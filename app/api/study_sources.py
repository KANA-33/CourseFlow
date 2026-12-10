"""Import an authorized Canvas document and index it for the existing AI module."""
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from app.api.coursework import DB, Identity
from app.api.course_content import authorized_canvas, require_unlocked
from app.api.access import get_authorized_file_ids
from app.api.study_content import get_openai_client
from app.canvas.content import download_file
from app.canvas.study_sources import accessible_files, accessible_pages, SUPPORTED
from app.canvas.study_readings import lesson_content, reading_pages
from app.ai.chunking import chunk_pages
from app.ai.document_parser import extract_pages
from app.ai.embeddings import embed_texts
from app.ai.retrieval import index_document
from app.db.models import CourseFile, DocumentChunk

router=APIRouter(prefix='/api/v1/courses/{course_id}/study-sources',tags=['study sources'])


@router.get('')
def sources(course_id:int,db:DB,user_id:Identity):
    with authorized_canvas(db,user_id,course_id) as (client,course):
        remote=accessible_files(client,course)+accessible_pages(client,course)
    if not remote:
        return []

    files = {
        str(file["id"]): file.get("filename") or file["display_name"]
        for file in remote
    }
    insert = sqlite_insert if db.get_bind().dialect.name == "sqlite" else pg_insert
    statement = insert(CourseFile).on_conflict_do_nothing(
        index_elements=[CourseFile.course_id, CourseFile.canvas_file_id]
    )
    db.execute(statement, [
        {"course_id": course_id, "canvas_file_id": file_id, "filename": files[file_id]}
        for file_id in sorted(files)
    ])
    rows = {
        row.canvas_file_id: row
        for row in db.scalars(select(CourseFile).where(
            CourseFile.course_id == course_id, CourseFile.canvas_file_id.in_(files)
        ))
    }
    result = []
    for file in remote:
        row = rows[str(file["id"])]
        result.append({
            "id": row.id,
            "title": file.get("display_name") or row.filename,
            "status": row.parse_status,
            "kind":file.get('kind','File'),
            "module_title":file.get('module_title'),
            "open_url":file.get('open_url') or f'{client.origin}/courses/{course.canvas_course_id}/files/{file["id"]}',
        })
    db.commit()
    return result


@router.post('/{file_id}/prepare')
def prepare(course_id:int,file_id:int,db:DB,user_id:Identity,
            allowed:Annotated[frozenset[int],Depends(get_authorized_file_ids)],
            provider:Annotated[httpx.Client | None,Depends(get_openai_client)]):
    if file_id not in allowed:raise HTTPException(404,'Study source unavailable')
    if provider is None:raise HTTPException(503,'Configure OPENAI_API_KEY on the backend to generate study content')
    row=db.get(CourseFile,file_id)
    try:
        with authorized_canvas(db,user_id,course_id) as (client,course):
            chunks,warnings,readings=read_material(client,course,row)
        if not chunks:raise HTTPException(422,'No readable text found. Scanned documents need OCR and are not supported yet')
        if len(chunks)>1500:raise HTTPException(422,'Document is too long; choose a shorter lecture file')
        with db.begin_nested():
            row=db.scalar(select(CourseFile).where(CourseFile.id==file_id).with_for_update())
            old={c.chunk_index:c for c in db.scalars(select(DocumentChunk).where(DocumentChunk.file_id==file_id))}
            for chunk in chunks:
                stored=old.pop(chunk.chunk_index,None)
                if stored is None:db.add(DocumentChunk(file_id=file_id,chunk_index=chunk.chunk_index,chunk_text=chunk.text,source_page=chunk.source_page))
                elif (stored.chunk_text,stored.source_page)!=(chunk.text,chunk.source_page):
                    stored.chunk_text=chunk.text;stored.source_page=chunk.source_page;stored.embedding=None;stored.vector_ref=None
            for stale in old.values():db.delete(stale)
            row.parse_status='ready';db.flush()
            count=index_document(db,file_id,lambda texts:embed_texts(provider,texts))
        db.commit()
        return {'id':file_id,'status':'ready','chunks':len(chunks),'new_embeddings':count,'warnings':warnings,'readings':readings}
    except HTTPException:raise
    except httpx.HTTPError:
        db.rollback();raise HTTPException(502,'Document indexing failed. Check the provider key, quota and connection') from None
    except (ValueError,KeyError,TypeError,RuntimeError):
        db.rollback();raise HTTPException(422,'Could not extract or index this document') from None


@router.get('/{file_id}/content')
def source_content(course_id:int,file_id:int,db:DB,user_id:Identity,
                   allowed:Annotated[frozenset[int],Depends(get_authorized_file_ids)]):
    if file_id not in allowed:raise HTTPException(404,'Study source unavailable')
    row=db.get(CourseFile,file_id)
    if not row.canvas_file_id.startswith('page:'):raise HTTPException(422,'Choose a class page')
    with authorized_canvas(db,user_id,course_id) as (client,course):
        source=next((p for p in accessible_pages(client,course) if p['id']==row.canvas_file_id),None)
        if source is None:raise HTTPException(404,'Class page unavailable')
        try:return lesson_content(client,course,source)
        except ValueError:raise HTTPException(403,'Class page is locked or unpublished') from None


def read_material(client,course,row):
    warnings=[];readings=[]
    if row.canvas_file_id.startswith('page:'):
        source=next((p for p in accessible_pages(client,course) if p['id']==row.canvas_file_id),None)
        if source is None:raise HTTPException(404,'Class page unavailable')
        pages,warnings,readings=reading_pages(client,course,source)
        chunks=chunk_pages(pages)
    else:
        file=client.get(client.course_path(course.canvas_course_id,f'files/{int(row.canvas_file_id)}'))
        require_unlocked(file)
        suffix=Path(file.get('filename') or row.filename).suffix.lower()
        if suffix not in SUPPORTED:raise HTTPException(422,'Use a PDF, PPTX, TXT, MD document or class page')
        data=download_file(client,file)
        with TemporaryDirectory(prefix='courseflow-study-') as folder:
            path=Path(folder)/('source'+suffix);path.write_bytes(data)
            chunks=chunk_pages(extract_pages(path))
    return chunks,warnings,readings


def material_fingerprint(file_id,chunks):
    from hashlib import sha256
    import json
    return sha256(json.dumps([(file_id,c.chunk_index,c.text) for c in chunks],ensure_ascii=False).encode()).hexdigest()


@router.get('/{file_id}/scope')
def inspect_scope(course_id:int,file_id:int,db:DB,user_id:Identity,
                  allowed:Annotated[frozenset[int],Depends(get_authorized_file_ids)]):
    if file_id not in allowed:raise HTTPException(404,'Study source unavailable')
    row=db.get(CourseFile,file_id)
    with authorized_canvas(db,user_id,course_id) as (client,course):
        try:chunks,warnings,readings=read_material(client,course,row)
        except (ValueError,KeyError,RuntimeError):raise HTTPException(422,'Could not read this study material') from None
    return {'id':file_id,'title':row.filename,'fingerprint':material_fingerprint(file_id,chunks),
            'readable':bool(chunks),'warnings':warnings,'readings':readings,'chunks':len(chunks)}

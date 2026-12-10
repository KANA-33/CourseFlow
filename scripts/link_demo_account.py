"""Trusted local binding of an empty login to this demo's existing Canvas user."""
import argparse
from sqlalchemy import delete, insert, select

from app.core.config import get_settings
from app.db.models import AccountCredential, AccountSession, Enrollment, QuizAttempt, StudyContent, StudyTask, User
from app.db.session import get_session_factory


def link_login(db,source_id,target_id):
    if source_id==target_id:return target_id
    if target_id!=get_settings().development_user_id:raise ValueError('Target must be the configured local Canvas user')
    source=db.get(User,source_id);target=db.get(User,target_id)
    if source is None or target is None or source.canvas_user_id or not target.canvas_user_id:
        raise ValueError('Expected an empty account and an existing Canvas identity')
    if db.get(AccountCredential,target_id) is not None:raise ValueError('Configured Canvas user already has a login')
    for model in (Enrollment,StudyTask,StudyContent,QuizAttempt):
        if db.scalar(select(model.user_id).where(model.user_id==source_id).limit(1)) is not None:
            raise ValueError('Source user has learning records and cannot be moved automatically')
    credential=db.execute(select(AccountCredential.__table__).where(AccountCredential.user_id==source_id)).mappings().one_or_none()
    if credential is None:raise ValueError('Source login not found')
    sessions=list(db.execute(select(AccountSession.__table__).where(AccountSession.user_id==source_id)).mappings())
    db.execute(delete(AccountSession).where(AccountSession.user_id==source_id))
    db.execute(delete(AccountCredential).where(AccountCredential.user_id==source_id))
    db.execute(insert(AccountCredential),[{**dict(credential),'user_id':target_id}])
    if sessions:db.execute(insert(AccountSession),[{**dict(session),'user_id':target_id} for session in sessions])
    db.flush()
    return target_id


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--from-user',type=int,required=True)
    args=parser.parse_args()
    with get_session_factory().begin() as db:
        target=link_login(db,args.from_user,get_settings().development_user_id)
    print(f'Login linked to configured Canvas user {target}; password and session tokens unchanged.')


if __name__=='__main__':main()

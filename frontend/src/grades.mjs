export function gradeView(payload, events) {
  const byId=new Map((payload?.assignments || []).filter(a=>a.assignment_id!=null).map(a=>[a.assignment_id,a]));
  const schedule=events.map(event=>{
    const row=byId.get(event.assignmentId);
    return row?{...event,score:row.score,possible:row.possible,grade:row.grade,status:row.status,missing:row.missing,late:row.late}:event;
  });
  const categories=(payload?.groups || []).map(group=>{
    const graded=payload.assignments.filter(a=>a.group_id===group.id&&a.counts_toward_total&&Number.isFinite(a.score)&&Number.isFinite(a.possible)&&a.possible>=0);
    const earned=graded.reduce((sum,a)=>sum+a.score,0),possible=graded.reduce((sum,a)=>sum+a.possible,0);
    return {...group,earned,possible,percent:possible?earned/possible*100:null};
  });
  return {total:payload?.current_score ?? null,categories,schedule};
}

export function submissionLabel(event) {
  if(event.status==='excused')return 'Excused';
  const state={graded:'Graded',submitted:'Submitted',pending_review:'Pending review',unsubmitted:'Not submitted',unknown:'Submission status unavailable'}[event.status] || 'Submission status unavailable';
  return state+(event.missing?' · Missing':event.late?' · Late':'');
}

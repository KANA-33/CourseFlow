import { deadlineOrder } from './canvasApi.mjs';

export const CURRENT_TERM = 'Fall 2026 Semester';
export function currentTermCourses(courses) {
  return courses.filter(course => {
    const term=(course.term_name || '').trim().toLowerCase();
    if(term===CURRENT_TERM.toLowerCase())return true;
    // Canvas puts the current off-campus orientation in a Continuous term.
    if(term && term!=='continuous')return false;
    const label=`${course.course_code || ''} ${course.name || ''}`;
    return /\b2026F\b|\bFall\s*2026\b/i.test(label);
  });
}

export const localDate = value => {
  if (!value) return null;
  const date = new Date(value);
  if (!Number.isFinite(date.getTime())) return null;
  return `${date.getFullYear()}-${String(date.getMonth()+1).padStart(2,'0')}-${String(date.getDate()).padStart(2,'0')}`;
};
export function friendlyDateTime(value, now = new Date()) {
  const day = localDate(value);
  if (!day) return null;
  const date = new Date(value);
  const tomorrow = new Date(now);
  tomorrow.setDate(now.getDate() + 1);
  const label = day === localDate(now) ? 'today' : day === localDate(tomorrow) ? 'tomorrow'
    : date.toLocaleDateString('en-US', {
      month: 'short', day: 'numeric',
      ...(date.getFullYear() !== now.getFullYear() && { year: 'numeric' }),
    });
  return `${label} at ${date.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' })}`;
}

const time = value => value ? new Date(value).toLocaleTimeString(undefined,{hour:'2-digit',minute:'2-digit',hour12:false}) : null;

export function nextStudyAssignment(schedule, tasks, now = Date.now()) {
  const completed = new Set(tasks.filter(task => task.status === 'done').map(task => task.assignmentId));
  let next;
  let nextDeadline = Infinity;
  for (const assignment of schedule) {
    const deadline = Date.parse(assignment.dueAt);
    if (deadline >= now && deadline < nextDeadline && !completed.has(assignment.assignmentId)) {
      next = assignment;
      nextDeadline = deadline;
    }
  }
  return next;
}

export function calendarTasks(items, savedTasks=[]) {
  return items.filter(item=>item.start_at).flatMap(item=>{
    const saved=item.assignment_id==null?null:savedTasks.find(task=>task.assignmentId===item.assignment_id);
    const day=item.all_day&&item.all_day_date?item.all_day_date:localDate(item.start_at);
    const task={id:saved?.id || `calendar-${item.id}`,backendId:saved?.backendId ?? null,assignmentId:item.assignment_id,
      course:item.course_id,title:item.title,type:item.item_type==='assignment'?'Assignment':'Calendar event',
      due:day,plannedDate:day,dueAt:item.start_at,dueTime:item.all_day?'All day':time(item.start_at),
      status:saved?.status || 'todo',url:item.html_url,readOnly:item.item_type!=='assignment'||item.assignment_id==null,
      reason:'Date and time from Canvas Calendar. Personal completion does not submit work to Canvas.'};
    if(item.item_type==='assignment' || !item.end_at)return [task];
    const finalDay=localDate(new Date(Date.parse(item.end_at)-1));
    const days=[];
    for(let cursor=day;cursor && cursor<=finalDay && days.length<366;){
      days.push({...task,id:`${task.id}:${cursor}`,plannedDate:cursor});
      const next=new Date(cursor+'T12:00:00');next.setDate(next.getDate()+1);cursor=localDate(next);
    }
    return days.length?days:[task];
  });
}

export function buildLiveData({ courses=[], assignments=[], modules=[], tasks=[], profile=null }, now=new Date()) {
  const today=localDate(now);
  const courseIds=new Set(courses.map(course=>course.id));
  const rows=deadlineOrder(assignments.filter(item=>courseIds.has(item.course_id)));
  const savedByAssignment=new Map(tasks.filter(task=>task.assignment_id!=null).map(task=>[task.assignment_id,task]));
  const schedule=rows.map(item=>({id:`assignment-${item.id}`,assignmentId:item.id,course:item.course_id,title:item.title,
    due:localDate(item.due_at),dueTime:time(item.due_at),dueAt:item.due_at,url:item.html_url,
    possible:item.points_possible,score:null,status:'unknown',category:null}));
  const asTask=(item,saved)=>({id:saved ? `task-${saved.id}` : `assignment-${item.id}`,backendId:saved?.id ?? null,
    assignmentId:saved?.assignment_id ?? item.id,course:saved?.course_id ?? item.course_id,title:saved?.title ?? item.title,
    type:'Assignment',due:localDate(saved?.due_at ?? item.due_at),dueAt:saved?.due_at ?? item.due_at,
    dueTime:time(saved?.due_at ?? item.due_at),plannedDate:localDate(saved?.due_at ?? item.due_at),
    effort:saved?.estimated_minutes ? saved.estimated_minutes/60 : null,importance:0,status:saved?.status ?? 'todo',
    url:item.html_url ?? null,reason:'Personal task completion does not submit work to Canvas.'});
  const mappedTasks=rows.map(item=>asTask(item,savedByAssignment.get(item.id)));
  mappedTasks.push(...tasks.filter(task=>task.assignment_id==null && courseIds.has(task.course_id)).map(task=>
    ({...asTask({},task),assignmentId:null,type:'Study task'})));
  const terms=[...new Set(courses.map(course=>course.term_name).filter(Boolean))];
  return {today,semester:terms.length===1?terms[0]:'Canvas',profile,
    courses:courses.map((course,index)=>({...course,code:course.course_code || course.name,short:course.name,
      color:['purple','blue','orange'][index%3],grading:[],syllabus:null})),
    schedule,tasks:mappedTasks,modules,lessons:[],reviewAssessments:[],weeks:[],materials:[]};
}

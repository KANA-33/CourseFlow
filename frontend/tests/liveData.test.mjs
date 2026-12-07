import test from 'node:test';
import assert from 'node:assert/strict';
import { buildLiveData, calendarTasks, currentTermCourses, friendlyDateTime, localDate, nextStudyAssignment } from '../src/liveData.mjs';
import { visibleTasks } from '../src/model.mjs';

const fixture={courses:[{id:7,name:'Real course',course_code:'LIVE-101',term_name:'Fall'}],
  assignments:[{id:42,course_id:7,title:'Actual assignment',due_at:'2026-12-10T18:00:00Z',points_possible:10,html_url:'https://canvas.example/assignment/42'}],
  modules:[{id:8,course:7,name:'Actual module'}],tasks:[],profile:{id:1,display_name:'Actual name'}};
test('friendly clock labels use local days and handle tomorrow across a year boundary', () => {
  const now = new Date(2026, 11, 31, 23, 59);
  assert.equal(friendlyDateTime(new Date(2026, 11, 31, 21, 41), now), 'today at 9:41 PM');
  assert.equal(friendlyDateTime(new Date(2027, 0, 1, 23, 59), now), 'tomorrow at 11:59 PM');
  assert.equal(friendlyDateTime(new Date(2027, 0, 2, 10, 30), now), 'Jan 2, 2027 at 10:30 AM');
  assert.equal(friendlyDateTime(null, now), null);
});
test('only Fall 2026 courses and explicitly current Continuous courses remain',()=>{
  const courses=[
    {id:1,term_name:'Fall 2026 Semester',name:'Current course'},
    {id:2,term_name:'Continuous',course_code:'Off-Campus-Living-2026F'},
    {id:3,term_name:'Spring 2024 Semester',name:'Old course'},
    {id:4,term_name:'Continuous',name:'Registration Guide Summer/Fall 2024'},
    {id:5,term_name:'Continuous',name:'Evergreen course'},
    {id:6,term_name:'Spring 2026 Semester',name:'Not Fall 2026'},
  ];
  assert.deepEqual(currentTermCourses(courses).map(c=>c.id),[1,2]);
  const data=buildLiveData({courses:currentTermCourses(courses),assignments:[
    {id:11,course_id:1,title:'Current'}, {id:12,course_id:3,title:'Old'}],tasks:[
    {id:13,course_id:3,assignment_id:null,title:'Old task'}]});
  assert.deepEqual(data.schedule.map(row=>row.title),['Current']);
  assert.equal(data.tasks.length,1);
});
test('live records map into original frontend without fabricated learning or grade data',()=>{
  const data=buildLiveData(fixture,new Date('2026-12-03T12:00:00Z'));
  assert.equal(data.courses[0].short,'Real course');
  assert.equal(data.schedule[0].title,'Actual assignment');
  assert.equal(data.schedule[0].score,null);
  assert.equal(data.schedule[0].status,'unknown');
  for(const key of ['lessons','reviewAssessments','materials','weeks']) assert.deepEqual(data[key],[]);
  assert.deepEqual(data.courses[0].grading,[]);
  assert.equal(data.tasks[0].due,localDate('2026-12-10T18:00:00Z'));
  assert.equal(data.profile.display_name,'Actual name');
});
test('saved task completion overrides assignment-derived task instead of duplicating it',()=>{
  const data=buildLiveData({...fixture,tasks:[{id:90,course_id:7,assignment_id:42,title:'Actual assignment',due_at:fixture.assignments[0].due_at,status:'done'}]});
  assert.equal(data.tasks.length,1);assert.equal(data.tasks[0].id,'task-90');
  assert.equal(data.tasks[0].backendId,90);assert.equal(data.tasks[0].status,'done');
});
test('Study next uses the nearest upcoming Canvas deadline across courses', () => {
  const now = new Date('2026-12-03T12:00:00Z');
  const data = buildLiveData({
    courses: [...fixture.courses, { id: 8, name: 'Another course' }],
    assignments: [
      fixture.assignments[0],
      { id: 43, course_id: 8, title: 'Later today', due_at: '2026-12-03T09:00:00-05:00' },
      { id: 44, course_id: 7, title: 'Already completed', due_at: '2026-12-03T13:00:00Z' },
      { id: 45, course_id: 7, title: 'Overdue today', due_at: '2026-12-03T11:00:00Z' },
    ],
    tasks: [
      { id: 90, course_id: 7, assignment_id: 44, status: 'done' },
      { id: 91, course_id: 8, assignment_id: 43, due_at: '2026-12-20T18:00:00Z', status: 'in_progress' },
    ],
  }, now);

  const next = nextStudyAssignment(data.schedule, data.tasks, now);
  assert.equal(next.assignmentId, 43);
  assert.equal(next.course, 8);
  assert.equal(next.dueAt, '2026-12-03T09:00:00-05:00');
});
test('Study next is empty when assignments are completed, undated or overdue', () => {
  const now = new Date('2026-12-03T12:00:00Z');
  const data = buildLiveData({
    ...fixture,
    assignments: [
      fixture.assignments[0],
      { id: 43, course_id: 7, title: 'Undated' },
      { id: 44, course_id: 7, title: 'Overdue', due_at: '2026-12-03T11:59:00Z' },
    ],
    tasks: [{ id: 90, course_id: 7, assignment_id: 42, status: 'done' }],
  }, now);

  assert.equal(nextStudyAssignment(data.schedule, data.tasks, now), undefined);
});
test('undated and unrelated assignments are not assigned invented deadlines or courses',()=>{
  const data=buildLiveData({...fixture,assignments:[{id:42,course_id:7,title:'Undated',due_at:null},{id:43,course_id:999,title:'Other user'}]});
  assert.equal(data.tasks.length,1);assert.equal(data.tasks[0].due,null);assert.equal(data.tasks[0].plannedDate,null);
});
test('multi-day events use their actual dates, with an exclusive midnight end',()=>{
  const tasks=calendarTasks([{id:'meeting',course_id:7,title:'Two day event',item_type:'event',
    start_at:'2026-12-03T12:00:00',end_at:'2026-12-05T00:00:00',all_day:true,all_day_date:'2026-12-03'}]);
  assert.deepEqual(tasks.map(item=>item.plannedDate),['2026-12-03','2026-12-04']);
});
test('Today follows actual calendar dates and never includes undated assignments',()=>{
  const data=buildLiveData({...fixture,assignments:[{id:42,course_id:7,title:'Undated',due_at:null}]});
  const items=calendarTasks([
    {id:'a',assignment_id:42,course_id:7,title:'Actual date override',start_at:'2026-12-04T17:00:00Z',item_type:'assignment'},
    {id:'b',course_id:7,title:'All-day event',start_at:'2026-12-03T00:00:00Z',all_day:true,all_day_date:'2026-12-03',item_type:'event'},
    {id:'c',course_id:7,title:'Undated',start_at:null,item_type:'assignment'},
  ],data.tasks);
  const today=visibleTasks(items,{filter:'all',status:'active',done:[],sort:'due',today:'2026-12-03',date:'2026-12-03'});
  assert.deepEqual(today.map(item=>item.title),['All-day event']);
  assert.equal(today[0].readOnly,true);
  assert.equal(items.length,2);
  assert.equal(items[0].backendId,null);
});

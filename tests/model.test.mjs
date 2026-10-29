import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import {daysUntil, priorityScore, gradeQuiz, visibleTasks, courseGrades} from '../src/model.mjs';
const context={};vm.createContext(context);vm.runInContext(fs.readFileSync(new URL('../src/data.js',import.meta.url),'utf8').replace('export const DATA =','globalThis.DATA ='),context);const D=context.DATA;
const opts={filter:'all',status:'active',done:[],sort:'priority',today:D.today};
test('priority ranks high workload above nearest deadline, while due sort changes order',()=>{assert.equal(visibleTasks(D.tasks,opts)[0].id,'t1');assert.equal(visibleTasks(D.tasks,{...opts,sort:'due'})[0].id,'t2');assert.equal(daysUntil(D.tasks[0],D.today),1);assert.equal(priorityScore(D.tasks[0],D.today),29);});
test('completed tasks leave active list and appear only under matching course filter',()=>{const p={...opts,done:['t1'],filter:'cs'};assert.deepEqual(Array.from(visibleTasks(D.tasks,p),t=>t.id),['t6','t4','t8']);assert.deepEqual(Array.from(visibleTasks(D.tasks,{...p,status:'done'}),t=>t.id),['t1']);assert.equal(visibleTasks(D.tasks,{...p,status:'done',filter:'db'}).length,0);});
test('each course quiz grades correct, incorrect, and missing answers',()=>{for(const qs of D.lessons.map(l=>l.quiz)){const correct=Object.fromEntries(qs.map((q,i)=>[i,q.answer]));assert.equal(gradeQuiz(qs,correct),3);assert.equal(gradeQuiz(qs,{...correct,2:(qs[2].answer+1)%3}),2);assert.equal(gradeQuiz(qs,{}),0);}});

test('study tasks, materials, and exam steps resolve to lessons in the correct course',()=>{
 for(const task of D.tasks){const lesson=D.lessons.find(l=>l.id===task.lesson);assert.ok(lesson);assert.equal(lesson.course,task.course);}
 for(const m of D.materials){const week=D.weeks.find(w=>w.id===m.week);assert.ok(week);assert.equal(week.course,m.course);assert.ok(m.date>=week.start&&m.date<=week.end);if(m.lesson){const lesson=D.lessons.find(l=>l.id===m.lesson);assert.ok(lesson);assert.equal(lesson.course,m.course);}}
 for(const exam of D.exams)for(const step of exam.steps){assert.equal(D.lessons.find(l=>l.id===step.lesson)?.course,exam.course);assert.ok(['preview','review','quiz'].includes(step.mode));}
 assert.ok(D.tasks.some(t=>t.type==='Preview'));assert.ok(D.tasks.some(t=>t.type==='Review'));
});

test('current grade combines weighted category averages and ignores ungraded work',()=>{
 const cs=D.courses.find(c=>c.id==='cs');const events=D.schedule.filter(e=>e.course==='cs');
 const result=courseGrades(cs.grading,events);assert.ok(Math.abs(result.total-87.6)<1e-9);
 assert.equal(result.categories.find(g=>g.id==='assignment').earned,45);
 assert.equal(result.categories.find(g=>g.id==='assignment').possible,50);
 assert.equal(courseGrades(cs.grading,events.filter(e=>e.score!==null)).total,result.total);
});
test('grade treats an earned zero as a grade and empty categories as ungraded',()=>{
 const groups=[{id:'exam',weight:40},{id:'assignment',weight:60}];
 assert.equal(courseGrades(groups,[]).total,null);
 const result=courseGrades(groups,[{category:'exam',score:0,possible:100},{category:'assignment',score:null,possible:100}]);
 assert.equal(result.total,0);assert.equal(result.categories[1].percent,null);
 assert.equal(courseGrades(groups,[{category:'exam',score:80,possible:100}]).total,80);
});
test('every sample course has ten valid weeks and grading weights sum to 100',()=>{
 for(const course of D.courses){assert.equal(course.grading.reduce((n,g)=>n+g.weight,0),100);
 assert.equal(D.weeks.filter(w=>w.course===course.id).length,10);
 for(const event of D.schedule.filter(e=>e.course===course.id)){assert.ok(course.grading.some(g=>g.id===event.category));assert.ok(event.score===null||Number.isFinite(event.score));}
 }
});

test('each review target has a due date and matching study materials and practice quiz',()=>{
 for(const a of D.reviewAssessments){assert.ok(a.due);assert.equal(D.lessons.find(l=>l.id===a.quizLesson)?.course,a.course);
 for(const id of a.lessonIds){assert.equal(D.lessons.find(l=>l.id===id)?.course,a.course);assert.ok(D.materials.some(m=>m.lesson===id));}}
});

test('calendar uses planned date rather than deadline and combines course and completion filters',()=>{
 const today=visibleTasks(D.tasks,{...opts,date:D.today});
 assert.ok(today.some(t=>t.id==='t1'&&t.due!==D.today));
 assert.ok(today.every(t=>t.plannedDate===D.today));
 assert.ok(!today.some(t=>t.id==='t8'));
 assert.deepEqual(Array.from(visibleTasks(D.tasks,{...opts,date:'2026-11-03',filter:'cs'}),t=>t.id),['t8']);
 assert.equal(visibleTasks(D.tasks,{...opts,date:'2026-11-03',filter:'db'}).length,0);
 assert.equal(visibleTasks(D.tasks,{...opts,date:'2026-11-03',done:['t8']}).length,0);
 assert.ok(D.tasks.every(t=>/^\d{4}-\d{2}-\d{2}$/.test(t.plannedDate)&&/^\d{2}:\d{2}$/.test(t.dueTime)));
});

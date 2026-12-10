import test from 'node:test';
import assert from 'node:assert/strict';
import {nextClassPreview} from '../src/nextClass.mjs';
const courses=[{id:1,name:'Micro'},{id:2,name:'Cloud'}];
const schedules={1:{days:[1,4],start_time:'12:55',time_zone:'America/New_York'},2:{days:[1,4],start_time:'14:30',time_zone:'America/New_York'}};
test('preview picks the closest future class, independent of assignment deadlines',()=>{
  const result=nextClassPreview(courses,schedules,new Date('2026-12-10T21:00:00Z'));
  assert.equal(result.course.id,1);assert.equal(result.startsAt,'2026-12-11T17:55:00.000Z');
});
test('a class already started is skipped for the next upcoming class',()=>{
  assert.equal(nextClassPreview(courses,schedules,new Date('2026-12-11T18:00:00Z')).course.id,2);
});
test('expired terms and missing schedules do not recommend classes',()=>{
  assert.equal(nextClassPreview(courses,{1:{...schedules[1],valid_until:'2026-12-10T00:00:00Z'}},new Date('2026-12-10T21:00:00Z')),null);
  assert.equal(nextClassPreview(courses,{},new Date()),null);
});
test('course timezone observes daylight saving time',()=>{
  const result=nextClassPreview(courses,{1:{...schedules[1],days:[0],start_time:'09:00'}},new Date('2027-03-13T21:00:00Z'));
  assert.equal(result.startsAt,'2027-03-15T13:00:00.000Z');
});

test('carousel contains all courses on the nearest class day in time order',async()=>{
  const {nextClassPreviews}=await import('../src/nextClass.mjs');
  const extra={id:3,name:'Monday class'};
  const result=nextClassPreviews([...courses,extra],{...schedules,3:{days:[0],start_time:'09:00',time_zone:'America/New_York'}},new Date('2026-12-10T21:00:00Z'));
  assert.deepEqual(result.map(item=>item.course.id),[1,2]);
});
test('carousel removes started classes without mixing in the following week',async()=>{
  const {nextClassPreviews}=await import('../src/nextClass.mjs');
  assert.deepEqual(nextClassPreviews(courses,schedules,new Date('2026-12-11T18:00:00Z')).map(item=>item.course.id),[2]);
  assert.deepEqual(nextClassPreviews(courses,{},new Date()),[]);
});

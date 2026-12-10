import test from 'node:test';
import assert from 'node:assert/strict';
import {orderStudySources,preferredStudySource} from '../src/studySources.mjs';
test('class pages are chronological and preview selects the next date',()=>{
 const sources=orderStudySources([{id:2,kind:'Page',title:'Class 28 - Dec 11'},{id:1,kind:'Page',title:'Class 27 - Dec 8'},{id:3,kind:'File',title:'Syllabus.pdf'}],{code:'SOCY.2026F'},new Date('2026-12-10T12:00:00'));
 assert.deepEqual(sources.map(s=>s.id),[1,2,3]);
 assert.equal(preferredStudySource(sources,'preview',new Date('2026-12-10T12:00:00')).id,2);
 assert.equal(preferredStudySource(sources,'review',new Date('2026-12-10T12:00:00')).id,1);
});

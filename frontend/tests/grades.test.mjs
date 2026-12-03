import test from 'node:test';
import assert from 'node:assert/strict';
import {gradeView,submissionLabel} from '../src/grades.mjs';

test('Canvas total is authoritative, earned zero survives, ungraded stays null',()=>{
  const result=gradeView({current_score:91.23,groups:[{id:1,name:'Work'}],assignments:[
    {assignment_id:5,group_id:1,score:0,possible:10,status:'graded',counts_toward_total:true},
    {assignment_id:6,group_id:1,score:null,possible:10,status:'unsubmitted',counts_toward_total:true},
    {assignment_id:7,group_id:1,score:100,possible:100,status:'graded',counts_toward_total:false}
  ]},[{assignmentId:5},{assignmentId:6}]);
  assert.equal(result.total,91.23);assert.equal(result.categories[0].percent,0);
  assert.equal(result.schedule[0].score,0);assert.equal(result.schedule[1].score,null);
});
test('unavailable total is not calculated from assignment points',()=>{
  assert.equal(gradeView(null,[]).total,null);
  assert.equal(submissionLabel({status:'submitted',late:true}),'Submitted · Late');
  assert.equal(submissionLabel({status:'excused'}),'Excused');
});
test('zero-point extra credit contributes earned points without a denominator',()=>{
  const result=gradeView({groups:[{id:1}],assignments:[{group_id:1,score:8,possible:10,counts_toward_total:true},{group_id:1,score:1,possible:0,counts_toward_total:true}]},[]);
  assert.equal(result.categories[0].earned,9);assert.equal(result.categories[0].percent,90);
});

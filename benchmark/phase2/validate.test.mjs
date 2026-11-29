import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {validateCases,validateSplit,lockTest,digest} from './validate.mjs';
const dev=JSON.parse(fs.readFileSync(new URL('../dev/phase2/cases.json',import.meta.url),'utf8'));
const clone=()=>structuredClone(dev);
test('Dev has 20 labeled cases and six substantive pairs',()=>assert.deepEqual(validateCases(dev,'dev'),{count:20,pairs:6}));
test('Independent arithmetic checks all numeric Gold',()=>{
  const expected=new Map([
    ['D201',q=>q.inputs.Q3],['D202',q=>q.inputs.Q1+q.inputs.Q2+q.inputs.Q3],
    ['D203',q=>(q.inputs.margin2024/q.inputs.margin2023-1)*100],
    ['D204',q=>(q.inputs.margin2024-q.inputs.margin2023)*100],
    ['D209',q=>q.inputs.npat_quarters.reduce((a,b)=>a+b)/((q.inputs.equity_start+q.inputs.equity_end)/2)],
    ['D217',q=>q.inputs.YTD9M-q.inputs.YTD6M],['D218',q=>q.inputs.Q3],
    ['D219',q=>q.inputs.current_Q3/q.inputs.previous_year_Q3-1],
    ['D220',q=>q.inputs.current_Q3/q.inputs.current_Q2-1]]);
  for(const q of dev.filter(q=>typeof q.gold.value==='number'))assert(Math.abs(q.gold.value-expected.get(q.id)(q))<1e-8,q.id);
});
test('Rank winner changes, empty has complete inputs, missing is not empty',()=>{
  const rows=dev[4].inputs.rows;
  assert.equal([...rows].sort((a,b)=>b.current-a.current)[0].ticker,dev[4].gold.value);
  assert.equal([...rows].sort((a,b)=>b.current/b.base-a.current/a.base)[0].ticker,dev[5].gold.value);
  assert(dev[6].inputs.rows.every(r=>r.base>0&&r.current/r.base-1<=1));
  assert.equal(dev[7].inputs.rows[1].base,null);
  assert.equal(dev[7].gold.status,'missing_data');
});
test('Reject missing pair, fake real provenance, duplicate IDs and absent ambiguity label',()=>{
  const a=clone();a.pop();assert.throws(()=>validateCases(a,'dev'),/Incomplete pair/);
  const b=clone();b[0].data_origin='real';assert.throws(()=>validateCases(b,'dev'),/PDF/);
  const c=clone();c[1].id=c[0].id;assert.throws(()=>validateCases(c,'dev'),/Duplicate/);
  const d=clone();d[10].ambiguity_type=null;assert.throws(()=>validateCases(d,'dev'),/ambiguity/);
});
// These are disposable tooling fixtures, not research benchmark questions.
function privateFixtures(){return Array.from({length:80},(_,i)=>({...structuredClone(dev[16]),id:`FIXTURE${i}`,split:'test',family_id:'private_fixture',template_group_id:'private_fixture',source_scenario_id:'private_fixture',question:`[Bảng giả lập] disposable tooling fixture ${i}`}));}
test('Reject family/template/scenario/pair/ID/text leakage and insufficient count',()=>{
  for(const key of ['family_id','template_group_id','source_scenario_id','pair_id','id','question']){
    const p=privateFixtures();p[0][key]=dev[0][key];
    assert.throws(()=>validateSplit(dev,p));
  }
  assert.throws(()=>validateSplit(dev,privateFixtures().slice(0,1)),/100/);
  const p=privateFixtures();assert.throws(()=>validateSplit(dev,p,[{family_id:'private_fixture'}]),/leakage/);
});
test('Lock requires review bound to hash, cannot overwrite, and detects changed input',()=>{
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'tv4-lock-'));
  try{
    const bytes=JSON.stringify(privateFixtures());fs.writeFileSync(path.join(dir,'cases.json'),bytes);
    const review={family_separation_reviewed_by:'unit-test-only',pilot_variants_excluded:true,cases_sha256:'wrong'};
    fs.writeFileSync(path.join(dir,'review.json'),JSON.stringify(review));
    assert.throws(()=>lockTest(dir,dev),/exact case bytes/);
    review.cases_sha256=digest(bytes);fs.writeFileSync(path.join(dir,'review.json'),JSON.stringify(review));
    const lock=lockTest(dir,dev);assert.equal(lock.test,80);
    assert.throws(()=>lockTest(dir,dev),/EEXIST/);
    fs.appendFileSync(path.join(dir,'cases.json'),' ');assert.notEqual(digest(fs.readFileSync(path.join(dir,'cases.json'))),lock.cases_sha256);
  }finally{
    assert.equal(path.dirname(path.resolve(dir)),path.resolve(os.tmpdir()));
    assert(path.basename(dir).startsWith('tv4-lock-'));
    fs.rmSync(dir,{recursive:true,force:true});
  }
});

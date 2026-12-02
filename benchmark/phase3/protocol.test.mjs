import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {sha,verifyConfig,packet,makePlan,collect,prepare,collectDirectory,read} from './protocol.mjs';
import {validateDiagnostic,validateQuery} from './diagnostics.mjs';
function fixture(fn){
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'tv4-phase3-'));
 try{
  const file=path.join(dir,'artifact.txt');fs.writeFileSync(file,'synthetic tooling fixture');
  const a={path:file,sha256:sha(fs.readFileSync(file))};const h='a'.repeat(64);
  const c={version:1,questions_sha256:h,gold_sha256:h,snapshot:a,seeds:[11,22,33],repair_max_calls:3,
   acceptance:{phase2_reviewed_by:'fixture-reviewer',test_family_reviewed_by:'fixture-reviewer',gold_reviewed_by:'fixture-reviewer',snapshot_reviewed_by:'fixture-reviewer',execution_isolation_reviewed_by:'fixture-reviewer',questions_sha256:h,gold_sha256:h,snapshot_sha256:a.sha256},
   builds:['B0','A','B','C'].map(method=>({method,version:'fixture-v1',artifact:a,prompt:a,llm:{provider:'fixture',model:'fixture',model_version:'v1',api_version:'v1',temperature:0,max_output_tokens:100}}))};
  return fn(c,file);
 }finally{assert.equal(path.dirname(path.resolve(dir)),path.resolve(os.tmpdir()));assert(path.basename(dir).startsWith('tv4-phase3-'));fs.rmSync(dir,{recursive:true,force:true});}
}
test('Packet is an allowlist: no Gold, family, source selection or formulas',()=>{
 assert.deepEqual(packet({id:'Q1',question:'Synthetic question',question_date:'2026-12-02',gold:{value:123},inputs:{answer:123},family_id:'secret',source_cell_ids:['answer']}),{question_id:'Q1',question:'Synthetic question',question_date:'2026-12-02'});
});
test('Schedule pairs seeds/modes, counts B0 once and LLM three times each',()=>fixture(c=>{
 const p=makePlan(c,[{id:'Q1'},{id:'Q2'}]);assert.equal(p.jobs.length,38);
 assert.equal(p.jobs.filter(j=>j.method==='B0').length,2);
 assert.equal(new Set(p.jobs.map(j=>j.job_id)).size,38);
 assert(p.jobs.filter(j=>j.mode==='first_pass'&&j.method!=='B0').every(j=>j.max_llm_calls===1));
}));
test('Reject absent approvals, altered artifacts, unequal models and repeated seeds',()=>fixture((c,file)=>{
 for(const change of [x=>x.acceptance.gold_reviewed_by=null,x=>x.builds[1].llm.model='mock',x=>x.builds[2].llm.model='different',x=>x.seeds=[1,1,1],x=>x.acceptance.snapshot_sha256='b'.repeat(64)]){
  const x=structuredClone(c);change(x);assert.throws(()=>verifyConfig(x));
 }
 fs.appendFileSync(file,'tampered');assert.throws(()=>verifyConfig(c),/changed/);
}));
test('Missing/failed jobs retained; budget violation never disappears',()=>fixture(c=>{
 const p=makePlan(c,[{id:'Q1'}]);const job=p.jobs.find(j=>j.method==='A');
 const r={...job,raw_response:'invalid JSON',output:null,error_type:'parse_error',execution_meta:{latency_ms:12,num_llm_calls:1,prompt_tokens:4,completion_tokens:2,total_tokens:6}};
 const rows=collect(p,[r]);assert.equal(rows.length,19);assert.equal(rows.filter(r=>r.collection_status==='missing_record').length,18);assert.equal(rows.find(r=>r.job_id===job.job_id).collection_status,'execution_error');
 r.execution_meta.num_llm_calls=2;assert(collect(p,[r]).find(x=>x.job_id===job.job_id).errors.includes('call_budget_exceeded'));
 assert.throws(()=>collect(p,[r,r]),/Duplicate/);assert.throws(()=>collect(p,[{job_id:'unknown'}]),/Unknown/);
}));
test('Diagnostic provenance required; query is data, never arbitrary code',()=>{
 const d={id:'DX001',split:'diagnostic',origin_split:'dev',origin_job_id:'fixture',origin_log_sha256:'a'.repeat(64),observed_error:'synthetic unit-test error',question:'fixture',created_by:'unit-test',created_at:'2026-12-02',status:'pending_annotation'};
 assert(validateDiagnostic(d));assert.throws(()=>validateDiagnostic({...d,split:'test'}));assert.throws(()=>validateDiagnostic({...d,origin_log_sha256:''}));
 validateQuery({op:'divide',args:[{op:'input',cell_id:'SYN_A'},{op:'constant',value:2}]});
 assert.throws(()=>validateQuery({op:'eval',code:'process.exit()'}));
 assert.throws(()=>validateDiagnostic({...d,status:'reviewed',annotated_by:'same',reviewed_by:'same'}));
});
test('Full custody smoke test: prepare, collect missing jobs, reject overwrite/tampering',()=>fixture((c,file)=>{
 const target=path.resolve('runs/phase3',`tool-test-${process.pid}-${Date.now()}`);
 const folder=path.dirname(file);
 const qs=[{id:'SYN_Q1',question:'Synthetic smoke input only',question_date:'2026-12-02',gold:{value:999},inputs:{secret:999}}];
 const qpath=path.join(folder,'questions.json'),gpath=path.join(folder,'answers.json'),cfg=path.join(folder,'config.json'),raw=path.join(folder,'raw.jsonl');
 fs.writeFileSync(qpath,JSON.stringify(qs));fs.writeFileSync(gpath,'[]');
 c.questions_sha256=sha(fs.readFileSync(qpath));c.gold_sha256=sha(fs.readFileSync(gpath));
 c.acceptance.questions_sha256=c.questions_sha256;c.acceptance.gold_sha256=c.gold_sha256;
 fs.writeFileSync(cfg,JSON.stringify(c));fs.writeFileSync(raw,'');
 try{
  assert.deepEqual(prepare(cfg,qpath,gpath,target),{questions:1,jobs:19});
  assert(!fs.readFileSync(path.join(target,'questions.for-runner.json'),'utf8').includes('999'));
  assert.throws(()=>prepare(cfg,qpath,gpath,target),/overwrite/);
  assert.deepEqual(collectDirectory(target,raw),{jobs:19,collected:0});
  assert.equal(read(path.join(target,'collection.json')).counts.missing_record,19);
  assert.equal(fs.readFileSync(path.join(target,'raw.received.jsonl'),'utf8'),'');
  assert.throws(()=>collectDirectory(target,raw),/overwrite/);
  fs.appendFileSync(path.join(target,'questions.for-runner.json'),' ');
  assert.throws(()=>collectDirectory(target,raw),/changed/);
 }finally{
  assert.equal(path.dirname(target),path.resolve('runs/phase3'));
  if(fs.existsSync(target))fs.rmSync(target,{recursive:true,force:true});
 }
}));

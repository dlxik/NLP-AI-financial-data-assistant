// TV4 custody/collection only: no model calls, no scoring, no Gold in model packets.
import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
export const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
export const read=p=>JSON.parse(fs.readFileSync(p,'utf8').replace(/^\uFEFF/,''));
const hash=p=>sha(fs.readFileSync(p));
const methods=['B0','A','B','C'];
const finite=n=>typeof n==='number'&&Number.isFinite(n)&&n>=0;
const named=s=>typeof s==='string'&&s.trim()&&!/TBD|pending|mock/i.test(s);
function artifact(a){assert(a?.path&&/^[a-f0-9]{64}$/.test(a.sha256),'Artifact requires path/hash');assert.equal(hash(a.path),a.sha256,'Frozen artifact changed');}
export function verifyConfig(c){
 assert.equal(c.version,1);
 for(const k of ['phase2_reviewed_by','test_family_reviewed_by','gold_reviewed_by','snapshot_reviewed_by','execution_isolation_reviewed_by'])assert(named(c.acceptance?.[k]),`Missing acceptance: ${k}`);
 assert.equal(c.acceptance?.questions_sha256,c.questions_sha256,'Acceptance not bound to questions');
 assert.equal(c.acceptance?.gold_sha256,c.gold_sha256,'Acceptance not bound to Gold');
 assert.equal(c.acceptance?.snapshot_sha256,c.snapshot?.sha256,'Acceptance not bound to snapshot');
 assert(/^[a-f0-9]{64}$/.test(c.questions_sha256)&&/^[a-f0-9]{64}$/.test(c.gold_sha256));
 artifact(c.snapshot);
 assert.equal(c.builds.length,4);assert.deepEqual([...c.builds.map(b=>b.method)].sort(),[...methods].sort());
 assert(Array.isArray(c.seeds)&&c.seeds.length>=3&&new Set(c.seeds).size===c.seeds.length&&c.seeds.every(Number.isSafeInteger),'Need at least three distinct run seeds');
 assert(Number.isSafeInteger(c.repair_max_calls)&&c.repair_max_calls>=2,'Repair mode needs total call budget >=2');
 let shared;
 for(const b of c.builds){
  artifact(b.artifact);assert(named(b.version),'Missing build version');
  if(b.method!=='B0'){
   for(const k of ['provider','model','model_version','api_version'])assert(named(b.llm?.[k]),`Missing LLM ${k}`);
   assert(finite(b.llm.temperature)&&Number.isSafeInteger(b.llm.max_output_tokens)&&b.llm.max_output_tokens>0);
   const config=JSON.stringify([b.llm.provider,b.llm.model,b.llm.model_version,b.llm.api_version,b.llm.temperature,b.llm.max_output_tokens]);
   if(shared)assert.equal(config,shared,'A/B/C must share model configuration');else shared=config;
   artifact(b.prompt);
  }
 }
 return true;
}
// Do not pass family, selected operands, formula, candidate labels or Gold to models.
export function packet(q){
 assert(typeof q.id==='string'&&q.id&&typeof q.question==='string'&&q.question&&q.question_date);
 return {question_id:q.id,question:q.question,question_date:q.question_date};
}
export function makePlan(c,questions){
 verifyConfig(c);assert(questions.length&&new Set(questions.map(q=>q.id)).size===questions.length,'Empty/duplicate questions');
 const jobs=[];
 for(const b of c.builds)for(const mode of b.method==='B0'?['first_pass']:['first_pass','repair'])for(const [runIndex,seed] of (b.method==='B0'?[c.seeds[0]]:c.seeds).entries())for(const q of questions){
  jobs.push({job_id:`${b.method}.${mode}.${runIndex+1}.${q.id}`,method:b.method,mode,run:runIndex+1,seed,question_id:q.id,max_llm_calls:b.method==='B0'?0:mode==='first_pass'?1:c.repair_max_calls});
 }
 return {version:1,created_at:new Date().toISOString(),status:'planned_not_executed',config_sha256:sha(JSON.stringify(c)),questions_sha256:c.questions_sha256,gold_sha256:c.gold_sha256,snapshot_sha256:c.snapshot.sha256,question_count:questions.length,jobs};
}
// Preserve one row for every scheduled job, even if missing, malformed or timed out.
export function collect(plan,records){
 const expected=new Map(plan.jobs.map(j=>[j.job_id,j]));const seen=new Map();
 for(const r of records){assert(expected.has(r.job_id),'Unknown job');assert(!seen.has(r.job_id),'Duplicate job');seen.set(r.job_id,r);}
 return plan.jobs.map(job=>{
  const r=seen.get(job.job_id);
  if(!r)return {...job,collection_status:'missing_record',raw_response:null,output:null,errors:['No record; keep this job in denominator']};
  const errors=[];
  for(const key of ['method','mode','run','seed','question_id'])if(r[key]!==job[key])errors.push(`mismatched_${key}`);
  if(typeof r.raw_response!=='string')errors.push('missing_raw_response');
  const meta=r.execution_meta;
  for(const key of ['latency_ms','num_llm_calls','prompt_tokens','completion_tokens','total_tokens'])if(!finite(meta?.[key]))errors.push(`missing_or_invalid_${key}`);
  if(meta){
   for(const key of ['num_llm_calls','prompt_tokens','completion_tokens','total_tokens'])if(!Number.isSafeInteger(meta[key]))errors.push(`non_integer_${key}`);
   if(meta.num_llm_calls>job.max_llm_calls)errors.push('call_budget_exceeded');
   if(meta.total_tokens!==meta.prompt_tokens+meta.completion_tokens)errors.push('token_total_mismatch');
   if(job.method==='B0'&&(meta.num_llm_calls!==0||meta.total_tokens!==0))errors.push('B0_used_LLM');
  }
  // Only transport/identity checks here; TV3/TV5 owns full Output Contract validation.
  if(!r.error_type&&(!r.output||r.output.question_id!==job.question_id))errors.push('missing_or_mismatched_output');
  return {...job,collection_status:errors.length?'invalid_record':r.error_type?'execution_error':'collected',raw_response:r.raw_response??null,output:r.output??null,execution_meta:meta??null,error_type:r.error_type??null,errors,original_record:r};
 });
}
function privateOutput(dir){
 const root=path.resolve('runs/phase3'),target=path.resolve(dir);
 assert(target.startsWith(root+path.sep),'Output must be a new subdirectory of runs/phase3');
 assert(!fs.existsSync(target),'Never overwrite a run directory');return target;
}
export function prepare(configPath,questionPath,goldPath,dir){
 const c=read(configPath);assert.equal(hash(questionPath),c.questions_sha256);assert.equal(hash(goldPath),c.gold_sha256);
 const qs=read(questionPath),plan=makePlan(c,qs),target=privateOutput(dir);
 fs.mkdirSync(target,{recursive:true});
 const write=(n,x)=>fs.writeFileSync(path.join(target,n),JSON.stringify(x,null,2)+'\n',{flag:'wx'});
 write('plan.json',plan);write('config.json',c);write('questions.for-runner.json',qs.map(packet));
 write('custody.json',{plan_sha256:hash(path.join(target,'plan.json')),config_sha256:hash(path.join(target,'config.json')),packet_sha256:hash(path.join(target,'questions.for-runner.json')),status:'prepared_not_executed'});
 return {questions:qs.length,jobs:plan.jobs.length};
}
export function collectDirectory(dir,resultPath){
 assert(path.resolve(dir).startsWith(path.resolve('runs/phase3')+path.sep),'Collection must stay private');
 const custody=read(path.join(dir,'custody.json'));
 for(const [n,k] of [['plan.json','plan_sha256'],['config.json','config_sha256'],['questions.for-runner.json','packet_sha256']])assert.equal(hash(path.join(dir,n)),custody[k],'Session files changed');
 verifyConfig(read(path.join(dir,'config.json')));
 const text=fs.readFileSync(resultPath,'utf8'),records=text.split(/\r?\n/).filter(s=>s.trim()).map(s=>JSON.parse(s));
 const rows=collect(read(path.join(dir,'plan.json')),records);
 for(const name of ['raw.received.jsonl','collected.jsonl','collection.json'])assert(!fs.existsSync(path.join(dir,name)),'Never overwrite a collection');
 fs.writeFileSync(path.join(dir,'raw.received.jsonl'),text,{flag:'wx'});
 fs.writeFileSync(path.join(dir,'collected.jsonl'),rows.map(r=>JSON.stringify(r)).join('\n')+'\n',{flag:'wx'});
 fs.writeFileSync(path.join(dir,'collection.json'),JSON.stringify({raw_log_sha256:sha(text),collected_sha256:hash(path.join(dir,'collected.jsonl')),jobs:rows.length,counts:rows.reduce((o,r)=>(o[r.collection_status]=(o[r.collection_status]??0)+1,o),{}),contract_validation:'pending_TV3_TV5',scoring:'not_performed'},null,2)+'\n',{flag:'wx'});
 return {jobs:rows.length,collected:rows.filter(r=>r.collection_status==='collected').length};
}
if(process.argv[1]&&path.resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 const [cmd,...args]=process.argv.slice(2);
 if(cmd==='prepare'){assert.equal(args.length,4);console.log(prepare(...args));}
 else if(cmd==='collect'){assert.equal(args.length,2);console.log(collectDirectory(...args));}
 else throw Error('Usage: protocol.mjs prepare CONFIG QUESTIONS GOLD runs/phase3/SESSION | collect SESSION RAW_JSONL');
}

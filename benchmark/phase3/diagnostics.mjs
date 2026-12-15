import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {sha,read} from './protocol.mjs';
// Annotator query format proposal. Never evaluated here or inferred from model output.
export function validateQuery(q,depth=0){
 assert(depth<32,'Query too deep');assert(q&&typeof q==='object');
 if(q.kind==='clarify'){
  assert(typeof q.metric==='string'&&q.metric.trim(),'Clarify metric required');
  assert(typeof q.ticker==='string'&&q.ticker.trim(),'Clarify ticker required');
  assert(Array.isArray(q.candidates)&&q.candidates.length>0,'Clarify candidates required');
  assert(q.candidates.every(c=>typeof c==='string'&&c.trim()),'Invalid clarify candidate');
  assert(new Set(q.candidates).size===q.candidates.length,'Duplicate clarify candidate');
  assert(typeof q.reason==='string'&&q.reason.trim(),'Clarify reason required');
  return;
 }
 if(q.op==='input'){assert(typeof q.cell_id==='string'&&q.cell_id);return;}
 if(q.op==='constant'){assert(typeof q.value==='number'&&Number.isFinite(q.value));return;}
 assert(['add','subtract','multiply','divide'].includes(q.op),'Unsupported operator');
 assert(Array.isArray(q.args)&&q.args.length===2);q.args.forEach(a=>validateQuery(a,depth+1));
}
export function validateDiagnostic(d){
 assert(/^DX[0-9A-Za-z_-]+$/.test(d.id));assert.equal(d.split,'diagnostic');
 assert(['dev','test'].includes(d.origin_split));
 for(const k of ['origin_job_id','observed_error','question','created_by','created_at'])assert(typeof d[k]==='string'&&d[k].trim(),`Missing ${k}`);
 assert(/^[a-f0-9]{64}$/.test(d.origin_log_sha256),'Need original log hash');
 assert(['pending_annotation','annotated','reviewed'].includes(d.status));
 if(d.status!=='pending_annotation'){
  assert(d.annotated_by&&d.gold_query);validateQuery(d.gold_query);
  assert(d.expected_result&&d.source_cell_ids?.length,'Missing independent result/source cells');
 }
 if(d.status==='reviewed')assert(d.reviewed_by&&d.reviewed_by!==d.annotated_by,'Independent review required');
 return true;
}
export function appendDiagnostic(file,d){
 validateDiagnostic(d);
 const target=path.resolve(file),root=path.resolve('runs/phase3');
 assert(target.startsWith(root+path.sep),'Diagnostic register must stay private in runs/phase3');
 const records=fs.existsSync(target)?read(target):[];
 assert(!records.some(r=>r.id===d.id),'Duplicate diagnostic ID');
 fs.mkdirSync(path.dirname(target),{recursive:true});
 fs.writeFileSync(target,JSON.stringify([...records,d],null,2)+'\n');
 return {count:records.length+1};
}
if(process.argv[1]&&path.resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 const [file,recordPath,logPath]=process.argv.slice(2);assert(file&&recordPath&&logPath);
 const d=read(recordPath);assert.equal(sha(fs.readFileSync(logPath)),d.origin_log_sha256,'Wrong originating log');
 const records=fs.readFileSync(logPath,'utf8').split(/\r?\n/).filter(s=>s.trim()).map(s=>JSON.parse(s));
 assert(records.some(r=>r.job_id===d.origin_job_id),'Unknown originating job');
 console.log(appendDiagnostic(file,d));
}

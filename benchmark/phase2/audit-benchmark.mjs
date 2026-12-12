import assert from 'node:assert/strict';
import fs from 'node:fs';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
import path from 'node:path';
import {validateCases,validateSplit} from './validate.mjs';
// Exact rational arithmetic, independent of the Number-based question builders.
export function rational(expression,inputs){
 const tokens=expression.match(/[a-z_]+\d*|\d+|[()+\-*/]/gi)||[];
 assert.equal(tokens.join(''),expression.replace(/\s/g,''),'Unsupported expression syntax');
 let i=0;
 const op=(a,b,c)=>c==='+'?[a[0]*b[1]+b[0]*a[1],a[1]*b[1]]:c==='-'?[a[0]*b[1]-b[0]*a[1],a[1]*b[1]]:c==='*'?[a[0]*b[0],a[1]*b[1]]:(assert.notEqual(b[0],0n,'Zero denominator'),[a[0]*b[1],a[1]*b[0]]);
 const atom=()=>{
  const t=tokens[i++];
  if(t==='('){const n=sum();assert.equal(tokens[i++],')');return n;}
  if(t==='-'){const n=atom();return [-n[0],n[1]];}
  assert(t&&(/^[0-9]+$/.test(t)||Object.hasOwn(inputs,t)),`Unknown operand ${t}`);
  return [BigInt(inputs[t]??t),1n];
 };
 const product=()=>{let a=atom();while(['*','/'].includes(tokens[i])){const c=tokens[i++];a=op(a,atom(),c);}return a;};
 const sum=()=>{let a=product();while(['+','-'].includes(tokens[i])){const c=tokens[i++];a=op(a,product(),c);}return a;};
 const answer=sum();assert.equal(i,tokens.length,'Unused tokens');return answer;
}
const hash=p=>createHash('sha256').update(fs.readFileSync(p)).digest('hex');
export function audit({verifyActionResult=true}={}){
 const read=p=>JSON.parse(fs.readFileSync(p,'utf8').replace(/^\uFEFF/,''));
 const sources=read('benchmark/phase2/sources.json'),cells=read('benchmark/phase2/source-cells.json');
 const cm=new Map(cells.map(c=>[c.id,c]));assert.equal(cm.size,cells.length);
 for(const s of sources)assert.equal(hash(s.file),s.sha256,`PDF hash ${s.id}`);
 for(const c of cells){assert.equal((BigInt(c.value)*(c.unit==='million_VND'?1000000n:1n)).toString(),c.value_vnd);assert.equal(c.source_ref.document_sha256,sources.find(s=>s.id===c.source_ref.document_id).sha256);}
 for(const t of ['FPT','HPG','MWG','VCB','TCB'])for(const y of ['23','24']){
  const v=k=>BigInt(cm.get(`${t}_${k}${y}`).value_vnd);
  assert.equal(v('assets'),v('liabilities')+v('equity'),`Accounting balance ${t}/${y}`);
  assert(v('equity')>v('nci_equity'));
 }
 const synthetic=read('benchmark/dev/phase2/cases.json'),real=read('benchmark/dev/phase2/real-cases.json');
 const decision=read('benchmark/phase2/decisions.json');
 const priv=decision.private_directory+'/',test=read(priv+'cases.json');
 const pilot=read('benchmark/phase1/pilot_questions.json');
 const counts=validateSplit([...synthetic,...real],test,pilot);
 let computed=0;
 for(const q of [...real,...test]){
  const input={};
  for(const id of q.source_cell_ids){const c=cm.get(id);assert(c,`Missing cell ${id}`);input[c.key]=c.value_vnd;assert.equal(q.inputs[c.key],Number(c.value_vnd));assert(q.source_refs.some(r=>JSON.stringify(r)===JSON.stringify(c.source_ref)));}
  if(q.gold.status==='ok'){
   const [n,d]=rational(q.gold.formula,input);const expected=Number(n)/Number(d);
   assert(Math.abs(expected-q.gold.value)<=q.gold.abs_tol,`Arithmetic mismatch ${q.id}`);computed++;
  }
 }
 const lock=read(priv+'questions.lock.json');
 assert.equal(createHash('sha256').update(JSON.stringify([...synthetic,...real])).digest('hex'),decision.dev_sha256,'Public Dev changed since handoff');
 assert.equal(lock.questions_sha256,decision.test_questions_sha256,'Test question commitment changed');
 assert.equal(lock.cases_sha256,decision.test_cases_sha256,'Test case commitment changed');
 assert.equal(lock.gold_sha256,decision.preliminary_gold_sha256,'Preliminary Gold commitment changed');
 for(const [file,key] of [['questions.json','questions_sha256'],['cases.json','cases_sha256'],['gold.json','gold_sha256']])assert.equal(hash(priv+file),lock[key],`Private lock mismatch ${file}`);
 assert.deepEqual(read(priv+'gold.json'),test.map(q=>({question_id:q.id,...q.gold})));
 assert.deepEqual(read(priv+'questions.json'),test.map(({gold,review,...q})=>q));
 let humanReview=null;
 if(decision.tv4_family_lock_sha256){
  assert.equal(hash(priv+'lock.json'),decision.tv4_family_lock_sha256,'TV4 family lock changed');
  const familyLock=read(priv+'lock.json'),review=read(priv+'review.json');
  assert.equal(familyLock.cases_sha256,lock.cases_sha256);
  assert.equal(review.cases_sha256,familyLock.cases_sha256);
  assert.equal(createHash('sha256').update(JSON.stringify(review)).digest('hex'),familyLock.review_sha256);
  assert.equal(review.pilot_variants_excluded,true);
  assert(review.family_separation_reviewed_by?.trim());
  humanReview={scope:'test_family_separation',reviewer:review.family_separation_reviewed_by};
 }
 let tv5Review=null;
 if(verifyActionResult && decision.tv5_action_sample_v2){
  const evidence=decision.tv5_action_sample_v2;
  assert.equal(hash(priv+'tv5-action-sample-v2.json'),evidence.submitted_sheet_sha256,'TV5 submitted sheet changed');
  assert.equal(hash(priv+'tv5-action-result-v2.json'),evidence.original_result_sha256,'TV5 original result changed');
  const result=read(priv+'tv5-action-result-v2.json');
  assert.equal(result.questions_sha256,lock.questions_sha256);
  tv5Review={scope:'independent_action_sample',n:result.n,matches:result.matches,kappa:result.kappa};
 }
 return {status:'assistant_checks_passed_not_human_acceptance',...counts,total:counts.dev+counts.test,synthetic_dev:synthetic.length,real_dev:real.length,real_test:test.length,pdfs:sources.length,source_cells:cells.length,independently_recomputed_numeric_gold:computed,dev_contrast_pairs:validateCases(synthetic,'dev').pairs,question_list_lock:'verified_against_committed_hashes',human_review:humanReview,tv5_review:tv5Review,snapshot_acceptance:null};
}
if(process.argv[1]&&path.resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 const report=audit();
 if(process.argv.includes('--write'))fs.writeFileSync('benchmark/phase2/audit-summary.json',JSON.stringify(report,null,2)+'\n');
 console.log(JSON.stringify(report,null,2));
}

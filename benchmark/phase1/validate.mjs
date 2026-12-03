import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const root=path.dirname(fileURLToPath(import.meta.url));
const read=n=>JSON.parse(fs.readFileSync(path.join(root,n),'utf8'));
const q=read('pilot_questions.json'),g=read('pilot_gold.json'),c=read('source_cells.json'),p=read('contrast_pairs.json'),m=read('sources/manifest.json'),reviews=read('review_register.json'),fixtures=read('input_fixtures.json');
const cm=new Map(c.map(x=>[x.id,x])),gm=new Map(g.map(x=>[x.question_id,x]));
assert.equal(q.length,30);assert.equal(g.length,30);assert.equal(new Set(q.map(x=>x.id)).size,30);assert.equal(gm.size,30);assert.equal(cm.size,c.length);
assert.deepEqual([...new Set(q.flatMap(x=>x.tickers))].sort(),['FPT','HPG','MWG','TCB','VCB']);
let checkedRows=0;
for(const x of q){
 const gold=gm.get(x.id);assert(gold,`Missing Gold ${x.id}`);assert.equal(x.split,'pilot_public');
 assert(['answer','clarify','missing_data','empty'].includes(gold.expected_action));
 if(gold.expected_action==='answer')assert(gold.rows.length>0);
 else assert.equal(gold.rows.length,0);
 if(gold.expected_action==='clarify')assert(gold.clarification);
 if(x.family_id==='BANK_REVENUE'||gold.expected_action==='missing_data')assert(gold.required_warning?.ticker && gold.required_warning?.period && gold.required_warning?.input);
 const f=fixtures.find(f=>f.id===(x.fixture_id??x.snapshot_id));assert(f);
 for(const r of [...gold.rows,...(gold.comparison_rows??[])]){
  assert(x.tickers.includes(r.ticker));const inputs=r.source_cell_ids.map(id=>{assert(f.allowed_cell_ids.includes(id));assert(cm.has(id));return cm.get(id);});
  assert(inputs.every(i=>i.report_id===inputs[0].report_id&&i.unit===inputs[0].unit),'Mixed version/unit');
  const [a,b,d]=inputs.map(i=>Number(i.value));
  const result={lookup:()=>a,subtract:()=>a-b,yoy_pct:()=>100*(a-b)/b,roe_ttm_pct:()=>200*a/(b+d)}[r.operation]();
  assert(Number.isFinite(result));assert(Math.abs(result-r.value)<=r.absolute_tolerance,`${x.id} arithmetic`);
  assert.equal(r.operands.length,inputs.length);r.operands.forEach((v,i)=>assert.equal(v.value,inputs[i].value));checkedRows++;
 }
}
for(const pair of p){const a=gm.get(pair.left),b=gm.get(pair.right);assert(a&&b);assert.notDeepEqual({action:a.expected_action,rows:a.rows.map(r=>[r.ticker,r.value,r.unit])},{action:b.expected_action,rows:b.rows.map(r=>[r.ticker,r.value,r.unit])},`Non-discriminating pair ${pair.id}`);}
for(const id of ['P25','P26']){const z=gm.get(id);const winner=z.comparison_rows.reduce((a,b)=>a.value>b.value?a:b);assert.equal(z.rows[0].ticker,winner.ticker);}
assert(gm.get('P27').comparison_rows.every(r=>r.value<=100));
assert(!fixtures.find(f=>f.id==='withhold_mwg_opening_equity').allowed_cell_ids.includes('MWG_eq0'));
let localPdfs=0;
for(const r of m){assert(/^[a-f0-9]{64}$/.test(r.sha256),'Missing SHA256');const f=path.join(root,r.file);if(fs.existsSync(f)){assert.equal(createHash('sha256').update(fs.readFileSync(f)).digest('hex'),r.sha256);localPdfs++;}else if(process.argv.includes('--require-pdfs'))throw Error(`Missing ${r.file}`);}
for(const cell of c){assert(m.some(r=>r.id===cell.report_id));assert(cell.pdf_page>0&&cell.row&&cell.column);assert(/^\d+$/.test(cell.value));}
assert.equal(read('related_work_samples.json').length,30);
assert.equal(reviews.length,30);
console.log(`PASS: 30 questions; ${c.length} cells; ${checkedRows} result/comparison rows; ${p.length} discriminating pairs; ${localPdfs}/5 local PDF hashes.`);
console.log('Core checks validate TV4 package consistency; --gate also checks review records, not the underlying human acts or scorer behavior.');
if(process.argv.includes('--gate')){
 const approved=reviews.filter(r=>r.hien_approved_assistant_verification===true);
 for(const r of approved){
  assert.equal(r.approval_method,'user_acceptance_of_assistant_verification');
  assert(r.approved_at && r.approval_evidence==='HIEN_APPROVAL.md');
  assert.equal(r.approval_hash_method,'sha256_json_stringify');
  for(const [name,digest] of Object.entries(r.approved_artifact_sha256))assert.equal(createHash('sha256').update(JSON.stringify(read(name))).digest('hex'),digest,`Approval stale: ${name}`);
 }
 console.log(`Hiền approved assistant verification: ${approved.length}/30. This is separate from self-recalculation and TV5 review.`);
 const pending=reviews.filter(r=>!r.hien_checked_source||!r.hien_recalculated||!r.reviewer||!r.reviewed_at);
 const audited=reviews.filter(r=>r.tv5_sampled);
 const seed='6dbd2026aafafcc5ccdac1ad86d6cd38'; // Committed draw in TV5_SAMPLE.md
 const rank=id=>createHash('sha256').update(`${seed}/${id}`).digest('hex');
 const sample=q.map(x=>x.id).sort((a,b)=>rank(a).localeCompare(rank(b))).slice(0,5);
 const validTv5Record=r=>r.tv5_result==='pass'&&r.tv5_recomputed_value!=null&&r.tv5_reviewer&&r.tv5_reviewed_at&&r.tv5_review_method&&r.tv5_review_evidence;
 const passed=sample.filter(id=>audited.some(r=>r.question_id===id&&validTv5Record(r)));
 if(pending.length||passed.length!==sample.length||audited.some(r=>!validTv5Record(r))){
  console.error(`GATE NOT APPROVED: ${pending.length} pending Hiền reviews; ${passed.length}/${sample.length} drawn TV5 records passed. See HANDOFF.md for other team gate conditions.`);
  process.exitCode=2;
 }
 else console.log('TV4/TV5 review records are complete. Team Phase Gate decision is recorded separately in HANDOFF.md.');
}

import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';

export function validateCases(cases,split){
  assert(Array.isArray(cases)&&cases.length>0,'Empty case list');
  const ids=new Set(),pairs=new Map();
  for(const q of cases){
    assert(q.id&&!ids.has(q.id),'Duplicate/missing ID');ids.add(q.id);
    assert.equal(q.split,split,'Wrong split');
    for(const k of ['family_id','template_group_id','source_scenario_id','question','question_date'])assert(typeof q[k]==='string'&&q[k].trim(),`Missing ${k}`);
    assert(['real','synthetic','real_data_withheld'].includes(q.data_origin),'Missing provenance');
    assert(q.inputs&&typeof q.inputs==='object','Missing inputs');
    if(q.data_origin==='synthetic')assert(q.question.includes('[Bảng giả lập'),'Synthetic label required');
    else assert(Array.isArray(q.source_refs)&&q.source_refs.length&&q.source_refs.every(s=>s.document_sha256?.match(/^[a-f0-9]{64}$/)&&s.page>0&&s.cell),'Missing PDF hash/page/cell');
    const g=q.gold;
    assert(g&&['ok','empty_valid','missing_data','not_meaningful','needs_clarification','not_applicable'].includes(g.status),'Invalid Gold status');
    if(g.status==='ok'){
      assert((typeof g.value==='number'&&Number.isFinite(g.value))||(typeof g.value==='string'&&g.unit==='ticker'),'Invalid value');
      assert(g.unit&&g.formula,'Missing unit/formula');
    }else{
      assert.equal(g.value,null,'Action must not carry numeric answer');assert(g.reason,'Missing rationale');
    }
    if(g.status==='needs_clarification')assert(q.ambiguity_type&&g.candidates?.length,'Missing ambiguity labels');
    if(['missing_data','not_meaningful'].includes(g.status))assert(g.required_warning?.code&&g.required_warning.ticker&&g.required_warning.period,'Missing scoped warning');
    if(g.status==='empty_valid')assert.deepEqual(g.rows,[],'Empty must have zero rows');
    if(q.pair_id){const group=pairs.get(q.pair_id)||[];group.push(q);pairs.set(q.pair_id,group);}
  }
  for(const [id,p] of pairs){
    assert.equal(p.length,2,`Incomplete pair ${id}`);
    assert.equal(p[0].family_id,p[1].family_id,'Pair crosses families');
    assert.notDeepEqual([p[0].gold.status,p[0].gold.value],[p[1].gold.status,p[1].gold.value],`No substantive contrast ${id}`);
  }
  return {count:cases.length,pairs:pairs.size};
}

// Exact IDs cannot detect semantic paraphrases: a human must audit group assignments.
export function validateSplit(dev,test,exposed=[]){
  validateCases(dev,'dev');validateCases(test,'test');
  assert(dev.length+test.length>=100,'Main benchmark requires at least 100 cases');
  const publicCases=[...dev,...exposed];
  for(const key of ['id','family_id','template_group_id','source_scenario_id','pair_id']){
    const seen=new Set(publicCases.map(q=>q[key]).filter(Boolean));
    assert(!test.some(q=>q[key]&&seen.has(q[key])),`Public/Test leakage in ${key}`);
  }
  const normalized=q=>q.question?.normalize('NFKC').toLowerCase().replace(/\s+/g,' ').trim();
  const texts=new Set(publicCases.map(normalized));
  assert(!test.some(q=>texts.has(normalized(q))),'Duplicate public question');
  return {dev:dev.length,test:test.length};
}
export const digest=bytes=>createHash('sha256').update(bytes).digest('hex');

// Locks exact private bytes; refuses overwrite. Gold acceptance is a separate gate.
export function lockTest(directory,dev,exposed=[]){
  const filename=path.join(directory,'cases.json'),bytes=fs.readFileSync(filename);
  const test=JSON.parse(bytes);
  const counts=validateSplit(dev,test,exposed);
  const audit=JSON.parse(fs.readFileSync(path.join(directory,'review.json'),'utf8'));
  assert(audit.family_separation_reviewed_by&&audit.pilot_variants_excluded===true,'Human leakage review required');
  assert(audit.cases_sha256===digest(bytes),'Review must refer to exact case bytes');
  const manifest={version:1,locked_at:new Date().toISOString(),cases_sha256:digest(bytes),review_sha256:digest(JSON.stringify(audit)),...counts,gold_acceptance:'pending_snapshot_and_TV5'};
  fs.writeFileSync(path.join(directory,'lock.json'),JSON.stringify(manifest,null,2)+'\n',{flag:'wx'});
  return manifest;
}
if(process.argv[1]&&path.resolve(process.argv[1])===fileURLToPath(import.meta.url)){
  const dev=[...JSON.parse(fs.readFileSync(new URL('../dev/phase2/cases.json',import.meta.url),'utf8')), ...JSON.parse(fs.readFileSync(new URL('../dev/phase2/real-cases.json',import.meta.url),'utf8'))];
  if(process.argv[2]==='lock'){
    // Fixed ignored local destination. Never print hidden questions or Gold.
    const {private_directory:directory}=JSON.parse(fs.readFileSync(new URL('./decisions.json',import.meta.url),'utf8'));
    const pilot=JSON.parse(fs.readFileSync(new URL('../phase1/pilot_questions.json',import.meta.url),'utf8'));
    const {audit}=await import('./audit-benchmark.mjs');
    audit(); // Check the committed question, case and preliminary Gold hashes first.
    console.log(lockTest(directory,dev,pilot));
  }else console.log(validateCases(dev,'dev'));
}

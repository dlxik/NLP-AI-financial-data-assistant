import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {isDeepStrictEqual} from 'node:util';
import {audit} from './audit-benchmark.mjs';
import {packet} from '../phase3/protocol.mjs';

// Simple random sample without replacement from all 100 IDs, fixed before TV5 labels.
const seed='tv4-phase2-v1-action-review-20261203';
const size=25;
const labels=['answer','missing','warning','clarify','empty'];
const actions={ok:'answer',missing_data:'missing',not_meaningful:'warning',
  not_applicable:'warning',needs_clarification:'clarify',empty_valid:'empty'};
const rank=id=>createHash('sha256').update(seed+'/'+id).digest('hex');
export function agreement(first,second){
  assert(first.length>0 && first.length===second.length,'Need complete paired labels');
  const counts=new Map(labels.map(l=>[l,[0,0]]));
  let matches=0;
  first.forEach((a,i)=>{
    const b=second[i];
    assert(counts.has(a)&&counts.has(b),'Unknown or missing action');
    counts.get(a)[0]++; counts.get(b)[1]++;
    if(a===b) matches++;
  });
  const n=first.length, expected=[...counts.values()].reduce((s,[a,b])=>s+a*b,0);
  return {n,matches,observed_agreement:matches/n,expected_agreement:expected/(n*n),
    kappa:expected===n*n?null:(n*matches-expected)/(n*n-expected)};
}
function main(mode){
  audit({verifyActionResult:mode!=='score'}); // score verifies the receipt and rebuilds the result below
  const read=f=>JSON.parse(fs.readFileSync(f,'utf8'));
  const decision=read('benchmark/phase2/decisions.json');
  const privateDir=decision.private_directory;
  const cases=[...read('benchmark/dev/phase2/cases.json'),...read('benchmark/dev/phase2/real-cases.json'),
    ...read(path.join(privateDir,'cases.json'))];
  const selected=cases.sort((a,b)=>rank(a.id).localeCompare(rank(b.id))).slice(0,size);
  const rows=selected.map(q=>({...packet(q),...(q.data_origin==='synthetic'?{inputs:q.inputs}:{}),tv5_action:null}));
  const filename=path.join(privateDir,'tv5-action-sample-v2.json');
  const sheet={benchmark_version:decision.benchmark_version,questions_sha256:decision.test_questions_sha256,
    seed,action_labels:labels,reviewer:'',rows};
  if(mode==='prepare'){
    fs.writeFileSync(filename,JSON.stringify(sheet,null,2)+'\n',{flag:'wx'});
    console.log('Đã tạo phiếu 25 câu trong thư mục Test nội bộ.');
  }else if(mode==='score'){
    const commitment=decision.tv5_action_sample_v2;
    if(commitment) assert.equal(createHash('sha256').update(fs.readFileSync(filename)).digest('hex'),commitment.submitted_sheet_sha256,'TV5 submitted sheet changed');
    const submitted=read(filename);
    assert(typeof submitted.reviewer==='string' && submitted.reviewer.trim(),'Missing TV5 reviewer');
    const masked={...submitted,reviewer:'',rows:submitted.rows.map(r=>({...r,tv5_action:null}))};
    assert(isDeepStrictEqual(masked,sheet),'Sample changed');
    const first=selected.map(q=>actions[q.gold.status]),second=submitted.rows.map(r=>r.tv5_action);
    const result=agreement(first,second);
    const disagreements=selected.flatMap((q,i)=>first[i]===second[i]?[]:
      [{question_id:q.id,tv4_action:first[i],tv5_action:second[i]}]);
    const bytes=JSON.stringify({reviewer:submitted.reviewer,questions_sha256:sheet.questions_sha256,seed,...result,disagreements},null,2)+'\n';
    if(commitment) assert.equal(createHash('sha256').update(bytes).digest('hex'),commitment.original_result_sha256,'Recomputed result changed');
    const output=path.join(privateDir,'tv5-action-result-v2.json');
    if(fs.existsSync(output)) assert.equal(fs.readFileSync(output,'utf8'),bytes,'Existing result differs');
    else fs.writeFileSync(output,bytes,{flag:'wx'});
    console.log(JSON.stringify(result));
  }else throw Error('Use prepare or score');
}
if(process.argv[1] && path.resolve(process.argv[1])===fileURLToPath(import.meta.url)) main(process.argv[2]);

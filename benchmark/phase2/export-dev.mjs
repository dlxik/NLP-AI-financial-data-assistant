import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
import {packet} from '../phase3/protocol.mjs';
import {validateCases} from './validate.mjs';

// The synthetic questions have explicit conventions even when the underlying metric
// is unnamed (the two margin examples). Warnings use the missing/base period.
const synthetic = {
  D201:['net_revenue','2024Q3'], D202:['net_revenue','9M2024'],
  D203:['margin_yoy','FY2024'], D204:['margin_yoy_pp','FY2024'],
  D205:['net_revenue','2024Q3'], D206:['net_revenue_yoy','2024Q3'],
  D207:['net_revenue_yoy','2024Q3'], D208:['net_revenue_yoy','2023Q3'],
  D209:['roe_ttm','TTM@2024-12-31'], D210:['roe_ttm','2024-12-31'],
  D211:['net_revenue',null], D212:['net_revenue',null], D213:['roe_ttm',null],
  D214:['net_revenue','FY2024'], D215:['net_revenue_yoy','FY2023'],
  D216:['roe_ttm','2023-12-31'], D217:['net_revenue','2024Q3'],
  D218:['equity_parent','2024-09-30'], D219:['net_revenue_yoy','2024Q3'], D220:['net_revenue_qoq','2024Q3'],
};
const realMetrics = {roe_parent:'roe_ttm',lookup_parent_profit:'npat_parent',
  lookup_revenue:'net_revenue',gross_margin:'gross_margin',net_margin:'net_margin',
  liabilities_equity:'liabilities_to_equity',lookup_bank_nii:'bank_nii',lookup_bank_toi:'bank_toi'};

export function devGold(q) {
  assert.equal(q.split,'dev');
  const g=q.gold, warning=g.required_warning;
  let metric, period;
  if(q.data_origin==='synthetic'){
    assert(Object.hasOwn(synthetic,q.id),'Unknown synthetic Dev case');
    [metric,period]=synthetic[q.id];
  }else{
    metric=realMetrics[q.family_id];
    assert(metric,'Unknown Dev metric');
    period=q.period;
    if(metric==='roe_ttm') period='TTM@'+q.period.slice(2)+'-12-31';
    if(metric==='liabilities_to_equity') period=q.period.slice(0,4)+'-12-31';
  }
  let ticker=warning?.ticker ?? q.tickers?.[0] ?? q.inputs.ticker ?? null;
  let unit=g.unit, value=g.value, tolerance=g.abs_tol ?? (unit==='VND'?1:1e-8);
  if(unit==='ticker'){
    // Contract represents a top-1 answer with the winning ticker and its numeric value.
    ticker=g.value;
    const row=q.inputs.rows.find(r=>r.ticker===ticker);
    assert(row);
    unit=metric==='net_revenue'?'VND':'ratio';
    value=unit==='VND'?row.current:(row.current-row.base)/row.base;
    tolerance=unit==='VND'?1:1e-8;
  }else if(unit==='pct'){
    unit='ratio'; value/=100; tolerance/=100;
  }else if(unit==='percentage_point'){
    unit='pp';
  }
  return {question_id:q.id,metric,period,ticker,status:g.status,
    answer_type:g.status==='ok'?'single':g.status==='empty_valid'?'table':'action',
    unit,value,abs_tol:tolerance,rel_tol:g.rel_tol??0,rows:[],family:q.family_id,
    required_warning_codes:warning?[warning.code]:[],required_candidates:g.candidates??[]};
}

export function exportDev(root,output,realOnly=false) {
  const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),'utf8'));
  const real=read('benchmark/dev/phase2/real-cases.json');
  const dev=realOnly?real:[...read('benchmark/dev/phase2/cases.json'),...real];
  validateCases(dev,'dev');
  const write=(name,data)=>fs.writeFileSync(path.join(output,name),JSON.stringify(data,null,2)+'\n');
  // All real questions share the complete public source table. Only synthetic
  // fixtures vary by question (some contrasts deliberately withhold an input).
  const questions=dev.map(q=>{
    const {question_id:id,question,question_date}=packet(q);
    return q.data_origin==='synthetic'?{id,question,question_date,inputs:q.inputs}:{id,question,question_date};
  });
  const gold=dev.map(devGold);
  fs.mkdirSync(output,{recursive:true});
  write('questions.json',questions);
  write('source-table.json',read('benchmark/phase2/source-cells.json').map(
    ({ticker,key,period,value_vnd,source_ref})=>({ticker,key,period,value_vnd,source_ref})));
  write('scorer-gold.json',gold);
  return questions.length;
}
if(process.argv[1] && path.resolve(process.argv[1])===fileURLToPath(import.meta.url)){
  const root=fileURLToPath(new URL('../../',import.meta.url));
  const realOnly=process.argv.includes('--real-only');
  const output=path.join(root,realOnly?'runs/phase2-dev-real':'runs/phase2-dev');
  console.log('Public Dev cases exported:',exportDev(root,output,realOnly));
}

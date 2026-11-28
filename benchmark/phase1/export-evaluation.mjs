// Explicit format conversion only. Never imports the semantic metric library.
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
const root=path.dirname(fileURLToPath(import.meta.url));
const read=n=>JSON.parse(fs.readFileSync(path.join(root,n),'utf8'));
export function convertGold(questions, gold) {
 const qm=new Map(questions.map(q=>[q.id,q]));
 if(qm.size!==questions.length || new Set(gold.map(g=>g.question_id)).size!==gold.length || gold.length!==questions.length)throw Error('Duplicate/missing question IDs');
 const statuses={answer:'ok',clarify:'needs_clarification',empty:'empty_valid',missing_data:'missing_data'};
 const codes={BANK_REVENUE_UNDEFINED:'bank_no_net_revenue',MISSING_OPENING_EQUITY:'missing_input'};
 return gold.map(g=>{
  const q=qm.get(g.question_id);if(!q)throw Error('Unknown question '+g.question_id);
  const status=statuses[g.expected_action];if(!status)throw Error('Unknown action');
  const rows=g.rows.map(r=>{
   if(!['VND','pct'].includes(r.unit)||!Number.isFinite(r.value))throw Error('Unsupported numeric unit/value');
   // Keep roe_total distinct from TV2 roe_ttm (parent shareholders).
   return {ticker:r.ticker,period:r.period,status:'ok',metric:r.metric,value:r.unit==='pct'?r.value/100:r.value,unit:r.unit==='pct'?'ratio':r.unit};
  });
  if(status==='ok'&&!rows.length)throw Error('Answer without rows');
  const type=status==='empty_valid'?'table':status!=='ok'?'action':rows.length===1?'single':'table';
  const metric=rows[0]?.metric??(q.family_id==='FILTER_EMPTY'?'net_revenue_yoy':['AMBIG_PERIOD','MISSING_EQUITY'].includes(q.family_id)&&q.question.includes('ROE')?'roe_total':'net_revenue');
  if(rows.some(r=>r.metric!==metric||r.unit!==rows[0].unit))throw Error('Mixed metric/unit table');
  const warning=g.required_warning;
  if(warning&&!codes[warning.code])throw Error('Unmapped warning '+warning.code);
  const ratio=rows[0]?.unit==='ratio';
  const out={question_id:q.id,status,answer_type:type,metric,ticker:q.tickers.length===1?q.tickers[0]:null,period:null,value:null,unit:null,rows:[],required_warning_codes:warning?[codes[warning.code]]:[],required_candidates:[],abs_tol:ratio?0.000001:1,rel_tol:0,row_key_fields:['ticker','period'],family:q.family_id};
  if(type==='single')Object.assign(out,rows[0]);
  else if(type==='table'){out.rows=rows;out.period=rows[0]?.period??q.periods[0]??null;out.unit=rows[0]?.unit??(metric==='net_revenue_yoy'?'ratio':null);}
  // For missing-input actions, scorer locates warnings by missing period.
  else out.period=warning?.period??(q.periods.length===1?q.periods[0]:null);
  if(status==='needs_clarification')out.required_candidates=warning?['net_interest_income','total_operating_income']:q.ambiguity_type==='quarter_vs_year'?['2024Q4','FY2024']:q.ambiguity_type==='absolute_vs_percentage'?['absolute_VND','relative_ratio']:['period','roe_basis'];
  return out;
 });
}
if(process.argv[1]&&path.resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 const q=read('pilot_questions.json'),g=read('pilot_gold.json');
 const records=convertGold(q,g);
 const out=path.join(root,'evaluation');fs.mkdirSync(out,{recursive:true});
 fs.writeFileSync(path.join(out,'gold.json'),JSON.stringify(records,null,2)+'\n');
 const hashes=Object.fromEntries(['pilot_questions.json','pilot_gold.json'].map(n=>[n,createHash('sha256').update(JSON.stringify(read(n))).digest('hex')]));
 fs.writeFileSync(path.join(out,'conversion.json'),JSON.stringify({status:'draft_mapping_not_team_frozen',tickers:[...new Set(q.flatMap(x=>x.tickers))],roe_basis:'total_including_nci',source_content_sha256:hashes,percentage_conversion:'pct / 100 = ratio; abs_tol / 100; rel_tol = 0',period_conversion:'unchanged; FY and TTM labels retained to avoid changing semantics',warning_mapping:{BANK_REVENUE_UNDEFINED:'bank_no_net_revenue',MISSING_OPENING_EQUITY:'missing_input'},note:'GoldCase schema export, not model predictions or a completed pilot run. Clarification candidate tokens are a proposal for TV3/TV5.'},null,2)+'\n');
 console.log(`Exported ${records.length} GoldCase records; draft mapping, original Gold unchanged.`);
}

import fs from 'node:fs';
const cells=JSON.parse(fs.readFileSync('benchmark/phase2/source-cells.json','utf8'));
const index=new Map(cells.map(c=>[c.id,c]));
const cases=[];
function add(t,family,question,keys,formula,calculate,unit='ratio',period='FY2024'){
 const operands=keys.map(k=>index.get(`${t}_${k}`));
 if(operands.some(c=>!c))throw Error('Missing source cell');
 const inputs=Object.fromEntries(operands.map(c=>[c.key,Number(c.value_vnd)]));
 cases.push({id:`D2R${String(cases.length+1).padStart(2,'0')}`,split:'dev',family_id:family,template_group_id:family,source_scenario_id:`dev_${family}_${t}`,pair_id:null,data_origin:'real',question_date:'2026-11-29',tickers:[t],period,question:question+' Dùng đúng phiên bản BCTC hợp nhất/VAS được cấp; tiền trả VND, tỷ lệ trả ratio.',inputs,source_cell_ids:operands.map(c=>c.id),source_refs:operands.map(c=>c.source_ref),gold:{status:'ok',value:calculate(inputs),unit,formula,abs_tol:unit==='VND'?1:1e-8,rel_tol:0},review:{assistant_prepared:true,human_source_review:null,tv5_review:null}});
}
for(const t of ['FPT','HPG','MWG','VCB','TCB']){
 add(t,'roe_parent',`ROE cổ đông mẹ ${t} năm 2024 bằng bao nhiêu? Dùng LNST mẹ cả năm và bình quân vốn mẹ đầu/cuối năm.`,['npat_parent24','equity24','equity23','nci_equity24','nci_equity23'],'npat_parent24 / ((equity24 - nci_equity24 + equity23 - nci_equity23) / 2)',x=>x.npat_parent24/((x.equity24-x.nci_equity24+x.equity23-x.nci_equity23)/2));
 add(t,'lookup_parent_profit',`LNST thuộc cổ đông mẹ ${t} năm 2024 là bao nhiêu?`,['npat_parent24'],'npat_parent24',x=>x.npat_parent24,'VND');
}
for(const t of ['FPT','HPG','MWG'])for(const y of ['24','23']){
 add(t,'lookup_revenue',`Doanh thu thuần ${t} cả năm 20${y} là bao nhiêu?`,['revenue'+y],'revenue'+y,x=>Object.values(x)[0],'VND','FY20'+y);
 add(t,'gross_margin',`Biên lợi nhuận gộp ${t} năm 20${y} bằng bao nhiêu?`,['gross_profit'+y,'revenue'+y],`gross_profit${y} / revenue${y}`,x=>Object.values(x)[0]/Object.values(x)[1],'ratio','FY20'+y);
 add(t,'net_margin',`Biên lợi nhuận ròng ${t} năm 20${y} bằng bao nhiêu? Dùng LNST toàn bộ chia doanh thu thuần.`,['npat'+y,'revenue'+y],`npat${y} / revenue${y}`,x=>Object.values(x)[0]/Object.values(x)[1],'ratio','FY20'+y);
 add(t,'liabilities_equity',`Nợ phải trả trên tổng vốn chủ ${t} tại 31/12/20${y} bằng bao nhiêu lần? Không dùng nợ vay hoặc vốn mẹ.`,['liabilities'+y,'equity'+y],`liabilities${y} / equity${y}`,x=>Object.values(x)[0]/Object.values(x)[1],'times','20'+y+'Q4');
}
for(const t of ['VCB','TCB'])for(const [key,name] of [['bank_nii','Thu nhập lãi thuần'],['bank_toi','Tổng thu nhập hoạt động']]){
 add(t,'lookup_'+key,`${name} ${t} năm 2024 là bao nhiêu?`,[key+'24'],key+'24',x=>Object.values(x)[0],'VND');
}
fs.writeFileSync('benchmark/dev/phase2/real-cases.json',JSON.stringify(cases,null,2)+'\n');
console.log(`Built ${cases.length} real-source Dev cases.`);

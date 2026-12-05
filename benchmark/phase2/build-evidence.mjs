// Transcribed from rendered source pages, independently of Semantic Layer.
import fs from 'node:fs';
import {createHash} from 'node:crypto';
const old=JSON.parse(fs.readFileSync('benchmark/phase1/sources/manifest.json','utf8'));
const sources=old.filter(s=>['HPG','FPT','VCB'].includes(s.ticker)).map(s=>({...s,file:'benchmark/phase1/'+s.file}));
sources.push({id:'MWG_Q4',ticker:'MWG',file:'data/raw_pdfs/phase2/MWG_2024Q4.pdf',url:'https://cdnv2.tgdd.vn/mwgvn/investorrelations/files/posts/2025/1/0/68/e7/68e773cfe4c0619427cf23736f7a8aa8.pdf',version:'quarterly_unaudited',scope:'consolidated',basis:'VAS'},
{id:'TCB_FY',ticker:'TCB',file:'data/raw_pdfs/phase2/TCB_2024.pdf',url:'https://techcombank.com/content/dam/techcombank/public-site/documents/bao-cao-thuong-nien-nam-2024-vie.pdf',version:'annual_audited_2023_income_restated',scope:'consolidated',basis:'VAS'});
for(const s of sources){s.sha256=createHash('sha256').update(fs.readFileSync(s.file)).digest('hex');s.retrieved_date??='2026-11-29';s.publication_date=null;s.publication_note='Historical publication date not verified. Fixed-document retrospective benchmark, not point-in-time availability test.';}
const existingCells=fs.existsSync('benchmark/phase2/source-cells.json')
 ?JSON.parse(fs.readFileSync('benchmark/phase2/source-cells.json','utf8')):[];
const priorReviews=new Map(existingCells.filter(c=>c.snapshot_comparison_review)
 .map(c=>[c.id,c.snapshot_comparison_review]));
const cells=[];
function cell(ticker,key,value,page,row,period,unit='VND'){
 const s=sources.find(s=>s.ticker===ticker);
 const id=`${ticker}_${key}`;
 const record={id,ticker,key,value:String(value),unit,value_vnd:(BigInt(value)*(unit==='million_VND'?1000000n:1n)).toString(),period,
 source_ref:{document_id:s.id,document_sha256:s.sha256,url:s.url,page,cell:`${row}; ${period}`,report_version:s.version,scope:'consolidated',basis:'VAS'},
 verification:'assistant_visual_transcription_2026-11-29',human_verified_by:null};
 if(priorReviews.has(id))record.snapshot_comparison_review=priorReviews.get(id);
 cells.push(record);
}
// Within each tuple: 2024 then 2023. All figures belong to one fixed report per issuer.
const companies={
 HPG:{unit:'VND',fields:{assets:['224489704917009','187782586563801',3,'270'],liabilities:['109842249570293','84946167324422',4,'300'],equity:['114647455346716','102836419239379',5,'400'],nci_equity:['292832827678','65769846491',5,'429'],revenue:['138855112131387','118953027893654',6,'10'],gross_profit:['18497549127684','12937840695572',6,'20'],npat:['12020020984285','6800388351081',6,'60'],npat_parent:['12010960895869','6835604334356',6,'61']}},
 FPT:{unit:'VND',fields:{assets:['72013238235529','60282827532899',5,'270'],liabilities:['36216611816559','30349816316666',6,'300'],equity:['35796626418970','29933011216233',7,'400'],nci_equity:['5933691775223','4958854855687',7,'429'],revenue:['62848794351368','52617900827385',8,'10'],gross_profit:['23799752019317','20319553444682',8,'20'],npat:['9420078521864','7788049739616',8,'60'],npat_parent:['7849035065588','6465190432622',8,'61']}},
 MWG:{unit:'VND',fields:{assets:['70218709730062','60111237212724',5,'270'],liabilities:['42097132906207','36751679245386',6,'300'],equity:['28121576823855','23359557967338',6,'400'],nci_equity:['364020651398','13401030472',6,'429'],revenue:['134341152848802','118279788455442',7,'10'],gross_profit:['27499210077021','22520613163730',7,'20'],npat:['3733288228720','167829154939',8,'60'],npat_parent:['3721868441661','167669392704',8,'61']}},
 VCB:{unit:'million_VND',fields:{assets:['2085873522','1839724560',66,'TOTAL ASSETS'],liabilities:['1889664354','1674644070',66,'TOTAL LIABILITIES'],equity:['196209168','165080490',66,'TOTAL OWNERS EQUITY'],nci_equity:['96261','93990',66,'Non-controlling interest'],npat:['33853117','33122272',67,'XIII'],npat_parent:['33831386','33101027',67,'XV'],bank_nii:['55405735','53614431',67,'I'],bank_toi:['68578496','67764326',67,'TOTAL OPERATING INCOME']}},
 TCB:{unit:'million_VND',fields:{assets:['978798549','849482012',99,'TONG TAI SAN'],liabilities:['830858928','717865947',99,'TONG NO PHAI TRA'],equity:['147939621','131616065',99,'TONG VON CHU SO HUU'],nci_equity:['2520466','1316833',99,'Loi ich co dong khong kiem soat'],npat:['21760104','18190866',100,'Loi nhuan sau thue'],npat_parent:['21522928','18003802',100,'Loi nhuan thuan cua co dong cua Ngan hang'],bank_nii:['35507963','27691120',100,'Thu nhap lai thuan'],bank_toi:['46990397','40061092',100,'Tong thu nhap hoat dong']}}
};
for(const [ticker,c] of Object.entries(companies))for(const [key,[v24,v23,page,row]] of Object.entries(c.fields)){
 const stock=['assets','liabilities','equity','nci_equity'].includes(key);
 cell(ticker,key+'24',v24,page,row,stock?'2024-12-31':'FY2024',c.unit);
 cell(ticker,key+'23',v23,page,row,stock?'2023-12-31':'FY2023',c.unit);
}
const write=(n,x)=>fs.writeFileSync('benchmark/phase2/'+n,JSON.stringify(x,null,2)+'\n');
write('sources.json',sources);write('source-cells.json',cells);
console.log(`Evidence: ${sources.length} PDFs, ${cells.length} visually transcribed cells.`);

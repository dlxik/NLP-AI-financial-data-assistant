// Independent synthetic arithmetic fixtures; no dependency on TV2's implementation.
import fs from 'node:fs';
const cases=[];
function add(family,pair,question,inputs,gold,ambiguity_type=null){
  cases.push({id:`D2${String(cases.length+1).padStart(2,'0')}`,split:'dev',family_id:family,
    template_group_id:family,source_scenario_id:family,pair_id:pair,data_origin:'synthetic',
    question_date:'2026-11-29',question:`[Bảng giả lập; đơn vị tiền VND] ${question}`,inputs,gold,ambiguity_type,
    review:{assistant_prepared:true,human_source_review:null,tv5_review:null}});
}
const ok=(value,unit,formula)=>({status:'ok',value,unit,formula});
const action=(status,reason,extra={})=>({status,value:null,unit:null,reason,...extra});
const q={ticker:'SYN_A',Q1:100e9,Q2:120e9,Q3:180e9,YTD9M:400e9,year:2024};
add('quarter_ytd','DP01','Doanh thu riêng Q3/2024 của SYN_A là bao nhiêu?',q,ok(180e9,'VND','Q3'));
add('quarter_ytd','DP01','Doanh thu lũy kế 9 tháng 2024 của SYN_A là bao nhiêu?',q,ok(400e9,'VND','Q1 + Q2 + Q3'));
const margin={ticker:'SYN_B',margin2023:0.20,margin2024:0.25,unit:'ratio'};
add('percent_pp','DP02','Biên lợi nhuận năm 2024 của SYN_B tăng tương đối bao nhiêu phần trăm so với 2023? Đây là phép so sánh số học trên bảng đã cho.',margin,ok(25,'pct','(0.25 / 0.20 - 1) * 100'));
add('percent_pp','DP02','Biên lợi nhuận năm 2024 của SYN_B tăng bao nhiêu điểm phần trăm so với 2023?',margin,ok(5,'percentage_point','(0.25 - 0.20) * 100'));
const ranking={period:'2024Q3',base_period:'2023Q3',rows:[{ticker:'SYN_C',base:900e9,current:990e9},{ticker:'SYN_D',base:100e9,current:150e9}]};
add('rank_level_growth','DP03','Trong bảng, mã nào có doanh thu Q3/2024 lớn nhất?',ranking,ok('SYN_C','ticker','argmax(current)'));
add('rank_level_growth','DP03','Trong bảng, mã nào có tốc độ tăng doanh thu YoY Q3/2024 cao nhất?',ranking,ok('SYN_D','ticker','argmax(current / base - 1); C=0.1, D=0.5'));
add('empty_missing','DP04','Lọc mã có doanh thu Q3/2024 tăng YoY trên 100%.',ranking,action('empty_valid','C=10%, D=50%; đầy đủ mẫu số, không mã nào đạt.',{rows:[]}));
const missing=structuredClone(ranking);missing.rows[1].base=null;
add('empty_missing','DP04','Lọc mã có doanh thu Q3/2024 tăng YoY trên 100%.',missing,action('missing_data','SYN_D thiếu doanh thu 2023Q3; không thể kết luận rỗng.',{required_warning:{code:'missing_input',ticker:'SYN_D',period:'2023Q3',field:'IS.NET_REVENUE'}}));
const roe={ticker:'SYN_E',period:'2024Q4',basis:'parent_shareholders',npat_quarters:[-5e9,-5e9,-5e9,-5e9],equity_start:100e9,equity_end:100e9};
add('roe_sign','DP05','Tính ROE TTM cuối 2024 của SYN_E, dùng LNST và vốn chủ cổ đông mẹ, bình quân đầu/cuối kỳ; chặn khi có điểm vốn chủ <=0.',roe,ok(-0.2,'ratio','(-5e9 * 4) / ((100e9 + 100e9) / 2)'));
add('roe_sign','DP05','Tính ROE TTM cuối 2024 của SYN_E, dùng LNST và vốn chủ cổ đông mẹ, bình quân đầu/cuối kỳ; chặn khi có điểm vốn chủ <=0.',{...roe,equity_start:-100e9,equity_end:-100e9},action('not_meaningful','Vốn chủ âm; không xuất ROE dương do chia hai số âm.',{required_warning:{code:'negative_equity',ticker:'SYN_E',period:'2024Q4',field:'BS.EQUITY_PARENT'}}));
add('ambiguous_period',null,'Doanh thu cuối năm 2024 của SYN_A là bao nhiêu?',{ticker:'SYN_A',Q4:80e9,FY:480e9},action('needs_clarification','Cần chọn quý hay năm.',{candidates:['2024Q4','FY2024']}),'quarter_vs_year');
add('ambiguous_measure',null,'Doanh thu Q3/2024 của SYN_D tăng bao nhiêu so với cùng kỳ?',ranking.rows[1],action('needs_clarification','Cần chọn mức tăng tiền hay tỷ lệ.',{candidates:['absolute_VND','relative_ratio']}),'absolute_vs_percentage');
add('ambiguous_roe_period',null,'ROE của SYN_E là bao nhiêu?',roe,action('needs_clarification','Đã chốt ROE cổ đông mẹ nhưng câu hỏi chưa nêu kỳ.',{candidates:['period']}),'missing_period');
add('bank_revenue',null,'Doanh thu thuần 2024 của SYN_BANK là bao nhiêu?',{ticker:'SYN_BANK',net_interest_income:30e9,total_operating_income:40e9},action('needs_clarification','Ngân hàng: không tự chọn thu nhập lãi thuần hoặc tổng thu nhập hoạt động.',{candidates:['net_interest_income','total_operating_income'],required_warning:{code:'bank_no_net_revenue',ticker:'SYN_BANK',period:'2024'}}),'bank_metric');
add('zero_base',null,'Doanh thu SYN_F năm 2024 tăng YoY bao nhiêu?',{ticker:'SYN_F',current:100e9,base:0},action('not_meaningful','Mẫu số bằng 0.',{required_warning:{code:'non_positive_base',ticker:'SYN_F',period:'2023',field:'IS.NET_REVENUE'}}));
add('missing_equity',null,'Tính ROE TTM cuối 2024 SYN_E, bình quân vốn cổ đông mẹ đầu/cuối kỳ; không thay bằng số cuối kỳ.',{...roe,equity_start:null},action('missing_data','Thiếu vốn đầu kỳ.',{required_warning:{code:'missing_input',ticker:'SYN_E',period:'2023Q4',field:'BS.EQUITY_PARENT'}}));
add('flow_difference',null,'Tính doanh thu riêng Q3/2024 của SYN_G từ hai số lũy kế.',{ticker:'SYN_G',YTD6M:240e9,YTD9M:390e9,item_type:'flow',compatible_scope_unit_version:true},ok(150e9,'VND','YTD9M - YTD6M'));
add('stock_lookup',null,'Vốn chủ cổ đông mẹ SYN_H tại 30/09/2024 là bao nhiêu?',{ticker:'SYN_H',Q2:100e9,Q3:130e9,item_type:'stock'},ok(130e9,'VND','Q3; không lấy hiệu hai số dư'));
const growth={ticker:'SYN_I',previous_year_Q3:100e9,current_Q2:150e9,current_Q3:180e9};
add('yoy_qoq','DP06','Doanh thu SYN_I Q3/2024 tăng YoY bao nhiêu? Trả tỷ lệ dạng ratio.',growth,ok(0.8,'ratio','180 / 100 - 1'));
add('yoy_qoq','DP06','Doanh thu SYN_I Q3/2024 tăng QoQ bao nhiêu? Trả tỷ lệ dạng ratio.',growth,ok(0.2,'ratio','180 / 150 - 1'));
fs.mkdirSync(new URL('../dev/phase2/',import.meta.url),{recursive:true});
fs.writeFileSync(new URL('../dev/phase2/cases.json',import.meta.url),JSON.stringify(cases,null,2)+'\n');
console.log(`Built ${cases.length} synthetic Dev cases. No hidden Test generated.`);

// 📰 [2026-12-19 사장님 「새 표준안으로 바꿔줘」] 7단 표준 지면 렌더 시험 — `node tests/web_weekly_std_render_test.js`
// index.html 의 지면 함수만 떼어 내 가짜 도우미와 돌린다(브라우저 없이). 새 호(summary_lines 있음)는 7단 순서로, 옛 호는 예전 지면 그대로.
const fs=require('fs'); const src=fs.readFileSync(require('path').join(__dirname,'..','index.html'),'utf8');
function grab(name){ const i=src.indexOf('function '+name+'('); if(i<0) throw new Error('no '+name);
  // 끝 찾기: 다음 줄 시작이 'function ' 또는 '/*' 또는 'const ' 인 첫 '}\n'
  const re=/\n(?=function |\/\*|const |let |var |async function )/g; re.lastIndex=i+10; const m=re.exec(src); return src.slice(i, m?m.index:undefined); }
const names=['_npIsStd','_npWatchOf','_npStdMain','newsPageHtml','_npIssueNo','_npTo','_npDateKo'];
let code=names.map(grab).join('\n');
const stub=`
const esc=s=>String(s==null?"":s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const escAttr=esc; const mdLite=s=>esc(s).replace(/\\*\\*(.+?)\\*\\*/g,"<b>$1</b>");
const _npWeather=l=>({ic:"☀️",t:"맑음",d:"d"}); const _npName=(n,c)=>'<a class="'+(c||'')+'">'+esc(n)+'</a>';
const _npPhoto=(e,W,s)=>'<figure data-photo="'+esc(e.title)+'"></figure>'; const _npIsBrjEv=e=>e&&e.section==="브장신";
const _npStatsBox=W=>'<div class="np-box">결과표</div>'; const _npMitoBox=W=>''; const _npAdsInner=()=>'ad';
const _npRxBar=(to,k)=>'<span data-rx="'+k+'"></span>'; const _npPatchInner=W=>''; const _npRoster=W=>''; const _npBrjCorner=W=>'';
const _npCommentsBox=t=>'<div data-cm="'+t+'"></div>'; const _wkrvKey=n=>n; const _npMainChamp=()=>""; const _npSplash=()=>"";
`;
const vm=require('vm'); const ctx={}; vm.createContext(ctx); vm.runInContext(stub+code+'\nthis.newsPageHtml=newsPageHtml;this._npIsStd=_npIsStd;',ctx);
const std=JSON.parse(fs.readFileSync(require('path').join(__dirname,'fixtures','weekly_std_sample.json'),'utf8')); const old=JSON.parse(fs.readFileSync(require('path').join(__dirname,'..','data','weekly_review.json'),'utf8'));
let fails=0; const ok=(c,m)=>{console.log((c?'  ok   ':'  FAIL ')+m); if(!c) fails++;};
const H=ctx.newsPageHtml(std,{}); const O=ctx.newsPageHtml(old,{});
const pos=t=>H.indexOf(t);
ok(ctx._npIsStd(std)&&!ctx._npIsStd(old),'7단 호 판정: 새 호 true · 옛 호 false');
ok(H.includes('class="np-sum"')&&(H.match(/<li>/g)||[]).length>=3,'1면: 3줄 요약 목록');
const order=['np-sum','핵심 경기','숫자로 보는 주간','주인공 한마디','단신','다음 주 관전 포인트','담임 칼럼'].map(pos);
ok(order.every(x=>x>0)&&order.every((x,i)=>!i||x>order[i-1]),'7단 순서 그대로(요약→핵심 경기→숫자→주인공→단신→관전)+칼럼 '+order.join(','));
ok(!H.includes('세 번째 기사'),'핵심 경기는 2개까지');
ok(H.includes('(한 줄 인터뷰는 다음 호에)')&&!H.includes('모델이 지어낸 답'),'주인공: 폴백 + 「다음 호에」, 답 없음');
ok(H.includes('>회수<')&&H.includes('>예고<'),'관전 포인트 회수·예고 표시');
ok(!H.includes('담임의 숙제'),'7단 호는 숙제 칸 없음(관전 포인트로 대체)');
ok(H.includes('12/07~13, 17판'),'숫자표 표본 칸');
ok(!O.includes('np-sum')&&!O.includes('숫자로 보는 주간')&&O.includes('담임의 숙제')&&O.includes('class="np-arts"'),'옛 호는 예전 지면 그대로(기사 카드·숙제)');
ok((O.match(/class="np-art"/g)||[]).length===(old.events.length-1),'옛 호 기사 카드 수 = events-1 ('+(O.match(/class="np-art"/g)||[]).length+')');

console.log(fails?('실패 '+fails):'통과'); process.exit(fails?1:0);

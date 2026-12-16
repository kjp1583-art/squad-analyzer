// 📈 미니게임 이용률 시험 — usage.js(기록 보내기) · 게임 페이지 연결 · usage_dash.html(사장님 전용 화면)을 가짜 DOM 으로 돌린다. 사용: node tests/web_usage_test.js
// 표본 tests/fixtures/usage_stats_sample.json 은 봇 tests/use_test.py --dump 가 찍은 실제 /use/stats 응답이다.
const fs=require('fs'), path=require('path'), vm=require('vm'); const R=p=>fs.readFileSync(path.join(__dirname,'..',p),'utf8');
let bad=0; const ok=(n,c)=>{console.log((c?'  ok   ':'  FAIL ')+n); if(!c)bad++;};
const tick=()=>new Promise(r=>setTimeout(r,5));
function store(init){ const m=Object.assign({},init); return {getItem:k=>k in m?m[k]:null,setItem:(k,v)=>{m[k]=String(v)},removeItem:k=>{delete m[k]},_m:m}; }
(async()=>{
  // 1) usage.js
  const U=R('usage.js'); const calls=[];
  const mk=(ls,g)=>{ const ctx={localStorage:ls,JSON,Date,String,window:{},document:{currentScript:{getAttribute:()=>g}},fetch:(u,o)=>{calls.push([u,JSON.parse(o.body)]);return Promise.resolve({ok:true});}}; vm.runInNewContext(U,ctx); return ctx; };
  const ls=store({sgg_dc:JSON.stringify({id:'1',token:'TOK',exp:Date.now()+1e6})});
  mk(ls,'sv'); await tick();
  ok('게임을 열면 /use/hit 로 게임 키·토큰을 보낸다',calls.length===2&&/\/use\/hit$/.test(calls[0][0])&&calls[0][1].g==='sv'&&calls[0][1].token==='TOK');
  ok('같은 순간 /visit 에 game:<키> 도 보낸다(탭 집계와 섞이지 않게)',/\/visit$/.test(calls[1][0])&&calls[1][1].tab==='game:sv'&&'sid' in calls[1][1]&&/^(pc|mobile)$/.test(calls[1][1].dev));
  ok('🏷 /visit 에도 로그인 토큰을 같이 보낸다(봇이 서버 닉네임으로 저장)',calls[1][1].token==='TOK');
  mk(ls,'sv'); await tick(); ok('30분 안에 다시 열면 안 보낸다',calls.length===2);
  mk(ls,'td'); await tick(); ok('다른 게임은 보낸다',calls.length===4);
  mk(store({}),'lg'); await tick(); ok('로그인 안 했으면 토큰 없이(익명)',calls.length===6&&calls[4][1].token===null&&calls[5][1].token==='');
  mk(store({}),'xx'); await tick(); ok('목록에 없는 키는 안 보낸다',calls.length===6);
  const lsn=store({sgg_dc:JSON.stringify({id:'2',name:'맛동산장인유미',token:'T2',exp:Date.now()+1e6})});
  mk(lsn,'bj'); await tick(); ok('로그인 이름은 /visit 의 who 로',calls.length===8&&calls[7][1].who==='맛동산장인유미'&&calls[7][1].tab==='game:bj');
  ok('로그인 토큰도 /visit 에 함께',calls[7][1].token==='T2');
  const ls2=store({}); const c2={localStorage:ls2,JSON,Date,String,window:{},document:{currentScript:{getAttribute:()=>'bp'}},fetch:()=>Promise.reject(new Error('net'))};
  vm.runInNewContext(U,c2); await tick(); ok('실패하면 기록 시각을 안 남겨 다음에 다시 보낸다',ls2.getItem('sgg_use_bp')===null);
  const ls3=store({}); mk(ls3,'ac'); await tick(); ok('카드 누르기와 게임 화면이 겹쳐도 30분에 한 번만',ls3.getItem('sgg_use_ac')!==null);
  // 2) 게임마다 연결
  const want={'survivors.html':'sv','novel.html':'nv','brjhunt.html':'bj','brjvolley.html':'vb','liar.html':'lg','bpdraw.html':'bp'};
  for(const [f,g] of Object.entries(want)) ok(`${f} → ${g}`,new RegExp(`<script src="usage\\.js[^"]*" data-g="${g}" async></script>`).test(R(f)));
  ok('타워디펜스 keyart.js → td',/'\.\.\/usage\.js[^']*'[\s\S]*'data-g','td'/.test(R('towerdef_godot/keyart.js')));
  ok('아리의 카페 keyart.js → ac',/'\.\.\/usage\.js[^']*'[\s\S]*'data-g','ac'/.test(R('aricafe_godot/keyart.js')));
  const idx=R('index.html'), cat=[...idx.matchAll(/\{id:'(\w+)', name:'/g)].map(m=>m[1]);
  ok('미니게임 탭 게임이 전부 기록 대상',cat.length>=8&&cat.every(k=>/KEYS=\{([^}]*)\}/.exec(U)[1].includes(k+':1')));
  ok('게임 카드를 누르면 mgOpen → sqUseHit 으로 이용률을 남긴다',/function mgOpen\(id\)\{[^}]*window\.sqUseHit/.test(idx)&&/class="mg-play" href="\$\{g\.url\}" onclick="mgOpen\('/.test(idx));
  ok('index.html 이 usage.js 를 먼저 불러온다',/<script src="usage\.js\?v=\d+[a-z]?"><\/script>/.test(idx)&&idx.indexOf('src="usage.js')<idx.indexOf('function mgOpen'));
  ok('관리자 페이지는 어디에도 링크하지 않는다',!/href=["'][^"']*usage_dash/.test(idx)&&/게임:usage_dash/.test(idx));
  // 3) usage_dash.html
  const H=R('usage_dash.html'); ok('검색 노출 막음',/noindex,nofollow/.test(H));
  const js=/<script>([\s\S]*?)<\/script>/.exec(H)[1];
  const els={}; const el=id=>els[id]||(els[id]={id,hidden:false,innerHTML:'',textContent:'',value:'',dataset:{},attrs:{},setAttribute(k,v){this.attrs[k]=v},appendChild(){},querySelector(){return this._q||(this._q={innerHTML:''})},querySelectorAll(){return []}});
  const S=JSON.parse(fs.readFileSync(path.join(__dirname,'fixtures','usage_stats_sample.json'),'utf8'));
  async function run(status,body,user){
    for(const k in els) delete els[k];
    const reqs=[]; const ctx={console,JSON,Date,Math,String,Object,Array,Number,Blob:function(){},URL:{createObjectURL(){return ''},revokeObjectURL(){}},setTimeout,clearTimeout,setInterval:()=>0,AbortController,
      localStorage:store(user?{sgg_dc:JSON.stringify({id:'99',token:'T',exp:Date.now()+1e6})}:{}),sessionStorage:store({}),performance:{now:()=>1},location:{origin:'https://x',href:'https://x/squad-analyzer/usage_dash.html'},
      document:{getElementById:el,createElement:()=>({}),hidden:false},
      fetch:(u,o)=>{reqs.push([u,o]);return Promise.resolve({status,json:()=>Promise.resolve(body)});}};
    vm.runInNewContext(js,ctx); await tick(); await tick(); return {reqs,els};
  }
  let r=await run(200,S,false); ok('로그인 안 했으면 로그인 버튼',/로그인이 필요/.test(r.els.state.innerHTML)&&r.reqs.length===0);
  r=await run(403,{ok:false,code:'owner'},true); ok('사장님이 아니면 숫자 없이 막힘',/관리자 전용/.test(r.els.state.innerHTML)&&r.els.main.hidden===true);
  ok('토큰은 주소가 아니라 POST 본문으로',r.reqs[0]&&/\/use\/stats$/.test(r.reqs[0][0])&&r.reqs[0][1].method==='POST'&&JSON.parse(r.reqs[0][1].body).token==='T');
  r=await run(200,S,true);
  ok('사장님이면 화면이 열림',r.els.main.hidden===false&&r.els.state.hidden===true);
  ok('요약 카드(오늘 5회)',/5회/.test(r.els.cards.innerHTML)&&/오늘 이용/.test(r.els.cards.innerHTML));
  const gt=r.els.gt._q.innerHTML; ok('게임표에 8개 게임 + 타워디펜스 끝낸 판',S.games.every(g=>gt.includes(g.name))&&/끝낸 판 3판/.test(gt));
  ok('그래프가 그려짐',/<rect class="b"/.test(r.els.chart.innerHTML)&&/<polyline/.test(r.els.chart.innerHTML));
  ok('이용자표에 이름과 게임별 횟수',/롤닉가가/.test(r.els.pt._q.innerHTML)&&/🏰 1/.test(r.els.pt._q.innerHTML));
  ok('주별표',/명<\/div>/.test(r.els.wt._q.innerHTML));
  console.log(bad?'FAILED':'ALL PASS'); process.exit(bad?1:0);
})();

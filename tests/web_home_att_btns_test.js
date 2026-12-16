// ⚔️ 홈 내전 버튼 네 개 시험 — homeAttBtnsHtml ~ attIntentFail 만 잘라 돌린다. 사용: node tests/web_home_att_btns_test.js
//  A 버튼 네 개(내전출석·출석취소·우선출석·진행보드 — 2026-12-16 막판선언 → 우선출석)가 나오고, 지면으로 새지 않는다(stopPropagation)
//  B 출석·취소·막판은 홈에서 그대로 처리 — 페이지 이동 없음 · 진행보드만 #attend 로 간다
//  C 대기판을 읽은 뒤 내 상태에 맞을 때만 /action 이 나간다(미출석→attend · 대기/호출→취소 팝업 · 게임 중→mak) · 끝나면 결과 토스트
//  D 맞지 않으면 안내만(요청 0) · 로그인 전이면 의도를 적고 로그인 → 홈으로 돌아와 한 번만 이어서 · 10분 넘은 의도는 버린다
//  E 서버 오류는 빨간 토스트 · 보내는 동안 버튼을 잠근다
//  F 홈 1면 옆 칸에 버튼이 들어가고 옛 기사 목록·「지면 전체 보기」는 없다 · 취소 팝업은 홈에서 연 것이면 홈에서 보낸다
const fs=require('fs'); const s=fs.readFileSync(__dirname+'/../index.html','utf8');
const a=s.indexOf('let HOME_ATT_BUSY=0;'), b=s.indexOf('function attIntentFail()'); if(a<0||b<0) throw new Error('코드 없음');
const body=s.slice(a,s.indexOf('\n',b)+1);
let bad=0; const ok=(c,m)=>{ console.log((c?'  ok   ':'  FAIL ')+m); if(!c) bad++; };

function make(opt){
  const log={posts:[],gets:0,toasts:[],go:[],login:[],cancelOpen:[],scroll:0,locks:[]};
  const store={}; if(opt.stored) store.sgg_home_att=opt.stored;
  const ATT={st:opt.st||null,intent:null,authLost:false};
  const flash={classList:{add(){},remove(){}},scrollIntoView(){log.scroll++;}};
  const env={
    ATT, log,
    ATT_API:'https://bot/attend', ATT_MSG:{busy:'잠시 뒤 다시 눌러 주세요'},
    attSigned:()=>!!opt.signed, attAlive:()=>opt.alive!==false, attTok:()=>'tok',
    attStateUrl:()=>'https://bot/attend/state',
    attReq:async(url,body)=>{
      if(!body){ log.gets++; return opt.state===undefined?{ok:true,me:null}:opt.state; }
      log.posts.push(body); return opt.reply||Object.assign({ok:true},opt.state||{});
    },
    attKeyOf:(x)=>String((x&&x.uid)||(x&&x.name)||''),
    attToast:(m,e)=>log.toasts.push((e?'!':'')+m), attCancelOpen:(h)=>log.cancelOpen.push(h),
    go:(r)=>log.go.push(r), dcLogin:(t)=>log.login.push(t),
    sessionStorage:{getItem:k=>store[k]===undefined?null:store[k],setItem:(k,v)=>{store[k]=String(v);},removeItem:k=>{delete store[k];}},
    document:{querySelector:()=>flash,querySelectorAll:()=>[{getAttribute:()=>'attend',set disabled(v){log.locks.push(v);}}]},
    setTimeout:()=>0, store,
  };
  const F=new Function(...Object.keys(env),body+';return {homeAttBtnsHtml,homeAttGo,homeAttResume,homeAttSend,attRunIntent,get busy(){return HOME_ATT_BUSY;}};')(...Object.values(env));
  return Object.assign(env,{F});
}
const st=(where,extra)=>({ok:true,me:Object.assign({uid:'1',name:'유미',where,mak:false,is_host:false},extra||{}),waiters:[]});
const tick=()=>new Promise(r=>setImmediate(r));

(async()=>{
// A
{ const E=make({}); const h=E.F.homeAttBtnsHtml();
  ok(['내전출석','출석취소','우선출석','진행보드'].every(t=>h.includes('<b>'+t+'</b>'))&&!h.includes('진행자보드')&&!h.includes('막판선언'),'버튼 네 개 이름 — 진행자보드는 「진행보드」로');
  ok((h.match(/<button /g)||[]).length===4&&(h.match(/event\.stopPropagation\(\)/g)||[]).length===4,'버튼 넷 · 모두 지면으로 새지 않는다');
  ok(/att-b pri/.test(h)&&/att-b warn/.test(h)&&/att-b blue/.test(h)&&/att-b gold/.test(h),'내전출석 탭과 같은 색 짝(초록·빨강·파랑·금)'); }
// B·C
{ const E=make({signed:true,state:st('none'),reply:{ok:true,me:{uid:'1',where:'wait'},waiters:[{uid:'9'},{uid:'1'}]}});
  E.F.homeAttGo('attend'); await tick(); await tick();
  ok(E.log.go.length===0&&E.log.login.length===0,'내전출석 — 페이지 이동 없음');
  ok(E.log.posts.length===1&&E.log.posts[0].action==='attend'&&E.log.posts[0].token==='tok','미출석 → attend 한 번 보냄');
  ok(/출석했어요 — 대기 2순위/.test(E.log.toasts[0]||''),'결과 토스트: 대기 순위까지'); }
{ const E=make({signed:true,state:st('wait')}); E.F.homeAttGo('cancel'); await tick(); await tick();
  ok(E.log.cancelOpen.join()==='true'&&E.log.posts.length===0&&E.log.go.length===0,'대기 중 + 출석취소 → 홈에서 사유 팝업(바로 보내지 않음)'); }
{ const E=make({signed:true,state:st('caller')}); E.F.homeAttGo('cancel'); await tick(); await tick();
  ok(E.log.cancelOpen.length===1,'호출 확정 + 출석취소 → 사유 팝업'); }
{ const E=make({signed:true}); await E.F.homeAttSend('cancel','급한 일');
  ok(E.log.posts[0].action==='cancel'&&E.log.posts[0].reason==='급한 일'&&/취소했어요/.test(E.log.toasts[0]||''),'사유 적고 보내면 cancel + 사유 · 결과 토스트'); }
{ const E=make({signed:true,state:st('wait',{can_prio:true})}); E.F.homeAttGo('prio'); await tick(); await tick();
  ok(E.log.posts.map(x=>x.action).join()==='prio'&&/우선출석/.test(E.log.toasts[0]||'')&&E.log.go.length===0,'대기 중 + 우선권 역할 + 우선출석 → prio · 결과 토스트 · 이동 없음'); }
{ const E=make({signed:true,state:st('team')}); E.F.homeAttGo('mak'); await tick(); await tick();
  ok(!E.log.posts.length&&!E.log.gets,'막판 버튼은 홈에서 없어졌다 — mak 은 보내지 않는다'); }
{ const E=make({signed:false}); E.F.homeAttGo('host');
  ok(E.log.go[0]==='attend'&&E.log.login.length===0&&E.ATT.intent==='host','진행보드만 #attend 로 간다(로그인 없이)'); }
{ const E=make({signed:true,st:st('none',{is_host:true})}); E.ATT.intent='host'; E.F.attRunIntent();
  ok(E.log.scroll===1&&E.log.toasts.length===0&&E.log.posts.length===0,'진행자 + 진행보드 → 관리 칸으로 내려감, 요청 없음'); }
{ const E=make({signed:true,st:st('none')}); E.ATT.intent='host'; E.F.attRunIntent(); ok(E.log.scroll===1&&/조회만/.test(E.log.toasts[0]||''),'진행자가 아니면 내려가서 조회 전용 안내'); }
// D
{ const E=make({signed:true,state:st('wait')}); E.F.homeAttGo('attend'); await tick(); await tick();
  ok(!E.log.posts.length&&/대기 명단/.test(E.log.toasts[0]||''),'이미 대기 중이면 출석 안 보내고 안내'); }
{ const E=make({signed:true,state:st('none')}); E.F.homeAttGo('cancel'); await tick(); await tick();
  ok(!E.log.cancelOpen.length&&!E.log.posts.length&&/취소할 출석이 없어요/.test(E.log.toasts[0]||''),'미출석이면 취소 팝업 안 띄움'); }
{ const E=make({signed:true,state:st('none',{can_prio:true})}); E.F.homeAttGo('prio'); await tick(); await tick();
  ok(!E.log.posts.length&&/먼저 내전출석/.test(E.log.toasts[0]||''),'미출석이면 우선출석 안 보내고 출석 먼저 안내'); }
{ const E=make({signed:true,state:st('wait',{can_prio:false})}); E.F.homeAttGo('prio'); await tick(); await tick();
  ok(!E.log.posts.length&&/우선권 역할/.test(E.log.toasts[0]||''),'우선권 역할 없으면 안내만'); }
{ const E=make({signed:true,state:st('wait',{can_prio:true,prio:'full'})}); E.F.homeAttGo('prio'); await tick(); await tick();
  ok(!E.log.posts.length,'이미 우선출석이면 안내만'); }
{ const E=make({signed:false}); E.F.homeAttGo('prio');
  ok(E.log.login[0]==='@home'&&E.log.gets===0&&/"k":"prio"/.test(E.store.sgg_home_att||''),'로그인 전 → 의도 저장 후 로그인, 홈으로 돌아온다'); }
{ const E=make({signed:true,state:st('wait',{can_prio:true}),stored:JSON.stringify({k:'prio',at:Date.now()-1000})}); E.F.homeAttResume(); await tick(); await tick();
  ok(E.log.posts.map(x=>x.action).join()==='prio'&&E.store.sgg_home_att===undefined,'로그인하고 홈으로 돌아오면 한 번 이어서 처리');
  E.F.homeAttResume(); await tick(); await tick(); ok(E.log.posts.length===1,'다시 그려도 두 번 안 나간다'); }
{ const E=make({signed:false,stored:JSON.stringify({k:'attend',at:Date.now()})}); E.F.homeAttResume();
  ok(E.store.sgg_home_att!==undefined&&E.log.gets===0,'로그인 확인 전 그린 홈이면 의도를 남겨 두고 기다린다'); }
{ const E=make({signed:true,state:st('none'),stored:JSON.stringify({k:'attend',at:Date.now()-11*60000})}); E.F.homeAttResume(); await tick();
  ok(E.log.gets===0&&!E.log.posts.length,'10분 넘은 의도는 버린다'); }
{ const E=make({signed:true,stored:JSON.stringify({k:'drop_wait',at:Date.now()})}); E.F.homeAttResume(); await tick();
  ok(E.log.gets===0,'모르는 조작 이름은 받지 않는다'); }
// E
{ const E=make({signed:true,state:{ok:true,net:true}}); E.F.homeAttGo('attend'); await tick(); await tick();
  ok(/^!봇 서버에 연결하지 못했어요/.test(E.log.toasts[0]||'')&&!E.log.posts.length,'봇 서버가 안 되면 빨간 토스트'); }
{ const E=make({signed:true,reply:{ok:false,code:'busy'}}); await E.F.homeAttSend('attend');
  ok(E.log.toasts[0]==='!잠시 뒤 다시 눌러 주세요','처리 실패는 빨간 토스트(봇 메시지)'); }
{ const E=make({signed:true,state:st('team')}); const p=E.F.homeAttSend('mak'); ok(E.F.busy===1&&E.log.locks[0]===true,'보내는 동안 버튼을 잠근다'); await p; ok(E.F.busy===0&&E.log.locks.at(-1)===false,'끝나면 다시 풀린다'); }
// F
{ const t=s.slice(s.indexOf('function newsTeaserHtml()'),s.indexOf('function loadNewsIssue('));
  ok(/nt-acts[^`]*\$\{homeAttBtnsHtml\(\)\}/.test(t),'홈 1면 옆 칸 = 내전 버튼');
  ok(!/>지면 전체 보기/.test(t)&&!/class="nt-it/.test(t)&&!/nt-open/.test(t),'옛 기사 목록·「지면 전체 보기」는 없다');
  ok(/class="nt"[^>]*onclick="go\('news'\)"/.test(t),'1면 카드는 그대로 지면으로 간다');
  const c=s.slice(s.indexOf('function attCancelSubmit()'),s.indexOf('function attToast('));
  ok(/home\) homeAttSend\("cancel",rz\)/.test(c)&&/fromHome===true\) pop\.dataset\.home="1"/.test(c),'홈에서 연 취소 팝업은 홈에서 보낸다');
  ok(/homeAttResume\(\);/.test(s.slice(s.indexOf('function renderHome()'),s.indexOf('function renderHome()')+12000)),'홈을 그릴 때 로그인 복귀 의도를 확인한다'); }
console.log(bad?'FAILED':'ALL PASS'); process.exit(bad?1:0);
})();

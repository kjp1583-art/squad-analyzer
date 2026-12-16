// ⚔️ 홈 내전 버튼 네 개 시험 — homeAttBtnsHtml·homeAttGo·attTakeIntent·attRunIntent 만 잘라 돌린다. 사용: node tests/web_home_att_btns_test.js
//  A 버튼 네 개(내전출석·출석취소·막판선언·진행자보드)가 나오고, 누르면 #attend 로 간다(지면으로 새지 않게 stopPropagation)
//  B 로그인 전 출석·취소·막판 = 의도를 적고 디스코드 로그인(@attend) · 진행자보드는 로그인 없이 바로 간다
//  C 대기판을 읽은 뒤 내 상태에 맞을 때만 조작이 나간다(미출석→attend · 대기/호출→취소 팝업 · 게임 중→mak)
//  D 맞지 않으면 안내만(요청 0) · 의도는 한 번 쓰면 사라진다 · 10분 넘은 로그인 의도는 버린다
//  E 홈 1면 옆 칸에 버튼이 들어가고 옛 기사 목록·「지면 전체 보기」는 없다
const fs=require('fs'); const s=fs.readFileSync(__dirname+'/../index.html','utf8');
const a=s.indexOf('function homeAttBtnsHtml()'), b=s.indexOf('function attIntentFail()'); if(a<0||b<0) throw new Error('코드 없음');
const body=s.slice(a,s.indexOf('\n',b)+1);
let bad=0; const ok=(c,m)=>{ console.log((c?'  ok   ':'  FAIL ')+m); if(!c) bad++; };

function make(opt){
  const log={acts:[],toasts:[],go:[],login:[],cancelOpen:0,scroll:0};
  const store={}; if(opt.stored) store.sgg_att_intent=opt.stored;
  const ATT={st:opt.st||null,intent:null};
  const flash={classList:{add(){},remove(){}},scrollIntoView(){log.scroll++;}};
  const env={
    ATT, log,
    attSigned:()=>!!opt.signed, attAlive:()=>opt.alive!==false,
    attAct:(x)=>log.acts.push(x), attToast:(m,e)=>log.toasts.push(m), attCancelOpen:()=>log.cancelOpen++,
    go:(r)=>log.go.push(r), dcLogin:(t)=>log.login.push(t),
    sessionStorage:{getItem:k=>store[k]===undefined?null:store[k],setItem:(k,v)=>{store[k]=String(v);},removeItem:k=>{delete store[k];}},
    document:{querySelector:()=>flash}, setTimeout:()=>0, store,
  };
  const F=new Function(...Object.keys(env),body+';return {homeAttBtnsHtml,homeAttGo,attTakeIntent,attRunIntent};')(...Object.values(env));
  return Object.assign(env,F);
}
const st=(where,extra)=>({me:Object.assign({uid:'1',name:'유미',where,mak:false,is_host:false},extra||{})});

// A
{ const E=make({}); const h=E.homeAttBtnsHtml();
  ok(['내전출석','출석취소','막판선언','진행자보드'].every(t=>h.includes('<b>'+t+'</b>')),'버튼 네 개 이름이 다 있다');
  ok((h.match(/<button /g)||[]).length===4&&(h.match(/event\.stopPropagation\(\)/g)||[]).length===4,'버튼 넷 · 모두 지면으로 새지 않는다');
  ok(/att-b pri/.test(h)&&/att-b warn/.test(h)&&/att-b blue/.test(h)&&/att-b gold/.test(h),'내전출석 탭과 같은 색 짝(초록·빨강·파랑·금)'); }
// B
{ const E=make({signed:false}); E.homeAttGo('attend');
  ok(E.log.login[0]==='@attend'&&E.log.go.length===0&&/"k":"attend"/.test(E.store.sgg_att_intent||''),'로그인 전 출석 → 의도 저장 후 디스코드 로그인'); }
{ const E=make({signed:false}); E.homeAttGo('host');
  ok(E.log.go[0]==='attend'&&E.log.login.length===0&&E.ATT.intent==='host','진행자보드는 로그인 없이 #attend 로'); }
{ const E=make({signed:true}); E.homeAttGo('mak');
  ok(E.log.go[0]==='attend'&&E.ATT.intent==='mak'&&E.log.login.length===0,'로그인 상태면 바로 #attend 로 · 의도는 ATT 에'); }
// C
{ const E=make({signed:true,st:st('none')}); E.ATT.intent='attend'; E.attRunIntent();
  ok(E.log.acts.join()==='attend'&&E.ATT.intent===null,'미출석 + 내전출석 → attend 한 번 · 의도는 비워진다'); E.attRunIntent(); ok(E.log.acts.length===1,'다시 불려도 두 번 안 나간다'); }
{ const E=make({signed:true,st:st('wait')}); E.ATT.intent='cancel'; E.attRunIntent(); ok(E.log.cancelOpen===1&&E.log.acts.length===0,'대기 중 + 출석취소 → 사유 팝업(바로 cancel 안 보냄)'); }
{ const E=make({signed:true,st:st('caller')}); E.ATT.intent='cancel'; E.attRunIntent(); ok(E.log.cancelOpen===1,'호출 확정 + 출석취소 → 사유 팝업'); }
{ const E=make({signed:true,st:st('team')}); E.ATT.intent='mak'; E.attRunIntent(); ok(E.log.acts.join()==='mak','게임 중 + 막판선언 → mak'); }
{ const E=make({signed:true,st:st('none',{is_host:true})}); E.ATT.intent='host'; E.attRunIntent(); ok(E.log.scroll===1&&E.log.toasts.length===0&&E.log.acts.length===0,'진행자 + 진행자보드 → 관리 칸으로 내려감, 요청 없음'); }
{ const E=make({signed:true,st:st('none')}); E.ATT.intent='host'; E.attRunIntent(); ok(E.log.scroll===1&&/조회만/.test(E.log.toasts[0]||''),'진행자가 아니면 내려가서 조회 전용 안내'); }
// D
{ const E=make({signed:true,st:st('wait')}); E.ATT.intent='attend'; E.attRunIntent(); ok(!E.log.acts.length&&/대기 명단/.test(E.log.toasts[0]||''),'이미 대기 중이면 출석 안 보내고 안내'); }
{ const E=make({signed:true,st:st('none')}); E.ATT.intent='cancel'; E.attRunIntent(); ok(!E.log.cancelOpen&&!E.log.acts.length,'미출석이면 취소 팝업 안 띄움'); }
{ const E=make({signed:true,st:st('wait')}); E.ATT.intent='mak'; E.attRunIntent(); ok(!E.log.acts.length&&/게임 중/.test(E.log.toasts[0]||''),'게임 중이 아니면 막판 안 보냄'); }
{ const E=make({signed:true,st:st('team',{mak:true})}); E.ATT.intent='mak'; E.attRunIntent(); ok(!E.log.acts.length,'이미 막판이면 다시 눌러 해제되지 않게 안내만'); }
{ const E=make({signed:true,st:st('none'),alive:false}); E.ATT.intent='attend'; E.attRunIntent(); ok(!E.log.acts.length,'그 사이 다른 탭으로 갔으면 아무것도 안 한다'); }
{ const E=make({signed:true,stored:JSON.stringify({k:'mak',at:Date.now()-1000})}); E.attTakeIntent(); ok(E.ATT.intent==='mak'&&E.store.sgg_att_intent===undefined,'로그인하고 돌아오면 의도를 한 번 꺼내 쓴다'); }
{ const E=make({signed:true,stored:JSON.stringify({k:'attend',at:Date.now()-11*60000})}); E.attTakeIntent(); ok(E.ATT.intent===null,'10분 넘은 의도는 버린다'); }
{ const E=make({signed:true,stored:JSON.stringify({k:'drop_wait',at:Date.now()})}); E.attTakeIntent(); ok(E.ATT.intent===null,'모르는 조작 이름은 받지 않는다'); }
// E
{ const t=s.slice(s.indexOf('function newsTeaserHtml()'),s.indexOf('function loadNewsIssue('));
  ok(/nt-acts[^`]*\$\{homeAttBtnsHtml\(\)\}/.test(t),'홈 1면 옆 칸 = 내전 버튼');
  ok(!/>지면 전체 보기/.test(t)&&!/class="nt-it/.test(t)&&!/nt-open/.test(t),'옛 기사 목록·「지면 전체 보기」는 없다');
  ok(/class="nt"[^>]*onclick="go\('news'\)"/.test(t),'1면 카드는 그대로 지면으로 간다'); }
console.log(bad?'FAILED':'ALL PASS'); process.exit(bad?1:0);

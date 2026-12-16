// 🏷 [2026-12-16] 웹 이름 통일 시험 — 방문자 로그 토큰 · 로그인 서버 닉네임 · 온라인 게임 이름
//   사용: node tests/web_name_unify_test.js
const fs=require('fs'), path=require('path'); const R=p=>fs.readFileSync(path.join(__dirname,'..',p),'utf8');
let bad=0; const ok=(n,c)=>{console.log((c?'  ok   ':'  FAIL ')+n); if(!c)bad++;};

// 1) index.html — sqVisit 토큰 · 로그인 직후 /p6/whoami 로 sgg_dc.name 갱신
const idx=R('index.html');
ok('sqVisit 가 sgg_dc.token 을 읽는다',/function sqVisit\(tab\)\{[\s\S]*?DISCORD_USER\.token[\s\S]*?fetch\(VISIT_API/.test(idx));
ok('sqVisit POST /visit 본문에 token 을 싣는다',/JSON\.stringify\(\{tab:t,who:who,dev:_sqVisitDev\(\),sid:_sqVisitSidGet\(\),token:tok\}\)/.test(idx));
ok('로그인 확인(/p6/whoami) 주소가 있다',/WHOAMI_API="https:\/\/hth3thmujs\.apps\.bot-hosting\.cloud\/p6\/whoami"/.test(idx));
ok('로그인 직후 whoami 로 서버 닉네임을 받아 sgg_dc.name 에 저장',/DC_VERIFY|dcHandleRedirect/.test(idx)&&/fetch\(WHOAMI_API,[\s\S]*?DISCORD_USER\.name=String\(j\.name\)[\s\S]*?localStorage\.setItem\("sgg_dc"/.test(idx));
ok('sgg_dc_auto 이름도 함께 갱신',/DISCORD_USER\.name=String\(j\.name\)[\s\S]*?sgg_dc_auto[\s\S]*?name:DISCORD_USER\.name/.test(idx));
ok('whoami 지연은 2.5초에 끊고 로그인 이름 그대로 진행(AbortController)',/new AbortController\(\), _wtT=setTimeout\([\s\S]{0,160}2500[\s\S]{0,300}fetch\(WHOAMI_API[\s\S]{0,200}signal:_wt\.signal/.test(idx));

// 2) usage.js — 게임 직접 진입도 /visit 에 토큰
const U=R('usage.js');
ok('usage.js 에 _tok() 가 있다',/function _tok\(\)\{[\s\S]*?o\.token/.test(U));
ok('usage.js /visit 본문에 token 을 싣는다',/body:JSON\.stringify\(\{tab:'game:'\+g,who:_who\(\),dev:_dev\(\),sid:_sid\(\),token:tok\|\|''\}\)/.test(U));

// 3) 캐시버전 — usage.js 를 쓰는 모든 파일이 새 버전(20261216c)
const files=['index.html','liar.html','brjvolley.html','survivors.html','novel.html','brjhunt.html','bpdraw.html','towerdef_godot/keyart.js','aricafe_godot/keyart.js'];
ok('모든 usage.js 사용처가 v=20261216c',files.every(f=>/usage\.js\?v=20261216c/.test(R(f))));
ok('usage.js 구버전(v=20261216b) 참조 없음',files.every(f=>!/usage\.js\?v=20261216b/.test(R(f))));

// 4) 타워디펜스 keyart.js — 로그인 토큰으로 방 API + 서버 닉네임 우선
const K=R('towerdef_godot/keyart.js');
ok('keyart: netTok() 로 dcUser().token 을 꺼낸다',/function netTok\(\)\s*\{\s*var u = dcUser\(\); return u \? u\.token : '';/.test(K));
ok('keyart: 방 create·join 에 token 을 보낸다',(K.match(/token: netTok\(\)/g)||[]).length>=3);
ok('keyart: netWho() 가 로그인 시 ME.name(서버 닉네임) 우선',/function netWho\(\)\s*\{[\s\S]*?if \(dcUser\(\) && ME && ME\.name\) return String\(ME\.name\)/.test(K));
ok('keyart: 로그인 시 닉네임 칸 비활성(서버 닉네임 표시)',/id="tdwho" maxlength="24"[\s\S]*?dcUser\(\) \? ' disabled title=/.test(K));
ok('towerdef index.html 이 새 keyart(v=d) 를 불러온다',/keyart\.js\?v=20261216d/.test(R('towerdef_godot/index.html')));

// 5) 브장신 배구 — 내 이름 표시도 서버가 준 이름 우선
const V=R('brjvolley.html');
ok('배구 내 카드: m.name(서버) → u.name 순',/esc\(m\.name\|\|\(u&&u\.name\)\|\|'나'\)/.test(V));
ok('배구 경기 이름: ON.me.name(서버) → u.name 순',/myName=\(ON\.me&&ON\.me\.name\)\|\|\(u&&u\.name\)\|\|'나'/.test(V));
ok('배구 페이지가 새 usage.js(v=c) 를 쓴다',/usage\.js\?v=20261216c" data-g="vb"/.test(V));

console.log(bad?'FAILED':'ALL PASS'); process.exit(bad?1:0);

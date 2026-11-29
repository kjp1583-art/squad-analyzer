/* 🏁 혈압 레이스 추첨 — 레이스 계산(화면과 분리 · 시드가 같으면 결과도 같다)
   2026-11-29 사장님 「음성채팅 참여 인원으로 추첨 · 게임 방식은 혈압마라톤 방식」
   규칙: 모두가 같은 타원 트랙을 정해진 바퀴만큼 돈다.
   - 4분의 1 바퀴(체크포인트)를 지날 때마다 탈것을 새로 뽑는다(달팽이~로켓 — 속도가 제각각).
   - 트랙의 포탑이 경고 뒤 구간을 쓸어 버린다. 맞으면 잠깐 쓰러졌다가 마지막 체크포인트로 되돌아간다(거북은 등껍질로 막는다).
   - 몇 초마다 판을 뒤집는 사건(선두 저격·역풍·꼴찌 부스터·탈것 대혼란·1등↔꼴찌 자리 바꾸기)이 터진다.
   - 1등부터 N명, 또는 꼴찌부터 N명이 당첨. 당첨이 정해지는 순간 레이스가 끝난다.
   브라우저(window.BPSim)와 node(require) 둘 다에서 쓴다. */
(function(root){
'use strict';
const FORMS=[
  {k:'snail', ic:'🐌', nm:'달팽이', v:0.55, w:10},
  {k:'turtle',ic:'🐢', nm:'거북',   v:0.80, w:14, armor:true},
  {k:'chick', ic:'🐥', nm:'병아리', v:1.00, w:26},
  {k:'shrimp',ic:'🦐', nm:'새우',   v:1.18, w:20, wobble:true},
  {k:'horse', ic:'🐎', nm:'말',     v:1.40, w:16},
  {k:'rocket',ic:'🚀', nm:'로켓',   v:2.05, w:8,  boom:0.20},
];
const FORM_W=FORMS.reduce((a,f)=>a+f.w,0);
const LAP_T=20;            // 병아리(속도 1)가 한 바퀴 도는 초
const DT=1/30;             // 계산 한 걸음(초)
const DOWN_T=1.1;          // 쓰러져 있는 시간
const CANNON_W=0.05;       // 포탑이 쓸어 내는 구간 폭(바퀴 비율)
const CANNON_HIT=0.55;     // 구간 안에 있어도 맞을 확률(다 맞으면 너무 잔인하다)
const WARN_T=0.7;          // 포탑 경고 시간
const MAX_T=360;
const CUT_T=2.6;           // 궁극기 컷씬 길이(레이스 시간이 멈춘다)
const EAGLE={k:'eagle',ic:'🦅',nm:'독수리',v:3.0,w:0,armor:true};           // 안전판 — 이 시간이 지나면 진행도 순으로 끝낸다
const COLORS=['#ff5d8f','#ffd23f','#3ee8b5','#5db8ff','#c77dff','#ff8a3d','#9bff5d','#ff4d4d','#4dfff0','#ffa8e0','#b8ff3d','#7d9bff','#ffcf8a','#62ffa0','#ff6bd6','#ffe76b'];

function mulberry32(a){ return function(){ a|=0; a=a+0x6D2B79F5|0; let t=Math.imul(a^a>>>15,1|a); t=t+Math.imul(t^t>>>7,61|t)^t; return ((t^t>>>14)>>>0)/4294967296; }; }

function parseNames(text){
  const out=[], seen=new Map();
  for(let raw of String(text||'').split(/[,\n\r\t]+/)){
    let n=raw.replace(/\s+/g,' ').trim().slice(0,24);
    if(!n) continue;
    const k=n.toLowerCase(); const c=(seen.get(k)||0)+1; seen.set(k,c);
    if(c>1) n=n+' ('+c+')';
    out.push(n); if(out.length>=100) break;
  }
  return out;
}

function create(opt){
  opt=opt||{};
  const names=(opt.names||[]).slice(0,100);
  const seed=(opt.seed>>>0)||1;
  const rng=mulberry32(seed);
  const laps=Math.max(1,Math.min(5,opt.laps|0||2));
  const mode=opt.mode==='last'?'last':'first';
  const count=Math.max(1,Math.min(Math.max(1,names.length-1),opt.count|0||1));
  const pick=()=>{ let x=rng()*FORM_W; for(const f of FORMS){ x-=f.w; if(x<0) return f; } return FORMS[2]; };
  const racers=names.map((nm,i)=>({i,nm,color:COLORS[i%COLORS.length],lane:((i*0.6180339887)%1)-0.5,
    p:0,cp:0,form:FORMS[2],wob:1,wobT:0,slow:0,down:0,rank:0,finT:0,hits:0,flash:0}));
  for(const r of racers) r.form=pick();
  // 포탑 4문 — 위치는 판마다 조금씩, 출발선 바로 앞은 비운다
  const cannons=[0.13,0.38,0.63,0.86].map(s=>({s:s+(rng()-0.5)*0.06,st:'idle',t:1.5+rng()*2.5,fx:0}));
  const S={seed,laps,mode,count,t:0,over:false,racers,cannons,finished:[],winners:[],log:[],nextEv:5+rng()*3,rng,pick,banner:null,
    holes:[],bananas:[],fx:[],snd:[],cut:null,cutN:0,ults:0,nextUlt:0,shake:0};

  function say(text,kind){ S.log.push({t:S.t,text,kind:kind||''}); if(S.log.length>60) S.log.shift(); S.banner={text,kind:kind||'',t:S.t}; }
  function snd(k){ S.snd.push(k); if(S.snd.length>30) S.snd.shift(); }   // 화면이 꺼내 가는 효과음 신호(난수와 무관 — 결과에 영향 없음)
  function running(){ return racers.filter(r=>!r.rank); }
  function canHit(r){ return !r.rank&&r.down<=0&&!(r.god>0); }
  function knock(r,back){
    if(!canHit(r)) return false;
    r.down=DOWN_T; r.hits++; r.flash=0.6; r.stun=0;
    if(back) r.cp=Math.max(0,r.cp-back);
    r.p=Math.min(r.p,r.cp/4);           // 마지막 체크포인트로(back 이면 그보다 더 뒤로)
    return true;
  }
  function place(r,p){ r.p=Math.max(0,Math.min(laps-0.02,p)); r.cp=Math.floor(r.p*4+1e-9); }
  function order(list){ return list.slice().sort((a,b)=>b.p-a.p||a.i-b.i); }
  function fx(k,o){ S.fx.push(Object.assign({k,t:S.t},o||{})); if(S.fx.length>40) S.fx.shift(); }
  function nlist(list){ return list.length>3?list.slice(0,3).map(r=>r.nm).join(', ')+' 외 '+(list.length-3)+'명':list.map(r=>r.nm).join(', '); }
  function choose(opts){ let x=rng()*opts.reduce((a,o)=>a+o[1],0); for(const o of opts){ x-=o[1]; if(x<0) return o[0]; } return opts[0][0]; }

  // ── 스킬: 달리는 참가자 한 명이 시전한다 ──
  function skill(){
    const run=running().filter(r=>r.down<=0); if(run.length<2) return;
    const ord=order(run), me=run[Math.floor(rng()*run.length)], others=ord.filter(r=>r!==me);
    const k=choose([['bolt',18],['hole',16],['banana',16],['warp',16],['ice',12],['rocket',10],['magnet',12]]);
    if(k==='bolt'){                 // ⚡ 연쇄 번개 — 자기 말고 상위 4명
      const tg=others.slice(0,4).filter(r=>rng()<0.8&&knock(r));
      fx('bolt',{from:me,tg}); S.shake=0.4;
      snd('bolt'); say('⚡ '+me.nm+'의 연쇄 번개! '+(tg.length?nlist(tg)+' 감전되어 귀환':'전부 빗나감'),'bad');
    }else if(k==='hole'){           // 🕳 블랙홀 — 선두 바로 앞에 4초. 빨려 들면 앞뒤 아무 데나 튕겨 나온다
      const s=((ord[0].p+0.04)%1); S.holes.push({s,t:4,by:me.nm});
      snd('hole'); say('🕳 '+me.nm+'의 블랙홀! 선두 앞을 삼킨다 — 빠지면 어디로 튈지 모름','big');
    }else if(k==='banana'){         // 🍌 바나나 지옥 — 트랙 곳곳에 8개
      for(let i=0;i<8;i++) S.bananas.push({s:rng(),t:8});
      snd('banana'); say('🍌 '+me.nm+'의 바나나 지옥! 트랙에 바나나 8개 투척','');
    }else if(k==='warp'){           // 🌀 순간이동 — 내 앞에 있는 아무나와 자리를 바꾼다
      const ahead=ord.filter(r=>r.p>me.p&&r!==me);
      if(!ahead.length){ me.slow=0; me.form=FORMS[5]; snd('warp'); say('🌀 '+me.nm+'의 순간이동… 앞에 아무도 없어서 🚀 로켓으로!','good'); return; }
      const t=ahead[Math.floor(rng()*ahead.length)], pa=me.p; place(me,t.p); place(t,pa);
      fx('warp',{a:me,b:t}); snd('warp'); say('🌀 '+me.nm+'의 순간이동! '+t.nm+'와 자리를 바꿨다','big');
    }else if(k==='ice'){            // 🧊 빙결 — 시전자 빼고 전원 1.6초 얼음
      for(const r of others) if(canHit(r)){ r.stun=1.6; r.ice=1.6; }
      fx('ice',{}); snd('ice'); say('🧊 '+me.nm+'의 절대영도! 나 빼고 전부 얼어붙었다','big');
    }else if(k==='rocket'){         // 🚀 전원 로켓 — 빠르지만 터진다
      for(const r of run) r.form=FORMS[5];
      snd('rocket'); say('🚀 '+me.nm+'의 로켓 배달! 전원 로켓 탑승 — 폭발 주의','');
    }else if(k==='magnet'){         // 🧲 자석 — 내 뒤 0.25바퀴 안 사람을 끌어오고, 앞 사람은 밀어낸다
      let pulled=0; for(const r of others){ const d=me.p-r.p; if(d>0&&d<0.25){ place(r,me.p-0.01); pulled++; } else if(d<0&&d>-0.15&&canHit(r)){ place(r,r.p-0.06); } }
      fx('magnet',{from:me}); snd('magnet'); say('🧲 '+me.nm+'의 자석! 뒤에 있던 '+pulled+'명을 끌어오고 앞사람은 밀어냈다','');
    }
  }

  // ── 궁극기: 컷씬이 끝난 뒤 효과가 터진다(레이스 중반 이후 · 한 판 최대 3번) ──
  const ULTS={
    meteor:{ic:'☄️',nm:'메테오 스트라이크',col:'#ff6a2b',line:'선두 무리에 운석이 떨어진다'},
    flip:  {ic:'🙃',nm:'세계 뒤집기',      col:'#c77dff',line:'1등이 꼴찌가 되고 꼴찌가 1등이 된다'},
    dragon:{ic:'🐉',nm:'용의 숨결',        col:'#ff3d5a',line:'트랙 절반이 불바다가 된다'},
    crown: {ic:'👑',nm:'역전의 왕관',      col:'#ffd23f',line:'하위권의 반란 — 무적의 독수리로 변신'},
    zero:  {ic:'⏳',nm:'시간 정지',        col:'#3ee8ff',line:'시전자만 움직이는 5초'},
  };
  function ultimate(){
    const run=running().filter(r=>r.down<=0); if(run.length<3) return false;
    const ord=order(run);
    const k=choose([['meteor',24],['flip',14],['dragon',22],['crown',22],['zero',18]]);
    const pool=k==='crown'||k==='zero'?ord.slice(Math.floor(ord.length/2)):run;   // 왕관·시간 정지는 하위권만
    const me=pool[Math.floor(rng()*pool.length)];
    S.cut={k,by:me,t:CUT_T,dur:CUT_T,...ULTS[k]}; S.cutN++; S.ults++;
    snd('ult'); say(ULTS[k].ic+' '+me.nm+'의 궁극기 — '+ULTS[k].nm+'!','win');
    return true;
  }
  function ultFire(c){
    const me=c.by, run=running(), ord=order(run.filter(r=>r!==me));
    S.shake=1;
    if(c.k==='meteor'){
      const lead=ord[0]; if(!lead) return;
      const tg=ord.filter(r=>lead.p-r.p<0.12).slice(0,6).filter(r=>knock(r,1));   // 선두 무리 최대 6명
      fx('meteor',{s:lead.p%1}); snd('meteor'); say('☄️ 쾅! '+(tg.length?nlist(tg)+' 한 구간 더 뒤로 날아갔다':'운석이 빗나갔다'),'bad');
    }else if(c.k==='flip'){
      const all=order(run); const ps=all.map(r=>r.p);
      all.forEach((r,ix)=>{ place(r,ps[all.length-1-ix]); r.flash=0.6; });
      fx('flip',{}); snd('flip'); say('🙃 순위가 통째로 뒤집혔다! '+all[all.length-1].nm+' ↔ '+all[0].nm,'big');
    }else if(c.k==='dragon'){
      const s0=(me.p+0.02)%1, tg=[];
      for(const r of ord){ let d=(r.p%1)-s0; d-=Math.floor(d); if(d<0.5&&rng()<0.7&&knock(r)) tg.push(r); }
      fx('fire',{s0,s1:s0+0.5}); snd('dragon'); say('🐉 불바다! '+(tg.length?nlist(tg)+' 전부 체크포인트로':'아무도 없었다'),'bad');
    }else if(c.k==='crown'){
      me.god=6; me.form=EAGLE; me.down=0; me.stun=0; me.slow=0;
      snd('crown'); say('👑 '+me.nm+' 6초간 무적의 🦅 독수리!','good');
    }else if(c.k==='zero'){
      for(const r of run) if(r!==me&&canHit(r)){ r.stun=5; r.ice=0; r.zero=5; }
      me.form=FORMS[4]; fx('zero',{}); snd('zero'); say('⏳ '+me.nm+' 혼자만 달린다 — 5초','good');
    }
  }

  function decide(){
    const n=racers.length;
    const need=mode==='first'?count:n-count;   // 몇 명이 들어와야 당첨이 정해지나
    if(S.finished.length<need&&S.t<MAX_T) return;
    const rest=order(running());
    const full=S.finished.concat(rest);
    full.forEach((r,ix)=>{ r.place=ix+1; });
    S.winners=mode==='first'?full.slice(0,count):full.slice(n-count).reverse();
    S.order=full; S.over=true;
    snd('win'); say('🏆 당첨: '+S.winners.map(r=>r.nm).join(', '),'win');
  }

  S.step=function(){
    if(S.over) return;
    const dt=DT;
    if(S.cut){ S.cut.t-=dt; if(S.cut.t<=0){ const c=S.cut; S.cut=null; ultFire(c); } return; }   // 컷씬 동안 레이스 정지
    S.t+=dt; if(S.shake>0) S.shake-=dt;
    for(const r of racers){
      if(r.flash>0) r.flash-=dt;
      if(r.ice>0) r.ice-=dt;
      if(r.rank) continue;
      if(r.down>0){ r.down-=dt; if(r.down<=0){ r.form=pick(); } continue; }
      if(r.god>0){ r.god-=dt; if(r.god<=0){ r.form=pick(); } }
      if(r.stun>0){ r.stun-=dt; if(r.zero>0) r.zero-=dt; continue; }
      const f=r.form;
      if(f.wobble){ r.wobT-=dt; if(r.wobT<=0){ r.wob=0.55+rng()*0.9; r.wobT=0.5; } } else r.wob=1;
      if(f.boom&&rng()<f.boom*dt&&canHit(r)){ knock(r); snd('boom'); say('💥 '+r.nm+'의 로켓 폭발!','bad'); continue; }
      let v=f.v*r.wob*(r.slow>0?0.45:1);
      if(r.slow>0) r.slow-=dt;
      r.p+=v*dt/LAP_T;
      const c=Math.floor(r.p*4+1e-9);
      if(c>r.cp){ r.cp=c; if(r.p<laps&&!(r.god>0)) r.form=pick(); }
      if(r.p>=laps){ r.p=laps; r.rank=S.finished.length+1; r.finT=S.t; S.finished.push(r);
        snd(r.rank===1?'first':'finish'); if(r.rank===1) say('🏁 '+r.nm+' 1등으로 골인!','good'); }
    }
    for(const c of S.cannons){
      if(c.fx>0) c.fx-=dt;
      c.t-=dt;
      if(c.st==='idle'&&c.t<=0){ c.st='warn'; c.t=WARN_T; snd('warn'); }
      else if(c.st==='warn'&&c.t<=0){
        c.st='idle'; c.t=1.6+rng()*2.2; c.fx=0.35;
        let hit=[];
        for(const r of racers){
          if(r.rank||r.down>0) continue;
          let d=(r.p%1)-c.s; d-=Math.floor(d); if(d>CANNON_W) continue;
          if(r.form.armor){ r.flash=0.3; continue; }
          if(rng()<CANNON_HIT&&knock(r)) hit.push(r.nm);
        }
        if(hit.length){ snd('cannon'); say('💣 포탑 명중! '+(hit.length>3?hit.slice(0,3).join(', ')+' 외 '+(hit.length-3)+'명':hit.join(', ')),'bad'); }
      }
    }
    // 블랙홀·바나나
    for(const h of S.holes){ h.t-=dt;
      for(const r of racers){ if(!canHit(r)) continue; let d=(r.p%1)-h.s; d-=Math.floor(d); if(d<0.012||d>0.988){ snd('spit'); place(r,r.p+(rng()-0.55)*0.6); r.stun=0.5; r.flash=0.5; fx('spit',{r}); say('🕳 '+r.nm+' 블랙홀에 빨려 들어갔다가 튕겨 나옴!',''); } } }
    S.holes=S.holes.filter(h=>h.t>0);
    for(const b of S.bananas){ b.t-=dt; if(b.used) continue;
      for(const r of racers){ if(!canHit(r)||r.stun>0) continue; let d=(r.p%1)-b.s; d-=Math.floor(d); if(d<0.006){ r.stun=0.9; r.spin=0.9; b.used=true; snd('slip'); break; } } }
    S.bananas=S.bananas.filter(b=>b.t>0&&!b.used);
    for(const r of racers) if(r.spin>0) r.spin-=dt;
    // 스킬·궁극기
    if(S.t>=S.nextEv){
      const lead=order(running())[0], prog=lead?lead.p/laps:0;
      if(S.ults<3&&prog>0.3&&S.t>=S.nextUlt&&rng()<0.45&&ultimate()) S.nextUlt=S.t+11;
      else skill();
      S.nextEv=S.t+4+rng()*3;
    }
    decide();
  };
  S.run=function(maxSteps){ let k=0; while(!S.over&&k<(maxSteps||1e7)){ S.step(); k++; } return S; };
  S.standing=function(){ return S.over&&S.order?S.order.slice():S.finished.concat(order(running())); };
  return S;
}

const API={FORMS,LAP_T,DT,CANNON_W,MAX_T,CUT_T,create,parseNames,mulberry32};
if(typeof module!=='undefined'&&module.exports) module.exports=API; else root.BPSim=API;
})(typeof window!=='undefined'?window:this);

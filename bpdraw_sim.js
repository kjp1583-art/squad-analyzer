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
const MAX_T=360;           // 안전판 — 이 시간이 지나면 진행도 순으로 끝낸다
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
  const S={seed,laps,mode,count,t:0,over:false,racers,cannons,finished:[],winners:[],log:[],nextEv:5+rng()*3,rng,pick,banner:null};

  function say(text,kind){ S.log.push({t:S.t,text,kind:kind||''}); if(S.log.length>60) S.log.shift(); S.banner={text,kind:kind||'',t:S.t}; }
  function running(){ return racers.filter(r=>!r.rank); }
  function knock(r,why){
    if(r.rank||r.down>0) return false;
    r.down=DOWN_T; r.hits++; r.flash=0.6;
    r.p=Math.min(r.p,r.cp/4);           // 마지막 체크포인트로
    return true;
  }
  function order(list){ return list.slice().sort((a,b)=>b.p-a.p||a.i-b.i); }

  function event(){
    const run=running(); if(run.length<2) return;
    const ord=order(run);
    const opts=[['snipe',26],['wind',20],['boost',20],['shuffle',16],['swap',run.length>=3?10:0]];
    let x=rng()*opts.reduce((a,o)=>a+o[1],0), k='snipe';
    for(const o of opts){ x-=o[1]; if(x<0){ k=o[0]; break; } }
    if(k==='snipe'){
      const top=ord.find(r=>r.down<=0); if(!top) return;
      knock(top); say('⚡ 선두 저격! '+top.nm+' 체크포인트로 강제 귀환','bad');
    }else if(k==='wind'){
      const tops=ord.slice(0,3); for(const r of tops) r.slow=3;
      say('🌪 역풍! 상위 '+tops.length+'명 3초간 느려짐','bad');
    }else if(k==='boost'){
      const lows=ord.slice(-3); for(const r of lows){ r.form=FORMS[5]; }
      say('🍀 꼴찌 부스터! 하위 '+lows.length+'명 🚀 로켓 탑승','good');
    }else if(k==='shuffle'){
      for(const r of run) r.form=pick();
      say('🔀 탈것 대혼란! 전원 탈것을 다시 뽑는다','');
    }else if(k==='swap'){
      const a=ord[0], b=ord[ord.length-1];
      const pa=a.p, ca=a.cp; a.p=b.p; a.cp=b.cp; b.p=pa; b.cp=ca;
      say('🔁 운명의 자리 바꾸기! '+a.nm+' ↔ '+b.nm,'big');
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
    say('🏆 당첨: '+S.winners.map(r=>r.nm).join(', '),'win');
  }

  S.step=function(){
    if(S.over) return;
    const dt=DT; S.t+=dt;
    for(const r of racers){
      if(r.flash>0) r.flash-=dt;
      if(r.rank) continue;
      if(r.down>0){ r.down-=dt; if(r.down<=0){ r.form=pick(); } continue; }
      const f=r.form;
      if(f.wobble){ r.wobT-=dt; if(r.wobT<=0){ r.wob=0.55+rng()*0.9; r.wobT=0.5; } } else r.wob=1;
      if(f.boom&&rng()<f.boom*dt){ knock(r); say('💥 '+r.nm+'의 로켓 폭발!','bad'); continue; }
      let v=f.v*r.wob*(r.slow>0?0.45:1);
      if(r.slow>0) r.slow-=dt;
      r.p+=v*dt/LAP_T;
      const c=Math.floor(r.p*4+1e-9);
      if(c>r.cp){ r.cp=c; if(r.p<laps) r.form=pick(); }
      if(r.p>=laps){ r.p=laps; r.rank=S.finished.length+1; r.finT=S.t; S.finished.push(r);
        if(r.rank===1) say('🏁 '+r.nm+' 1등으로 골인!','good'); }
    }
    for(const c of S.cannons){
      if(c.fx>0) c.fx-=dt;
      c.t-=dt;
      if(c.st==='idle'&&c.t<=0){ c.st='warn'; c.t=WARN_T; }
      else if(c.st==='warn'&&c.t<=0){
        c.st='idle'; c.t=1.6+rng()*2.2; c.fx=0.35;
        let hit=[];
        for(const r of racers){
          if(r.rank||r.down>0) continue;
          let d=(r.p%1)-c.s; d-=Math.floor(d); if(d>CANNON_W) continue;
          if(r.form.armor){ r.flash=0.3; continue; }
          if(rng()<CANNON_HIT&&knock(r)) hit.push(r.nm);
        }
        if(hit.length) say('💣 포탑 명중! '+(hit.length>3?hit.slice(0,3).join(', ')+' 외 '+(hit.length-3)+'명':hit.join(', ')),'bad');
      }
    }
    if(S.t>=S.nextEv){ event(); S.nextEv=S.t+5.5+rng()*3.5; }
    decide();
  };
  S.run=function(maxSteps){ let k=0; while(!S.over&&k<(maxSteps||1e7)){ S.step(); k++; } return S; };
  S.standing=function(){ return S.over&&S.order?S.order.slice():S.finished.concat(order(running())); };
  return S;
}

const API={FORMS,LAP_T,DT,CANNON_W,MAX_T,create,parseNames,mulberry32};
if(typeof module!=='undefined'&&module.exports) module.exports=API; else root.BPSim=API;
})(typeof window!=='undefined'?window:this);

// 🏁 혈압 레이스 추첨 — 레이스 계산 시험. 사용: node tests/web_bpdraw_test.js
const B=require('../bpdraw_sim.js');
let bad=0; const ok=(n,c)=>{ console.log((c?'  ok   ':'  FAIL ')+n); if(!c) bad++; };
const mk=n=>Array.from({length:n},(_,i)=>'p'+i);
// 이름 다듬기
ok('쉼표·줄바꿈으로 나눈다', JSON.stringify(B.parseNames('a, b\nc,,  d '))==='["a","b","c","d"]');
ok('같은 이름은 번호를 붙여 둘 다 남긴다', JSON.stringify(B.parseNames('흐접새우,흐접새우'))==='["흐접새우","흐접새우 (2)"]');
ok('100명까지', B.parseNames(mk(150).join(',')).length===100);
// 같은 시드 = 같은 결과
const a=B.create({names:mk(20),laps:2,seed:4242}).run(), b=B.create({names:mk(20),laps:2,seed:4242}).run();
ok('같은 판 번호면 같은 당첨', a.winners[0].nm===b.winners[0].nm && a.t===b.t);
// 모든 크기·모드에서 끝나고 당첨 수가 맞다
let allEnd=true, cntOk=true, maxT=0;
for(const n of [2,3,7,30,100]) for(const mode of ['first','last']) for(const count of [1,2,5]) for(let s=1;s<=15;s++){
  const r=B.create({names:mk(n),laps:2,mode,count,seed:s*131}).run();
  if(!r.over) allEnd=false; maxT=Math.max(maxT,r.t);
  const want=Math.min(count,n-1); if(r.winners.length!==want||new Set(r.winners).size!==want) cntOk=false;
  if(mode==='first'&&r.winners[0]!==r.order[0]) cntOk=false;
  if(mode==='last'&&r.winners[0]!==r.order[n-1]) cntOk=false;
}
ok('모든 판이 끝난다(최대 '+maxT.toFixed(0)+'초)', allEnd && maxT<B.MAX_T);
ok('당첨 인원·1등/꼴찌 방향이 맞다', cntOk);
// 공정성 — 자리(입력 순서)에 따라 유리하지 않다
for(const mode of ['first','last']){
  const w=new Array(5).fill(0), N=4000;
  for(let s=1;s<=N;s++){ w[B.create({names:mk(5),laps:1,mode,seed:s*7919+3}).run().winners[0].i]++; }
  const mx=Math.max(...w)/N, mn=Math.min(...w)/N;
  ok(mode+' 당첨 확률이 고르다 ('+w.map(x=>(x/N*100).toFixed(1)+'%').join(' ')+')', mx<0.235 && mn>0.165);
}
// 사건이 실제로 일어난다(혈압 요소)
const r=B.create({names:mk(30),laps:3,mode:'last',seed:99}).run();
const kinds=r.log.map(l=>l.text).join('\n');
ok('포탑·사건 로그가 쌓인다', /포탑|저격|역풍|부스터|대혼란|자리 바꾸기/.test(kinds));
// 스킬·궁극기가 전부 나온다 · 궁극기는 한 판 3번까지 · 컷씬 동안 레이스 시간이 멈춘다
{
  const sk=new Set(), ul=new Set(); let maxU=0, frozen=true, godHit=false;
  for(let s=1;s<=300;s++){
    const r=B.create({names:mk(16),laps:2,mode:s%2?'first':'last',seed:s*31+7});
    let lastCut=0;
    while(!r.over){
      if(r.cut){ const t0=r.t, ps=r.racers.map(x=>x.p); r.step(); if(r.t!==t0||r.racers.some((x,i)=>x.p!==ps[i])&&r.cut) frozen=false; continue; }
      const gods=r.racers.filter(x=>x.god>0&&!x.rank).map(x=>[x,x.hits]);
      r.step();
      for(const [x,h] of gods) if(x.god>0&&x.hits>h) godHit=true;
      if(r.cutN!==lastCut){ lastCut=r.cutN; if(r.cut) ul.add(r.cut.k); }
    }
    maxU=Math.max(maxU,r.ults);
    for(const l of r.log){ const m=/(연쇄 번개|블랙홀!|바나나 지옥|순간이동|절대영도|로켓 배달|자석)/.exec(l.text); if(m) sk.add(m[1]); }
  }
  ok('일반 스킬 7종이 다 나온다 ('+[...sk].join('·')+')', sk.size===7);
  ok('궁극기 5종이 다 나온다 ('+[...ul].join('·')+')', ul.size===5);
  ok('궁극기는 한 판 최대 3번', maxU<=3);
  ok('컷씬 동안 레이스는 멈춘다', frozen);
  ok('무적 독수리는 맞지 않는다', !godHit);
}
console.log(bad?'FAILED':'ALL PASS'); process.exit(bad?1:0);

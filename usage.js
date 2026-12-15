/* 📈 미니게임 이용률 기록 (2026-12-15 사장님 「미니게임 전체 이용률 로그수집 · 나만 보는 걸로」)
   게임 화면이 열리면 봇 /use/hit 에 '이 게임을 열었다'는 한 줄만 보낸다. 같은 기기·같은 게임은 30분에 1번.
   로그인(sgg_dc)돼 있으면 토큰을 같이 보내 봇이 디스코드 id·이름으로 센다. 안 돼 있으면 익명 1회.
   통계는 사장님만 usage_dash.html 에서 본다(봇이 사장님 계정인지 확인). 실패해도 게임에는 아무 영향 없다.
   사용: <script src="usage.js" data-g="sv" async></script>  · 고닷 게임은 keyart.js 에서 sqUseHit('td', '../') */
(function(){
  var API='https://hth3thmujs.apps.bot-hosting.cloud', GAP=30*60*1000, KEYS={td:1,ac:1,sv:1,nv:1,bj:1,vb:1,lg:1,bp:1};
  function hit(g){
    try{
      if(!KEYS[g]) return;
      var k='sgg_use_'+g, now=Date.now(), last=0;
      try{ last=+localStorage.getItem(k)||0; }catch(e){}
      if(now-last<GAP&&now>=last) return;
      var tok=null;
      try{ var o=JSON.parse(localStorage.getItem('sgg_dc')||'null'); if(o&&o.token&&o.exp>now) tok=o.token; }catch(e){}
      fetch(API+'/use/hit',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({g:g,token:tok}),keepalive:true,cache:'no-store'})
        .then(function(r){ if(r.ok){ try{ localStorage.setItem(k,String(now)); }catch(e){} } }).catch(function(){});
    }catch(e){}
  }
  window.sqUseHit=hit;
  try{ var s=document.currentScript, g=s&&s.getAttribute('data-g'); if(g) hit(g); }catch(e){}
})();

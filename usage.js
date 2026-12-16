/* 📈 미니게임 이용률 기록 (2026-12-15 사장님 「미니게임 전체 이용률 로그수집 · 나만 보는 걸로」)
   게임 화면이 열리면 봇 /use/hit 에 '이 게임을 열었다'는 한 줄만 보낸다. 같은 기기·같은 게임은 30분에 1번.
   로그인(sgg_dc)돼 있으면 토큰을 같이 보내 봇이 디스코드 id·이름으로 센다. 안 돼 있으면 익명 1회.
   통계는 사장님만 usage_dash.html 에서 본다(봇이 사장님 계정인지 확인). 실패해도 게임에는 아무 영향 없다.
   사용: <script src="usage.js" data-g="sv" async></script>  · 고닷 게임은 keyart.js 에서 ../usage.js 를 넣는다

   📊 [2026-12-16] 같은 순간 봇 방문 로그(/visit)에도 tab='game:<게임키>' 한 줄을 보낸다 — 웹 방문자 로그(/visit/stats)의
   미니게임별 이용률(top_games·games)이 이 기록으로 쌓인다. 게임 포털(index.html)의 카드도 누를 때 sqUseHit 을 부르므로,
   카드 누르기 → 게임 화면 열기가 겹쳐도 30분 잠금(sgg_use_<게임>) 때문에 한 번만 센다. */
(function(){
  var API='https://hth3thmujs.apps.bot-hosting.cloud', GAP=30*60*1000, KEYS={td:1,ac:1,sv:1,nv:1,bj:1,vb:1,lg:1,bp:1};
  function _sid(){   /* index.html 의 sqVisit 과 같은 키(sq_sid) — 같은 탭에서 이어 보면 같은 사람으로 센다 */
    try{ var v=sessionStorage.getItem('sq_sid'); if(!v){ v=Date.now().toString(36)+Math.random().toString(36).slice(2,10); sessionStorage.setItem('sq_sid',v); } return v; }
    catch(e){ return 'm'+Date.now().toString(36)+Math.random().toString(36).slice(2,8); }
  }
  function _dev(){ try{ return (/Mobi|Android|iPhone|iPad|iPod/i.test(navigator.userAgent||'')||(window.innerWidth||9999)<=820)?'mobile':'pc'; }catch(e){ return 'pc'; } }
  function _who(){ try{ var o=JSON.parse(localStorage.getItem('sgg_dc')||'null'); return (o&&o.exp>Date.now()&&o.name)?String(o.name).slice(0,32):''; }catch(e){ return ''; } }
  function _tok(){ try{ var o=JSON.parse(localStorage.getItem('sgg_dc')||'null'); return (o&&o.exp>Date.now()&&o.token)?String(o.token):''; }catch(e){ return ''; } }
  function hit(g){
    try{
      if(!KEYS[g]) return;
      var k='sgg_use_'+g, now=Date.now(), last=0;
      try{ last=+localStorage.getItem(k)||0; }catch(e){}
      if(now-last<GAP&&now>=last) return;
      try{ localStorage.setItem(k,String(now)); }catch(e){}   /* 먼저 찍고, 보내기 실패하면 지운다 — 카드 누르기와 게임 화면이 겹쳐도 한 번만 */
      var tok=_tok()||null;
      var fail=function(){ try{ if(localStorage.getItem(k)===String(now)) localStorage.removeItem(k); }catch(e){} };
      fetch(API+'/use/hit',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({g:g,token:tok}),keepalive:true,cache:'no-store'})
        .then(function(r){ if(!r.ok) fail(); }).catch(fail);
      /* 🏷 /visit 에도 토큰을 같이 보낸다 — 봇이 스쿼드 클랜 서버 닉네임(display_name)으로 who 를 바꿔 적는다 */
      fetch(API+'/visit',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({tab:'game:'+g,who:_who(),dev:_dev(),sid:_sid(),token:tok||''}),keepalive:true,cache:'no-store'}).catch(function(){});
    }catch(e){}
  }
  window.sqUseHit=hit;
  try{ var s=document.currentScript, g=s&&s.getAttribute('data-g'); if(g) hit(g); }catch(e){}
})();

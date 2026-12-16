/* 🎴 아리카페 키아트 첫 화면 (2026-12-05 사장님 「이 게임 뭐지? 싶은 강렬한 키아트 페이지」 · 그림은 사장님이 준 완성본 — 제목 글자 포함)
   - 고닷 웹 빌드(index.html)는 다시 내보내면 덮어써진다 → index.html 끝에 <script src="keyart.js?v=…"></script> 한 줄만 다시 넣으면 된다.
   - 🔗 링크 미리보기(og:/twitter: 메타 · 그림 img/aricafe/og_thumb.jpg)도 index.html <title> 바로 아래에 있다 → 재export 하면 같이 다시 넣을 것(aricafe.html 머리의 메타를 복사).
   - 고닷 엔진(40MB)을 뒤에서 받는 동안 키아트를 띄우고, 다 받으면 「영업 시작」 버튼이 켜진다.
     누르면 덮개가 걷히고 캔버스에 포커스(이 클릭이 브라우저 소리 잠금도 풀어 준다).
   - 그림의 제목 글자가 잘리면 안 되므로 그림은 늘 통째로(contain) 보이고, 남는 자리는 같은 그림을 흐리게 깔아 메운다.
   - 시안: ?ka=A|B|C (기본값 KA_DEFAULT) · ?ka=off 면 덮개 없이 바로 게임 */
(function () {
  if (/[?&]ka=off/i.test(location.search)) return;
  var KA_DEFAULT = 'A';
  var V = ((location.search.match(/[?&]ka=([ABC])/i) || [])[1] || KA_DEFAULT).toUpperCase();
  var IMG = 'keyart/ka.webp?v=20261205b';

  var css = [
    '#ka{position:fixed;inset:0;z-index:50;background:#140b08;color:#fff;overflow:hidden;font-family:"Black Han Sans",system-ui,sans-serif;transition:opacity .45s,transform .45s;-webkit-user-select:none;user-select:none}',
    '#ka.out{opacity:0;transform:scale(1.05);pointer-events:none}',
    '#ka .blur{position:absolute;inset:-40px;background:url(' + IMG + ') center/cover;filter:blur(28px) brightness(.45) saturate(1.3)}',
    '#ka .back{position:absolute;left:12px;top:12px;z-index:5;font:700 13px/1 system-ui,sans-serif;color:#fff;text-decoration:none;background:rgba(20,11,8,.72);padding:10px 12px;border-radius:20px}',
    '#ka .art{display:block;width:100%;height:auto;aspect-ratio:1080/607}',
    '#ka .tags{display:flex;gap:8px;flex-wrap:wrap;justify-content:center}',
    '#ka .tag{font:800 14px/1 system-ui,sans-serif;white-space:nowrap}',
    '#ka .go{font:inherit;font-size:clamp(22px,2.6vw,30px);min-width:min(300px,78vw);min-height:62px;border:0;border-radius:14px;cursor:pointer;position:relative;overflow:hidden;color:#3a1400;background:linear-gradient(180deg,#ffe27a,#ff9d2e);box-shadow:0 6px 0 #a8460c,0 0 36px rgba(255,150,40,.55)}',
    '#ka .go[disabled]{cursor:progress;filter:saturate(.3) brightness(.85)}',
    '#ka .go .bar{position:absolute;left:0;top:0;bottom:0;width:0;background:rgba(255,255,255,.4);transition:width .3s}',
    '#ka .go span{position:relative}',
    '#ka .go2{display:block;margin:10px auto 0;font:700 15px/1 system-ui,sans-serif;color:#fff;background:rgba(20,11,8,.6);border:1px solid rgba(255,255,255,.35);border-radius:20px;padding:9px 18px;cursor:pointer}',
    '#ka .go:not([disabled]){animation:kaPulse 1.1s ease-in-out infinite}',
    '@keyframes kaPulse{50%{transform:scale(1.05)}}',
    '#ka .go:focus-visible{outline:3px solid #fff;outline-offset:3px}',

    /* A — 풀스크린: 그림을 화면 가득(통째로) · 버튼은 그림 아래쪽에 겹쳐 띄움 */
    '#ka.vA .stage{position:absolute;inset:0;display:flex;align-items:center;justify-content:center}',
    '#ka.vA .frame{position:relative;width:min(100vw,calc(100vh*1080/607));box-shadow:0 0 80px rgba(0,0,0,.7);animation:kaIn .7s cubic-bezier(.2,1.4,.4,1) both}',
    '@keyframes kaIn{from{transform:scale(1.15);opacity:0}to{transform:none;opacity:1}}',
    '#ka.vA .foot{position:absolute;left:0;right:0;bottom:clamp(10px,3.5%,28px);display:flex;flex-direction:column;align-items:center;gap:10px}',
    '#ka.vA .tag{background:rgba(20,11,8,.78);color:#ffe27a;padding:8px 12px;border-radius:20px;border:1px solid rgba(255,226,122,.5)}',
    '@media (orientation:portrait){#ka.vA .frame{position:static;width:100vw}#ka.vA .stage{flex-direction:column;gap:22px}#ka.vA .foot{position:static}}',

    /* B — 카드: 흐접새우 서바이벌 첫 화면과 같은 꼴(그림 카드 + 아래 버튼판) */
    '#ka.vB .stage{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;padding:16px}',
    '#ka.vB .card{width:min(860px,100%,calc((100vh - 200px)*1080/607));background:#fff8ec;border-radius:18px;overflow:hidden;box-shadow:0 20px 60px rgba(0,0,0,.6);animation:kaIn .6s ease-out both}',
    '#ka.vB .foot{display:flex;flex-direction:column;align-items:center;gap:12px;padding:16px 16px 20px}',
    '#ka.vB .tag{background:#5a2a14;color:#fff8ec;padding:8px 12px;border-radius:8px}',
    '#ka.vB .go{box-shadow:0 6px 0 #a8460c}',

    /* C — 영수증: 그림은 크게, 오른쪽(세로 화면은 아래)에 영수증 종이가 출력되며 버튼이 찍혀 나옴 */
    '#ka.vC .stage{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;gap:clamp(14px,2vw,28px);padding:16px}',
    '#ka.vC .frame{flex:0 1 auto;width:min(calc(100vw - 330px),calc((100vh - 32px)*1080/607));border-radius:12px;overflow:hidden;box-shadow:0 0 60px rgba(255,140,40,.35);animation:kaShake .5s linear .25s both}',
    '@keyframes kaShake{0%{transform:scale(1.2);opacity:0}30%{transform:scale(1) translate(-8px,4px);opacity:1}50%{transform:translate(6px,-4px)}70%{transform:translate(-4px,2px)}100%{transform:none}}',
    '#ka.vC .rc{flex:0 0 280px;background:#fffdf6;color:#2a1a10;font-family:ui-monospace,Menlo,Consolas,monospace;padding:18px 18px 26px;clip-path:polygon(0 0,100% 0,100% 96%,95% 100%,90% 96%,85% 100%,80% 96%,75% 100%,70% 96%,65% 100%,60% 96%,55% 100%,50% 96%,45% 100%,40% 96%,35% 100%,30% 96%,25% 100%,20% 96%,15% 100%,10% 96%,5% 100%,0 96%);transform-origin:top;animation:kaPrint 1s steps(10) .7s both}',
    '@keyframes kaPrint{from{clip-path:inset(0 0 100% 0)}}',
    '#ka.vC .rc h3{margin:0 0 8px;font:800 15px/1.3 ui-monospace,monospace;text-align:center;border-bottom:2px dashed #2a1a10;padding-bottom:8px}',
    '#ka.vC .rc .ln{display:flex;justify-content:space-between;font-size:14px;line-height:1.9}',
    '#ka.vC .rc .ln b{font-weight:800}',
    '#ka.vC .rc .tot{border-top:2px dashed #2a1a10;margin:8px 0 14px;padding-top:8px;font-weight:800}',
    '#ka.vC .go{width:100%;min-width:0;font-family:"Black Han Sans",system-ui,sans-serif}',
    '@media (orientation:portrait),(max-width:760px){#ka.vC .stage{flex-direction:column}#ka.vC .frame{width:100%}#ka.vC .rc{flex:0 0 auto;width:min(320px,90vw)}}',
    '@media (prefers-reduced-motion:reduce){#ka *,#ka{animation:none!important}}'
  ].join('\n');

  var f = document.createElement('link');
  f.rel = 'stylesheet'; f.href = 'https://fonts.googleapis.com/css2?family=Black+Han+Sans&display=swap';
  document.head.appendChild(f);
  var st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);

  var tags = ['☕ 2주 영업', '🔥 불 조절', '🧾 진상 손님', '👑 보스 심사'];
  var tagHtml = '<div class="tags">' + tags.map(function (t) { return '<span class="tag">' + t + '</span>'; }).join('') + '</div>';
  var btnHtml = '<button type="button" class="go" disabled><i class="bar"></i><span>로딩 0%</span></button>';
  var art = '<img class="art" src="' + IMG + '" alt="두근두근! 아리의 카페 챌린지" decoding="async" fetchpriority="high">';
  var body;
  if (V === 'B') {
    body = '<div class="stage"><div class="card">' + art + '<div class="foot">' + tagHtml + btnHtml + '</div></div></div>';
  } else if (V === 'C') {
    var rows = [['영업 기간', '2주'], ['불 조절', '약·중·강'], ['진상 손님', '영수증 폭탄'], ['최종 심사', '마왕 신림']];
    body = '<div class="stage"><div class="frame">' + art + '</div><div class="rc"><h3>☕ ARI CAFE<br>주문서 #0001</h3>' +
      rows.map(function (r) { return '<div class="ln"><span>' + r[0] + '</span><b>' + r[1] + '</b></div>'; }).join('') +
      '<div class="ln tot"><span>합계</span><span>클리어?</span></div>' + btnHtml + '</div></div>';
  } else {
    body = '<div class="stage"><div class="frame">' + art + '<div class="foot">' + tagHtml + btnHtml + '</div></div></div>';
  }

  var el = document.createElement('div');
  el.id = 'ka'; el.className = 'v' + V;
  el.setAttribute('role', 'dialog'); el.setAttribute('aria-label', '두근두근! 아리의 카페 챌린지');
  el.innerHTML = '<div class="blur"></div><a class="back" href="../">← SQUAD.GG</a>' + body;
  document.body.appendChild(el);

  var btn = el.querySelector('.go'), lab = btn.querySelector('span'), bar = btn.querySelector('.bar');
  // 고닷 타이틀이 뜨면 window.aricafe_title {save, info} 를 알려 준다 → 여기 버튼이 곧장 이어하기/새 게임으로 들어간다
  var ready = function (ti) {
    btn.disabled = false; bar.style.width = '0';
    lab.textContent = ti && ti.save ? '▶ 이어하기 · ' + ti.info : '▶ 영업 시작';
    if (ti && ti.save) {
      var nw = document.createElement('button');
      nw.type = 'button'; nw.className = 'go2'; nw.textContent = '처음부터';
      nw.addEventListener('click', function () { start('new'); });
      btn.insertAdjacentElement('afterend', nw);
    }
  };
  var waited = 0;
  var t = setInterval(function () {
    if (!document.getElementById('status')) {   // 고닷이 다 뜨면 #status 를 지운다
      if (window.aricafe_title || waited > 4000) { clearInterval(t); ready(window.aricafe_title); }
      else { waited += 200; lab.textContent = '로딩 99%'; }
      return;
    }
    var p = document.getElementById('status-progress');
    if (p && p.max) {
      var pc = Math.min(99, Math.floor(100 * p.value / p.max));
      lab.textContent = '로딩 ' + pc + '%'; bar.style.width = pc + '%';
    }
  }, 200);
  var start = function (mode) {
    if (el.classList.contains('out')) return;
    if (window.aricafe_title && typeof window.aricafe_go === 'function') { try { window.aricafe_go(mode); } catch (e) {} }
    el.classList.add('out');
    var c = document.getElementById('canvas'); if (c) c.focus();
    setTimeout(function () { el.remove(); }, 500);
  };
  btn.addEventListener('click', function () { start('go'); });
})();
/* 📈 이용률 기록(2026-12-15 · 사장님 전용 통계 usage_dash.html) — 게임 화면을 열면 ../usage.js 가 봇에 한 줄 보낸다. 실패해도 게임과 무관 */
(function(){try{var s=document.createElement('script');s.src='../usage.js?v=20261216b';s.async=true;s.setAttribute('data-g','ac');document.head.appendChild(s);}catch(e){}})();

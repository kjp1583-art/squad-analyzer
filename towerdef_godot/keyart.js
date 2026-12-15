/* 🏰 스쿼드 타워디펜스 키아트 첫 화면 + 🏆 순위표 (2026-12-14 사장님 「흐접새우서바이벌처럼 키아트페이지 따로 · 랭킹시스템 추가」)
   - 고닷 웹 빌드(index.html)는 다시 내보내면 덮어써진다 → index.html 끝에 <script src="keyart.js?v=…"></script> 한 줄만 다시 넣으면 된다(아리의 카페와 같은 방식).
   - 엔진을 뒤에서 받는 동안 키아트를 띄우고, 다 받으면 「게임 시작」 버튼이 켜진다. 누르면 덮개가 걷히고 캔버스에 포커스(이 클릭이 소리 잠금도 푼다).
   - 그림: keyart/ka.webp (만드는 법은 tooling/towerdef_keyart.py)
   - 순위표: 봇 서버 /td/board(읽기) · /td/run(기록) · /td/me(내 기록). 서버에 아직 없으면 「준비 중」으로만 보인다.
     게임(main.gd _submit_rank)이 판이 끝날 때 window.td_submit(JSON 문자열)을 부른다 → 디스코드 로그인(메인 사이트와 같은 sgg_dc) 토큰을 붙여 보낸다.
     게임 첫 화면의 「순위표 보기」는 window.tdShowCover() 로 이 덮개를 다시 연다.
   - ?ka=off 면 덮개 없이 바로 게임 */
(function () {
  var API = 'https://hth3thmujs.apps.bot-hosting.cloud';
  var DISCORD_CLIENT_ID = '1520763174675022028';
  var DIFF = ['쉬움', '보통', '어려움', '지옥', '불지옥', '공허', '신'];
  var DCOL = ['#5fd16a', '#ffcf3f', '#e2334f', '#b05cff', '#ff6a1f', '#8f7dff', '#ffe08a'];
  var WAVES = 100;
  var IMG = 'keyart/ka.webp?v=20261214b';
  var esc = function (v) { return String(v == null ? '' : v).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); };
  var num = function (v, lo, hi) { v = Math.floor(+v); return isFinite(v) && v >= lo && v <= hi ? v : null; };

  function dcUser() { try { var o = JSON.parse(localStorage.getItem('sgg_dc') || 'null'); if (o && o.id && o.token && o.exp > Date.now()) return o; } catch (e) {} return null; }
  function dcLogin() {   // 디스코드 복귀 주소는 메인 페이지뿐 → 메인이 로그인 처리 후 '게임:towerdef' 를 보고 여기로 되돌려 준다
    var st = Math.random().toString(36).slice(2) + '.' + Math.floor(performance.now());
    var none = false; try { var a = JSON.parse(localStorage.getItem('sgg_dc_auto') || 'null'); none = !!(a && a.id); } catch (e) {}
    try { sessionStorage.setItem('sgg_oauth_state', st); sessionStorage.setItem('sgg_oauth_return', '게임:towerdef'); if (none) localStorage.setItem('sgg_dc_try', String(Date.now())); } catch (e) {}
    var main = location.origin + new URL('../', location.href).pathname;
    location.href = 'https://discord.com/api/oauth2/authorize?response_type=token&client_id=' + encodeURIComponent(DISCORD_CLIENT_ID) +
      '&redirect_uri=' + encodeURIComponent(main) + '&scope=identify&state=' + encodeURIComponent(st) + (none ? '&prompt=none' : '');
  }
  function api(path, body) {
    var o = body ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) } : {};
    return fetch(API + path, o).then(function (r) { return r.json().catch(function () { return { ok: false, code: 'http' }; }); })
      .catch(function () { return { ok: false, code: 'net' }; });
  }

  // ── 순위 기록(덮개를 꺼도 동작해야 하므로 ?ka=off 보다 먼저 건다) ──
  var PEND = 'td_rank_pend';
  function pendGet() { try { var a = JSON.parse(localStorage.getItem(PEND) || '[]'); return Array.isArray(a) ? a.slice(-5) : []; } catch (e) { return []; } }
  function pendSet(a) { try { localStorage.setItem(PEND, JSON.stringify(a.slice(-5))); } catch (e) {} }
  function toast(msg) {
    var t = document.createElement('div');
    t.textContent = msg;
    t.style.cssText = 'position:fixed;left:50%;top:14px;transform:translateX(-50%);z-index:60;background:rgba(20,14,6,.92);color:#ffe27a;border:1px solid rgba(255,226,122,.6);padding:10px 16px;border-radius:20px;font:700 15px/1.3 system-ui,sans-serif;pointer-events:none;transition:opacity .4s';
    document.body.appendChild(t);
    setTimeout(function () { t.style.opacity = '0'; }, 3200); setTimeout(function () { t.remove(); }, 3700);
  }
  function send(run) {
    var u = dcUser(); if (!u) return Promise.resolve(null);
    var b = { token: u.token, diff: run.diff, wave: run.wave, won: !!run.won, kills: run.kills, summons: run.summons, t: run.t, top: run.top, rid: run.rid };
    return api('/td/run', b).then(function (j) {
      if (j && j.ok) { pendSet(pendGet().filter(function (r) { return r.rid !== run.rid; })); return j; }
      if (j && (j.code === 'net' || j.code === 'http' || j.code === 'busy')) {   // 서버가 아직 없거나 잠깐 안 되면 이 기기에 두었다가 다음에 다시 올린다
        var a = pendGet().filter(function (r) { return r.rid !== run.rid; }); a.push(run); pendSet(a);
      }
      return j;
    });
  }
  window.td_submit = function (s) {
    var d; try { d = typeof s === 'string' ? JSON.parse(s) : s; } catch (e) { return; }
    var run = { diff: num(d.diff, 0, DIFF.length - 1), wave: num(d.wave, 1, WAVES), won: !!d.won, kills: num(d.kills, 0, 1e6), summons: num(d.summons, 0, 1e5), t: num(d.t, 0, 1e6), top: num(d.top, 0, 9),
      rid: Date.now().toString(36) + Math.random().toString(36).slice(2, 10) };
    if (run.diff == null || run.wave == null) return;
    if (!dcUser()) { toast('디스코드 로그인하면 이 기록이 순위표에 올라가요 (순위표 보기 → 로그인)'); return; }
    send(run).then(function (j) {
      if (j && j.ok) toast('🏆 ' + DIFF[run.diff] + ' 순위표에 기록했어요' + (j.rank ? ' · ' + j.rank + '위' : '') + (j.best === false ? ' (최고 기록은 그대로)' : ''));
      else if (j && j.code === 'auth') toast('로그인이 만료됐어요 — 순위표 보기에서 다시 로그인해 주세요');
      else toast('순위표 서버에 아직 못 올렸어요 — 다음에 다시 올릴게요');
    });
  };
  (function () { var a = pendGet(); if (a.length && dcUser()) a.forEach(function (r) { send(r); }); })();

  // ── 📊 밸런스 로그(2026-12-14 사장님 「유저들의 플레이로그를 남겨서 밸런스 패치할 수 있도록」) ──
  // 게임(main.gd _submit_log)이 판이 끝날 때 window.td_log(JSON 문자열)을 부른다. 로그인했으면 디스코드 토큰을 붙여(서버는 디스코드 id 만 남긴다), 아니면 익명으로 봇 /td/log 에 보낸다.
  // 화면에는 아무것도 띄우지 않는다. 서버가 잠깐 안 되면 이 기기에 3판까지 두었다가 다음에 다시 보낸다. 모아 본 통계: stats.html
  var LPEND = 'td_log_pend';
  function lpGet() { try { var a = JSON.parse(localStorage.getItem(LPEND) || '[]'); return Array.isArray(a) ? a.slice(-3) : []; } catch (e) { return []; } }
  function lpSet(a) { try { localStorage.setItem(LPEND, JSON.stringify(a.slice(-3))); } catch (e) {} }
  function sendLog(lg) {
    var u = dcUser(), b = { log: lg };
    if (u) b.token = u.token;
    return api('/td/log', b).then(function (j) {
      var rest = lpGet().filter(function (r) { return r.rid !== lg.rid; });
      if (j && !j.ok && (j.code === 'net' || j.code === 'http' || j.code === 'busy')) rest.push(lg);
      lpSet(rest);
      return j;
    });
  }
  window.td_log = function (s) {
    var d; try { d = typeof s === 'string' ? JSON.parse(s) : s; } catch (e) { return; }
    if (!d || typeof d !== 'object') return;
    d.rid = Date.now().toString(36) + Math.random().toString(36).slice(2, 10);
    sendLog(d);
  };
  setTimeout(function () { lpGet().forEach(function (r, i) { setTimeout(function () { sendLog(r); }, 16000 * i); }); }, 4000);

  // ── 키아트 덮개 ──
  var noCover = /[?&]ka=off/i.test(location.search);
  var css = [
    '#ka{position:fixed;inset:0;z-index:50;background:#120b06;color:#fff;overflow:auto;font-family:system-ui,-apple-system,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;transition:opacity .45s,transform .45s;-webkit-user-select:none;user-select:none}',
    '#ka.out{opacity:0;transform:scale(1.04);pointer-events:none}',
    '#ka.gone{display:none}',
    '#ka .blur{position:fixed;inset:-40px;background:url(' + IMG + ') center/cover;filter:blur(28px) brightness(.4) saturate(1.3)}',
    '#ka .back{position:fixed;left:12px;top:12px;z-index:5;font:700 13px/1 system-ui,sans-serif;color:#fff;text-decoration:none;background:rgba(20,11,8,.72);padding:10px 12px;border-radius:20px}',
    '#ka .stage{position:relative;min-height:100%;display:flex;align-items:center;justify-content:center;padding:52px 14px 20px;box-sizing:border-box}',
    '#ka .card{width:min(900px,100%);background:#1d140b;border:1px solid rgba(255,207,63,.35);border-radius:18px;overflow:hidden;box-shadow:0 20px 60px rgba(0,0,0,.6);animation:kaIn .6s ease-out both}',
    '@keyframes kaIn{from{transform:scale(1.06);opacity:0}to{transform:none;opacity:1}}',
    '#ka .art{display:block;width:100%;height:auto;aspect-ratio:1080/607}',
    '#ka .foot{display:flex;flex-direction:column;align-items:center;gap:12px;padding:16px 16px 20px}',
    '#ka .tags{display:flex;gap:8px;flex-wrap:wrap;justify-content:center}',
    '#ka .tag{font:800 14px/1 system-ui,sans-serif;white-space:nowrap;background:#4a300c;color:#ffe9b0;padding:8px 12px;border-radius:8px}',
    '#ka .go{font:900 clamp(22px,2.6vw,28px)/1 system-ui,sans-serif;min-width:min(300px,78vw);min-height:60px;border:0;border-radius:14px;cursor:pointer;position:relative;overflow:hidden;color:#3a1400;background:linear-gradient(180deg,#ffe27a,#ff9d2e);box-shadow:0 6px 0 #a8460c,0 0 36px rgba(255,150,40,.45)}',
    '#ka .go[disabled]{cursor:progress;filter:saturate(.3) brightness(.85)}',
    '#ka .go .bar{position:absolute;left:0;top:0;bottom:0;width:0;background:rgba(255,255,255,.4);transition:width .3s}',
    '#ka .go span{position:relative}',
    '#ka .go:not([disabled]){animation:kaPulse 1.1s ease-in-out infinite}',
    '@keyframes kaPulse{50%{transform:scale(1.04)}}',
    '#ka .go:focus-visible,#ka button:focus-visible{outline:3px solid #fff;outline-offset:3px}',
    '#ka .acct{font-size:14px;color:#e9dcc4;text-align:center;line-height:1.6}',
    '#ka .acct b{color:#ffe27a}',
    '#ka .dc{font:800 14px/1 system-ui,sans-serif;border:0;border-radius:10px;padding:10px 16px;background:#5865f2;color:#fff;cursor:pointer;margin-top:4px}',
    '#ka .muted{color:#b9a98c;font-size:13px}',
    '#ka .board{width:100%;max-width:640px;background:rgba(0,0,0,.3);border:1px solid rgba(255,255,255,.1);border-radius:12px;padding:12px 14px;box-sizing:border-box}',
    '#ka .board h4{margin:0 0 8px;font-size:17px;color:#ffe27a}',
    '#ka .btabs{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:8px}',
    '#ka .btabs button{font:800 13px/1 system-ui,sans-serif;border:1px solid rgba(255,255,255,.2);background:rgba(255,255,255,.05);color:#ddd;border-radius:16px;padding:7px 11px;cursor:pointer}',
    '#ka .btabs button.on{color:#1d140b;border-color:transparent}',
    '#ka ol{margin:0;padding-left:28px;max-height:300px;overflow:auto}',
    '#ka li{padding:4px 0;border-bottom:1px solid rgba(255,255,255,.06);font-size:14px}',
    '#ka li.me{color:#ffe27a}',
    '#ka li b{float:right;font-variant-numeric:tabular-nums}',
    '#ka li small{color:#b9a98c;margin-left:6px}'
  ].join('\n');

  var el, btn, lab, bar, BOARDS = null, BTAB = 0, ME = null, loaded = false, reopened = false;
  function boardHtml() {
    var tabs = DIFF.map(function (n, i) { return '<button type="button" data-bt="' + i + '" class="' + (i === BTAB ? 'on' : '') + '"' + (i === BTAB ? ' style="background:' + DCOL[i] + '"' : '') + '>' + n + '</button>'; }).join('');
    var body;
    if (BOARDS === 'loading') body = '<div class="muted">순위표를 불러오는 중…</div>';
    else if (!BOARDS) body = '<div class="muted">순위표 준비 중이에요. 서버가 열리면 이곳에 기록이 쌓여요.</div>';
    else {
      var rows = BOARDS[BTAB] || [], mine = ME && ME.name ? String(ME.name) : '';
      body = rows.length ? '<ol>' + rows.slice(0, 100).map(function (r) {
        var me = mine && String(r.name) === mine;
        var w = r.won ? '클리어' : 'WAVE ' + esc(r.wave);
        return '<li' + (me ? ' class="me"' : '') + '>' + esc(r.name) + (me ? ' ← 나' : '') + '<small>처치 ' + esc(r.kills) + '</small><b>' + w + '</b></li>';
      }).join('') + '</ol>' : '<div class="muted">' + DIFF[BTAB] + ' 기록이 아직 없어요 — 첫 1등이 되어 보세요!</div>';
    }
    return '<h4>🏆 순위표</h4><div class="btabs">' + tabs + '</div>' + body;
  }
  function acctHtml() {
    var u = dcUser();
    if (!u) return '로그인하면 기록이 순위표에 올라가요. 2·3배속(맛동산 상점 「배속 해금」)도 로그인해야 켜져요.<br><button type="button" class="dc">디스코드 로그인</button><div class="muted">로그인 없이도 플레이할 수 있어요(순위표 제외).</div>';
    var best = ME && Array.isArray(ME.best) ? ME.best : null, s = '';
    if (best) s = best.map(function (b, i) { return b ? DIFF[i] + ' ' + (b > WAVES ? '클리어' : 'W' + b) : ''; }).filter(Boolean).join(' · ');
    var sp = window.td_spd ? '<br><span class="muted">⏩ 2·3배속 해금됨 — 게임 안 「속도」 버튼으로 바꿔요</span>' : '<br><span class="muted">🔒 2·3배속은 디스코드 맛동산 상점 「배속 해금」(🍘 3)으로 열려요</span>';
    return '🔐 <b>' + esc(ME && ME.name || u.name) + '</b> 로그인 중' + (s ? '<br><span class="muted">내 최고: ' + esc(s) + '</span>' : '') + sp;
  }
  function render() {
    if (!el) return;
    el.querySelector('.board').innerHTML = boardHtml();
    el.querySelector('.acct').innerHTML = acctHtml();
    var i, bs = el.querySelectorAll('[data-bt]');
    for (i = 0; i < bs.length; i++) bs[i].onclick = function () { BTAB = +this.getAttribute('data-bt'); render(); };
    var d = el.querySelector('.dc'); if (d) d.onclick = dcLogin;
  }
  function loadBoard() {
    BOARDS = 'loading'; render();
    api('/td/board').then(function (j) {
      BOARDS = j && j.ok && Array.isArray(j.boards) ? j.boards : null; render();
    });
    spdCheck();
  }
  function hide() {
    if (!el || el.classList.contains('out')) return;
    el.classList.add('out');
    var c = document.getElementById('canvas'); if (c) c.focus();
    setTimeout(function () { el.classList.add('gone'); }, 450);
  }
  // 🔓 난이도 해금 — /td/me 의 clr(난이도별 깬 적 있음)를 window.td_clr 로 둔다(게임 main.gd _clr_sync 가 1초마다 읽어 저장).
  // ⏩ 2·3배속 해금(디스코드 맛동산 상점 「배속 해금」) — 봇 /td/me 의 spd → window.td_spd(게임 main.gd _spd_ok 가 읽는다).
  //    봇에 잠깐 못 닿으면 같은 디스코드 계정의 지난 확인값을 쓴다(산 사람이 1배속으로 묶이지 않게).
  var SPD = 'td_spd_ok';
  function spdSet(u, ok) { window.td_spd = !!ok; try { if (ok) localStorage.setItem(SPD, u.id); else localStorage.removeItem(SPD); } catch (e) {} }
  function spdCheck() {
    var u = dcUser(); window.td_spd = false;
    if (!u) return;
    try { if (localStorage.getItem(SPD) === u.id) window.td_spd = true; } catch (e) {}
    api('/td/me', { token: u.token }).then(function (j) { if (j && j.ok) { ME = j; spdSet(u, j.spd === true); if (Array.isArray(j.clr)) window.td_clr = j.clr; render(); } });
  }
  window.tdShowCover = function () {
    if (!el) return;
    reopened = true;
    el.classList.remove('gone'); void el.offsetWidth; el.classList.remove('out');
    if (loaded) lab.textContent = '▶ 게임으로 돌아가기';
    loadBoard();
  };
  if (noCover) { spdCheck(); return; }

  var st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
  var tags = ['🐣 클랜원 소환', '🔗 같은 사람 합치기', '🗺 자리 전략', '✨ 신까지'];
  el = document.createElement('div');
  el.id = 'ka';
  el.setAttribute('role', 'dialog'); el.setAttribute('aria-label', '스쿼드 타워디펜스');
  el.innerHTML = '<div class="blur"></div><a class="back" href="../">← SQUAD.GG</a><div class="stage"><div class="card">' +
    '<img class="art" src="' + IMG + '" alt="스쿼드 타워디펜스" decoding="async" fetchpriority="high"><div class="foot">' +
    '<div class="tags">' + tags.map(function (t) { return '<span class="tag">' + t + '</span>'; }).join('') + '</div>' +
    '<button type="button" class="go" disabled><i class="bar"></i><span>로딩 0%</span></button>' +
    '<div class="acct"></div><div class="board"></div><a class="muted" href="stats.html" target="_blank" rel="noopener" style="color:#b9a98c">📊 모두의 플레이 통계 보기</a>' +
    '<div class="muted">쉬움을 깨면 보통, 보통을 깨면 어려움 … 불지옥, 공허, 신까지 차례로 열려요.</div></div></div></div>';
  document.body.appendChild(el);
  btn = el.querySelector('.go'); lab = btn.querySelector('span'); bar = btn.querySelector('.bar');
  render(); loadBoard();
  var t = setInterval(function () {
    if (!document.getElementById('status')) {   // 고닷이 다 뜨면 #status 를 지운다
      clearInterval(t); loaded = true; btn.disabled = false; bar.style.width = '0';
      lab.textContent = reopened ? '▶ 게임으로 돌아가기' : '▶ 게임 시작';
      return;
    }
    var p = document.getElementById('status-progress');
    if (p && p.max) { var pc = Math.min(99, Math.floor(100 * p.value / p.max)); lab.textContent = '로딩 ' + pc + '%'; bar.style.width = pc + '%'; }
  }, 200);
  btn.addEventListener('click', hide);
})();
/* 📈 이용률 기록(2026-12-15 · 사장님 전용 통계 usage_dash.html) — 게임 화면을 열면 ../usage.js 가 봇에 한 줄 보낸다. 실패해도 게임과 무관 */
(function(){try{var s=document.createElement('script');s.src='../usage.js?v=20261215';s.async=true;s.setAttribute('data-g','td');document.head.appendChild(s);}catch(e){}})();

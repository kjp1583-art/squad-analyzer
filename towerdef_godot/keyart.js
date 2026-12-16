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
    '#ka li small{color:#b9a98c;margin-left:6px}',
    /* 🔊 타이틀 보이스 줄 */
    '#ka .vrow{display:flex;gap:8px;align-items:center;justify-content:center;flex-wrap:wrap}',
    '#ka .vrow .vb{font:800 13px/1 system-ui,sans-serif;border:1px solid rgba(255,255,255,.22);background:rgba(255,255,255,.06);color:#f4e8cf;border-radius:16px;padding:8px 12px;cursor:pointer}',
    '#ka .vrow .vb.on{background:rgba(255,226,122,.18);border-color:rgba(255,226,122,.6);color:#ffe27a}',
    /* 🌐 온라인 생존 대결 로비 */
    '#ka .net{width:100%;max-width:640px;background:rgba(0,0,0,.3);border:1px solid rgba(143,224,255,.28);border-radius:12px;padding:12px 14px;box-sizing:border-box}',
    '#ka .net h4{margin:0 0 8px;font-size:17px;color:#8fe0ff}',
    '#ka .net .nrow{display:flex;gap:6px;flex-wrap:wrap;align-items:center;margin-bottom:8px}',
    '#ka .net input{font:700 14px/1 system-ui,sans-serif;background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.2);color:#fff;border-radius:10px;padding:10px 12px;min-width:0;width:120px}',
    '#ka .net input#tdcode{width:96px;letter-spacing:2px;text-transform:uppercase}',
    '#ka .net button{font:800 13px/1 system-ui,sans-serif;border:1px solid rgba(255,255,255,.22);background:rgba(143,224,255,.14);color:#dff4ff;border-radius:16px;padding:9px 13px;cursor:pointer}',
    '#ka .net button.on{background:#8fe0ff;color:#10222b;border-color:transparent}',
    '#ka .net button[disabled]{opacity:.42;cursor:not-allowed}',
    '#ka .net .dsel{display:flex;gap:4px;flex-wrap:wrap;margin:0 0 8px}',
    '#ka .net .room{display:flex;gap:8px;align-items:center;justify-content:space-between;border-top:1px solid rgba(255,255,255,.08);padding:7px 0;font-size:13px}',
    '#ka .net .room b{color:#ffe27a;letter-spacing:1px}',
    '#ka .net .pl{display:flex;gap:6px;flex-wrap:wrap;margin:6px 0}',
    '#ka .net .pl span{background:rgba(143,224,255,.12);border:1px solid rgba(143,224,255,.25);border-radius:12px;padding:5px 9px;font-size:13px}',
    '#ka .net .hint{color:#b9a98c;font-size:12px;line-height:1.5}',
    '#ka .net .code{font:900 26px/1 system-ui,sans-serif;letter-spacing:4px;color:#8fe0ff}',
    /* 게임 위 생존 현황 패널 · 우승 창 */
    '#tdnetp{position:fixed;left:8px;top:8px;z-index:56;pointer-events:none;background:rgba(8,14,18,.8);border:1px solid rgba(143,224,255,.35);border-radius:12px;padding:7px 9px;color:#eaf7ff;font:700 12px/1.45 system-ui,sans-serif;max-width:48vw}',
    '#tdnetp .hd{color:#8fe0ff;font-size:12px;margin-bottom:3px}',
    '#tdnetp .rw{display:flex;gap:6px;align-items:center;white-space:nowrap}',
    '#tdnetp .rw .nm{max-width:90px;overflow:hidden;text-overflow:ellipsis}',
    '#tdnetp .rw.me{color:#ffe27a}',
    '#tdnetp .rw.out{opacity:.5;text-decoration:line-through}',
    '#tdnetp .rw[data-wuid]{pointer-events:auto;cursor:pointer;border-radius:6px;padding-left:4px;padding-right:4px}',
    '#tdnetp .rw[data-wuid]:hover{background:rgba(143,224,255,.14)}',
    '#tdnetp .rw.watch{outline:1px solid rgba(255,226,122,.85);background:rgba(255,226,122,.10)}',
    '#tdnetp .wback{pointer-events:auto;cursor:pointer;margin-left:6px;font:800 11px/1 system-ui,sans-serif;border:1px solid rgba(255,226,122,.6);background:rgba(255,226,122,.16);color:#ffe27a;border-radius:10px;padding:4px 7px}',
    '#tdnetp .hint{color:#b9a98c;font-size:11px;margin-top:2px}',
    '#tdnetw{position:fixed;inset:0;z-index:70;display:flex;align-items:center;justify-content:center;background:rgba(5,8,10,.72);padding:16px}',
    '#tdnetw .c{max-width:420px;width:100%;background:#101a20;border:1px solid rgba(143,224,255,.45);border-radius:16px;padding:20px 18px;text-align:center;color:#fff;font:700 15px/1.6 system-ui,sans-serif}',
    '#tdnetw h3{margin:0 0 8px;font-size:22px;color:#ffe27a}',
    '#tdnetw ol{margin:8px 0 0;padding-left:22px;max-height:34vh;overflow:auto;text-align:left;font-size:13px}',
    '#tdnetw button{margin-top:14px;font:800 15px/1 system-ui,sans-serif;border:0;border-radius:12px;padding:12px 18px;background:#8fe0ff;color:#10222b;cursor:pointer}',
    '#tdnetx{position:fixed;inset:0;z-index:80;display:flex;align-items:center;justify-content:center;background:rgba(5,8,10,.80);padding:16px}',
    '#tdnetx .c{max-width:420px;width:100%;background:#1c1212;border:1px solid rgba(255,130,130,.55);border-radius:16px;padding:22px 18px;text-align:center;color:#fff;font:700 15px/1.65 system-ui,sans-serif}',
    '#tdnetx h3{margin:0 0 8px;font-size:22px;color:#ff9a9a}',
    '#tdnetx .sub{margin-top:10px;color:#b9a98c;font-size:12px}',
    '#tdnetx button{margin-top:16px;font:800 15px/1 system-ui,sans-serif;border:0;border-radius:12px;padding:12px 18px;background:#8fe0ff;color:#10222b;cursor:pointer}'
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
    if (NET.room && !NET.started) netQuiet();   // 로비에 있던 채로 혼자 시작하면 방에서 빠진다
    el.classList.add('out');
    var c = document.getElementById('canvas'); if (c) c.focus();
    setTimeout(function () { el.classList.add('gone'); }, 450);
  }

  // ── 🔊 타이틀 보이스 3종 랜덤 재생 (2026-12-16 사장님 「3명 tts로 스쿼드 타워디펜스~ 3개중 1개 랜덤」) ──
  //   키아트 화면이 열릴 때 세 목소리 중 하나를 고른다. 브라우저가 자동재생을 막으면 첫 클릭·터치에서 한 번 재생.
  //   음소거·다시 듣기는 카드 안 작은 줄에 — 어색하지 않게 낮은 볼륨으로 깔아 둔다.
  var VOICES = [
    { k: 'ari', n: '아리', src: 'audio/towerdef_title_ari.mp3' },
    { k: 'hee', n: '히히', src: 'audio/towerdef_title_hee.mp3' },
    { k: 'gyeoul', n: '겨울', src: 'audio/towerdef_title_gyeoul.mp3' }
  ];
  var voice = null, voiceN = -1, voiceMuted = false, voicePlayed = false;
  try { voiceMuted = localStorage.getItem('td_voice_mute') === '1'; } catch (e) {}
  function voiceRender() {
    var w = document.getElementById('kavoice'); if (!w) return;
    if (voiceN < 0) { w.innerHTML = ''; return; }
    w.innerHTML = '<button type="button" class="vb mute' + (voiceMuted ? '' : ' on') + '">' + (voiceMuted ? '🔇 소리 꺼짐' : '🔊 소리 켜짐') + '</button>' +
      '<button type="button" class="vb again">🔁 다시 듣기</button>' +
      '<span class="muted">' + esc(VOICES[voiceN].n) + ' 타이틀 보이스</span>';
    w.querySelector('.mute').onclick = function () {
      voiceMuted = !voiceMuted;
      try { localStorage.setItem('td_voice_mute', voiceMuted ? '1' : '0'); } catch (e) {}
      if (voiceMuted) { try { voice.pause(); } catch (e) {} } else voicePlay();
      voiceRender();
    };
    w.querySelector('.again').onclick = function () {
      voiceMuted = false; voicePlayed = false;
      try { localStorage.setItem('td_voice_mute', '0'); } catch (e) {}
      voicePlay(); voiceRender();
    };
  }
  function voicePlay() {
    if (!voice || voiceMuted) { voiceRender(); return; }
    try { voice.currentTime = 0; voice.volume = 0.5; } catch (e) {}
    var p = voice.play();
    if (p && p.then) p.then(function () { voicePlayed = true; voiceRender(); }).catch(function () { voiceRender(); });
    else voicePlayed = true;
  }
  function initVoice() {
    if (!VOICES.length) return;
    voiceN = Math.floor(Math.random() * VOICES.length);
    voice = new Audio(VOICES[voiceN].src);
    voice.preload = 'auto';
    voiceRender();
    voicePlay();
    // 자동재생이 막렸으면 첫 클릭·터치·키에서 바로 1회 (그 뒤로는 다시 안 운다)
    ['pointerdown', 'keydown', 'touchstart'].forEach(function (t) {
      document.addEventListener(t, function () { if (!voicePlayed && !voiceMuted) voicePlay(); }, { once: true, passive: true });
    });
  }
  // 점검용 — 타이틀 보이스 상태(화면에는 안 쓴다)
  window.td_voice_info = function () {
    return { i: voiceN, n: voiceN >= 0 ? VOICES[voiceN].n : '', src: voice ? voice.src.split('/').pop() : '', muted: voiceMuted,
             played: voicePlayed, paused: voice ? voice.paused : null, t: voice ? +voice.currentTime.toFixed(2) : 0 };
  };

  // ── 🌐 온라인 생존 대결 (2026-12-16 사장님 「누가 오래살아남냐로 대결」) ──
  //   봇의 방 중계 API 만 쓴다: GET /td/rooms · POST /td/room/create|join|speed|start|sync (CLAUDE.md 🏰 절).
  //   방의 공통 시드·배속(+방장이 만든 난이도)을 window.td_room 에 넣고, 게임(main.gd)이 그 값으로 시작해
  //   window.td_room_stat 으로 내 상태를 넘긴다 → 여기서 3초마다 /td/room/sync 로 올리고 화면 위 패널에
  //   상대의 남은 목숨·웨이브·처치와 최후 생존 우승을 띄운다. 이름·id 는 봇 메모리에만 잠깐 있고 저장되지 않는다.
  //   배속은 「배속설정권한(디스코드 맛동산 상점 「배속 해금」 → /td/me spd → window.td_spd)」을 가진 사람이 방에
  //   한 명이라도 있으면 시작 전에 고를 수 있고, 고른 값은 방 전원에게 똑같이 적용된다.
  var NET = { uid: '', who: '', room: '', roomUid: '', view: null, started: false, diff: 1,
              rooms: null, err: '', tickT: 0, synT: null, stat: null, fin: false,
              watch: '', ctl: null, last: null, stT: null, stateBusy: false, dead: false, failN: 0 };
  try { NET.diff = Math.max(0, Math.min(DIFF.length - 1, parseInt(localStorage.getItem('td_diff') || '1', 10) || 1)); } catch (e) { NET.diff = 1; }

  function netUid() {
    if (NET.uid) return NET.uid;
    try { var s = localStorage.getItem('td_uid'); if (s && /^[A-Za-z0-9_-]{6,24}$/.test(s)) { NET.uid = s; return s; } } catch (e) {}
    NET.uid = 't' + Date.now().toString(36).slice(-6) + Math.random().toString(36).slice(2, 6);
    try { localStorage.setItem('td_uid', NET.uid); } catch (e) {}
    return NET.uid;
  }
  function netTok() { var u = dcUser(); return u ? u.token : ''; }   // 🏷 로그인 토큰 — 봇이 이름을 스쿼드 클랜 서버 닉네임으로 바꾼다
  function netWho() {
    if (dcUser() && ME && ME.name) return String(ME.name).slice(0, 24);   // 🏷 로그인하면 서버 닉네임(/td/me name) 우선
    if (NET.who) return NET.who;
    var n = '';
    try { n = localStorage.getItem('td_who') || ''; } catch (e) {}
    if (!n && ME && ME.name) n = String(ME.name);
    if (!n) n = '픽클' + String(Math.floor(Math.random() * 9000 + 1000));
    NET.who = String(n).slice(0, 24);
    return NET.who;
  }
  function netSaveWho(v) { if (dcUser() && ME && ME.name) return; NET.who = String(v || '').trim().slice(0, 24) || NET.who; try { localStorage.setItem('td_who', NET.who); } catch (e) {} }
  function netSpdAuth() { return !!window.td_spd; }
  function netMyUid() { return NET.roomUid || netUid() + '-d' + NET.diff;   // 방을 만든 사람은 uid 끝에 난이도를 실어 보낸다(참가자가 읽는다)
  }
  function netHostDiff(v) {
    // 방 난이도는 방 상태의 diff(0~6)가 기준 — 옛 방식(방장 uid 끝 -d<0~6>)도 읽는다
    var dv = v && v.diff != null ? parseInt(v.diff, 10) : NaN;
    if (isFinite(dv) && dv >= 0 && dv <= DIFF.length - 1) return Math.max(0, Math.min(DIFF.length - 1, dv));
    var m = /-d([0-6])$/.exec(String((v && v.host && v.host.uid) || ''));
    return m ? Math.max(0, Math.min(DIFF.length - 1, parseInt(m[1], 10))) : NET.diff;
  }
  function netErrText(c) {
    return ({ rate: '잠깐 뒤에 다시 (연달아 만들 수 없어요)', full: '방이 가득 찼어요 (최대 4명)', no_room: '그런 방이 없어요 — 코드를 확인해 주세요',
      finished: '이미 끝난 방이에요', playing: '이미 시작한 방이에요', need_players: '2명 이상 모여야 시작할 수 있어요', host_only: '방장만 시작할 수 있어요',
      no_speed_auth: '배속 설정 권한이 없어요 (맛동산 상점 「배속 해금」)', not_in_room: '방에서 나갔어요', not_waiting: '이미 시작해 배속을 바꿀 수 없어요',
      big: '요청이 너무 커요', net: '서버에 닿지 못했어요 — 잠깐 뒤 다시', http: '서버가 잠깐 안 되요', busy: '잠깐 뒤 다시' })[c] || '안 됐어요 (' + esc(c) + ')';
  }

  function netBoot() {
    netRender();
    setInterval(netTick, 2500);
  }
  function netTick() {
    if (NET.room && !NET.started) { netRefreshRoom(); return; }
    if (NET.room || !el || el.classList.contains('gone')) return;
    NET.tickT++;
    if (NET.tickT % 3 === 0) netRooms();
  }
  function netRooms() {
    api('/td/rooms').then(function (j) { NET.rooms = j && j.ok && Array.isArray(j.rooms) ? j.rooms : null; netRoomsRender(); });
  }
  function netRoomsRender() {
    var w = document.getElementById('tdrooms'); if (!w) return;
    var rooms = NET.rooms;
    if (!rooms) { w.innerHTML = '<div class="hint">방 목록을 불러오는 중…</div>'; return; }
    var live = rooms.filter(function (r) { return r && r.status !== 'finished'; });
    if (!live.length) { w.innerHTML = '<div class="hint">아직 열린 방이 없어요 — 첫 방을 만들어 보세요.</div>'; return; }
    w.innerHTML = live.slice(0, 6).map(function (r) {
      var st = r.status === 'playing' ? '대결 중' : '대기 ' + (r.n || 1) + '/4';
      var sp = (+r.speed || 1) + '배속';
      var ok = r.status === 'waiting' && (+r.n || 0) < 4;
      return '<div class="room"><span><b>' + esc(r.room_id) + '</b> · ' + esc((r.host && r.host.who) || '?') + ' · ' + st + ' · ' + sp + ' · ' + (r.has_speed_auth ? '⏩권한' : '1배속 고정') + '</span>' +
        (ok ? '<button type="button" data-j="' + esc(r.room_id) + '">참가</button>' : '<span class="hint">' + (r.status === 'playing' ? '진행 중' : '정원') + '</span>') + '</div>';
    }).join('');
    var bs = w.querySelectorAll('[data-j]');
    for (var i = 0; i < bs.length; i++) bs[i].onclick = function () { netJoin(this.getAttribute('data-j')); };
  }
  function netRender() {
    var w = document.getElementById('tdnet'); if (!w) return;
    if (NET.room) {
      var v = NET.view || {};
      var pl = (v.players || []).map(function (p) { return '<span>' + esc(p.who) + (p.uid === netMyUid() ? ' ← 나' : '') + '</span>'; }).join('');
      var sp = +v.speed || 1;
      var canSet = !!v.can_set_speed && netSpdAuth();
      var spB = [1, 1.5, 2, 3].map(function (x) {
        return '<button type="button" data-s="' + x + '" class="' + (Math.abs(sp - x) < 0.01 ? 'on' : '') + '"' + (canSet ? '' : ' disabled') + '>' + x + 'x</button>';
      }).join('');
      var isHost = String((v.host && v.host.uid) || '') === netMyUid();
      var diffN = netHostDiff(v);
      w.innerHTML = '<h4>🌐 온라인 생존 대결</h4>' +
        '<div class="nrow"><span>방 코드</span><span class="code">' + esc(NET.room) + '</span><span class="hint">친구에게 이 코드를</span><button type="button" class="again2">새로고침</button></div>' +
        '<div class="pl">' + (pl || '<span>나</span>') + '</div>' +
        '<div class="nrow"><span class="hint">난이도 ' + esc(DIFF[diffN]) + ' · 배속</span>' + spB + '</div>' +
        '<div class="hint">' + (v.has_speed_auth ? (canSet ? '배속을 고르면 방 전원에게 똑같이 적용돼요.' : '배속은 권한자가 시작 전에 고릅니다.') : '배속설정권한자가 없어 1배속으로 시작해요. (맛동산 상점 「배속 해금」)') + '</div>' +
        '<div class="nrow" style="margin-top:10px"><button type="button" class="go2"' + (isHost ? '' : ' disabled') + '>' + (isHost ? '대결 시작' : '방장이 시작하면 자동 입장') + '</button>' +
        '<button type="button" class="leave">나가기</button><span class="hint">2~4명 · 생존자가 마지막까지 남으면 우승</span></div>' +
        (NET.err ? '<div class="hint" style="color:#ff9a9a">' + esc(NET.err) + '</div>' : '');
      var sb = w.querySelectorAll('[data-s]');
      for (var i = 0; i < sb.length; i++) sb[i].onclick = function () { netSpeed(parseFloat(this.getAttribute('data-s'))); };
      var g = w.querySelector('.go2'); if (g) g.onclick = netStart;
      var lv = w.querySelector('.leave'); if (lv) lv.onclick = function () { netQuiet(); netRender(); };
      var ag = w.querySelector('.again2'); if (ag) ag.onclick = function () { netRefreshRoom(true); };
      return;
    }
    var dbtns = DIFF.map(function (n, i) {
      return '<button type="button" data-d="' + i + '" class="' + (i === NET.diff ? 'on' : '') + '">' + esc(n) + '</button>';
    }).join('');
    w.innerHTML = '<h4>🌐 온라인 생존 대결</h4>' +
      '<div class="hint" style="margin-bottom:8px">같은 시드로 동시에 시작해 <b>누가 더 오래 살아남나</b> 겨루는 모드 · 최대 4명</div>' +
      '<div class="nrow"><input id="tdwho" maxlength="24" placeholder="닉네임" value="' + esc(netWho()) + '"' + (dcUser() ? ' disabled title="디스코드 서버 닉네임으로 표시돼요"' : '') + '><span class="hint">난이도</span></div>' +
      '<div class="dsel">' + dbtns + '</div>' +
      '<div class="nrow"><button type="button" class="mk">방 만들기</button>' +
      '<input id="tdcode" maxlength="5" placeholder="코드"><button type="button" class="jn">참가</button></div>' +
      '<div id="tdrooms"><div class="hint">방 목록을 불러오는 중…</div></div>' +
      (netSpdAuth() ? '<div class="hint" style="margin-top:6px">⏩ 배속설정권한 있음 — 방을 만들면 시작 전에 배속을 고를 수 있어요.</div>' : '<div class="hint" style="margin-top:6px">배속은 「배속 해금」을 산 사람이 방에 있을 때 그 사람이 고릅니다.</div>') +
      (NET.err ? '<div class="hint" style="color:#ff9a9a">' + esc(NET.err) + '</div>' : '');
    var ni = w.querySelector('#tdwho'); if (ni) ni.onchange = function () { netSaveWho(this.value); };
    var db = w.querySelectorAll('[data-d]');
    for (var k = 0; k < db.length; k++) db[k].onclick = function () { NET.diff = parseInt(this.getAttribute('data-d'), 10); try { localStorage.setItem('td_diff', String(NET.diff)); } catch (e) {} netRender(); };
    var mk = w.querySelector('.mk'); if (mk) mk.onclick = netCreate;
    var jn = w.querySelector('.jn'); if (jn) jn.onclick = function () { var c = (w.querySelector('#tdcode').value || '').toUpperCase().trim(); if (c) netJoin(c); };
    netRooms();
  }
  function netCreate() {
    if (NET.started) return;
    var w = document.getElementById('tdwho'); if (w) netSaveWho(w.value);
    NET.err = '';
    var uid = netUid() + '-d' + NET.diff;
    api('/td/room/create', { who: netWho(), uid: uid, has_speed_auth: netSpdAuth(), token: netTok(), diff: NET.diff }).then(function (j) {
      if (!j || !j.ok) { NET.err = netErrText(j && j.code); netRender(); return; }
      NET.room = j.room_id; NET.roomUid = uid; NET.view = j; NET.started = false; NET.err = '';
      netRender();
    });
  }
  function netJoin(code) {
    if (NET.started) return;
    var w = document.getElementById('tdwho'); if (w) netSaveWho(w.value);
    NET.err = '';
    api('/td/room/join', { room_id: String(code).toUpperCase(), who: netWho(), uid: netUid(), has_speed_auth: netSpdAuth(), token: netTok() }).then(function (j) {
      if (!j || !j.ok) { NET.err = netErrText(j && j.code); netRender(); return; }
      NET.room = j.room_id; NET.roomUid = netUid(); NET.view = j; NET.started = false; NET.err = '';
      NET.diff = netHostDiff(j);
      if (j.status === 'playing') beginMatch(j); else netRender();
    });
  }
  function netRefreshRoom(manual) {
    if (!NET.room) return;
    api('/td/room/join', { room_id: NET.room, who: netWho(), uid: netMyUid(), has_speed_auth: netSpdAuth(), token: netTok() }).then(function (j) {
      if (!j || !j.ok) {
        if (j && (j.code === 'no_room' || j.code === 'finished')) { NET.err = netErrText(j.code); netQuiet(); netRender(); }
        else if (manual) { NET.err = netErrText(j && j.code); netRender(); }
        return;
      }
      NET.view = j; NET.err = '';
      if (j.status === 'playing' && !NET.started) { beginMatch(j); return; }
      if (j.status === 'finished' && !NET.started) { NET.err = '이미 끝난 방이에요'; netQuiet(); netRender(); return; }
      if (manual || NET.tickT % 2 === 0) netRender();
    });
  }
  function netSpeed(sp) {
    if (!NET.room || NET.started) return;
    api('/td/room/speed', { room_id: NET.room, uid: netMyUid(), speed: sp }).then(function (j) {
      if (!j || !j.ok) { NET.err = netErrText(j && j.code); netRender(); return; }
      NET.view = j; NET.err = ''; netRender();
    });
  }
  function netStart() {
    if (!NET.room || NET.started) return;
    api('/td/room/start', { room_id: NET.room, uid: netMyUid() }).then(function (j) {
      if (!j || !j.ok) { NET.err = netErrText(j && j.code); netRender(); return; }
      beginMatch(j);
    });
  }
  function beginMatch(v) {
    if (NET.started) return;
    NET.started = true; NET.view = v; NET.err = ''; NET.fin = false; NET.stat = null; NET.last = null;
    NET.dead = false; NET.failN = 0; window.td_room_lost = null;
    NET.watch = ''; window.td_watch = null; window.td_watch_snap = null;
    var diff = netHostDiff(v);
    window.td_room = { room_id: NET.room, uid: netMyUid(), who: netWho(), seed: +v.seed || 0, speed: +v.speed || 1, diff: diff, auto: true };
    window.td_room_go = 1;
    netCtlSet({ paused: !!v.paused, paused_by: v.paused_by || null, speed: +v.speed || 1, status: 'playing', alive: 0 });
    netPanel({ status: 'playing', speed: +v.speed || 1, players: [], paused: !!v.paused, paused_by: v.paused_by || null });
    if (NET.syn) clearInterval(NET.syn);
    NET.syn = setInterval(netSync, 1500);
    if (NET.stT) clearInterval(NET.stT);
    NET.stT = setInterval(netPollState, 900);
    NET.stateBusy = false;
    netSync();
    netPollState();
    var wait = setInterval(function () { if (loaded) { clearInterval(wait); hide(); } }, 300);
  }
  // 방 전원 정지·배속·생존 현황을 main.gd 가 읽는 곳 — window.td_room_ctl / window.td_watch(_snap)
  function netCtlSet(c) { NET.ctl = c; window.td_room_ctl = c; }
  function netApplyState(j) {
    if (!j || !j.ok) return;
    NET.last = j;
    netCtlSet({ paused: !!j.paused, paused_by: j.paused_by || null, speed: +j.speed || 0, status: j.status || '', alive: j.alive | 0, winner: j.winner || null });
    if (Array.isArray(j.players)) netPanel(j);
  }
  window.td_room_pause = function (want) {
    if (!NET.room || !NET.started || NET.dead) return;
    want = !!want;
    var prev = NET.ctl || {};
    netCtlSet({ paused: want, paused_by: want ? { uid: netMyUid(), who: netWho() } : null, speed: prev.speed || 0, status: prev.status || 'playing', alive: prev.alive | 0 });
    api('/td/room/pause', { room_id: NET.room, uid: netMyUid(), paused: want }).then(function (j) {
      if (j && j.ok) netApplyState(j);
    });
  };
  function netPollState() {
    if (!NET.room || !NET.started || NET.fin || NET.dead || NET.stateBusy) return;
    NET.stateBusy = true;
    var q = '/td/room/state?room_id=' + encodeURIComponent(NET.room) + '&uid=' + encodeURIComponent(netMyUid());
    if (NET.watch) q += '&snap=' + encodeURIComponent(NET.watch);
    api(q).then(function (j) {
      NET.stateBusy = false;
      if (NET.dead) return;
      if (!j || !j.ok) { netFail(j); return; }
      NET.failN = 0;
      netApplyState(j);
      if (NET.watch && j.snap && j.snap.uid === NET.watch) {
        window.td_watch_snap = { uid: j.snap.uid, who: j.snap.who, snap: j.snap.snap };
      }
      if (j.status === 'finished' && !NET.fin) { netFinish(j); }
    });
  }
  // 연결 끊김 — 404(방 사라짐: 봇 재시작·만료)는 즉시, 연속 실패 3회면 끊긴 것으로 본다. 혼자 계속 진행하지 않게 안내 창을 띄우고 로비로 돌려보낸다.
  function netFail(j) {
    if (NET.dead) return;
    var c = j && j.code;
    if (c === 'no_room' || c === 'not_found' || c === 'finished') { netDisconnect(c); return; }
    NET.failN = (NET.failN | 0) + 1;
    if (NET.failN >= 3) netDisconnect(c || 'net');
  }
  function netDisconnect(code) {
    if (NET.dead || NET.fin) return;
    NET.dead = true;
    if (NET.syn) { clearInterval(NET.syn); NET.syn = null; }
    if (NET.stT) { clearInterval(NET.stT); NET.stT = null; }
    NET.watch = ''; window.td_watch = null; window.td_watch_snap = null;
    window.td_room_lost = { code: code || 'net', room: NET.room, at: Date.now() };
    netCtlSet({ paused: true, paused_by: null, speed: (NET.ctl && NET.ctl.speed) || 0, status: 'lost', alive: (NET.ctl && NET.ctl.alive) | 0, dead: true });
    var bp = document.getElementById('tdnetp'); if (bp) bp.style.display = 'none';
    var x = document.getElementById('tdnetx');
    if (!x) { x = document.createElement('div'); x.id = 'tdnetx'; document.body.appendChild(x); }
    x.innerHTML = '<div class="c"><h3>방 연결이 끊겼습니다</h3>' +
      '<div>봇 서버가 다시 시작됐거나 방이 사라져<br>이 대결을 더는 이어갈 수 없어요.</div>' +
      '<div class="sub">' + (code === 'no_room' || code === 'not_found' || code === 'finished' ? '방을 찾을 수 없어요 (404)' : '서버에 연결하지 못했어요') + '</div>' +
      '<button type="button" class="back">로비로 돌아가기</button></div>';
    x.querySelector('.back').onclick = function () { location.reload(); };
  }
  function netSync() {
    if (!window.td_room || NET.dead) return;
    var st = NET.stat || { wave: 0, lives: 25, kills: 0, alive: true };
    var body = { room_id: NET.room, uid: netMyUid(), wave: st.wave | 0, lives: st.lives | 0, kills: st.kills | 0, alive: !!st.alive };
    if (st.snap && typeof st.snap === 'object') body.snap = st.snap;
    api('/td/room/sync', body).then(function (j) {
      if (NET.dead) return;
      if (!j || !j.ok) { netFail(j); return; }
      NET.failN = 0;
      netApplyState(j);
      if (j.status === 'finished') netFinish(j);
    });
  }
  window.td_room_stat = function (s) {
    try { var d = typeof s === 'string' ? JSON.parse(s) : s; if (d && typeof d === 'object') NET.stat = d; } catch (e) {}
  };
  window.td_room_leave = function () { netQuiet(); };
  // 👁 관전 — 다른 참가자 닉네임을 누르면 그 사람 uid 로 window.td_watch 를 세우고, 상태 조회가 그 사람 스냅샷을 받아 window.td_watch_snap 에 넣는다.
  function netWatch(uid, who) {
    if (!NET.started || !uid) return;
    if (uid === netMyUid()) { netWatchBack(); return; }
    NET.watch = uid;
    window.td_watch = { uid: uid, who: who || '' };
    if (!window.td_watch_snap || window.td_watch_snap.uid !== uid) window.td_watch_snap = { uid: uid, who: who || '', snap: null };
    if (NET.last) netPanel(NET.last);
    netPollState();
  }
  function netWatchBack() {
    NET.watch = '';
    window.td_watch = null;
    window.td_watch_snap = null;
    if (NET.last) netPanel(NET.last);
  }
  window.td_watch_back = netWatchBack;
  // 점검용 — 화면에는 안 쓰고 시험·디버깅에서만 읽는다(방 상태를 그대로 돌려준다)
  window.td_net_info = function () { return { room: NET.room, uid: netMyUid(), started: NET.started, view: NET.view, stat: NET.stat, watch: NET.watch, ctl: NET.ctl, dead: NET.dead, failN: NET.failN }; };
  function netQuiet() {
    NET.room = ''; NET.roomUid = ''; NET.started = false; NET.view = null; NET.stat = null; NET.fin = false; NET.err = '';
    NET.watch = ''; NET.last = null; NET.stateBusy = false; NET.dead = false; NET.failN = 0;
    try { delete window.td_room; } catch (e) { window.td_room = null; }
    try { delete window.td_room_ctl; } catch (e) { window.td_room_ctl = null; }
    window.td_room_lost = null;
    window.td_watch = null; window.td_watch_snap = null;
    window.td_room_go = 0;
    if (NET.syn) { clearInterval(NET.syn); NET.syn = null; }
    if (NET.stT) { clearInterval(NET.stT); NET.stT = null; }
    var p = document.getElementById('tdnetp'); if (p) p.remove();
    var b = document.getElementById('tdnetw'); if (b) b.remove();
  }
  function netPanel(j) {
    var box = document.getElementById('tdnetp');
    if (!box) {
      box = document.createElement('div'); box.id = 'tdnetp'; document.body.appendChild(box);
    }
    var pl = (j.players || []).slice().sort(function (a, b) { return (a.rank || 9) - (b.rank || 9); });
    var aliveN = pl.filter(function (p) { return p.alive; }).length;
    var wUid = NET.watch || '', wWho = '';
    if (wUid) { var f = pl.filter(function (p) { return p.uid === wUid; })[0]; wWho = f ? f.who : wUid; }
    var pby = j.paused && j.paused_by ? j.paused_by.who : '';
    var html = '<div class="hd">🌐 생존 대결 · ' + esc(NET.room) + ' · ' + (j.status === 'finished' ? '끝' : '생존 ' + aliveN + '/' + pl.length) + (j.speed ? ' · ' + j.speed + 'x' : '') +
      (j.paused ? ' · ⏸ ' + esc(pby || '일시정지') + ' 정지' : '') + '</div>' +
      (wUid ? '<div class="hd" style="color:#ffe27a">👁 ' + esc(wWho) + ' 관전 중 <button type="button" class="wback">내 화면으로</button></div>' : '') +
      (pl.length ? pl.map(function (p) {
        var isMe = p.uid === netMyUid();
        return '<div class="rw' + (isMe ? ' me' : '') + (p.alive ? '' : ' out') + (wUid === p.uid ? ' watch' : '') + '"' +
          (isMe ? '' : ' data-wuid="' + esc(p.uid) + '" data-wwho="' + esc(p.who) + '" title="눌러서 화면 관전"') + '><span class="nm">' + esc(p.who) + '</span>' +
          '<span>W' + (p.wave | 0) + '</span><span>♥' + (p.lives | 0) + '</span><span>' + (p.kills | 0) + '킬</span><span>' + (p.rank || '') + '위</span></div>';
      }).join('') : '<div class="hint">상대를 기다리는 중…</div>') +
      (pl.length > 1 ? '<div class="hint">닉네임을 누르면 그 사람 화면을 관전</div>' : '');
    if (box._html === html) { placePanel(); return; }
    box._html = html;
    box.innerHTML = html;
    var wb = box.querySelector('.wback'); if (wb) wb.onclick = function (e) { if (e && e.stopPropagation) e.stopPropagation(); netWatchBack(); };
    var rws = box.querySelectorAll('[data-wuid]');
    for (var i = 0; i < rws.length; i++) rws[i].onclick = function () { netWatch(this.getAttribute('data-wuid'), this.getAttribute('data-wwho')); };
    placePanel();
  }
  // 게임 화면 위쪽 띠(WAVE·목숨·금화)를 가리지 않게 — 캔버스 위에서 지도 시작점(논리 124/1280) 아래에 놓는다
  function placePanel() {
    var p = document.getElementById('tdnetp'); if (!p) return;
    var c = document.getElementById('canvas');
    if (!c) return;
    var r = c.getBoundingClientRect();
    if (!r.height) return;
    p.style.top = Math.max(4, Math.round(r.top + r.height * (190 / 1280) + 4)) + 'px';   // 첫 판 안내 띠(② 합성) 아래
    p.style.left = Math.max(4, Math.round(r.left + 6)) + 'px';
  }
  window.addEventListener('resize', placePanel);
  window.addEventListener('orientationchange', function () { setTimeout(placePanel, 400); });
  function netFinish(j) {
    if (NET.fin || NET.dead) return;
    NET.fin = true;
    if (NET.syn) { clearInterval(NET.syn); NET.syn = null; }
    if (NET.stT) { clearInterval(NET.stT); NET.stT = null; }
    NET.watch = ''; window.td_watch = null; window.td_watch_snap = null;
    if (j && j.ok && Array.isArray(j.players)) netApplyState(j);
    var w = document.getElementById('tdnetw');
    if (!w) { w = document.createElement('div'); w.id = 'tdnetw'; document.body.appendChild(w); }
    var pl = (j.players || []).slice().sort(function (a, b) { return (a.rank || 9) - (b.rank || 9); });
    var win = j.winner || (pl.length ? pl[0] : null);
    var me = win && win.uid === netMyUid();
    var rows = pl.map(function (p, i) {
      return '<li>' + (i + 1) + '. ' + esc(p.who) + ' — ' + (p.alive ? '생존' : '탈락') + ' · W' + (p.wave | 0) + ' · ' + (p.kills | 0) + '킬</li>';
    }).join('');
    w.innerHTML = '<div class="c"><h3>' + (me ? '🏆 우승!' : '🌐 대결 끝') + '</h3>' +
      '<div>최후 생존 · <b style="color:#8fe0ff">' + esc(win ? win.who : '?') + '</b></div>' +
      (rows ? '<ol>' + rows + '</ol>' : '') +
      '<button type="button" class="again">로비로 (새 방)</button><button type="button" class="close" style="background:rgba(255,255,255,.12);color:#fff;margin-left:8px">닫기</button></div>';
    w.querySelector('.again').onclick = function () { location.reload(); };
    w.querySelector('.close').onclick = function () { w.remove(); };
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
    '<div class="vrow" id="kavoice"></div>' +
    '<button type="button" class="go" disabled><i class="bar"></i><span>로딩 0%</span></button>' +
    '<div class="acct"></div><div class="net" id="tdnet"></div><div class="board"></div><a class="muted" href="stats.html" target="_blank" rel="noopener" style="color:#b9a98c">📊 모두의 플레이 통계 보기</a>' +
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
  initVoice();
  netBoot();
})();
/* 📈 이용률 기록(2026-12-15 · 사장님 전용 통계 usage_dash.html) — 게임 화면을 열면 ../usage.js 가 봇에 한 줄 보낸다. 실패해도 게임과 무관 */
(function(){try{var s=document.createElement('script');s.src='../usage.js?v=20261216c';s.async=true;s.setAttribute('data-g','td');document.head.appendChild(s);}catch(e){}})();

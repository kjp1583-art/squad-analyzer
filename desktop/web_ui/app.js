/* ─────────────────────────────────────────────────────────────
   스쿼드해체분석기 · 일반 모드(웹 UI) 스크립트
   - 두뇌(파이썬)는 그대로. 이 파일은 상태를 받아 그리기만 한다.
   - 상태는 1초마다 window.pywebview.api.get_state() 로 받는다(폴링 — 창이 숨으면 쉰다).
   - pywebview 없이 브라우저로 열면 demo_state.json 으로 미리보기(디자인 확인용).
   ───────────────────────────────────────────────────────────── */
(() => {
  'use strict';

  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.prototype.slice.call(r.querySelectorAll(s));

  const SITE = 'https://kjp1583-art.github.io/squad-analyzer/';
  const DRAFT_TOOL = 'https://auc-gg.up.railway.app/?tab=draft-tool';

  // 🎮 [아리 요청 8] 리그 오브 레전드 공식 포지션 아이콘(CommunityDragon rcp-fe-lol-static-assets position-*.svg) —
  //   원본 도형 그대로 두고 fill 만 currentColor 로 바꿔 팀 색(다크·라이트 테마)을 따라간다.
  const ROLE_SVG = {
    TOP: '<svg viewBox="0 0 34 34" aria-hidden="true"><path opacity="0.5" fill="currentColor" fill-rule="evenodd" d="M21,14H14v7h7V14Zm5-3V26L11.014,26l-4,4H30V7.016Z"/><polygon fill="currentColor" points="4 4 4.003 28.045 9 23 9 9 23 9 28.045 4.003 4 4"/></svg>',
    JUNGLE: '<svg viewBox="0 0 34 34" aria-hidden="true"><path fill="currentColor" fill-rule="evenodd" d="M25,3c-2.128,3.3-5.147,6.851-6.966,11.469A42.373,42.373,0,0,1,20,20a27.7,27.7,0,0,1,1-3C21,12.023,22.856,8.277,25,3ZM13,20c-1.488-4.487-4.76-6.966-9-9,3.868,3.136,4.422,7.52,5,12l3.743,3.312C14.215,27.917,16.527,30.451,17,31c4.555-9.445-3.366-20.8-8-28C11.67,9.573,13.717,13.342,13,20Zm8,5a15.271,15.271,0,0,1,0,2l4-4c0.578-4.48,1.132-8.864,5-12C24.712,13.537,22.134,18.854,21,25Z"/></svg>',
    MIDDLE: '<svg viewBox="0 0 34 34" aria-hidden="true"><path opacity="0.5" fill="currentColor" fill-rule="evenodd" d="M30,12.968l-4.008,4L26,26H17l-4,4H30ZM16.979,8L21,4H4V20.977L8,17,8,8h8.981Z"/><polygon fill="currentColor" points="25 4 4 25 4 30 9 30 30 9 30 4 25 4"/></svg>',
    BOTTOM: '<svg viewBox="0 0 34 34" aria-hidden="true"><path opacity="0.5" fill="currentColor" fill-rule="evenodd" d="M13,20h7V13H13v7ZM4,4V26.984l3.955-4L8,8,22.986,8l4-4H4Z"/><polygon fill="currentColor" points="29.997 5.955 25 11 25 25 11 25 5.955 29.997 30 30 29.997 5.955"/></svg>',
    UTILITY: '<svg viewBox="0 0 34 34" aria-hidden="true"><path fill="currentColor" fill-rule="evenodd" d="M26,13c3.535,0,8-4,8-4H23l-3,3,2,7,5-2-3-4h2ZM22,5L20.827,3H13.062L12,5l5,6Zm-5,9-1-1L13,28l4,3,4-3L18,13ZM11,9H0s4.465,4,8,4h2L7,17l5,2,2-7Z"/></svg>',
    NONE: '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="8"/><path d="M12 8v8"/></svg>',
  };
  const TOOL_SVG = {
    copy: '<svg viewBox="0 0 24 24"><rect x="9" y="9" width="11" height="11" rx="2"/><path d="M6 15V6a2 2 0 0 1 2-2h9"/></svg>',
    search: '<svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="M16.5 16.5 21 21"/></svg>',
    share: '<svg viewBox="0 0 24 24"><path d="M5 12h11"/><path d="M12 6l6 6-6 6"/></svg>',
  };
  const SYNERGY_ICO = {
    flame: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><path d="M12 3c3 4 5 6 5 9a5 5 0 0 1-10 0c0-2 1-3 2-4 0 2 1 3 2 3 0-3 1-6 1-8z"/></svg>',
    warn: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><path d="M12 4 2.5 20h19L12 4z"/><path d="M12 10v4"/><circle cx="12" cy="17" r=".8" fill="currentColor"/></svg>',
    swords: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><path d="M4 4l7 7M20 4l-7 7"/><path d="M4 4h3v3M20 4h-3v3"/><path d="M8 20l4-4 4 4"/><path d="M12 16v-4"/></svg>',
  };

  // 테마 견본 — theme.py 의 THEMES 와 같은 키
  // (bg/bar/card/line 은 데모 미리보기용 근사값 — 실제 값은 파이썬 theme.py 토큰이 내려온다)
  const THEMES = [
    { key: 'default', label: '기본', bg: '#11131a', bar: '#171a23', card: '#1b1f2b', raised: '#212636', text: '#e7eaf3', sub: '#9aa3b8', mut: '#7d869c', line: '#2a3042', lineStrong: '#3a4056', accent: '#e0a437', accentH: '#f0c05a', a: '#16243f', b: '#3a1c25' },
    { key: 'ocean', label: '오션 블루', bg: '#0e1a2e', bar: '#13223b', card: '#172a46', raised: '#1f3556', text: '#eaf2ff', sub: '#a6badb', mut: '#8ea3c6', line: '#27405f', lineStrong: '#36557e', accent: '#4da3ff', accentH: '#7bbcff', a: '#173462', b: '#40203a' },
    { key: 'purple', label: '퍼플 나이트', bg: '#141022', bar: '#1b1530', card: '#211a3a', raised: '#2b2249', text: '#eee9fc', sub: '#ada3cf', mut: '#958bb6', line: '#352a52', lineStrong: '#4a3d6e', accent: '#b483ff', accentH: '#c9a3ff', a: '#1d2350', b: '#421c3d' },
    { key: 'emerald', label: '에메랄드', bg: '#0c1513', bar: '#111e1b', card: '#152621', raised: '#1c322b', text: '#e6f4ee', sub: '#9bbdb0', mut: '#82a497', line: '#233a32', lineStrong: '#315246', accent: '#34d399', accentH: '#62e3b2', a: '#132c40', b: '#38201f' },
    { key: 'sunset', label: '선셋 코랄', bg: '#191213', bar: '#21181a', card: '#2a1e1f', raised: '#362728', text: '#f8ede8', sub: '#c9b0a8', mut: '#ad958e', line: '#3f2d2d', lineStrong: '#584240', accent: '#ff7d5c', accentH: '#ff9d83', a: '#1c2541', b: '#441f22' },
    { key: 'light', label: '라이트', bg: '#eef1f6', bar: '#f8f9fc', card: '#ffffff', raised: '#e2e7f0', text: '#1b2232', sub: '#4a5468', mut: '#586276', line: '#d3d9e4', lineStrong: '#b4bccc', accent: '#2f63dc', accentH: '#2550b8', blue: '#3a73e8', blueBg: '#e2ebff', blueFg: '#1b4cbf', blueSoft: '#f1f5ff', red: '#e84057', redBg: '#ffe4e9', redFg: '#b12238', redSoft: '#fff2f4', gold: '#a0650f', green: '#137f51', warn: '#a85d00', cyan: '#0a7381', purple: '#8a5cd6', a: '#e2ebff', b: '#ffe4e9' },
    { key: 'image', label: '내 이미지', bg: '#101725', bar: '#161f2e', card: '#182233', line: '#2a3042', a: '#182233', b: '#281a20' },
  ];
  const ACCENTS = ['#e0a437', '#3a73e8', '#39c7d6', '#2bb177', '#8a5cd6', '#e84057', '#ff8f5c', '#f0c05a'];
  const VIDEOS = { src: 'assets/ahri.mp4', poster: 'assets/ahri_poster.jpg' };
  // 🎙 보이스 팩 → 미리듣기 폴더(desktop/voice_<팩>/brief). index.html 기준 상위(../)에 있다.
  const VOICE_DIRS = { default: 'voice_default', ari: 'voice_ari', hee: 'voice_hee', winter: 'voice_winter' };
  const VOICE_PREVIEW_FILE = 'brief/01_우리탑_3연승.mp3';
  const DEMO_DEFAULTS = {
    theme: 'default', accent: '', opacity: 78, glow: 70, fontScale: 100,
    animation: true, sideArt: false, posView: true, voicePack: 'default', voiceVolume: 100,
  };

  const S = {
    started: false,
    bridge: null,
    demo: false,
    anim: true,
    sideArt: false,
    timer: 0,
    inflight: false,
    snap: null,
    sig: {},
    drawerOpen: false,
    voiceAudio: null,
    voicePlaying: '',
  };

  // ── 작은 도우미 ─────────────────────────────────────────────
  const esc = (s) => String(s == null ? '' : s);
  const setText = (el, t) => { if (el && el.textContent !== t) el.textContent = t; };
  const show = (el, on) => { if (el) el.hidden = !on; };

  function toast(msg, ms = 2600) {
    const el = $('#toast');
    if (!el) return;
    el.textContent = msg;
    el.hidden = false;
    clearTimeout(toast._t);
    toast._t = setTimeout(() => { el.hidden = true; }, ms);
  }

  function themeVars(t) {
    if (!t) return;
    const sig = JSON.stringify(t);
    if (themeVars._sig === sig) return;      // 1초 폴링마다 스타일 재계산하지 않는다
    themeVars._sig = sig;
    const root = document.documentElement.style;
    const map = {
      '--bg': t.bg, '--bg-bar': t.bgBar, '--card': t.card, '--raised': t.raised,
      '--text': t.text, '--sub': t.sub, '--mut': t.mut, '--line': t.line, '--line-strong': t.lineStrong,
      '--accent': t.accent, '--accent-h': t.accentH,
      '--blue': t.blue, '--blue-bg': t.blueBg, '--blue-fg': t.blueFg, '--blue-soft': t.blueSoft,
      '--red': t.red, '--red-bg': t.redBg, '--red-fg': t.redFg, '--red-soft': t.redSoft,
      '--gold': t.gold, '--green': t.green, '--warn': t.warn, '--cyan': t.cyan, '--purple': t.purple,
    };
    Object.keys(map).forEach((k) => { if (map[k]) root.setProperty(k, map[k]); });
    root.setProperty('--op', String((t.opacity == null ? 78 : t.opacity) / 100));
    root.setProperty('--glow', String(t.glow == null ? 0.7 : t.glow));
    root.setProperty('--fs', String(t.fontScale == null ? 1 : t.fontScale));
    // 라이트 테마면 네이티브 컨트롤(스크롤바·입력)도 밝게 — 배경 밝기로 판단한다.
    const light = isLightHex(t.bg);
    document.documentElement.style.colorScheme = light ? 'light' : 'dark';
    document.documentElement.setAttribute('data-light', light ? '1' : '0');
  }

  function isLightHex(hex) {
    const m = /^#?([0-9a-fA-F]{6})$/.exec(String(hex || '').trim());
    if (!m) return false;
    const n = parseInt(m[1], 16);
    const r = (n >> 16) & 255, g = (n >> 8) & 255, b = n & 255;
    return (0.2126 * r + 0.7152 * g + 0.0722 * b) > 150;
  }

  function applyDemoTheme(t) {
    if (!t) return;
    const root = document.documentElement.style;
    const map = { bg: '--bg', bar: '--bg-bar', card: '--card', raised: '--raised',
      text: '--text', sub: '--sub', mut: '--mut', line: '--line', lineStrong: '--line-strong',
      accent: '--accent', accentH: '--accent-h',
      blue: '--blue', blueBg: '--blue-bg', blueFg: '--blue-fg', blueSoft: '--blue-soft',
      red: '--red', redBg: '--red-bg', redFg: '--red-fg', redSoft: '--red-soft',
      gold: '--gold', green: '--green', warn: '--warn', cyan: '--cyan', purple: '--purple' };
    Object.keys(map).forEach((k) => { if (t[k]) root.setProperty(map[k], t[k]); });
    const light = isLightHex(t.bg);
    document.documentElement.style.colorScheme = light ? 'light' : 'dark';
    document.documentElement.setAttribute('data-light', light ? '1' : '0');
  }

  // ── 슬롯 뼈대(한 번만 만든다) ─────────────────────────────
  function buildSlot(side, pos, idx) {
    const el = document.createElement('div');
    el.className = 'slot is-empty';
    el.dataset.side = side;
    el.dataset.pos = pos;
    el.innerHTML = `
      <div class="role" data-role><span data-role-label>${pos}</span></div>
      <div class="body">
        <div class="name-row">
          <span class="name" data-name>대기 중...</span>
          <span class="ping off" data-ping></span>
          <span class="tag" data-tag hidden></span>
        </div>
        <div class="sub" data-sub>소환사를 정찰하고 있습니다.</div>
        <div class="champs" data-champs></div>
      </div>
      <div class="tools">
        <button class="tool" data-tool="copy" title="아이디 복사" disabled>${TOOL_SVG.copy}</button>
        <button class="tool" data-tool="search" title="전적 검색" disabled>${TOOL_SVG.search}</button>
        <button class="tool" data-tool="share" title="상대팀 멀티서치" disabled>${TOOL_SVG.share}</button>
      </div>
      <div class="wrline"><i data-wr></i></div>`;
    const role = $('[data-role]', el);
    role.innerHTML = ROLE_SVG[pos] || ROLE_SVG.NONE;
    const lbl = document.createElement('span');
    lbl.textContent = { TOP: 'TOP', JUNGLE: 'JUNGLE', MIDDLE: 'MID', BOTTOM: 'ADC', UTILITY: 'SUPPORT', NONE: '' }[pos] || '';
    role.appendChild(lbl);
    return el;
  }

  function posLabel(pos) {
    return { TOP: '탑', JUNGLE: '정글', MIDDLE: '미드', BOTTOM: '원딜', UTILITY: '서폿', NONE: '선택' }[pos] || '선택';
  }
  const POS_ORDER = ['TOP', 'JUNGLE', 'MIDDLE', 'BOTTOM', 'UTILITY'];

  function ensureSlots(side) {
    const box = side === 'blue' ? $('#blueSlots') : $('#redSlots');
    if (!box) return [];
    if (box.children.length !== 5) {
      box.innerHTML = '';
      POS_ORDER.forEach((pos) => box.appendChild(buildSlot(side, pos, 0)));
    }
    return Array.prototype.slice.call(box.children);
  }

  function champChips(list, kind) {
    if (!list || !list.length) return '';
    const items = list.slice(0, 5).map((c) => {
      const tip = c.count != null ? `${c.name} · ${c.count}판`
        : (c.wr != null ? `${c.name} · 승률 ${c.wr}%` : c.name);
      if (c.icon) return `<img class="champ-ico" src="${c.icon}" alt="${esc(tip)}" title="${esc(tip)}" loading="lazy">`;
      return `<span class="champ-txt" title="${esc(tip)}">${esc(c.name)}</span>`;
    }).join('');
    return `<span class="lbl">${kind}</span>${items}`;
  }

  function renderSlot(el, slot) {
    if (!el || !slot) return;
    const sig = JSON.stringify(slot);
    if (el._sig === sig) return;
    el._sig = sig;

    el.classList.toggle('is-empty', !!slot.empty);
    setText($('[data-name]', el), slot.name || '대기 중...');
    const ping = $('[data-ping]', el);
    if (ping) ping.classList.toggle('off', !!slot.empty);
    const tag = $('[data-tag]', el);
    if (tag) {
      const t = slot.empty ? '' : (slot.posTag || '');
      tag.textContent = t ? `[${t}]` : '';
      tag.hidden = !t;
    }
    const sub = $('[data-sub]', el);
    if (sub) {
      let line;
      if (slot.empty) line = slot.sub || '소환사를 정찰하고 있습니다.';
      else {
        const bits = [];
        if (slot.records) bits.push(slot.records);
        if (slot.tierLabel && slot.tier !== 'UNRANKED') bits.push(`${slot.tierLabel} ${slot.lp}LP`);
        if (slot.power != null) bits.push(`⚔${slot.power}`);
        if (slot.streak >= 3) bits.push(`🔥${slot.streak}연승`);
        line = bits.join('  ·  ') || '기록 없음';
      }
      setText(sub, line);
    }
    const champs = $('[data-champs]', el);
    if (champs) {
      const html = slot.empty ? '' : (champChips(slot.most, '모스트') + champChips(slot.op, '고승률'));
      if (champs._html !== html) { champs.innerHTML = html; champs._html = html; }
    }
    const wr = $('[data-wr]', el);
    if (wr) {
      const pct = slot.empty ? 0 : Math.max(0, Math.min(100, slot.wr == null ? 0 : slot.wr));
      wr.style.width = pct + '%';
    }
    $$('.tool', el).forEach((b) => {
      const kind = b.dataset.tool;
      b.disabled = !!slot.empty || (kind === 'share' && !slot.name);
      b.dataset.name = slot.empty ? '' : (slot.name || '');
    });
  }

  function renderTeam(side, team) {
    const slots = ensureSlots(side);
    (team.slots || []).forEach((slot, i) => renderSlot(slots[i], slot));
    setText($(side === 'blue' ? '#blueBan' : '#redBan'), team.ban || '자유 밴');
    const wr = team.winRate == null ? null : team.winRate;
    const fill = $(side === 'blue' ? '#blueWrFill' : '#redWrFill');
    if (fill) fill.style.width = (wr == null ? 0 : Math.max(0, Math.min(100, wr))) + '%';
    setText($(side === 'blue' ? '#blueWrNum' : '#redWrNum'), wr == null ? '-' : wr + '%');
  }

  function renderSynergy(key, card) {
    const map = { good: 'synGood', bad: 'synBad', nemesis: 'synNemesis' };
    const el = document.getElementById(map[key] || '');
    if (!el || !card) return;
    const pill = $('.pill', el);
    const box = $('.syn-lines', el);
    const sig = JSON.stringify(card);
    if (el._sig === sig) return;
    el._sig = sig;
    el.classList.toggle('calm', !!card.quiet);
    setText(pill, card.pill || (card.quiet ? '평온' : '주의'));
    if (box) {
      box.innerHTML = (card.lines && card.lines.length ? card.lines : ['- 특이사항 없음'])
        .map((l) => `<p>${esc(l)}</p>`).join('');
    }
  }

  function renderBubble(text) {
    const p = $('#bubbleText');
    if (!p) return;
    const t = (text || '').trim() || '소환사를 정찰하고 있습니다...';
    if (p.textContent !== t) {
      p.textContent = t;
      p.scrollTop = 0;
    }
  }

  // ── 레이더 ─────────────────────────────────────────────────
  function renderRadar(radar) {
    const svgGrid = $('#radarGrid');
    const labels = $('#radarLabels');
    if (!svgGrid || !radar) return;
    const cx = 110, cy = 96, R = 62;
    const n = 5;
    const ang = (i) => (-90 + i * 360 / n) * Math.PI / 180;
    const pt = (i, r) => [cx + Math.cos(ang(i)) * r, cy + Math.sin(ang(i)) * r];

    if (!svgGrid._built) {
      let g = '';
      [0.25, 0.5, 0.75, 1].forEach((k) => {
        const pts = [];
        for (let i = 0; i < n; i++) pts.push(pt(i, R * k).map((v) => v.toFixed(1)).join(','));
        g += `<polygon points="${pts.join(' ')}"></polygon>`;
      });
      for (let i = 0; i < n; i++) {
        const [x, y] = pt(i, R);
        g += `<line x1="${cx}" y1="${cy}" x2="${x.toFixed(1)}" y2="${y.toFixed(1)}"></line>`;
      }
      svgGrid.innerHTML = g;
      svgGrid._built = true;
    }
    if (!labels._built && radar.labels) {
      labels.innerHTML = radar.labels.map((name, i) => {
        const [x, y] = pt(i, R + 15);
        return `<text x="${x.toFixed(1)}" y="${y.toFixed(1)}">${esc(name)}</text>`;
      }).join('');
      labels._built = true;
    }

    const max = radar.max || 12;
    const shape = (vals) => {
      let any = false;
      const pts = (vals || []).map((v, i) => {
        if (v == null) return null;
        any = true;
        const r = R * Math.max(0.06, Math.min(1, v / max));
        return pt(i, r).map((x) => x.toFixed(1)).join(',');
      });
      if (!any) return '';
      // 값이 없는 축은 이웃 값으로 이어 그린다(구멍 뚫린 오각형 방지)
      const filled = pts.map((p, i) => p || pts[(i + 1) % pts.length] || pts[(i + pts.length - 1) % pts.length] || `${cx},${cy}`);
      return filled.join(' ');
    };
    const b = shape(radar.blue);
    const r = shape(radar.red);
    const pb = $('#radarBlue');
    const pr = $('#radarRed');
    if (pb) { pb.setAttribute('points', b); pb.style.opacity = b ? 1 : 0; }
    if (pr) { pr.setAttribute('points', r); pr.style.opacity = r ? 1 : 0; }
  }

  // ── 상태 반영 ───────────────────────────────────────────────
  function render(snap) {
    if (!snap || snap.ok === false) return;
    S.snap = snap;
    const app = snap.app || {};
    setText($('#appVersion'), app.version ? 'v' + app.version : '');
    document.title = '스쿼드해체분석기' + (app.version ? ' [v' + app.version + ']' : '');
    setText($('#lcuStatus'), app.status || '');
    const dot = $('#lcuDot');
    if (dot) {
      dot.classList.remove('idle', 'warn');
      if (app.phase === 'OFFLINE' || app.phase === 'IDLE') dot.classList.add('idle');
      if (app.phase === 'CHAMPSELECT') dot.classList.add('warn');
    }
    setText($('#banLine'), app.bans && app.bans.trim() ? app.bans : '🚫 10밴 현황: 대기 중');

    renderTeam('blue', snap.teams && snap.teams.blue || {});
    renderTeam('red', snap.teams && snap.teams.red || {});
    const syn = snap.synergy || {};
    renderSynergy('good', syn.good);
    renderSynergy('bad', syn.bad);
    renderSynergy('nemesis', syn.nemesis);
    renderBubble((snap.briefing && snap.briefing.text) || '');
    renderRadar(snap.radar);
    if (snap.theme) themeVars(snap.theme);
    if (snap.settings) syncControls(snap.settings);
  }

  // ── 설정 UI ─────────────────────────────────────────────────
  function buildSwatches() {
    const box = $('#swatches');
    if (!box || box._built) return;
    box.innerHTML = THEMES.map((t) => `
      <button class="swatch" data-theme="${t.key}" title="${t.label}">
        <span class="pv" style="background:${t.bg}">
          <i class="bar" style="background:${t.bar}"></i>
          <i class="a" style="background:${t.a}"></i>
          <i class="b" style="background:${t.b}"></i>
        </span>
        <span class="nm">${t.label}</span>
      </button>`).join('');
    box._built = true;
    box.addEventListener('click', (e) => {
      const b = e.target.closest('[data-theme]');
      if (!b) return;
      if (!S.bridge) {                        // 미리보기(브라우저) — 고른 테마 느낌만 즉시 보여 준다
        const t = THEMES.find((x) => x.key === b.dataset.theme);
        if (t) {
          applyDemoTheme(t);
          if (S.settings) S.settings.theme = t.key;
          syncControls(S.settings);
        }
      }
      savePatch({ theme: b.dataset.theme });
    });
  }

  function buildAccentChips() {
    const box = $('#accentChips');
    if (!box || box._built) return;
    box.innerHTML = ACCENTS.map((c) => `<button data-accent="${c}" style="background:${c}" title="${c}"></button>`).join('');
    box._built = true;
    box.addEventListener('click', (e) => {
      const b = e.target.closest('[data-accent]');
      if (b) savePatch({ web_accent: b.dataset.accent });
    });
  }

  function mark(on, sel, attr) {
    $$(sel).forEach((b) => b.classList.toggle('on', b.getAttribute(attr) === String(on)));
  }

  function syncControls(st) {
    S.settings = st;
    // 아리 일러스트 (기본 꺼짐)
    setSideArt(!!st.sideArt, false);
    // 애니메이션
    const anim = !!st.animation;
    setAnim(anim, false);
    const cb = $('#setAnim');
    if (cb) cb.checked = anim;
    // 모드
    mark(st.uiMode || 'web', '#modeSeg button', 'data-mode');
    // 테마
    $$('#swatches .swatch').forEach((b) => b.classList.toggle('on', b.dataset.theme === (st.theme || 'default')));
    // 포인트 컬러
    const acc = (st.accent || '').toLowerCase();
    const inp = $('#setAccent');
    if (inp) {
      // 빈 값(테마 기본색)이면 지금 테마의 --accent 를 보여 준다 — 기본값 복원 뒤에도 색칸이 실제와 맞게
      const cur = (getComputedStyle(document.documentElement).getPropertyValue('--accent') || '').trim();
      inp.value = acc || cur || '#e0a437';
    }
    $$('#accentChips button').forEach((b) => b.classList.toggle('on', b.dataset.accent.toLowerCase() === acc));
    // 슬라이더
    const op = $('#setOpacity'), gl = $('#setGlow'), fs = $('#setFont');
    if (op && document.activeElement !== op) { op.value = st.opacity; setText($('#opOut'), st.opacity + '%'); }
    if (gl && document.activeElement !== gl) { gl.value = st.glow; setText($('#glowOut'), st.glow + '%'); }
    if (fs && document.activeElement !== fs) { fs.value = st.fontScale; setText($('#fsOut'), st.fontScale + '%'); }
    const vv = $('#setVoiceVol');
    let vol = st.voiceVolume != null ? st.voiceVolume : 100;
    if (vv && document.activeElement !== vv) { vv.value = vol; setText($('#voiceVolOut'), vol + '%'); }
    else if (vv) { vol = Number(vv.value); st.voiceVolume = vol; setText($('#voiceVolOut'), vol + '%'); }
    if (S.voiceAudio) { S.voiceAudio.volume = Math.max(0, Math.min(1, Number(vol) / 100)); S.voiceAudio.muted = Number(vol) <= 0; }
    // 포지션 뷰 / 보이스
    mark(st.posView ? 1 : 0, '#posSeg button', 'data-pos');
    mark(st.voicePack || 'default', '#voiceSeg button', 'data-voice');
    const tab = $('#posViewTab');
    if (tab) tab.textContent = st.posView ? '포지션별' : '전체라인';
  }

  function setAnim(on, persist = true) {
    on = !!on;
    if (S.animReady && S.anim === on) {       // 이미 그 상태 — 영상 play/pause 를 매 초 반복하지 않는다
      if (persist) savePatch({ web_animation: on });
      return;
    }
    S.anim = on;
    S.animReady = true;
    document.documentElement.setAttribute('data-anim', on ? 'on' : 'off');
    const btn = $('#animToggle');
    if (btn) btn.setAttribute('aria-pressed', on ? 'true' : 'false');
    setText($('#animLabel'), on ? '애니메이션' : '정지');
    playVideo(on && S.sideArt);              // 일러스트가 꺼져 있으면 영상은 늘 멈춤
    if (persist) savePatch({ web_animation: !!on });
  }

  // 아리 일러스트 배경 — 기본은 꺼짐(오른쪽 패널이 깔끔한 단색 배경). 켜면 영상이 재생된다.
  function setSideArt(on, persist = true) {
    on = !!on;
    S.sideArt = on;
    const art = $('#sideArt');
    const side = $('#side');
    if (art) art.hidden = !on;
    if (side) side.classList.toggle('no-art', !on);
    const cb = $('#setSideArt');
    if (cb) cb.checked = on;
    playVideo(on && S.anim);
    if (persist) savePatch({ web_side_art: on });
  }

  function playVideo(on) {
    const v = $('#ahriVideo');
    if (!v) return;
    if (on) { const p = v.play(); if (p && p.catch) p.catch(() => {}); }
    else { try { v.pause(); v.currentTime = 0; } catch (e) {} }
  }

  let patchTimer = 0;
  let patchQueue = {};
  function savePatch(patch) {
    Object.assign(patchQueue, patch);
    clearTimeout(patchTimer);
    patchTimer = setTimeout(flushPatch, 220);
    // 화면은 먼저 즉시 반영(체감 속도)
    if (patch.web_animation != null) setAnim(patch.web_animation, false);
    if (patch.web_accent) {
      document.documentElement.style.setProperty('--accent', patch.web_accent);
      document.documentElement.style.setProperty('--accent-h', patch.web_accent);
    }
    if (patch.web_opacity != null) document.documentElement.style.setProperty('--op', patch.web_opacity / 100);
    if (patch.web_glow != null) document.documentElement.style.setProperty('--glow', patch.web_glow / 100);
    if (patch.web_font_scale != null) document.documentElement.style.setProperty('--fs', patch.web_font_scale / 100);
    if (patch.voice_volume != null && S.voiceAudio) {
      const v = Math.max(0, Math.min(100, Number(patch.voice_volume)));
      S.voiceAudio.volume = v / 100;
      S.voiceAudio.muted = v <= 0;
    }
  }

  async function flushPatch() {
    const patch = patchQueue;
    patchQueue = {};
    if (!Object.keys(patch).length) return;
    if (!S.bridge) { toast('미리보기 모드 — 설정이 저장되지 않아요'); return; }
    try {
      const res = await S.bridge.apply_settings(patch);
      if (res && res.ok) {
        if (res.state) render(res.state);
        if (res.mode && res.mode.note) showModeNote(res.mode.note);
        else toast('설정을 저장했어요');
      } else if (res && res.error) {
        toast('설정을 저장하지 못했어요: ' + res.error);
      }
    } catch (e) {
      toast('설정 저장 실패: ' + e);
    }
  }

  function showModeNote(text) {
    const n = $('#modeNote');
    if (n) { n.textContent = text; n.hidden = false; }
    show($('#restartBtn'), true);
  }

  // ── 보이스 팩 미리듣기 · 볼륨 ─────────────────────────────────
  function voiceVolume() {
    const st = S.settings || {};
    const n = Number(st.voiceVolume != null ? st.voiceVolume : 100);
    return Math.max(0, Math.min(100, isNaN(n) ? 100 : n));
  }

  function voicePreviewUrl(pack) {
    const dir = VOICE_DIRS[pack] || VOICE_DIRS.default;
    return new URL('../' + dir + '/' + VOICE_PREVIEW_FILE, location.href).href;
  }

  function stopVoicePreview() {
    S.voicePlaying = '';
    if (S.voiceAudio) {
      try { S.voiceAudio.pause(); S.voiceAudio.currentTime = 0; } catch (e) {}
    }
    const btn = $('#voicePreviewBtn');
    if (btn) btn.textContent = '▶ 미리듣기';
  }

  function playVoicePreview(pack) {
    const p = VOICE_DIRS[pack] ? pack : ((S.settings && S.settings.voicePack) || 'default');
    try {
      if (!S.voiceAudio) S.voiceAudio = new Audio();
      const a = S.voiceAudio;
      try { a.pause(); } catch (e) {}
      a.preload = 'auto';
      a.src = voicePreviewUrl(p);
      const vol = voiceVolume();
      a.volume = vol / 100;
      a.muted = vol <= 0;
      S.voicePlaying = p;
      const pr = a.play();
      if (pr && pr.catch) pr.catch(() => { S.voicePlaying = ''; toast('미리듣기 음성을 재생하지 못했어요'); });
      const btn = $('#voicePreviewBtn');
      if (btn) btn.textContent = '▶ ' + ({ default: '기본(하윤)', ari: '아리', hee: 'Heeッ', winter: '겨울' }[p] || '미리듣기') + ' 미리듣기';
    } catch (e) {
      toast('미리듣기 음성을 재생하지 못했어요');
    }
  }

  // ── 기본값으로 돌아가기 ────────────────────────────────────────
  async function resetSettings() {
    stopVoicePreview();
    clearTimeout(patchTimer);
    patchQueue = {};
    if (S.bridge) {
      try {
        if (S.bridge.reset_settings) {
          const res = await S.bridge.reset_settings();
          if (res && res.ok) {
            if (res.state) render(res.state);
            toast('기본값으로 되돌렸어요');
          } else {
            toast('기본값으로 되돌리지 못했어요');
          }
          return;
        }
        const res = await S.bridge.apply_settings(Object.assign({}, DEMO_DEFAULTS));
        if (res && res.ok) { if (res.state) render(res.state); toast('기본값으로 되돌렸어요'); }
      } catch (e) {
        toast('기본값으로 되돌리지 못했어요: ' + e);
      }
      return;
    }
    // 미리보기(브라우저) — 화면만 기본값으로
    const t = THEMES.find((x) => x.key === 'default');
    applyDemoTheme(t);
    setAnim(true, false);
    setSideArt(false, false);
    const root = document.documentElement.style;
    root.setProperty('--op', '0.78'); root.setProperty('--glow', '0.7'); root.setProperty('--fs', '1');
    S.settings = Object.assign({}, S.settings || {}, DEMO_DEFAULTS);
    syncControls(S.settings);
    toast('기본값으로 되돌렸어요');
  }

  // ── 설정 서랍 열고 닫기 ─────────────────────────────────────
  function openDrawer() {
    S.drawerOpen = true;
    show($('#drawer'), true);
    show($('#drawerScrim'), true);
    buildSwatches();
    buildAccentChips();
    if (S.settings) syncControls(S.settings);
  }
  function closeDrawer() {
    S.drawerOpen = false;
    show($('#drawer'), false);
    show($('#drawerScrim'), false);
  }

  // ── 메뉴 동작 ───────────────────────────────────────────────
  async function nav(name) {
    const api = S.bridge;
    if (name === 'positions') {
      const next = !(S.settings && S.settings.posView);
      savePatch({ web_pos_view: next });
      if (S.settings) S.settings.posView = next;
      syncControls(S.settings || {});
      return;
    }
    if (name === 'squad') { openExternal(SITE); return; }
    if (name === 'draft') { openExternal(DRAFT_TOOL); return; }
    if (!api) { toast('미리보기 모드에서는 열 수 없어요'); return; }
    try {
      const res = await api.action(name);
      if (res && res.open) { openExternal(res.open); return; }
      if (res && res.donate) { showDonate(res.donate); return; }
      if (res && res.note) { toast(res.note, 3400); return; }
      if (res && res.ok === false && res.error) toast(res.error);
    } catch (e) { toast('실행하지 못했어요: ' + e); }
  }

  function openExternal(url) {
    if (S.bridge) { S.bridge.open_url(url); return; }
    window.open(url, '_blank');
  }

  function showDonate(info) {
    const box = document.createElement('div');
    box.className = 'drawer-scrim';
    box.style.display = 'flex';
    box.style.alignItems = 'center';
    box.style.justifyContent = 'center';
    box.innerHTML = `
      <div style="max-width:400px;width:92%;background:linear-gradient(180deg,#111a29,#0a0f1a);
        border:1px solid var(--line-strong);border-radius:16px;padding:20px 22px;box-shadow:0 24px 60px rgba(0,0,0,.6)">
        <h2 style="margin:0 0 8px;font-size:16px;color:var(--gold)">💝 후원하기</h2>
        <p style="margin:0 0 12px;font-size:12px;color:var(--sub);line-height:1.6">
          분석기·SQUAD.GG·디스코드 봇은 클랜원 한 명이 사비로 굴리고 있어요.<br>AI 비용·서버비에 그대로 들어갑니다. 부담 갖지 마세요 🙏</p>
        <div style="background:var(--raised);border:1px solid var(--line);border-radius:12px;padding:12px 14px">
          <div style="font-size:11px;color:var(--sub)">${esc(info.bank || '')}</div>
          <div style="font-size:21px;font-weight:800;letter-spacing:.5px">${esc(info.acct || '')}</div>
          <div style="font-size:11px;color:var(--sub)">예금주 ${esc(info.name || '')}</div>
        </div>
        <div style="display:flex;gap:8px;margin-top:14px">
          <button class="ghost" data-copy="acct">계좌번호 복사</button>
          <button class="ghost" data-copy="all">전체 복사</button>
          <button class="ghost" data-copy="close" style="margin-left:auto">닫기</button>
        </div>
      </div>`;
    document.body.appendChild(box);
    box.addEventListener('click', (e) => {
      const b = e.target.closest('[data-copy]');
      if (!b) { if (e.target === box) box.remove(); return; }
      const kind = b.dataset.copy;
      if (kind === 'close') { box.remove(); return; }
      const text = kind === 'all'
        ? `${info.bank || ''} ${info.acct || ''} ${info.name || ''}`
        : String(info.acct || '').replace(/-/g, '');
      if (S.bridge) S.bridge.copy_text(text);
      toast('복사했어요');
      setTimeout(() => box.remove(), 700);
    });
  }

  async function slotAction(name, kind, side) {
    const api = S.bridge;
    if (!api) return;
    if (kind === 'copy') {
      const r = await api.copy_text(name);
      toast(r && r.ok ? '아이디를 복사했어요' : '복사하지 못했어요');
      return;
    }
    if (kind === 'search') {
      const clean = name.replace(/^🤖\s*/, '').replace(/\s*봇$/, '');
      const riot = clean.includes('#') ? clean.split('#')[0].trim() + '-' + clean.split('#')[1].trim() : clean;
      openExternal('https://www.deeplol.gg/summoner/KR/' + encodeURIComponent(riot));
      return;
    }
    if (kind === 'share') {
      const team = (S.snap && S.snap.teams && S.snap.teams[side]) || {};
      const names = (team.slots || []).filter((s) => !s.empty)
        .map((s) => String(s.name).replace(/^🤖\s*/, '').split('#')[0].trim());
      if (names.length) openExternal('https://www.op.gg/multisearch/kr?summoners=' + encodeURIComponent(names.join(',')));
      else toast('정찰된 소환사가 없어요');
    }
  }

  // ── 부팅 ───────────────────────────────────────────────────
  async function boot() {
    if (S.started) return;
    S.started = true;
    const api = (window.pywebview && window.pywebview.api) || null;
    S.bridge = api;
    S.demo = !api;
    buildSwatches();
    buildAccentChips();

    if (api) {
      try {
        const r = await api.bootstrap();
        if (r && r.state) render(r.state);
      } catch (e) {
        console.error('bootstrap', e);
      }
      S.timer = setInterval(poll, 1000);
    } else {
      try {
        const q = new URLSearchParams(location.search);
        const file = q.get('demo') === 'full' ? 'demo_state_full.json' : 'demo_state.json';
        const res = await fetch(file, { cache: 'no-store' });
        const snap = await res.json();
        render(snap);
      } catch (e) {
        console.warn('demo 상태를 못 읽었어요', e);
      }
    }
  }

  async function poll() {
    if (!S.bridge || S.inflight || document.hidden) return;
    S.inflight = true;
    try {
      const st = await S.bridge.get_state();
      if (st) render(st);
    } catch (e) {
      /* 한 번 실패는 조용히 넘어간다 — 다음 초에 다시 */
    } finally {
      S.inflight = false;
    }
  }

  // ── 이벤트 연결 ─────────────────────────────────────────────
  function wire() {
    document.addEventListener('pywebviewready', boot);
    window.addEventListener('load', () => setTimeout(() => { if (!S.started) boot(); }, 600));

    $('#settingsBtn').addEventListener('click', openDrawer);
    $('#drawerClose').addEventListener('click', closeDrawer);
    $('#drawerScrim').addEventListener('click', closeDrawer);
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && S.drawerOpen) closeDrawer(); });

    $('#animToggle').addEventListener('click', () => setAnim(!S.anim, true));
    $('#setAnim').addEventListener('change', (e) => setAnim(e.target.checked, true));
    $('#setSideArt').addEventListener('change', (e) => setSideArt(e.target.checked, true));

    $('#modeSeg').addEventListener('click', (e) => {
      const b = e.target.closest('[data-mode]');
      if (!b) return;
      mark(b.dataset.mode, '#modeSeg button', 'data-mode');
      savePatch({ ui_mode: b.dataset.mode });
    });
    $('#restartBtn').addEventListener('click', () => {
      if (S.bridge) S.bridge.restart_app();
      toast('분석기를 다시 시작합니다...');
    });

    $('#posSeg').addEventListener('click', (e) => {
      const b = e.target.closest('[data-pos]');
      if (b) savePatch({ web_pos_view: b.dataset.pos === '1' });
    });
    $('#voiceSeg').addEventListener('click', (e) => {
      const b = e.target.closest('[data-voice]');
      if (!b) return;
      mark(b.dataset.voice, '#voiceSeg button', 'data-voice');
      savePatch({ voice_pack: b.dataset.voice, spell_voice_pack: 'ari' });
      if (S.settings) S.settings.voicePack = b.dataset.voice;
      playVoicePreview(b.dataset.voice);
    });
    const vpBtn = $('#voicePreviewBtn');
    if (vpBtn) vpBtn.addEventListener('click', () => {
      const on = $('#voiceSeg button.on');
      playVoicePreview((on && on.dataset.voice) || (S.settings && S.settings.voicePack) || 'default');
    });
    const resetBtn = $('#resetSettingsBtn');
    if (resetBtn) resetBtn.addEventListener('click', resetSettings);

    const bindRange = (id, key, out) => {
      const el = $(id);
      if (!el) return;
      el.addEventListener('input', () => {
        setText($(out), el.value + '%');
        const patch = {}; patch[key] = Number(el.value);
        savePatch(patch);
      });
    };
    bindRange('#setOpacity', 'web_opacity', '#opOut');
    bindRange('#setGlow', 'web_glow', '#glowOut');
    bindRange('#setFont', 'web_font_scale', '#fsOut');
    bindRange('#setVoiceVol', 'voice_volume', '#voiceVolOut');
    const vvEl = $('#setVoiceVol');
    if (vvEl) vvEl.addEventListener('input', () => {
      const n = Math.max(0, Math.min(100, Number(vvEl.value)));
      if (S.settings) S.settings.voiceVolume = n;
      if (S.voiceAudio) { S.voiceAudio.volume = n / 100; S.voiceAudio.muted = n <= 0; }
    });

    $('#setAccent').addEventListener('input', (e) => savePatch({ web_accent: e.target.value }));
    $('#accentReset').addEventListener('click', () => savePatch({ web_accent: '' }));

    $('#tabs').addEventListener('click', (e) => {
      const b = e.target.closest('[data-nav]');
      if (!b) return;
      nav(b.dataset.nav);
    });
    $$('[data-multi]').forEach((b) => b.addEventListener('click', () => {
      const side = b.dataset.multi;
      const team = (S.snap && S.snap.teams && S.snap.teams[side]) || {};
      const names = (team.slots || []).filter((s) => !s.empty)
        .map((s) => String(s.name).replace(/^🤖\s*/, '').split('#')[0].trim());
      if (names.length) openExternal('https://www.op.gg/multisearch/kr?summoners=' + encodeURIComponent(names.join(',')));
      else toast('정찰된 소환사가 없어요');
    }));

    ['blueSlots', 'redSlots'].forEach((id) => {
      const box = document.getElementById(id);
      if (!box) return;
      box.addEventListener('click', (e) => {
        const b = e.target.closest('[data-tool]');
        if (!b || b.disabled) return;
        slotAction(b.dataset.name || '', b.dataset.tool, id === 'blueSlots' ? 'blue' : 'red');
      });
    });

    $('#coupangCard').addEventListener('click', (e) => {
      e.preventDefault();
      openExternal('https://link.coupang.com/a/epBR4G2abY');
    });
  }

  wire();
})();

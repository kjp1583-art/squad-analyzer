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
  // [v84.45.31b FixCode-0149] 오버레이 독립 창 — 전체 UI 렌더 없이 상태만 전달
  const OVERLAY_MODE = /[?&]overlay=1/.test(location.search);
  function dispatchOverlay(snap) {
    try { window.dispatchEvent(new CustomEvent('squad:state', { detail: snap })); } catch (e) {}
  }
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
    // 🏗️ [16차 id 242] '내 이미지' 테마 색 칸은 뺐다 — 웹 UI 에는 배경 이미지 테마가 없어 늘 빈 칸이었다.
  ];
  const ACCENTS = ['#e0a437', '#3a73e8', '#39c7d6', '#2bb177', '#8a5cd6', '#e84057', '#ff8f5c', '#f0c05a'];
  const VIDEOS = { src: 'assets/ahri.mp4', poster: 'assets/ahri_poster.jpg' };
  // 🎙 보이스 팩 → 미리듣기 폴더(desktop/voice_<팩>/brief). index.html 기준 상위(../)에 있다.
  const VOICE_DIRS = { default: 'voice_default', ari: 'voice_ari', hee: 'voice_hee', winter: 'voice_winter' };
  const VOICE_PREVIEW_FILE = 'brief/01_우리탑_3연승.mp3';
  const DEMO_DEFAULTS = {
    theme: 'default', accent: '', opacity: 78, glow: 70, fontScale: 100,
    animation: true, sideArt: false, yuumiArt: false, ahriBgmPaused: false, yuumiBgmPaused: false, posView: true, voicePack: 'default', voiceVolume: 100,
    briefPreset: 'normal', minimapBrief: false, minimapInterval: 30,
    minimapVolume: 100, objBriefVolume: 100, startTab: 'auto', ghostOverlay: false, ghostOverlayTop: false, lolpsCard: true,
    briefCannon: true, briefCrab: true, briefGrub: true, briefHerald: true, briefBaron: true, briefDragon: true,
  };

  const S = {
    started: false,
    bridge: null,
    demo: false,
    anim: true,
    sideArt: false,
    yuumiArt: false,
    timer: 0,
    inflight: false,
    snap: null,
    sig: {},
    drawerOpen: false,
    helpOpen: false,  // [v84.43.11b FixCode-0112] 도움말 모달
    voiceAudio: null,
    voicePlaying: '',
    // 🖥 [아리 요청 1·2·3] 설정은 '미리보기 → 설정 저장' 두 단계. 서랍을 열 때의 저장본(savedSnapshot)과
    //   지금 서랍 안 초안(draft)을 비교해 dirty 를 판단한다.
    savedSnapshot: null,
    draft: null,
    dirty: false,
    warnOpen: false,
    previewTimer: 0,
    hideSynergy: false,
    hideRadar: false,
    ahriTierSession: null,   // [v84.42.24b FixCode-0083] 아리 모드 상단 토글은 저장 없이 이번 실행에서만 유지
    // [v84.43.03b FixCode-0104] 수동 포지션 변경 레이어(세션 42·43 A안 동결)
    lastLcuSnapshot: null, manualDirty: false, manualPosByKey: {}, manualSlots: null, frozenTeams: null,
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

  // ── 설정 미리보기 / 설정 저장 (🖥 아리 요청 1·2·3) ───────────────
  //   서랍 안에서 바꾼 값은 화면에만 먼저 반영하고(미리보기), 「설정 저장」을 눌러야 config.json 에 쓴다.
  const SETTING_FIELDS = ['theme', 'accent', 'opacity', 'glow', 'fontScale', 'animation',
                          'sideArt', 'yuumiArt', 'posView', 'voicePack', 'voiceVolume', 'briefPreset', 'displayPreset',
                          'minimapBrief', 'minimapInterval', 'minimapVolume', 'objBriefVolume',
                          'briefCannon', 'briefCrab', 'briefGrub', 'briefHerald', 'briefBaron', 'briefDragon',
                          'winPreset', 'startTab', 'ghostOverlay', 'ghostOverlayTop', 'lolpsCard', 'uiMode'];
  const FIELD_KEY = { theme: 'theme', accent: 'web_accent', opacity: 'web_opacity', glow: 'web_glow',
    fontScale: 'web_font_scale', animation: 'web_animation', sideArt: 'web_side_art', yuumiArt: 'web_yuumi_art',
    posView: 'web_pos_view', voicePack: 'voice_pack', voiceVolume: 'voice_volume',
    briefPreset: 'brief_preset', displayPreset: 'display_preset', minimapBrief: 'minimap_brief', minimapInterval: 'minimap_interval',
    minimapVolume: 'minimap_volume', objBriefVolume: 'obj_brief_volume',
    briefCannon: 'brief_cannon', briefCrab: 'brief_crab', briefGrub: 'brief_grub',
    briefHerald: 'brief_herald', briefBaron: 'brief_baron', briefDragon: 'brief_dragon',
    winPreset: 'win_preset',                 // 🖥 [21차 id 274-2] 창 크기 프리셋(tkinter 설정과 같은 키)
    startTab: 'web_start_tab',               // 🧭 [22차 id 275] 시작 시 오른쪽 화면 탭
    ghostOverlay: 'web_ghost_overlay', ghostOverlayTop: 'web_ghost_overlay_top',  // [v84.45.17b FixCode-0135]
    lolpsCard: 'show_lolps_card',  // [v84.46.04b FixCode-0161]
    uiMode: 'ui_mode' };
  // 🧭 [22차 id 275] 시작 탭 값 — 서버(ui_mode.START_TABS)와 같다. 'auto' = 마지막에 보던 탭.
  const START_TABS = ['auto', 'lobby', 'synergy', 'ghost', 'memo', 'none'];
  const KEY_FIELD = Object.keys(FIELD_KEY).reduce((m, k) => { m[FIELD_KEY[k]] = k; return m; }, {});

  // [v84.41.16b FixCode-0047] 설정창 5탭 — 필드별 소속 탭(미저장 점 표시용)
  const SET_TABS = ['screen', 'bgm', 'voice', 'display', 'advanced'];
  const FIELD_TAB = { theme: 'screen', accent: 'screen', opacity: 'screen', glow: 'screen', fontScale: 'screen',
    animation: 'screen', winPreset: 'screen', uiMode: 'screen', sideArt: 'bgm', yuumiArt: 'bgm',
    voicePack: 'voice', voiceVolume: 'voice', briefPreset: 'voice', minimapBrief: 'voice',
    minimapInterval: 'voice', minimapVolume: 'voice', objBriefVolume: 'voice',
    briefCannon: 'voice', briefCrab: 'voice', briefGrub: 'voice',
    briefHerald: 'voice', briefBaron: 'voice', briefDragon: 'voice',
    posView: 'display', displayPreset: 'display', startTab: 'display', ghostOverlay: 'display', ghostOverlayTop: 'display', lolpsCard: 'display' };
  function selectSetTab(name) {
    if (SET_TABS.indexOf(name) < 0) name = 'screen';
    S.setTab = name;
    try { localStorage.setItem('sa-set-tab', name); } catch (e) {}
    document.querySelectorAll('[data-set-tab-btn]').forEach((b) => {
      const on = b.dataset.setTabBtn === name;
      b.classList.toggle('on', on); b.setAttribute('aria-selected', on ? 'true' : 'false');
    });
    document.querySelectorAll('[data-set-tab]').forEach((el) => {
      el.classList.toggle('tab-on', el.dataset.setTab === name);
    });
  }

  function settingsOf() {
    return (S.snap && S.snap.settings) || S.settings || {};
  }

  function settingsToDraft(st) {
    st = st || {};
    return {
      theme: st.theme || 'default',
      accent: String(st.accent || '').toLowerCase(),
      opacity: st.opacity == null ? 78 : Number(st.opacity),
      glow: st.glow == null ? 70 : Number(st.glow),
      fontScale: st.fontScale == null ? 100 : Number(st.fontScale),
      animation: !!st.animation,
      sideArt: !!st.sideArt,
      yuumiArt: !!st.yuumiArt,
      posView: st.posView !== false,
      voicePack: st.voicePack || 'default',
      voiceVolume: st.voiceVolume == null ? 100 : Number(st.voiceVolume),
      briefPreset: st.briefPreset === 'ahri' ? 'ahri' : 'normal',
      displayPreset: st.displayPreset === 'ahri' ? 'ahri' : 'yumi',   // [v84.38.02b #10]
      minimapBrief: !!st.minimapBrief,
      minimapInterval: st.minimapInterval == null ? 30 : Number(st.minimapInterval),
      minimapVolume: st.minimapVolume == null ? 100 : Number(st.minimapVolume),
      objBriefVolume: st.objBriefVolume == null ? 100 : Number(st.objBriefVolume),
      briefCannon: st.briefCannon !== false, briefCrab: st.briefCrab !== false,
      briefGrub: st.briefGrub !== false, briefHerald: st.briefHerald !== false,
      briefBaron: st.briefBaron !== false, briefDragon: st.briefDragon !== false,
      winPreset: st.winPreset || 'auto',       // 🖥 [21차 id 274-2] 창 크기 프리셋
      startTab: START_TABS.indexOf(st.startTab) >= 0 ? st.startTab : 'auto',   // 🧭 [22차 id 275]
      ghostOverlay: !!st.ghostOverlay, ghostOverlayTop: !!st.ghostOverlayTop,  // [v84.45.17b FixCode-0135]
      lolpsCard: st.lolpsCard !== false,  // [v84.46.04b FixCode-0161] 기본 켬
      uiMode: st.uiMode || 'web',
    };
  }

  function draftPatchOf(from, to) {        // 바뀐 값만 서버 키 이름으로 뽑는다
    const patch = {};
    SETTING_FIELDS.forEach((f) => {
      if (String(from[f]) !== String(to[f])) patch[FIELD_KEY[f]] = to[f];
    });
    return patch;
  }

  function isDirty() {
    if (!S.draft || !S.savedSnapshot) return false;
    return SETTING_FIELDS.some((f) => String(S.draft[f]) !== String(S.savedSnapshot[f]));
  }

  function updateDirtyUi() {
    S.dirty = isDirty();
    const btn = $('#saveSettingsBtn');
    if (btn) { btn.disabled = !S.dirty; btn.classList.toggle('is-dirty', S.dirty); }
    show($('#dirtyNote'), S.dirty);
    document.querySelectorAll('[data-set-tab-btn]').forEach((b) => {
      const dot = b.querySelector('.set-dot');
      if (!dot) return;
      const dirty = !!(S.draft && S.savedSnapshot && SETTING_FIELDS.some((f) =>
        FIELD_TAB[f] === b.dataset.setTabBtn && String(S.draft[f]) !== String(S.savedSnapshot[f])));
      dot.hidden = !dirty;
    });
  }

  // 화면 즉시 반영(파이썬 왕복을 기다리지 않는다 — 슬라이더·색을 끌 때 바로 보이도록)
  function applyLocalPreview(patch) {
    const root = document.documentElement.style;
    if (patch.web_accent) {
      root.setProperty('--accent', patch.web_accent);
      root.setProperty('--accent-h', patch.web_accent);
    }
    if (patch.web_opacity != null) root.setProperty('--op', patch.web_opacity / 100);
    if (patch.web_glow != null) root.setProperty('--glow', patch.web_glow / 100);
    if (patch.web_font_scale != null) root.setProperty('--fs', patch.web_font_scale / 100);
    if (patch.web_animation != null) setAnim(!!patch.web_animation, false);
    if (patch.web_side_art != null) setSideArt(!!patch.web_side_art, false);
    if (patch.web_yuumi_art != null) setYuumiArt(!!patch.web_yuumi_art, false);
    if (patch.voice_volume != null && S.voiceAudio) {
      const v = Math.max(0, Math.min(100, Number(patch.voice_volume)));
      S.voiceAudio.volume = v / 100;
      S.voiceAudio.muted = v <= 0;
    }
    if (patch.theme && !S.bridge) {          // 미리보기(브라우저)에서만 근사 색으로 보여 준다
      const t = THEMES.find((x) => x.key === patch.theme);
      if (t) applyDemoTheme(t);
    }
  }

  function setDraft(patch) {
    // [v84.41.7b 반려 보완] 아리·유미 일러스트 상호배타 — 초안에서도 반대 키를 함께 끈다.
    //   안 끄면 둘 다 true 로 저장돼 syncControls 가 매번 서로를 꺼 영상·BGM 이 0초로 리셋된다.
    patch = Object.assign({}, patch);
    if (patch.web_yuumi_art) patch.web_side_art = false;
    else if (patch.web_side_art) patch.web_yuumi_art = false;
    if (!S.draft) S.draft = settingsToDraft(settingsOf());
    const next = {};
    Object.keys(patch).forEach((k) => { const f = KEY_FIELD[k]; if (f) next[f] = patch[k]; });
    Object.assign(S.draft, next);
    applyLocalPreview(patch);
    syncControls(S.draft);                   // 서랍 안 표시(체크·마커·숫자)를 초안에 맞춘다
    updateDirtyUi();
    schedulePreview();
  }

  function schedulePreview() {
    clearTimeout(S.previewTimer);
    S.previewTimer = setTimeout(sendPreview, 220);
  }

  // 파이썬에 '미리보기'만 청한다(apply_settings(patch, false)) — config.json 은 건드리지 않는다.
  async function sendPreview() {
    if (!S.bridge || !S.drawerOpen || !S.draft) return;
    const patch = draftPatchOf(S.savedSnapshot, S.draft);
    delete patch.ui_mode;                    // 화면 모드는 저장할 때만(재시작 안내가 따라붙는다)
    if (!Object.keys(patch).length) return;
    try {
      const res = await S.bridge.apply_settings(patch, false);
      if (res && res.ok && res.state) {
        S.snap = res.state;
        if (res.state.theme) themeVars(res.state.theme);
        if (res.state.settings) { S.settings = res.state.settings; applyPanelVisibility(res.state.settings); }
      }
    } catch (e) { /* 미리보기 실패는 조용히 넘어간다 — 저장은 따로 한다 */ }
  }

  function showWarn(on) {
    S.warnOpen = !!on;
    show($('#closeWarn'), S.warnOpen);
  }

  function requestClose() {
    if (!S.drawerOpen) return;
    if (!isDirty()) { closeDrawer(); return; }
    showWarn(true);
  }

  // 「설정 저장」 — 바뀐 값만 apply_settings(patch, true) 로 보내 config.json 에 쓰게 한다.
  async function saveDraft(closeAfter) {
    const patch = draftPatchOf(S.savedSnapshot, S.draft || S.savedSnapshot);
    if (!Object.keys(patch).length) { updateDirtyUi(); if (closeAfter) closeDrawer(); return true; }
    if (!S.bridge) { toast('미리보기 모드 — 설정을 저장할 수 없어요'); return false; }
    const btn = $('#saveSettingsBtn');
    if (btn) btn.disabled = true;
    try {
      const res = await S.bridge.apply_settings(patch, true);
      if (res && res.ok) {
        if (res.state) render(res.state);
        S.savedSnapshot = settingsToDraft((res.state && res.state.settings) || S.draft);
        S.draft = Object.assign({}, S.savedSnapshot);
        updateDirtyUi();
        if (res.mode && res.mode.note) showModeNote(res.mode.note);
        toast('설정이 저장되었습니다');
        if (closeAfter) closeDrawer();
        return true;
      }
      toast('설정을 저장하지 못했어요' + (res && res.error ? ': ' + res.error : ''));
    } catch (e) {
      toast('설정 저장 실패: ' + e);
    }
    updateDirtyUi();
    return false;
  }

  // 「저장 안 하고 닫기」 — 저장된 스냅샷으로 화면을 되돌리고 닫는다.
  async function discardDraft() {
    const revert = draftPatchOf(S.draft || {}, S.savedSnapshot || {});
    showWarn(false);
    S.draft = Object.assign({}, S.savedSnapshot || {});
    closeDrawer();
    if (!Object.keys(revert).length) return;
    applyLocalPreview(revert);
    if (S.bridge) {
      try {
        const res = await S.bridge.apply_settings(revert, false);
        if (res && res.ok && res.state) render(res.state);
      } catch (e) { /* 다음 폴링이 저장본으로 다시 그린다 */ }
    }
    toast('저장하지 않고 닫았어요');
  }

  // ── 우측 패널 표시 (id 179: 숨기기 기능 제거 → 시너지 정보·라인 전투력 항상 펼쳐 보임) ──
  function applyPanelVisibility() {
    show($('#synGroup'), true);
    show($('#radarCard'), true);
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


  // ── [v84.43.03b FixCode-0104] 대기실 카드 포지션 수동 변경(세션 42·43 합의 A안) ──
  //   카드 포지션 클릭 → 6종 세로 메뉴(TOP·JUNGLE·MID·ADC·SUPPORT·NONE) → 선택 포지션으로 변경.
  //   수동 변경하면 LCU 대기실 정보·위치 동기화 중지(동결): 원본은 lastLcuSnapshot에 계속
  //   수신·보관하고 게임 시작/종료/방 해산 감지는 유지하되, 화면 카드 표기·위치는 동결본
  //   (frozenTeams + manualPosByKey 오버라이드)만 그린다. '후원하기' 옆 '초기화'는
  //   manualDirty일 때만 나타나고, 누르면 오버라이드 해제 + 최신 LCU 즉시 재렌더 후 사라진다.
  // [v84.43.15b FixCode-0116] 메뉴 라벨 영어화 — 카드 포지션 라벨 규격(TOP·JUNGLE·MID·ADC·SUPPORT)과 통일
  const POS_MENU = [['TOP', 'TOP'], ['JUNGLE', 'JUNGLE'], ['MIDDLE', 'MID'],
                    ['BOTTOM', 'ADC'], ['UTILITY', 'SUPPORT'], ['NONE', 'NONE']];
  function normPos(pos) {
    const p = String(pos || 'NONE').toUpperCase();
    return { MID: 'MIDDLE', SUPPORT: 'UTILITY', ADC: 'BOTTOM' }[p] || p;
  }
  // 선수 고유 키 — PUUID 우선, 없으면 공백·태그 정규화 Riot ID(슬롯 인덱스·표시 이름 단독 금지)
  function manualKeyOf(slot) {
    if (!slot || slot.empty) return '';
    const id = slot.puuid || slot.key || slot.summonerId || '';
    if (id) return String(id).toLowerCase();
    return String(slot.name || '').replace(/\s+/g, '').toLowerCase();
  }
  function effectivePos(slot) {
    const k = manualKeyOf(slot);
    if (k && Object.prototype.hasOwnProperty.call(S.manualPosByKey, k)) return S.manualPosByKey[k];
    return normPos(slot && slot.pos);
  }
  function cloneTeams(teams) {
    return JSON.parse(JSON.stringify(teams || {}));
  }
  function manualResetBtnSync() {
    const btn = $('#manualResetBtn');
    if (btn) btn.hidden = !S.manualDirty;
  }
  function renderManualTeams() {
    const teams = S.manualDirty && S.frozenTeams ? S.frozenTeams
      : (S.lastLcuSnapshot && S.lastLcuSnapshot.teams) || {};
    renderTeam('blue', teams.blue || {});
    renderTeam('red', teams.red || {});
    manualResetBtnSync();
  }
  // 수동 포지션 적용 — 동일 포지션 재선택은 no-op, 같은 팀 기존 점유자와는 맞바꾸기(swap),
  // '없음'은 중복 허용. 반환값: 실제 변경 여부.
  function applyManualPosition(side, key, newPos) {
    if (!key) return false;
    const teams = S.manualDirty && S.frozenTeams ? S.frozenTeams
      : (S.lastLcuSnapshot && S.lastLcuSnapshot.teams) || {};
    const slots = ((teams[side] || {}).slots || []).filter((s) => s && !s.empty);
    const mine = slots.find((s) => manualKeyOf(s) === key);
    if (!mine) return false;
    const oldPos = effectivePos(mine);
    const target = normPos(newPos);
    if (oldPos === target) return false;   // no-op — manualDirty로 전환하지 않는다
    if (!S.manualDirty) {
      S.frozenTeams = cloneTeams(teams);   // 동결 시작 — 이후 LCU 갱신은 카드에 덮어쓰지 않는다
      S.manualSlots = {
        blue: (((teams.blue || {}).slots) || []).map(manualKeyOf),
        red: (((teams.red || {}).slots) || []).map(manualKeyOf),
      };
    }
    if (target !== 'NONE') {
      const other = slots.find((s) => manualKeyOf(s) !== key && effectivePos(s) === target);
      if (other) S.manualPosByKey[manualKeyOf(other)] = oldPos;   // 맞바꾸기(swap)
    }
    S.manualPosByKey[key] = target;
    S.manualDirty = true;
    refreshManualDerived();   // [FixCode-0165] 파생값 재계산 후 전체 재렌더
    renderManualTeamsFull();
    return true;
  }
  // [v84.43.04b FixCode-0105] 카드 Drag&Drop — 03b 공용 수동 레이어 재사용.
  //   카드 스왑/빈 슬롯 이동은 frozenTeams 슬롯 순서와 manualSlots 키 배열만 갱신하고,
  //   포지션은 선수 따라가기(manualPosByKey 유지). 동일 슬롯·무효 드롭은 no-op이라
  //   manualDirty로 전환하지 않는다. 전 사용자 허용(proUser 가드 없음).
  function manualPadSlots(teams) {
    ['blue', 'red'].forEach((side) => {
      if (!teams[side]) teams[side] = {};
      const slots = teams[side].slots || (teams[side].slots = []);
      while (slots.length < 5) slots.push({ empty: true, pos: 'NONE' });
    });
    return teams;
  }
  // [v84.43.13b FixCode-0114] 단일 진실 공급원 — 카드·리스트 소속은 effectiveSlots()에서 파생.
  function effectiveSlots() {
    const teams = S.manualDirty && S.frozenTeams ? S.frozenTeams
      : (S.lastLcuSnapshot && S.lastLcuSnapshot.teams) || {};
    return { blue: ((teams.blue || {}).slots || []).slice(),
             red: ((teams.red || {}).slots || []).slice() };
  }
  function manualEnsureFrozen() {
    if (S.manualDirty && S.frozenTeams) return S.frozenTeams;
    const teams = (S.lastLcuSnapshot && S.lastLcuSnapshot.teams) || {};
    S.frozenTeams = manualPadSlots(cloneTeams(teams));            // 동결 시작(03b와 동일)
    S.manualSlots = {
      blue: (((teams.blue || {}).slots) || []).map(manualKeyOf),
      red: (((teams.red || {}).slots) || []).map(manualKeyOf),
    };
    while (S.manualSlots.blue.length < 5) S.manualSlots.blue.push('');
    while (S.manualSlots.red.length < 5) S.manualSlots.red.push('');
    return S.frozenTeams;
  }
  // 수동 변경 직후 팝업(리스트·레이더)도 같은 동결본을 보도록 즉시 알린다.
  function dispatchManualState() {
    if (!S.snap) return;
    const outSnap = (S.manualDirty && S.frozenTeams)
      ? Object.assign({}, S.snap, { teams: cloneTeams(S.frozenTeams) }) : S.snap;
    if (outSnap !== S.snap) {
      ['blue', 'red'].forEach((side) => {
        const t = outSnap.teams[side];
        if (t && t.slots) t.slots = t.slots.map((s) => (s && !s.empty
          ? Object.assign({}, s, { pos: effectivePos(s) }) : s));
      });
    }
    try { window.dispatchEvent(new CustomEvent('squad:state', { detail: outSnap })); } catch (e) {}
  }
  // [v84.47.03b FixCode-0165 세션 55] 플레이어 고유값으로 현재 위치를 찾는다.
  //   드래그 시작 때의 자리 번호만 믿으면 빠른 왕복·재렌더 뒤 다른 카드를 잡을 수 있다.
  function manualLocateByKey(key) {
    if (!key) return null;
    const eff = effectiveSlots();
    for (const side of ['blue', 'red']) {
      const idx = (eff[side] || []).findIndex(
        (s) => s && !s.empty && (manualKeyOf(s) === key
          || manualKeyOf({ name: s.name }) === key));
      if (idx >= 0) return { side, idx };
    }
    return null;
  }
  // [FixCode-0165] 스왑 뒤 파생값 재계산 — 슬롯 side·manualSlots 키 배열을
  //   동결본 기준으로 다시 맞추고, 팀 예상 승률은 백엔드와 같은 산식
  //   (50 + (블루 전투력 합 - 레드 전투력 합) * 4, 15~85 클램프)으로 다시 구한다.
  function refreshManualDerived() {
    if (!S.frozenTeams) return;
    const power = { blue: 0, red: 0 };
    ['blue', 'red'].forEach((side) => {
      const team = S.frozenTeams[side] || (S.frozenTeams[side] = { slots: [] });
      (team.slots || []).forEach((s) => {
        if (s && !s.empty) {
          s.side = side;
          if (typeof s.power === 'number' && isFinite(s.power)) power[side] += s.power;
        }
      });
    });
    S.manualSlots = {
      blue: ((S.frozenTeams.blue.slots) || []).map(manualKeyOf),
      red: ((S.frozenTeams.red.slots) || []).map(manualKeyOf),
    };
    while (S.manualSlots.blue.length < 5) S.manualSlots.blue.push('');
    while (S.manualSlots.red.length < 5) S.manualSlots.red.push('');
    const bw = (power.blue + power.red) > 0
      ? Math.max(15, Math.min(85, Math.floor(50 + (power.blue - power.red) * 4 + 0.5)))
      : 50;
    S.frozenTeams.blue.winRate = bw;
    S.frozenTeams.red.winRate = 100 - bw;
  }
  // [FixCode-0165] 수동 변경 뒤에는 카드 서명을 비워 전체 카드를 다시 그린다.
  //   서명 캐시만 믿으면 왕복 스왑 뒤 옛 정보가 남을 수 있다.
  function renderManualTeamsFull() {
    document.querySelectorAll('#blueSlots .slot, #redSlots .slot')
      .forEach((el) => { el._sig = null; });
    renderManualTeams();
  }
  function applyManualDrag(fromSide, fromIdx, toSide, toIdx) {
    if (fromSide === toSide && fromIdx === toIdx) return false;   // 동일 슬롯 no-op
    const src = (effectiveSlots()[fromSide] || [])[fromIdx];
    if (!src || src.empty || !manualKeyOf(src)) return false;     // 무효 드롭 no-op
    manualEnsureFrozen();
    const fromSlots = S.frozenTeams[fromSide].slots;
    const toSlots = S.frozenTeams[toSide].slots;
    const tmp = fromSlots[fromIdx];
    fromSlots[fromIdx] = toSlots[toIdx] || { empty: true, pos: 'NONE' };
    toSlots[toIdx] = tmp;                                          // 스왑/빈 슬롯 이동
    const kTmp = S.manualSlots[fromSide][fromIdx] || '';
    S.manualSlots[fromSide][fromIdx] = S.manualSlots[toSide][toIdx] || '';
    S.manualSlots[toSide][toIdx] = kTmp;
    S.manualDirty = true;
    refreshManualDerived();   // [FixCode-0165] 파생값 재계산 후 전체 재렌더
    renderManualTeamsFull();
    dispatchManualState();
    return true;
  }
  // [v84.43.13b FixCode-0114] 카드 → 리스트 방출 — 슬롯을 비우고 포지션 오버라이드 제거
  //   (재진입 시 주라인 적용). 리스트 행은 effectiveSlots()에 없으므로 회색 미배치·맨 위 정렬.
  function applyManualEject(side, idx) {
    const src = (effectiveSlots()[side] || [])[idx];
    if (!src || src.empty || !manualKeyOf(src)) return false;
    manualEnsureFrozen();
    delete S.manualPosByKey[manualKeyOf(src)];
    S.frozenTeams[side].slots[idx] = { empty: true, side: side, pos: 'NONE' };
    if (S.manualSlots && S.manualSlots[side]) S.manualSlots[side][idx] = '';
    S.manualDirty = true;
    refreshManualDerived();   // [FixCode-0165] 파생값 재계산 후 전체 재렌더
    renderManualTeamsFull();
    dispatchManualState();
    return true;
  }
  // [v84.43.13b FixCode-0114] 리스트 → 카드 배치 — 빈칸·차 있는 칸 모두 허용(B안:
  //   기존 멤버는 리스트/회색으로 방출 후 교체). 이미 카드에 있는 멤버는 중복 배치 차단.
  //   포지션은 주라인(mainPos, 없으면 '없음'). 전 사용자 허용(proUser 가드 없음).
  // [v84.45.16b FixCode-0134] 재삽입 시 원본 슬롯 조회 — power·itier·ahri*·puuid 보존용.
  //   power는 슬롯에만 계산돼 있어(lobby 행엔 없음) 원본을 복원하지 않으면 누락된다.
  function manualOrigSlotOf(name) {
    const srcs = [S.lastLcuSnapshot, S.snap];
    for (const sn of srcs) {
      const teams = (sn && sn.teams) || {};
      for (const side of ['blue', 'red']) {
        const found = ((teams[side] || {}).slots || []).find(
          (s) => s && !s.empty && String(s.name || '') === String(name));
        if (found) return found;
      }
    }
    return null;
  }
  function applyManualInsert(name, toSide, toIdx) {
    if (!name || (toSide !== 'blue' && toSide !== 'red')) return false;
    const eff = effectiveSlots();
    const dup = ['blue', 'red'].some((side) => (eff[side] || []).some(
      (s) => s && !s.empty && String(s.name || '') === String(name)));
    if (dup) return false;                                        // 중복 0건 보장
    const snap = S.snap || {};
    const row = (Array.isArray(snap.lobby) ? snap.lobby : [])
      .find((r) => r && String(r.name || '') === String(name)) || {};
    const m = (snap.members && snap.members[name]) || {};
    const mainPos = normPos(m.mainPos || row.mainPos || 'NONE');
    manualEnsureFrozen();
    const occupant = S.frozenTeams[toSide].slots[toIdx];
    if (occupant && !occupant.empty && manualKeyOf(occupant)) {
      delete S.manualPosByKey[manualKeyOf(occupant)];             // B안 방출
    }
    const orig = manualOrigSlotOf(name);
    const slot = orig
      ? Object.assign({}, orig, {
          empty: false, side: toSide, pos: mainPos, name: name,
          matchKey: orig.matchKey || row.matchKey || '',
          puuid: orig.puuid || row.puuid || '',
        })
      : {
          empty: false, side: toSide, pos: mainPos, name: name,
          matchKey: row.matchKey || '', puuid: row.puuid || '',
          tier: row.tier || m.tier || 'UNRANKED',
          tierLabel: row.tierLabel || m.tierLabel || '',
          itier: row.internalTier || m.internalTier || '',
          ahriTier: row.ahriTier || m.ahriTier || '',
          ahriPower: row.ahriPower != null ? row.ahriPower
            : (m.ahriPower != null ? m.ahriPower : null),
          ahriLineTiers: row.ahriLineTiers || m.ahriLineTiers || {},
          ahriPresetMissing: !!(row.ahriPresetMissing || m.ahriPresetMissing),
          lp: row.lp != null ? row.lp : (m.lp || 0), power: null, champ: null,
          records: row.records || m.records || '', streak: 0,
          games: row.games != null ? row.games : (m.games || 0), wr: null,
          most: m.most || [], op: m.best || [], ahri: m.ahri || [], spectator: false,
        };
    delete S.manualPosByKey[manualKeyOf(slot)];                   // 재진입 시 주라인
    S.frozenTeams[toSide].slots[toIdx] = slot;
    if (S.manualSlots && S.manualSlots[toSide]) {
      S.manualSlots[toSide][toIdx] = manualKeyOf(slot);
    }
    S.manualDirty = true;
    refreshManualDerived();   // [FixCode-0165] 파생값 재계산 후 전체 재렌더
    renderManualTeamsFull();
    dispatchManualState();
    return true;
  }
  // Pointer Events + 6px 이동 임계값 — <6px pointerup은 포지션 메뉴 클릭(03b),
  // >=6px은 드래그. HTML5 DnD 대신 써서 WebView2 충돌을 피한다.
  const DRAG_THRESHOLD_PX = 6;
  let dragState = null;
  let suppressRoleClickUntil = 0;
  // [v84.43.08b 세션 47] 드래그 직후 합성 click 1회 소비 — 캡처 단계에서 차단해
  // 상세 팝업(popup.js 위임)·포지션 메뉴·도구 버튼이 같이 열리는 것을 막는다.
  // 300ms 만료는 click이 발생하지 않는 경우(취소·포커스 이탈)의 안전망.
  let suppressNextClick = false;
  let suppressNextClickUntil = 0;
  function armSuppressNextClick() {
    suppressNextClick = true;
    suppressNextClickUntil = Date.now() + 300;
    suppressRoleClickUntil = suppressNextClickUntil;
  }
  document.addEventListener('click', (e) => {
    if (!suppressNextClick) return;
    suppressNextClick = false;   // 1회 소비 — 두 번째 정상 클릭은 통과
    if (Date.now() > suppressNextClickUntil) return;   // 만료된 안전망은 통과
    e.preventDefault();
    e.stopPropagation();
  }, true);
  // [v84.43.09b FixCode-0110] 카드 호버 → 전투력 지표·라인별 전투력 지표 표기.
  // popup.js setRadarHover 단일 경로 재사용(활성 탭 hex/line 모두 같은 상태).
  function radarHover(name) {
    if (window.__mpop && typeof window.__mpop.setRadarHover === 'function') {
      window.__mpop.setRadarHover(name || null);
    }
  }
  // [v84.43.14b FixCode-0115] 카드 호버 → 우측 하단 그래프 표기 보강.
  //   카드별 mouseenter(09b)만으로는 카드 재구성·폴링 재렌더 뒤 호버가 끊길 수 있어
  //   컨테이너 위임(mouseover/mouseout)과 렌더 시점 :hover 재동기화를 함께 둔다.
  function bindCardHover(box) {
    if (!box || box._cardHoverBound) return;
    box._cardHoverBound = true;
    box.addEventListener('mouseover', (e) => {
      const slot = e.target && e.target.closest ? e.target.closest('.slot') : null;
      if (!slot || (e.relatedTarget && slot.contains(e.relatedTarget))) return;
      if (dragState && dragState.active) return;
      if (slot.classList.contains('is-empty') || !slot.dataset.name) return;
      radarHover(slot.dataset.name);
    });
    box.addEventListener('mouseout', (e) => {
      const slot = e.target && e.target.closest ? e.target.closest('.slot') : null;
      if (!slot || (e.relatedTarget && slot.contains(e.relatedTarget))) return;
      const to = e.relatedTarget && e.relatedTarget.closest
        ? e.relatedTarget.closest('.slot') : null;
      if (to) return;   // 다른 카드로 이동 — 그 카드 mouseover 가 전환한다
      radarHover(null);
    });
  }
  function syncCardRadarHover() {
    if (dragState && dragState.active) return;
    const slot = document.querySelector('#blueSlots .slot:hover, #redSlots .slot:hover');
    if (!slot || slot.classList.contains('is-empty') || !slot.dataset.name) return;
    radarHover(slot.dataset.name);
  }
  // [v84.47.03b FixCode-0165 세션 55] 드롭 대상은 좌표로 그때그때 다시 계산한다.
  //   마지막 pointermove 때 정한 칸을 pointerup에서 그대로 쓰면 빠르게 왕복할 때
  //   직전 칸으로 확정돼 카드 정보가 어긋나 보인다.
  function dropTargetAt(el, x, y, allowLobby) {
    el.style.pointerEvents = 'none';
    const under = document.elementFromPoint(x, y);
    el.style.pointerEvents = '';
    if (!under || !under.closest) return null;
    const target = under.closest('.slot')
      || (allowLobby ? under.closest('#lobbyList') : null);
    return target && target !== el ? target : null;
  }
  function dragCleanup() {
    if (!dragState) return;
    if (dragState.pointerId != null) {
      try {
        if (dragState.el.hasPointerCapture(dragState.pointerId)) {
          dragState.el.releasePointerCapture(dragState.pointerId);
        }
      } catch (err) {}
    }
    // [FixCode-0120] .is-dragging(transition:none) 유지 중 transform을 먼저 비우고
    // 강제 리플로우로 확정해야 클래스 해제 뒤 .slot 기본 transition(.16s)이
    // 되살아나 카드가 원래 자리로 되돌아가는 모션이 생기지 않는다.
    dragState.el.style.transform = '';
    void dragState.el.offsetWidth;
    dragState.el.classList.remove('is-dragging');
    dragState.el.style.zIndex = '';
    // [FixCode-0122] 리스트 드래그 종료(pointerup·pointercancel·ESC 공용) 시 클리핑 원복
    document.querySelectorAll('.side.is-row-drag')
      .forEach((s) => s.classList.remove('is-row-drag'));
    document.querySelectorAll('.slot.is-drop-target, .lobby-list.is-drop-target')
      .forEach((s) => s.classList.remove('is-drop-target'));
    dragState = null;
  }
  function bindSlotDrag(el) {
    el.addEventListener('pointerdown', (e) => {
      if (e.button != null && e.button !== 0) return;
      if (el.classList.contains('is-empty') || !el.dataset.manualKey) return;
      if (e.target.closest('.tool')) return;   // 도구 버튼 클릭은 드래그 아님
      dragState = { el, side: el.dataset.side, idx: Number(el.dataset.idx || 0),
                    key: el.dataset.manualKey || '',   // [FixCode-0165] 고유값 기준 식별
                    x0: e.clientX, y0: e.clientY, active: false, target: null };
    });
    el.addEventListener('pointermove', (e) => {
      if (!dragState || dragState.el !== el) return;
      const dx = e.clientX - dragState.x0, dy = e.clientY - dragState.y0;
      if (!dragState.active && Math.hypot(dx, dy) < DRAG_THRESHOLD_PX) return;
      if (!dragState.active) {
        dragState.active = true;
        radarHover(null);   // [FixCode-0110] 드래그 시작 시 호버 표시 해제
        closePosMenu();
        if (window.__mpop && window.__mpop.closeAllPanels) window.__mpop.closeAllPanels();
        el.classList.add('is-dragging');
        el.style.zIndex = '60';
        dragState.pointerId = e.pointerId;
        try { el.setPointerCapture(e.pointerId); } catch (err) {}
      }
      el.style.transform = 'translate(' + dx + 'px,' + dy + 'px)';
      // [FixCode-0114] 카드 슬롯 또는 인원 리스트(방출) 위에 놓을 수 있다
      const target = dropTargetAt(el, e.clientX, e.clientY, true);
      if (dragState.target !== target) {
        document.querySelectorAll('.slot.is-drop-target, .lobby-list.is-drop-target')
          .forEach((s) => s.classList.remove('is-drop-target'));
        dragState.target = target;
        if (dragState.target) dragState.target.classList.add('is-drop-target');
      }
    });
    const finish = (e, cancelled) => {
      if (!dragState || dragState.el !== el) return;
      const st = dragState;
      // [FixCode-0165] 드롭 대상은 pointerup 좌표로 재계산한다(캐시 사용 금지).
      //   cleanup 전에 계산해야 드래그 카드가 좌표 판정을 가리지 않는다.
      const target = (!cancelled && st.active && e)
        ? dropTargetAt(el, e.clientX, e.clientY, true) : null;
      dragCleanup();   // 임시 상태(변형·표시·캡처)는 취소·실패 포함 항상 초기화
      if (!st.active) return;                  // <6px — 클릭(포지션 메뉴) 그대로
      radarHover(null);   // [FixCode-0110] 드래그 종료 후 잔존 표시 없음
      armSuppressNextClick();   // 드래그 뒤 합성 click 1회 차단(세션 47)
      if (cancelled || !target) return;        // ESC 취소·무효 드롭 no-op
      const from = manualLocateByKey(st.key) || { side: st.side, idx: st.idx };
      if (target.id === 'lobbyList') {         // [FixCode-0114] 카드 → 리스트 방출
        applyManualEject(from.side, from.idx);
        return;
      }
      applyManualDrag(from.side, from.idx, target.dataset.side,
                      Number(target.dataset.idx || 0));
    };
    el.addEventListener('pointerup', (e) => finish(e, false));
    el.addEventListener('pointercancel', (e) => finish(e, true));
  }
  // [v84.43.13b FixCode-0114] 리스트(미배치·관전자 회색 행) → 카드 Drag&Drop.
  //   행은 buildLobby가 다시 그리므로 #lobbyList 위임으로 받는다.
  // [v84.45.01b FixCode-0119] 블루/레드 색 있는 행도 카드로 드래그 허용(A안 스왑):
  //   spec 행은 applyManualInsert, blue/red 행은 카드↔카드 applyManualDrag 재사용
  //   (빈칸 이동·차 있는 칸 스왑·자기 칸 무시·중복 0건). proUser 가드 없음.
  function bindLobbyDrag() {
    const list = $('#lobbyList');
    if (!list || list._dragBound) return;
    list._dragBound = true;
    list.addEventListener('pointerdown', (e) => {
      if (e.button != null && e.button !== 0) return;
      const row = e.target.closest ? e.target.closest('.lobby-row') : null;
      if (!row || !row.dataset.name) return;
      if (row.dataset.side !== 'spec' && row.dataset.side !== 'blue'
          && row.dataset.side !== 'red') return;
      dragState = { el: row, kind: 'list', name: row.dataset.name,
                    key: manualKeyOf({ name: row.dataset.name }),   // [FixCode-0165] 고유값 기준 식별
                    side: row.dataset.side, idx: Number(row.dataset.idx || 0),
                    x0: e.clientX, y0: e.clientY, active: false, target: null };
    });
    list.addEventListener('pointermove', (e) => {
      if (!dragState || dragState.kind !== 'list') return;
      const el = dragState.el;
      const dx = e.clientX - dragState.x0, dy = e.clientY - dragState.y0;
      if (!dragState.active && Math.hypot(dx, dy) < DRAG_THRESHOLD_PX) return;
      if (!dragState.active) {
        dragState.active = true;
        radarHover(null);
        closePosMenu();
        if (window.__mpop && window.__mpop.closeAllPanels) window.__mpop.closeAllPanels();
        el.classList.add('is-dragging');
        el.style.zIndex = '60';
        // [FixCode-0122] 드래그 행이 .side/.lobby-list overflow 클리핑에 잘려
        // 카드 아래로 가려지지 않도록 드래그 중에만 부모 클리핑 해제
        const _side = el.closest ? el.closest('.side') : null;
        if (_side) _side.classList.add('is-row-drag');
        dragState.pointerId = e.pointerId;
        try { el.setPointerCapture(e.pointerId); } catch (err) {}
      }
      el.style.transform = 'translate(' + dx + 'px,' + dy + 'px)';
      const target = dropTargetAt(el, e.clientX, e.clientY, false);
      if (dragState.target !== target) {
        document.querySelectorAll('.slot.is-drop-target')
          .forEach((s) => s.classList.remove('is-drop-target'));
        dragState.target = target;
        if (dragState.target) dragState.target.classList.add('is-drop-target');
      }
    });
    const finish = (e, cancelled) => {
      if (!dragState || dragState.kind !== 'list') return;
      const st = dragState;
      // [FixCode-0165] 드롭 대상은 pointerup 좌표로 재계산한다(캐시 사용 금지)
      const target = (!cancelled && st.active && e)
        ? dropTargetAt(st.el, e.clientX, e.clientY, false) : null;
      dragCleanup();   // 임시 상태는 취소·실패 포함 항상 초기화
      if (!st.active) return;                  // <6px — 행 클릭(상세 팝업) 그대로
      radarHover(null);
      armSuppressNextClick();                  // 드래그 뒤 합성 click 1회 차단
      if (cancelled || !target) return;        // 무효 드롭 no-op
      if (st.side === 'blue' || st.side === 'red') {
        const from = manualLocateByKey(st.key) || { side: st.side, idx: st.idx };
        applyManualDrag(from.side, from.idx, target.dataset.side,
                        Number(target.dataset.idx || 0));
      } else {
        applyManualInsert(st.name, target.dataset.side,
                          Number(target.dataset.idx || 0));
      }
    };
    list.addEventListener('pointerup', (e) => finish(e, false));
    list.addEventListener('pointercancel', (e) => finish(e, true));
  }
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && dragState && dragState.active) {
      radarHover(null);   // [FixCode-0110]
      armSuppressNextClick();
      dragCleanup();                           // ESC 취소 — manualDirty 미전환
    }
  });
  function resetManual() {
    S.manualDirty = false;
    S.manualPosByKey = {};
    S.manualSlots = null;
    S.frozenTeams = null;
    closePosMenu();
    renderManualTeams();   // 최신 LCU(lastLcuSnapshot) 즉시 재렌더 + 초기화 버튼 숨김
    dispatchManualState(); // [FixCode-0114] 리스트 소속·색도 즉시 원복
  }
  // 동결 중에도 원본 감지는 유지 — 게임 시작(INGAME)/방 해산·종료(OFFLINE·IDLE) 시 자동 초기화,
  // 퇴장한 선수의 오버라이드는 제거하고, 남은 수동 변경이 없으면 동기화를 재개한다.
  function manualSyncCheck(snap) {
    S.lastLcuSnapshot = snap;
    if (!S.manualDirty) return;
    const phase = String((snap.app && snap.app.phase) || '').toUpperCase();
    // [FixCode-0121] 더미 미리보기(preview)는 phase가 OFFLINE/IDLE로 내려와도 수동 배치를 유지한다
    // [FixCode-0126] 인게임(INGAME)에서도 밴픽창처럼 수동 배치를 고정한다 — 자동 초기화는 비-preview OFFLINE/IDLE만
    const preview = !!(snap.app && snap.app.preview === true);
    if (!preview && (phase === 'OFFLINE' || phase === 'IDLE')) { resetManual(); return; }
    const alive = new Set();
    ['blue', 'red'].forEach((side) => {
      (((snap.teams || {})[side] || {}).slots || []).forEach((s) => {
        const k = manualKeyOf(s); if (k) alive.add(k);
      });
    });
    // [FixCode-0124] 관전자(spec)는 카드 슬롯에 없어도 대기실(snap.lobby)에 남아 있으면 퇴장이 아니다
    (Array.isArray(snap.lobby) ? snap.lobby : []).forEach((r) => {
      const k = manualKeyOf({ name: (r && r.name) || '' });
      if (k) alive.add(k);
    });
    let removed = false;
    Object.keys(S.manualPosByKey).forEach((k) => {
      if (!alive.has(k)) { delete S.manualPosByKey[k]; removed = true; }
    });
    // [FixCode-0105] 드래그만으로 동결된 경우도 퇴장 카드는 빈 슬롯으로 비운다
    if (S.frozenTeams) {
      ['blue', 'red'].forEach((side) => {
        (((S.frozenTeams[side] || {}).slots) || []).forEach((s, i) => {
          const k = manualKeyOf(s);
          if (k && !alive.has(k)) {
            S.frozenTeams[side].slots[i] = { empty: true, pos: 'NONE' };
            if (S.manualSlots && S.manualSlots[side]) S.manualSlots[side][i] = '';
            removed = true;
          }
        });
      });
    }
    const anyCard = S.frozenTeams && ['blue', 'red'].some((side) =>
      (((S.frozenTeams[side] || {}).slots) || []).some((s) => manualKeyOf(s)));
    if (removed && !Object.keys(S.manualPosByKey).length && !anyCard) resetManual();
  }
  // 포지션 선택 메뉴 — 단일 열림, 바깥 클릭/ESC 닫기, 현재 포지션 표시, 화면 밖 잘림 방지
  let posMenuEl = null;
  // [v84.45.18b FixCode-0136] 라인 버튼 호버 시 카드 전투력 알약에 라인 전투력 미리보기
  let posPreviewEl = null;
  function clearPosPreview() {
    if (!posPreviewEl) return;
    const el = posPreviewEl; posPreviewEl = null;
    delete el.dataset.posPreviewPower;
    const badge = $('[data-ahri-itier]', el);
    applyPowerPill(el, badge && badge.dataset.tierMode === 'inner' ? 'inner' : 'ahri');
  }
  function setPosPreview(el, power) {
    if (posPreviewEl && posPreviewEl !== el) clearPosPreview();
    posPreviewEl = el;
    el.dataset.posPreviewPower = String(power);
    applyPowerPill(el, 'ahri');
  }
  function closePosMenu() {
    clearPosPreview();
    if (posMenuEl) { posMenuEl.remove(); posMenuEl = null; }
  }
  function openPosMenu(slotEl) {
    closePosMenu();
    const key = slotEl.dataset.manualKey || '';
    const side = slotEl.dataset.side || 'blue';
    if (!key) return;
    const current = slotEl.dataset.pos || 'NONE';
    const menu = document.createElement('div');
    menu.className = 'pos-menu' + (side === 'red' ? ' is-red' : ''); // [v84.43.10b FixCode-0111] 레드 메뉴 팀 색
    menu.setAttribute('role', 'menu');
    // [v84.45.18b FixCode-0136] 라인 버튼 안 캡션 대신 카드 전투력 알약에
    //   해당 라인 전투력을 미리보기로 표시한다(NONE·값 없는 라인·비아리
    //   프리셋은 표시 없음. 네이티브 title 금지 규칙 v84.38.15b 유지).
    let lineTiers = null;
    if (ahriPresetOn()) {
      const slot = (effectiveSlots()[side] || []).find((s) => manualKeyOf(s) === key);
      const member = (S.snap && S.snap.members && slotEl.dataset.name)
        ? S.snap.members[slotEl.dataset.name] : null;
      lineTiers = (slot && slot.ahriLineTiers) || (member && member.ahriLineTiers) || null;
    }
    POS_MENU.forEach(([pos, label]) => {
      const b = document.createElement('button');
      b.type = 'button';
      b.dataset.pos = pos;
      if (pos === current) b.className = 'is-current';
      b.innerHTML = (ROLE_SVG[pos] || ROLE_SVG.NONE) + '<span>' + label + '</span>';
      const linePower = (pos !== 'NONE' && lineTiers && lineTiers[pos])
        ? lineTiers[pos].power : null;
      if (typeof linePower === 'number' && isFinite(linePower)) {
        b.addEventListener('mouseenter', () => setPosPreview(slotEl, linePower));
        b.addEventListener('focus', () => setPosPreview(slotEl, linePower));
        b.addEventListener('mouseleave', () => clearPosPreview());
        b.addEventListener('blur', () => clearPosPreview());
      }
      b.addEventListener('click', (e) => {
        e.stopPropagation();
        closePosMenu();
        applyManualPosition(side, key, pos);
      });
      menu.appendChild(b);
    });
    document.body.appendChild(menu);
    posMenuEl = menu;
    const r = slotEl.getBoundingClientRect();
    const mw = menu.offsetWidth, mh = menu.offsetHeight;
    // [v84.43.10b FixCode-0111] 레드는 포지션 마크 쪽(오른쪽 끝 r.right) 정렬, 블루는 왼쪽(r.left) 유지
    const anchorLeft = side === 'red' ? r.right - mw : r.left;
    menu.style.left = Math.max(6, Math.min(anchorLeft, window.innerWidth - mw - 6)) + 'px';
    menu.style.top = Math.max(6, Math.min(r.top, window.innerHeight - mh - 6)) + 'px';
  }
  document.addEventListener('click', (e) => {
    if (posMenuEl && !e.target.closest('.pos-menu')) closePosMenu();
  });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') closePosMenu();
  });

  // ── 슬롯 뼈대(한 번만 만든다) ─────────────────────────────
  function buildSlot(side, pos, idx) {
    const el = document.createElement('div');
    el.className = 'slot is-empty';
    el.dataset.side = side;
    el.dataset.idx = idx;
    el.dataset.pos = pos;
    el.innerHTML = `
      <div class="role" data-role><span data-role-label>${pos}</span></div>
      <div class="body">
        <div class="name-row">
          <span class="name" data-name><span data-name-main>대기 중...</span><span class="name-tag" data-name-tag hidden></span></span>
          <!-- 🎖 [21차 id 271] 닉네임 옆 내부티어(1下) + 솔랭 티어(엠블럼 + 다이아 · 91LP / 언랭)
               블루는 좌→우, 레드는 CSS(.team-red .name-row row-reverse)로 좌우 대칭 그대로 뒤집힌다. -->
          <span class="itier" data-itier hidden></span>
          <span class="itier ahri" data-ahri-itier hidden aria-label="아리티어"></span>
          <span class="stier" data-stier hidden>
            <img class="stier-emblem" data-stier-img alt="" loading="lazy">
            <b data-stier-label></b><i data-stier-lp></i>
          </span>
        </div>
        <div class="sub" data-sub>소환사를 정찰하고 있습니다.</div>
        <div class="champs" data-champs></div>
      </div>
      <div class="tools">
        <button class="tool" data-tool="copy" aria-label="아이디 복사" disabled>${TOOL_SVG.copy}</button>
        <button class="tool" data-tool="search" aria-label="전적 검색" disabled>${TOOL_SVG.search}</button>
        <button class="tool" data-tool="share" aria-label="상대팀 멀티서치" disabled>${TOOL_SVG.share}</button>
      </div>
      <div class="wrline"><i data-wr></i></div>
      <span class="wrpct" data-wrpct aria-label="승률">—</span>`;
    const role = $('[data-role]', el);
    role.innerHTML = ROLE_SVG[pos] || ROLE_SVG.NONE;
    const lbl = document.createElement('span');
    lbl.textContent = { TOP: 'TOP', JUNGLE: 'JUNGLE', MIDDLE: 'MID', BOTTOM: 'ADC', UTILITY: 'SUPPORT', NONE: '없음' }[pos] || '';
    role.appendChild(lbl);
    // 🦊 [v84.42.30b FixCode-0089] 카드(.slot) 자체 호버 — 전투력·티어를 반대쪽으로 교체, 벗어나면 복원.
    //   티어 배지 위 호버(FixCode-0073)는 제거. 솔랭 티어(.stier)는 바꾸지 않는다.
    // [v84.43.03b FixCode-0104] 포지션 영역 클릭 → 6종 세로 선택 메뉴(빈 슬롯은 열지 않는다)
    const roleEl = $('[data-role]', el);
    if (roleEl) roleEl.addEventListener('click', (e) => {
      if (Date.now() < suppressRoleClickUntil) return;   // [FixCode-0105] 드래그 직후 클릭 무시
      if (el.classList.contains('is-empty') || !el.dataset.manualKey) return;
      e.stopPropagation();
      openPosMenu(el);
    });
    bindSlotDrag(el);   // [v84.43.04b FixCode-0105] 카드 Drag&Drop(전 사용자 허용)
    el.addEventListener('mouseenter', () => showTierHover(el, true));
    el.addEventListener('mouseleave', () => showTierHover(el, false));
    // [v84.43.09b FixCode-0110] 카드 호버 시 전투력 지표에 그 선수 표기(빈 슬롯·드래그 중 무시)
    el.addEventListener('mouseenter', () => {
      if (dragState && dragState.active) return;
      if (el.classList.contains('is-empty') || !el.dataset.name) return;
      radarHover(el.dataset.name);
    });
    el.addEventListener('mouseleave', () => radarHover(null));
    return el;
  }

  function posLabel(pos) {
    return { TOP: '탑', JUNGLE: '정글', MIDDLE: '미드', BOTTOM: '원딜', UTILITY: '서폿', NONE: '없음' }[pos] || '선택';
  }
  const POS_ORDER = ['TOP', 'JUNGLE', 'MIDDLE', 'BOTTOM', 'UTILITY'];

  function ensureSlots(side) {
    const box = side === 'blue' ? $('#blueSlots') : $('#redSlots');
    if (!box) return [];
    bindCardHover(box);   // [FixCode-0115] 카드 재구성과 무관한 위임 호버
    if (box.children.length !== 5) {
      box.innerHTML = '';
      POS_ORDER.forEach((pos, i) => box.appendChild(buildSlot(side, pos, i)));
    }
    return Array.prototype.slice.call(box.children);
  }

  // [v84.38.04b id 393·394] 표시 프리셋 — 유미: 모스트/고승률 사각형 박스 분리,
  //   아리: 고승률 영역 없이 모스트 최대 10개, 승률 55% 초과만 금색 테두리 강조
  function displayPresetOf() {
    const st = settingsOf();
    return st && st.displayPreset === 'ahri' ? 'ahri' : 'yumi';
  }
  // 🦊 [v84.40.11b FixCode-0023~0026] 아리전용내부티어·전투력 표시 조건 —
  //   고스트밴픽왕 구독(app.pro) + 아리 데이터 프리셋일 때만. 값은 스냅샷 ahriTier/ahriPower
  //   (백엔드 번들 스냅샷 매칭, 외부인은 빈 값이라 배지 자체가 안 뜬다).
  function ahriPresetOn() {
    return displayPresetOf() === 'ahri' && !!(S.snap && S.snap.app && S.snap.app.pro);
  }
  // 🦊 [v84.40.12b FixCode-0029] 아리티어 배지 티어색 클래스 — 0 보라·1 빨강·2 파랑·3 노랑·4 초록
  function ahriTierCls(v) {
    const m = /^([0-4])/.exec(String(v || '').trim());
    return m ? ' ahri-t' + m[1] : '';
  }
  // [FixCode-0031①] 비프리셋은 빈칸이 아니라 '프리셋 없음'으로 표시한다(백엔드 판정 플래그)
  function ahriMissingOf(obj) {
    return !!(ahriPresetOn() && obj && !obj.ahriTier && obj.ahriPresetMissing);
  }
  // 🦊 [v84.42.16b FixCode-0073] 상단 토글(FixCode-0070) 연동 — 아리 프리셋+구독에서
  //   posView true(기본)='아리티어' 모드: 아리 전투력·아리티어 표시(호버 시 기존 내부티어),
  //   posView false='내부티어' 모드: 기존 전투력·내부티어 표시(호버 시 아리티어).
  //   FixCode-0071·0072의 '기존 제거'는 '아리티어' 모드 한정이 된다.
  // [v84.42.24b FixCode-0083] 아리 프리셋+구독 상단 토글은 클릭해도 저장하지 않는다.
  //   이번 실행 동안만 세션 값(S.ahriTierSession)으로 전환하고, 재시작하면 저장값으로 돌아간다.
  function ahriTierPosView() {
    return S.ahriTierSession != null ? !!S.ahriTierSession : settingsOf().posView !== false;
  }
  function ahriTierModeOn() {
    return ahriPresetOn() && ahriTierPosView();
  }
  // 🦊 [v84.42.38b FixCode-0097] 플레이어 카드 아리티어·아리 전투력 값 —
  //   아리 프리셋+구독에서 밴픽창(CHAMPSELECT·INGAME)이면 해당 슬롯 포지션의
  //   라인별 값(ahriLineTiers[pos].tier/.power), 대기실 등 그 외 phase는 기존
  //   5라인 평균값(ahriTier/ahriPower). 라인 값 결측 시 평균값으로 폴백한다.
  function ahriCardVals(slot) {
    const avg = { tier: String((slot && slot.ahriTier) || '').trim(),
                  power: slot && slot.ahriPower != null ? slot.ahriPower : null,
                  isLinePower: false };
    const phase = String((S.snap && S.snap.app && S.snap.app.phase) || '').toUpperCase();
    // [v84.45.09b FixCode-0127] 대기실에서도 수동 라인 변경 슬롯은 그 라인의
    //   라인 전투력으로 표기한다(수동 변경 없는 카드는 5라인 평균 유지,
    //   초기화로 manualPosByKey가 비면 평균으로 복귀).
    const manualKey = manualKeyOf(slot);
    const manuallyMoved = !!(manualKey && Object.prototype.hasOwnProperty.call(S.manualPosByKey, manualKey));
    if (!ahriPresetOn() || ((phase !== 'CHAMPSELECT' && phase !== 'INGAME') && !manuallyMoved)) return avg;
    const rawPos = String((slot && slot.pos) || '').toUpperCase();
    const pos = { MID: 'MIDDLE', SUPPORT: 'UTILITY', ADC: 'BOTTOM' }[rawPos] || rawPos;
    if (pos === 'NONE') return avg;   // [v84.45.27b FixCode-0145] NONE(라인 없음) = 5라인 평균(비라인 값) · isLinePower:false
    const lt = ((slot && slot.ahriLineTiers) || {})[pos] || {};
    const linePower = (typeof lt.power === 'number' && isFinite(lt.power)) ? lt.power : null;
    // [v84.43.16b FixCode-0117] 표시 전투력 출처가 라인 개별 값일 때만 캡션 대상
    return { tier: String(lt.tier || '').trim() || avg.tier,
             power: linePower != null ? linePower : avg.power,
             isLinePower: linePower != null };
  }
  // 티어 배지 한 요소에 아리/기존 어느 쪽이든 그린다(호버 교체용).
  function applyTierBadge(badge, side, innerV, ahriV, missing) {
    if (side === 'ahri') {
      badge.textContent = ahriV || (missing ? '프리셋 없음' : '');
      badge.className = 'itier ahri' + ahriTierCls(ahriV) + (missing && !ahriV ? ' is-nopreset' : '');
      badge.setAttribute('aria-label', '아리티어');
      badge.dataset.tier = ahriV || '';
    } else {
      badge.textContent = innerV || '';
      badge.className = 'itier' + (/^0/.test(innerV) ? ' is-high' : '')
        + (/^1/.test(innerV) ? ' it1' : '') + (/^2/.test(innerV) ? ' it2' : '')
        + (/^3/.test(innerV) ? ' it3' : '');
      badge.setAttribute('aria-label', '내부티어');
      badge.dataset.tier = innerV || '';
    }
    badge.hidden = !badge.textContent;
  }
  // 🦊 [v84.42.30b FixCode-0089] 전투력 알약 한 요소에 아리/기존 어느 쪽이든 그린다(카드 호버 교체용).
  function applyPowerPill(el, side) {
    const pill = $('[data-power-pill]', el);
    if (!pill) return;
    // [v84.45.18b FixCode-0136] 라인 메뉴 미리보기 중에는 그 라인 값을 우선 표시
    const preview = el.dataset.posPreviewPower;
    const effSide = (preview != null && preview !== '') ? 'ahri' : side;
    const v = (preview != null && preview !== '') ? preview
      : (effSide === 'ahri' ? el.dataset.ahriPower : el.dataset.innerPower);
    pill.hidden = v === '' || v == null;
    if (pill.hidden) return;
    pill.className = effSide === 'ahri' ? 'power-pill ahri' : 'power-pill';
    // [v84.43.16b FixCode-0117] 아리 라인 개별 전투력일 때만 숫자 아래 '라인 전투력' 캡션
    //   호버로 기존 전투력으로 교체되면 캡션도 함께 숨긴다.
    const lineCap = effSide === 'ahri' && el.dataset.pos !== 'NONE' && (el.dataset.ahriLinePower === '1' || (preview != null && preview !== '')); // [v84.45.27b FixCode-0145] NONE 카드 캡션 차단
    if (lineCap) pill.classList.add('is-line-power');
    const cap = $('[data-power-cap]', pill);
    if (cap) cap.hidden = !lineCap;
    pill.setAttribute('aria-label', effSide === 'ahri' ? (lineCap ? '아리 라인 전투력' : '아리전용전투력') : '전투력');
    const val = $('b', pill);
    if (val) val.textContent = Number(v).toFixed(1);
  }
  function showTierHover(el, hover) {
    const badge = $('[data-ahri-itier]', el);
    if (!badge || badge.dataset.hoverable !== '1') return;
    const primary = badge.dataset.tierMode === 'inner' ? 'inner' : 'ahri';
    const side = hover ? (primary === 'ahri' ? 'inner' : 'ahri') : primary;
    applyTierBadge(badge, side,
      badge.dataset.innerTier || '', badge.dataset.ahriTier || '',
      badge.dataset.ahriMissing === '1');
    if (el.dataset.posPreviewPower == null || el.dataset.posPreviewPower === '') applyPowerPill(el, side);
  }
  function champChips(list, kind, limit) {
    if (!list || !list.length) return '';
    const items = list.slice(0, limit || 5).map((c) => {
      const wr = c.wr != null ? c.wr : c.winRate;
      const tip = c.count != null ? `${c.name} · ${c.count}판${wr != null ? ' · 승률 ' + wr + '%' : ''}`
        : (wr != null ? `${c.name} · 승률 ${wr}%` : c.name);
      const hot = displayPresetOf() === 'ahri' && wr != null && Number(wr) > 55;
      if (c.icon) return `<img class="champ-ico${hot ? ' is-hot' : ''}" src="${c.icon}" alt="${esc(tip)}" loading="lazy">`;
      return `<span class="champ-txt${hot ? ' is-hot' : ''}" aria-label="${esc(tip)}">${esc(c.name)}</span>`;
    }).join('');
    return `<span class="champ-box"><span class="lbl">${kind}</span>${items}</span>`;
  }
  // [v84.42.01b FixCode-0057] 3순위 예비 경로(slot.most+slot.op, 20판 미만 컷) 제거 —
  //   slot.ahri → members[name].ahri → 없으면 [] (모스트 박스 자체가 사라진다)
  function ahriChamps(slot) {
    if (slot.ahri && slot.ahri.length) return slot.ahri.slice(0, 10);
    const m = S.snap && S.snap.members && slot.name ? S.snap.members[slot.name] : null;
    if (m && m.ahri && m.ahri.length) return m.ahri.slice(0, 10);
    return [];
  }

  // 🏷️ [23차 id 290] 메인 10인 카드 — 닉네임 옆 #태그는 작고 은은하게(.name-tag).
  //   이름에 #가 없거나 태그가 비면 통째로 닉네임으로 그린다. textContent로만 넣어 안전하게.
  function setSlotName(el, name) {
    const full = String(name || '대기 중...');
    const cut = full.lastIndexOf('#');
    const main = cut > 0 && cut < full.length - 1 ? full.slice(0, cut) : full;
    const tag = cut > 0 && cut < full.length - 1 ? full.slice(cut) : '';
    setText($('[data-name-main]', el), main);
    const tagEl = $('[data-name-tag]', el);
    if (tagEl) { setText(tagEl, tag); tagEl.hidden = !tag; }
  }

  function renderSlot(el, slot) {
    if (!el || !slot) return;
    // [FixCode-0165] 서명에 고유값·실효 포지션·수동 이동 여부를 포함해
    //   왕복 스왑·포지션 오버라이드 뒤 옛 카드 정보가 남지 않게 한다.
    const _mk = manualKeyOf(slot);
    const sig = JSON.stringify([slot, displayPresetOf(), ahriPresetOn(), ahriTierModeOn(),
      _mk, effectivePos(slot),
      !!(_mk && Object.prototype.hasOwnProperty.call(S.manualPosByKey, _mk)),
      String((S.snap && S.snap.app && S.snap.app.phase) || '')]); // [FixCode-0097] phase 전환 시 카드 값 재계산
    el.dataset.name = slot.empty ? '' : (slot.name || '');   // [FixCode-0110] 호버용 이름은 sig 조기 반환 전 갱신
    el.dataset.manualKey = _mk;   // [FixCode-0165] 식별자도 조기 반환 전 갱신
    if (el._sig === sig) return;
    el._sig = sig;

    el.classList.toggle('is-empty', !!slot.empty);
    // [v84.38.11b id 169] 역할 아이콘·라벨은 슬롯 자리 고정이 아니라 실제 포지션 그대로
    //   (아리 프리셋: 대기실 배치 순서·선택 포지션, 중복·미선택(NONE) 포함)
    const _pos = effectivePos(slot);   // [FixCode-0104] 수동 오버라이드 우선
    el.dataset.manualKey = manualKeyOf(slot);
    if (el.dataset.pos !== _pos) {
      el.dataset.pos = _pos;
      const role = $('[data-role]', el);
      if (role) {
        role.innerHTML = ROLE_SVG[_pos] || ROLE_SVG.NONE;
        const lbl = document.createElement('span');
        lbl.textContent = { TOP: 'TOP', JUNGLE: 'JUNGLE', MIDDLE: 'MID', BOTTOM: 'ADC', UTILITY: 'SUPPORT', NONE: '없음' }[_pos] || '';
        role.appendChild(lbl);
      }
    }
    setSlotName(el, slot.name || '대기 중...');
    const sub = $('[data-sub]', el);
    if (sub) {
      // ⚔️ [v84.38.10b id 426] 전투력은 서브라인 글자에 묻히지 않게 알약 배지로 분리 —
      //    아이콘·숫자를 키우고 팀 색 테두리·발광으로 한눈에 보이게 한다.
      sub.textContent = '';
      if (slot.empty) {
        sub.textContent = slot.sub || '소환사를 정찰하고 있습니다.';
      } else {
        const bits = [];
        if (slot.records) bits.push(slot.records);
        if (slot.streak >= 3) bits.push(`🔥${slot.streak}연승`);
        if (bits.length) {
          const t = document.createElement('span');
          t.className = 'sub-txt';
          t.textContent = bits.join('  ·  ');
          sub.appendChild(t);
        }
        // 솔랭 티어는 닉네임 옆 배지로 올렸다(21차 id 271) — 서브라인에서는 뺀다
        // 🦊 [v84.42.14b FixCode-0071 → v84.42.16b FixCode-0073] '아리티어' 모드면 기존 전투력 제거 —
        //   뒤이어 그려지는 아리전용 알약(.power-pill.ahri 보라)이 그 자리(첫 알약)로 올라온다.
        //   '내부티어' 모드면 기존 전투력 표시. ahriPower/power null이면 알약 없음(폴백 없음).
        //   유미/비구독은 기존 그대로.
        // [v84.38.12b id 430] 개인 카드 전투력 표기에서 '전투력' 텍스트 제거 — 아이콘+수치만
        // 🦊 [v84.42.30b FixCode-0089] 전투력 알약은 한 요소로 두고 카드 호버 시 반대쪽 값으로 교체한다.
        //   기본 표시는 모드 쪽(아리티어 모드=아리전용, 내부티어 모드=기존), 값 없으면 숨김(폴백 없음).
        el.dataset.innerPower = slot.power != null ? slot.power : '';
        const ahriVals = ahriCardVals(slot); // [FixCode-0097] 밴픽창 라인 값·대기실 평균값
        el.dataset.ahriPower = ahriVals.power != null ? ahriVals.power : '';
        el.dataset.ahriLinePower = ahriVals.isLinePower ? '1' : '';
        if (slot.power != null || ahriVals.power != null) {
          const pill = document.createElement('span');
          pill.dataset.powerPill = '1';
          const row = document.createElement('span');
          row.className = 'power-row';
          const ico = document.createElement('i');
          ico.textContent = '⚔';
          const val = document.createElement('b');
          row.append(ico, val);
          const cap = document.createElement('small');
          cap.className = 'power-cap';
          cap.dataset.powerCap = '1';
          cap.textContent = '라인 전투력';
          cap.hidden = true;
          pill.append(row, cap);
          sub.appendChild(pill);
          applyPowerPill(el, ahriTierModeOn() ? 'ahri' : 'inner');
        }
        if (!sub.childNodes.length) sub.textContent = '기록 없음';
      }
    }
    // 🎖 [21차 id 271] 내부티어 배지 + 솔랭 티어(엠블럼 + 티어/LP · 언랭은 '언랭'만)
    const innerV = slot.empty ? '' : String(slot.itier || '').trim();
    const it = $('[data-itier]', el);
    if (it) {
      // 🦊 [v84.42.15b FixCode-0072 → v84.42.16b FixCode-0073] 아리 프리셋+구독이면
      //   티어는 아래 [data-ahri-itier] 한 요소가 모드·호버에 따라 아리/기존을 오가며 그린다.
      //   유미/비구독은 기존 내부티어 그대로.
      const v = ahriPresetOn() ? '' : innerV;
      it.textContent = v;
      it.hidden = !v;
      it.dataset.tier = v;
      // [v84.38.02b id 344] 내부티어 배지 색상 — 1티어 빨강 · 2티어 파랑 · 3티어 노랑 (0티어는 폐지 · 휴면은 기본 색)
      it.classList.toggle('it1', /^1/.test(v));
      it.classList.toggle('it2', /^2/.test(v));
      it.classList.toggle('it3', /^3/.test(v));
    }
    // 🦊 [v84.40.11b FixCode-0023 → v84.42.16b FixCode-0073] 티어 배지 — 이름 바로 옆 자리.
    //   '아리티어' 모드: 아리티어(투명·테두리형, 미보유면 '프리셋 없음') 표시, 호버 시 기존 내부티어.
    //   '내부티어' 모드: 기존 내부티어(채움) 표시, 호버 시 아리티어. 한쪽 값이 없으면 호버 없음.
    const ait = $('[data-ahri-itier]', el);
    if (ait) {
      const av = (!slot.empty && ahriPresetOn()) ? ahriCardVals(slot).tier : ''; // [FixCode-0097]
      const missing = !slot.empty && ahriMissingOf(slot);
      ait.dataset.innerTier = ahriPresetOn() ? innerV : '';
      ait.dataset.ahriTier = av;
      ait.dataset.ahriMissing = missing ? '1' : '';
      ait.dataset.tierMode = ahriTierModeOn() ? 'ahri' : 'inner';
      ait.dataset.hoverable = (ahriPresetOn() && innerV && (av || missing)) ? '1' : '';
      if (ahriPresetOn()) {
        applyTierBadge(ait, ahriTierModeOn() ? 'ahri' : 'inner', innerV, av, missing);
      } else {
        ait.textContent = '';
        ait.hidden = true;
        ait.dataset.tier = '';
        ait.className = 'itier ahri';
        ait.setAttribute('aria-label', '아리티어');
      }
    }
    const st = $('[data-stier]', el);
    if (st) {
      const tk = String((slot.empty ? 'UNRANKED' : (slot.tier || 'UNRANKED'))).toUpperCase();
      const unranked = tk === 'UNRANKED';
      st.hidden = !!slot.empty;
      st.dataset.tier = tk;
      const img = $('[data-stier-img]', st);
      if (img) {
        img.hidden = unranked;
        if (!unranked) {
          const src = `../${tk}.png`;
          if (img.getAttribute('src') !== src) img.setAttribute('src', src);
        }
      }
      setText($('[data-stier-label]', st), slot.empty ? '' : (unranked ? '언랭' : (slot.tierLabel || '')));
      setText($('[data-stier-lp]', st), unranked || slot.empty ? '' : `${slot.lp || 0}LP`);
    }
    const champs = $('[data-champs]', el);
    if (champs) {
      const html = slot.empty ? '' : (displayPresetOf() === 'ahri'
        ? champChips(ahriChamps(slot), '모스트', 10)
        : champChips(slot.most, '모스트') + champChips(slot.op, '고승률'));
      if (champs._html !== html) { champs.innerHTML = html; champs._html = html; }
    }
    const wr = $('[data-wr]', el);
    const wrPct = slot.empty ? 0 : Math.max(0, Math.min(100, slot.wr == null ? 0 : slot.wr));
    if (wr) wr.style.width = wrPct + '%';
    // [12차 id 209-2 → 14차 id 222] 카드 하단 승률 바마다 실제 승률 % 숫자 — 비어 있는 칸은 '—'
    //  · 숫자는 트랙 끝이 아니라 **채워진 바가 끝나는 지점**을 따라간다(--wr, styles.css)
    const wpct = $('[data-wrpct]', el);
    if (wpct) {
      const w = slot.empty || slot.wr == null ? null : Number(slot.wr);
      wpct.style.setProperty('--wr', String(wrPct));
      wpct.textContent = w == null || !isFinite(w)
        ? '—'
        : (Math.abs(w - Math.round(w)) < 0.05 ? Math.round(w) + '%' : w.toFixed(1) + '%');
      wpct.classList.toggle('is-empty', w == null || !isFinite(w));
    }
    $$('.tool', el).forEach((b) => {
      const kind = b.dataset.tool;
      b.disabled = !!slot.empty || (kind === 'share' && !slot.name);
      b.dataset.name = slot.empty ? '' : (slot.name || '');
    });
  }

  // 🖼 [2026-12-17 아리 요청] 밴 추천 — 텍스트 대신 챔피언 초상화 아이콘(+ 이름 칩 폴백).
  //   툴팁은 "이름 · 승률 % · 판수" (통계가 없으면 있는 것만). 로드 실패 이미지는 capture 오류 핸들러가 이름 칩으로 바꿔 준다.
  function banTip(c) {
    const bits = [];
    if (c && c.wr != null) bits.push(`승률 ${c.wr}%`);
    if (c && c.count != null) bits.push(`${c.count}판`);
    return bits.length ? `${c.name} · ${bits.join(' · ')}` : (c && c.name) || '';
  }

  function renderBanList(side, team) {
    const el = $(side === 'blue' ? '#blueBan' : '#redBan');
    if (!el) return;
    const list = Array.isArray(team.banList) ? team.banList : [];
    const sig = JSON.stringify([list, team.ban || '']);
    if (el._sig === sig) return;
    el._sig = sig;
    if (!list.length) {
      el.classList.remove('ban-icons');
      el.textContent = team.ban || '자유 밴';
      return;
    }
    el.classList.add('ban-icons');
    el.innerHTML = list.map((c) => {
      const tip = banTip(c);
      if (c.icon) {
        return `<img class="ban-ico" src="${esc(c.icon)}" alt="${esc(c.name || '')}" data-name="${esc(c.name || '')}" loading="lazy">`;
      }
      return `<span class="ban-chip" aria-label="${esc(tip)}">${esc(c.name || '')}</span>`;
    }).join('');
  }

  function renderTeam(side, team) {
    const slots = ensureSlots(side);
    (team.slots || []).forEach((slot, i) => renderSlot(slots[i],
      slot && !slot.empty ? Object.assign({}, slot, { pos: effectivePos(slot) }) : slot));
    renderBanList(side, team);
    // [v84.42.10b FixCode-0067] 가로줄·숫자는 프리셋과 무관하게 유미 계산식(team.winRate).
    //   아리전용 점(●)·%는 아래 FixCode-0056 블록에서 그대로 유지한다.
    const wr = team.winRate == null ? null : team.winRate;
    const fill = $(side === 'blue' ? '#blueWrFill' : '#redWrFill');
    if (fill) fill.style.width = (wr == null ? 0 : Math.max(0, Math.min(100, wr))) + '%';
    setText($(side === 'blue' ? '#blueWrNum' : '#redWrNum'), wr == null ? '-' : wr + '%');
    // [v84.41.25b FixCode-0056 세션38] 아리전용 전투력 점·% — 값·표시 조건·기준은 백엔드 판정
    //   (ahriDotBlue/ahriDotRed/ahriDotBasis). 프론트는 재계산·모드 추측 없이 null이면 숨긴다.
    //   점·라벨 위치만 양끝 클램프하고 표시 수치는 그대로 소수 1자리로 보여준다.
    const _dotV = S.snap ? (side === 'blue' ? S.snap.ahriDotBlue : S.snap.ahriDotRed) : null;
    const _dot = $(side === 'blue' ? '#blueAhriDot' : '#redAhriDot');
    const _dotNum = $(side === 'blue' ? '#blueAhriDotNum' : '#redAhriDotNum');
    const _wrap = $(side === 'blue' ? '#blueWrWrap' : '#redWrWrap');
    const _showDot = _dotV != null && isFinite(Number(_dotV));
    if (_wrap) _wrap.classList.toggle('has-ahri-dot', !!_showDot);
    if (_dot) _dot.hidden = !_showDot;
    if (_dotNum) _dotNum.hidden = !_showDot;
    if (_showDot) {
      const _v = Math.max(0, Math.min(100, Number(_dotV)));
      const _basisTxt = S.snap.ahriDotBasis === 'lane' ? '라인 적용' : '평균 티어';
      const _label = '아리전용 전투력 예상 승률 ' + _v.toFixed(1) + '% (' + _basisTxt + ' 기준)';
      if (_dot) {
        _dot.style.left = 'clamp(6px, ' + _v + '%, calc(100% - 6px))';
        _dot.setAttribute('aria-label', _label);
      }
      if (_dotNum) {
        _dotNum.style.left = 'clamp(20px, ' + _v + '%, calc(100% - 20px))';
        _dotNum.textContent = _v.toFixed(1) + '%';
        _dotNum.setAttribute('aria-label', _label);
      }
    }
  }

  // 🦊 [v84.38.14b id 441·450] 표시 데이터 프리셋에 따라 시너지 정보 영역을 바꾼다.
  //   · 아리 프리셋: 여우 말풍선 숨김(CSS html[data-preset="ahri"] .bubble) · 셋째 카드 제목 '인간상성'
  //   · 유미 프리셋: 기존 그대로(말풍선 유지 · '적팀 인간상성')
  function applyPresetUi() {
    const preset = displayPresetOf();
    const root = document.documentElement;
    if (root.getAttribute('data-preset') !== preset) root.setAttribute('data-preset', preset);
    const h = document.querySelector('#synNemesis h3');
    if (h) setText(h, preset === 'ahri' ? '인간상성' : '적팀 인간상성');
  }

  // [v84.38.15b id 468] 순수 게임명(닉네임 옆 #태그 없이) · 주격 조사
  function synShort(nm) {
    const s = String(nm == null ? '' : nm).trim();
    const cut = s.indexOf('#');
    return (cut > 0 ? s.slice(0, cut) : s).trim() || s;
  }
  function synGa(nm) {
    const s = String(nm || '').trim();
    if (!s) return '가';
    const c = s.charCodeAt(s.length - 1);
    return (c >= 0xAC00 && c <= 0xD7A3 && (c - 0xAC00) % 28) ? '이' : '가';
  }
  function renderSynergy(key, card, ahriMode) {
    const map = { good: 'synGood', bad: 'synBad', nemesis: 'synNemesis' };
    const el = document.getElementById(map[key] || '');
    if (!el || !card) return;
    const pill = $('.pill', el);
    const box = $('.syn-lines', el);
    const sig = JSON.stringify([card, !!ahriMode]);
    if (el._sig === sig) return;
    el._sig = sig;
    const h3 = $('h3', el);
    if (h3 && card.title) setText(h3, card.title);
    el.classList.toggle('calm', !!card.quiet);
    setText(pill, card.pill || (card.quiet ? '평온' : '주의'));
    if (box) {
      // 🦊 [v84.38.15b id 468] 아리 프리셋 — 팀 묶음·앞 이모지 없이, 닉네임(순수 게임명)을 굵고 진하게
      const pairs = Array.isArray(card.pairs) ? card.pairs : [];
      if (ahriMode && pairs.length) {
        box.innerHTML = pairs.map((p) => {
          const a = synShort(p.a), b = synShort(p.b);
          // [v84.38.16b id 474] 인간상성 표기 통일 — 'vs' 형식 (불리한 쪽 a 가 항상 앞 — id 465)
          const nm = key === 'nemesis'
            ? `<b class="syn-nm">${esc(a)}</b> vs <b class="syn-nm">${esc(b)}</b> `
            : `<b class="syn-nm">${esc(a)}</b>·<b class="syn-nm">${esc(b)}</b> `;
          return `<p class="syn-pair">${nm}<span class="syn-rec">${p.games || 0}판 ${p.wins || 0}승 ${p.losses == null ? 0 : p.losses}패</span> <em class="syn-wr">${p.wr == null ? '—' : p.wr}%</em></p>`;
        }).join('');
      } else {
        box.innerHTML = (card.lines && card.lines.length ? card.lines : ['- 특이사항 없음'])
          .map((l) => `<p>${esc(l)}</p>`).join('');
      }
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
      labels._built = true;
    }
    const names = radar.labels || ['탑', '정글', '미드', '원딜', '서폿'];
    const bVals = radar.blue || [];
    const rVals = radar.red || [];
    // id 183: 각 라인별 승률(%) — 블루 전투력 / (블루+레드) 비중
    const lanePct = names.map((_, i) => {
      const b = bVals[i]; const r = rVals[i];
      const bn = typeof b === 'number' && isFinite(b);
      const rn = typeof r === 'number' && isFinite(r);
      if (!bn && !rn) return null;
      const bv = bn ? Math.max(0, b) : 0; const rv = rn ? Math.max(0, r) : 0;
      const sum = bv + rv;
      const bp = sum > 0 ? Math.round((bv / sum) * 100) : 50;
      return { b: bp, r: 100 - bp };
    });
    const labSig = JSON.stringify([names, lanePct]);
    if (labels._sig !== labSig && radar.labels) {
      labels._sig = labSig;
      labels.innerHTML = names.map((name, i) => {
        const [x, y] = pt(i, R + 12);
        const p = lanePct[i];
        const pct = p ? `<tspan class="rd-pct" x="${x.toFixed(1)}" dy="10">${p.b}%</tspan>` : '';
        return `<text x="${x.toFixed(1)}" y="${y.toFixed(1)}">${esc(name)}${pct}</text>`;
      }).join('');
    }
    const lw = $('#laneWr');
    if (lw && lw._sig !== labSig) {
      lw._sig = labSig;
      lw.innerHTML = names.map((name, i) => {
        const p = lanePct[i];
        return `<div class="lw"><b>${esc(name)}</b>`
          + (p ? `<em class="b">${p.b}%</em><em class="r">${p.r}%</em>` : '<em class="b">-</em><em class="r">-</em>') + '</div>';
      }).join('');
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
    // [세션31] 아리 프리셋 기준일(asOf) 표시 — 데이터가 언제 기준인지 보이게
    const _ahriAsOf = (displayPresetOf() === 'ahri' && snap.ahriPreset && snap.ahriPreset.asOf)
      ? ' · 아리 ' + snap.ahriPreset.asOf + ' 기준' : '';
    setText($('#appVersion'), (app.version ? 'v' + app.version : '') + _ahriAsOf);
    // [v84.45.36b FixCode-0154] 동기화 상태는 툴팁으로만 노출(레이아웃 불변)
    { const _ap = snap.ahriPreset || {};
      const _t = [_ap.source || '', _ap.lastSyncOk ? '동기화 ' + _ap.lastSyncOk : '',
                  _ap.lastSyncError ? '오류 ' + _ap.lastSyncError : ''].filter(Boolean).join(' · ');
      const _av = $('#appVersion'); if (_av && _t) _av.setAttribute('aria-label', '아리 프리셋 ' + _t); }
    document.title = '스쿼드해체분석기' + (app.version ? ' [v' + app.version + ']' : '');
    setText($('#lcuStatus'), app.status || '');
    const lcuBox = $('.topright .lcu');  // [v84.45.13b FixCode-0131] 미리보기에서 LCU 줄 숨김
    if (lcuBox) lcuBox.style.display = (app.preview === true) ? 'none' : '';
    const dot = $('#lcuDot');
    if (dot) {
      dot.classList.remove('idle', 'warn');
      if (app.phase === 'OFFLINE' || app.phase === 'IDLE') dot.classList.add('idle');
      if (app.phase === 'CHAMPSELECT') dot.classList.add('warn');
    }
    setText($('#banLine'), app.bans && app.bans.trim() ? app.bans : '🚫 10밴 현황: 대기 중');

    manualSyncCheck(snap);   // [FixCode-0104] 원본 보관 + 동결 중 감지(게임 시작/방 해산/퇴장)
    if (S.manualDirty && S.frozenTeams) {
      renderTeam('blue', S.frozenTeams.blue || {});
      renderTeam('red', S.frozenTeams.red || {});
    } else {
      renderTeam('blue', snap.teams && snap.teams.blue || {});
      renderTeam('red', snap.teams && snap.teams.red || {});
    }
    manualResetBtnSync();
    syncCardRadarHover();   // [FixCode-0115] 폴링 재렌더 뒤에도 카드 호버 그래프 표기 유지
    // 🦊 [v84.38.14b id 450·452] 아리 프리셋은 전용 기준(20판↑·65%↑ / 35%↓ / 다른 팀 20판↑·25%↓)으로 계산된
    //   synergy_ahri 를 쓴다. 유미 프리셋은 기존 synergy 그대로.
    applyPresetUi();
    const ahriMode = displayPresetOf() === 'ahri';
    const syn = (ahriMode && snap.synergy_ahri) ? snap.synergy_ahri : (snap.synergy || {});
    renderSynergy('good', syn.good, ahriMode);
    renderSynergy('bad', syn.bad, ahriMode);
    renderSynergy('nemesis', syn.nemesis, ahriMode);
    renderBubble((snap.briefing && snap.briefing.text) || '');
    renderRadar(snap.radar);
    if (S.drawerOpen) {
      // 서랍을 열어 둔 동안의 기준은 '초안' — 1초 폴링이 미리보기를 저장본으로 되돌리지 않게 한다.
      if (snap.settings) S.settings = snap.settings;
      applyPanelVisibility(snap.settings);
    } else {
      if (snap.theme) themeVars(snap.theme);
      if (snap.settings) syncControls(snap.settings);
    }
    // 🎨 [아리 요청 128~130] 멤버 팝업·대기실 탭·6지표 레이더(popup.js)가 같은 스냅샷을 쓰도록 알린다
    // [v84.42.29b FixCode-0088] 세션 토글 값을 스냅샷에 실어 리스트 연동 유지(저장값은 불변)
    if (S.ahriTierSession != null && snap.settings) snap.settings.posView = S.ahriTierSession;
    // [FixCode-0104] 팝업(.mpop-role 등)도 유효 포지션/동결본을 보도록 팀 정보만 교체해 알린다
    const outSnap = (S.manualDirty && S.frozenTeams)
      ? Object.assign({}, snap, { teams: cloneTeams(S.frozenTeams) }) : snap;
    if (outSnap !== snap) {
      ['blue', 'red'].forEach((side) => {
        const t = outSnap.teams[side];
        if (t && t.slots) t.slots = t.slots.map((s) => (s && !s.empty
          ? Object.assign({}, s, { pos: effectivePos(s) }) : s));
      });
    }
    try { window.dispatchEvent(new CustomEvent('squad:state', { detail: outSnap })); } catch (e) {}
  }

  // ── 설정 UI ─────────────────────────────────────────────────
  function buildSwatches() {
    const box = $('#swatches');
    if (!box || box._built) return;
    box.innerHTML = THEMES.map((t) => `
      <button class="swatch" data-theme="${t.key}">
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
      if (S.drawerOpen) { setDraft({ theme: b.dataset.theme }); return; }
      savePatch({ theme: b.dataset.theme });
    });
  }

  function buildAccentChips() {
    const box = $('#accentChips');
    if (!box || box._built) return;
    box.innerHTML = ACCENTS.map((c) => `<button data-accent="${c}" style="background:${c}" aria-label="강조색 ${c}"></button>`).join('');
    box._built = true;
    box.addEventListener('click', (e) => {
      const b = e.target.closest('[data-accent]');
      if (!b) return;
      if (S.drawerOpen) { setDraft({ web_accent: b.dataset.accent }); return; }
      savePatch({ web_accent: b.dataset.accent });
    });
  }

  function mark(on, sel, attr) {
    $$(sel).forEach((b) => b.classList.toggle('on', b.getAttribute(attr) === String(on)));
  }

  function syncControls(st) {
    S.settings = st;
    applyPresetUi();                       // 🦊 [v84.38.14b id 441·450] 미리보기 중에도 프리셋 표시가 즉시 따라온다
    // [v84.41.15b FixCode-0046] BGM 일시정지 기억을 일러스트 켜기 전에 반영 — 재실행 시 자동재생 방지
    BGM.paused = !!st.ahriBgmPaused;
    YBGM.paused = !!st.yuumiBgmPaused;
    // 아리·유미 일러스트 (기본 꺼짐, 상호배타 — 둘 다 true 인 옛 저장값은 유미 우선으로 한쪽만)
    setSideArt(!!st.sideArt && !st.yuumiArt, false);
    setYuumiArt(!!st.yuumiArt, false);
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
    // 🗣 [아리 요청 5] 브리핑 프리셋 — 일반(기본 브리핑) / 아리(브리핑을 모두 비운 백지)
    mark(st.briefPreset === 'ahri' ? 'ahri' : 'normal', '#briefSeg button', 'data-brief');
    mark(st.displayPreset === 'ahri' ? 'ahri' : 'yumi', '#displaySeg button', 'data-display');   // [v84.38.02b #10]
    // [v84.42.33b FixCode-0092] 아리 데이터 프리셋에서는 대기실 모스트 선택 섹션 숨김 (web_pos_view 저장값은 변경 없음)
    show($('#mostBlock'), st.displayPreset !== 'ahri');
    // 🗺 [2026-12-17 아리 요청] 미니맵 브리핑 — ON/OFF 토글 + 간격 슬라이더(10~60초, 5초 단위)
    const mmCb = $('#setMinimap');
    if (mmCb) mmCb.checked = !!st.minimapBrief;
    // 🎙 [v84.42.09b FixCode-0065] 브리핑 항목별 토글(기본 켬)
    [['#setBriefCannon', 'briefCannon'], ['#setBriefCrab', 'briefCrab'], ['#setBriefGrub', 'briefGrub'],
     ['#setBriefHerald', 'briefHerald'], ['#setBriefBaron', 'briefBaron'], ['#setBriefDragon', 'briefDragon']]
      .forEach(([id, f]) => { const el = $(id); if (el) el.checked = st[f] !== false; });
    const mmInt = $('#setMinimapInt');
    const mmVal = st.minimapInterval == null ? 30 : Number(st.minimapInterval);
    if (mmInt && document.activeElement !== mmInt) { mmInt.value = mmVal; setText($('#minimapIntOut'), mmVal + '초'); }
    // 🔊 [2026-12-17 아리 요청 6] 미니맵·오브젝트 브리핑 볼륨
    const mmVol = $('#setMinimapVol'), obVol = $('#setObjVol');
    const mmV = st.minimapVolume == null ? 100 : Number(st.minimapVolume);
    const obV = st.objBriefVolume == null ? 100 : Number(st.objBriefVolume);
    if (mmVol && document.activeElement !== mmVol) { mmVol.value = mmV; setText($('#minimapVolOut'), mmV + '%'); }
    if (obVol && document.activeElement !== obVol) { obVol.value = obV; setText($('#objVolOut'), obV + '%'); }
    // 🗺 [2026-12-17 아리 요청 7] 간격·미니맵 볼륨·오브젝트 볼륨 슬라이더는 '아리' 프리셋에서만 보인다
    show($('#ariBriefOnly'), st.briefPreset === 'ahri');
    // 🗺 [11차 id 195-1] 미니맵 브리핑 항목 자체도 '아리' 프리셋에서만 보인다 — 일반 프리셋은 통째로 숨김
    show($('#minimapBlock'), st.briefPreset === 'ahri');
    // 🖥 [23차 id 287] 창 크기 프리셋 5개 — 미선택(auto)이면 어느 버튼도 켜지지 않는다
    mark(['min', '1280x720', '1600x900', '1920x1080', 'max'].includes(st.winPreset) ? st.winPreset : 'auto',
         '#winSeg button', 'data-win');
    // 🧭 [22차 id 275] 시작 시 오른쪽 화면 탭 — 'auto' 면 아직 고르지 않은 상태(마지막 탭 기억)
    const startTab = START_TABS.indexOf(st.startTab) >= 0 ? st.startTab : 'auto';
    $$('#startTabSeg button').forEach((b) => b.classList.toggle('on', startTab !== 'auto' && b.dataset.start === startTab));
    const goCb = $('#setGhostOverlay'); if (goCb) goCb.checked = !!st.ghostOverlay;
    const gotCb = $('#setGhostOverlayTop'); if (gotCb) gotCb.checked = !!st.ghostOverlayTop;
    const lpsCb = $('#setLolpsCard'); if (lpsCb) lpsCb.checked = st.lolpsCard !== false;  // [FixCode-0161]
    // [v84.42.19b FixCode-0076] 시작 탭 아래 작은 문구(#startTabHint) 제거
    // 🔑 [21차 id 274-1] 스해분PRO 구독 토큰 상태 — 토큰 값 자체는 화면으로 내려오지 않는다(등록 여부·끝 4자리만)
    const pro = (st && st.pro) || (settingsOf() || {}).pro || {};   // 초안(draft)에는 토큰이 없다 — 저장된 상태에서 읽는다
    setText($('#proState'), pro.has ? ('등록됨 · ' + (pro.hint || '')) : '미입력');
    const proOut = $('#proState');
    if (proOut) proOut.classList.toggle('is-on', !!pro.has);
    const tab = $('#posViewTab');
    if (tab) {
      // 🦊 [v84.42.13b FixCode-0070] 아리 프리셋+고스트밴픽왕이면 상단 토글을
      //   기본 '아리티어'(보라) ↔ 클릭 '내부티어'(초록)로 표시. 그 외는 기존 문구 그대로.
      const ahriTab = !!(S.snap && S.snap.app && S.snap.app.pro)
        && ((st && st.displayPreset) || (settingsOf() || {}).displayPreset) === 'ahri';
      const tierPosView = ahriTab && S.ahriTierSession != null ? !!S.ahriTierSession : !!st.posView;
      tab.textContent = ahriTab
        ? (tierPosView ? '아리티어' : '내부티어')
        : (st.posView ? '포지션별' : '전체라인');
      tab.classList.toggle('is-ahri-tier', ahriTab && tierPosView);
      tab.classList.toggle('is-inner-tier', ahriTab && !tierPosView);
    }
    // 🖥 [아리 요청 4] 우측 패널 숨김 상태는 서버(config.json)가 기억한다
    applyPanelVisibility(st);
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
    playYuumiVideo(on && S.yuumiArt);
    if (persist) savePatch({ web_animation: !!on });
  }

  // [v84.42.04b FixCode-0060] 배경·BGM 탭 썸네일 카드 선택 상태 표시(상호배타는 기존 토글이 담당)
  function syncArtPreview() {
    [['ahri', S.sideArt], ['yuumi', S.yuumiArt]].forEach(([key, on]) => {
      const card = document.querySelector(`[data-art-card="${key}"]`);
      if (card) card.classList.toggle('is-on', !!on);
      const thumb = $(key === 'ahri' ? '#ahriArtThumb' : '#yuumiArtThumb');
      if (thumb) thumb.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
  }

  // 아리 일러스트 배경 — 기본은 꺼짐(오른쪽 패널이 깔끔한 단색 배경). 켜면 영상이 재생된다.
  function setSideArt(on, persist = true) {
    on = !!on;
    if (on && S.yuumiArt) setYuumiArt(false, persist);   // [v84.41.7b] 아리·유미 상호배타
    S.sideArt = on;
    const art = $('#sideArt');
    const side = $('#side');
    if (art) art.hidden = !on;
    if (side) side.classList.toggle('no-art', !on);
    const cb = $('#setSideArt');
    if (cb) cb.checked = on;
    playVideo(on && S.anim);
    syncArtPreview();
    bgmSetEnabled(on);                       // 🎵 [18차 id 256] 일러스트와 함께 BGM 도 켜고 끈다
    if (persist) savePatch({ web_side_art: on });
  }

  function playVideo(on) {
    const v = $('#ahriVideo');
    if (!v) return;
    if (on) { const p = v.play(); if (p && p.catch) p.catch(() => {}); }
    else { try { v.pause(); v.currentTime = 0; } catch (e) {} }
  }

  // [v84.41.7b FixCode-0038] 유미 일러스트 배경 — 아리와 상호배타, 영상 확대는 CSS(.yuumi-video scale).
  function setYuumiArt(on, persist = true) {
    on = !!on;
    if (on && S.sideArt) setSideArt(false, persist);
    S.yuumiArt = on;
    const art = $('#yuumiArt');
    const side = $('#side');
    if (art) art.hidden = !on;
    if (side) side.classList.toggle('no-art', !(on || S.sideArt));
    const cb = $('#setYuumiArt');
    if (cb) cb.checked = on;
    playYuumiVideo(on && S.anim);
    syncArtPreview();
    yuumiBgmSetEnabled(on);
    if (persist) savePatch({ web_yuumi_art: on });
  }

  function playYuumiVideo(on) {
    const v = $('#yuumiVideo');
    if (!v) return;
    if (on) { const p = v.play(); if (p && p.catch) p.catch(() => {}); }
    else { try { v.pause(); v.currentTime = 0; } catch (e) {} }
  }

  // [v84.41.7b FixCode-0038] 유미 BGM — 아리 BGM과 같은 방식(재생/멈춤·진행 바·음량, 반복).
  const YBGM = { el: null, want: false, vol: 5, armed: false, auto: false, paused: false };
  function yuumiBgmEl() { if (!YBGM.el) YBGM.el = $('#yuumiBgm'); return YBGM.el; }
  function yuumiBgmSync() {
    const a = yuumiBgmEl(); const fill = $('#yuumiBgmFill'); const time = $('#yuumiBgmTime');
    if (a && fill) {
      const dur = isFinite(a.duration) && a.duration > 0 ? a.duration : 0;
      const pct = dur ? Math.min(100, a.currentTime / dur * 100) : 0;
      fill.style.width = pct.toFixed(2) + '%';
      const track = $('#yuumiBgmTrack');
      if (track) track.setAttribute('aria-valuenow', String(Math.round(pct)));
      if (time) time.textContent = bgmClock(a.currentTime);
    }
    const play = $('#yuumiBgmPlay');
    if (play) {
      const on = !!(a && !a.paused);
      play.classList.toggle('on', on);
      play.setAttribute('aria-pressed', on ? 'true' : 'false');
      play.textContent = on ? '❚❚' : '▶';
    }
    const vlab = $('#yuumiBgmVlab');
    if (vlab) vlab.textContent = Math.round(YBGM.vol) + '%';
  }
  function yuumiBgmStart() {
    const a = yuumiBgmEl(); if (!a) return;
    a.loop = true; a.volume = Math.max(0, Math.min(1, YBGM.vol / 100));
    const p = a.play(); if (p && p.catch) p.catch(() => { yuumiBgmArmOnce(); });
    yuumiBgmSync();
  }
  function yuumiBgmPause(reset) {
    const a = yuumiBgmEl(); if (!a) return;
    try { a.pause(); if (reset) a.currentTime = 0; } catch (e) {}
    yuumiBgmSync();
  }
  function yuumiBgmArmOnce() {
    if (YBGM.armed) return; YBGM.armed = true;
    const resume = () => {
      document.removeEventListener('pointerdown', resume, true);
      document.removeEventListener('keydown', resume, true);
      YBGM.armed = false;
      if (YBGM.want && YBGM.auto) yuumiBgmStart();
    };
    document.addEventListener('pointerdown', resume, true);
    document.addEventListener('keydown', resume, true);
  }
  function yuumiBgmSetEnabled(on) {
    on = !!on; const was = YBGM.want; YBGM.want = on;
    const bar = $('#yuumiBgmBar'); if (bar) bar.hidden = !on;
    if (!on) { if (was) yuumiBgmPause(true); return; }
    // [v84.41.15b FixCode-0046] 일시정지를 기억한 상태면 켜져도 자동재생하지 않는다(재생 버튼으로만 해제)
    if (!was && !YBGM.paused) { YBGM.auto = true; yuumiBgmStart(); }
    else if (!was) { YBGM.auto = false; yuumiBgmSync(); }
  }
  function bindYuumiBgm() {
    const a = yuumiBgmEl(); const bar = $('#yuumiBgmBar');
    if (!a || !bar || bar._bgmBound) return;
    bar._bgmBound = true;
    a.loop = true; a.volume = Math.max(0, Math.min(1, YBGM.vol / 100));
    $('#yuumiBgmPlay').addEventListener('click', () => {
      const el = yuumiBgmEl();
      if (el && !el.paused) { YBGM.want = true; YBGM.auto = false; YBGM.paused = true; savePatch({ web_yuumi_bgm_paused: true }); yuumiBgmPause(false); return; }
      YBGM.want = true; YBGM.auto = true; YBGM.paused = false; savePatch({ web_yuumi_bgm_paused: false }); yuumiBgmStart();
    });
    $('#yuumiBgmStop').addEventListener('click', () => { YBGM.auto = false; YBGM.paused = true; savePatch({ web_yuumi_bgm_paused: true }); yuumiBgmPause(true); });
    const vol = $('#yuumiBgmVol');
    if (vol) {
      vol.value = String(YBGM.vol);
      vol.addEventListener('input', (e) => {
        YBGM.vol = Math.max(0, Math.min(100, Number(e.target.value) || 0));
        a.volume = YBGM.vol / 100; yuumiBgmSync();
      });
    }
    const track = $('#yuumiBgmTrack');
    if (track) {
      track.addEventListener('click', (e) => {
        const r = track.getBoundingClientRect();
        if (!r.width || !isFinite(a.duration) || !a.duration) return;
        a.currentTime = Math.max(0, Math.min(a.duration, (e.clientX - r.left) / r.width * a.duration));
        yuumiBgmSync();
      });
    }
    ['timeupdate', 'loadedmetadata', 'durationchange', 'play', 'pause'].forEach((ev) => a.addEventListener(ev, yuumiBgmSync));
    bar.hidden = !YBGM.want;
    yuumiBgmSync();
  }

  // 🎵 [18차 id 256] 아리 일러스트 BGM — 일러스트 토글이 켜져 있는 동안 반복 재생한다.
  //  · 토글 바로 아래에 재생/멈춤 버튼 · 진행 바 · 음량 슬라이더를 보이고, 끄면 음악도 멈추고 바를 숨킨다.
  //  · WebView2·브라우저는 첫 조작 전 자동재생을 막을 수 있다 → 막히면 그 다음 클릭·키 입력에서 한 번만 재개한다.
  //  · [19차 id 262] 아리님 — "볼륨 초기 설정 5%로 맞춰줘 · 일시정지 버튼이 안 먹힌다".
  //    기본 음량 60 → 5%. 일시정지가 안 먹히던 원인은 두 가지였다:
  //     ① 재생 버튼(#bgmPlay) 핸들러가 늘 bgmStart()(= play())만 불렀다 — ❚❚ 를 눌러도 다시 재생.
  //     ② 화면은 1초마다 스냅샷을 받아 syncControls → setSideArt → bgmSetEnabled(true) 를 타는데,
  //        이 함수가 매번 bgmStart() 를 불러 **멈춘 음악을 곧바로 다시 틀었다**(사용자가 멈춰도 1초 뒤 부활).
  //     → 재생 버튼은 재생/일시정지를 토글하고, bgmSetEnabled 는 '꺼짐 → 켜짐'으로 바뀔 때만 새로 튼다.
  const BGM = { el: null, want: false, vol: 5, armed: false, auto: false, paused: false };

  function bgmEl() {
    if (!BGM.el) BGM.el = $('#ahriBgm');
    return BGM.el;
  }

  function bgmBar(on) {
    const bar = $('#bgmBar');
    if (bar) bar.hidden = !on;
  }

  function bgmClock(t) {
    t = Math.max(0, Number(t) || 0);
    const s = Math.floor(t % 60);
    return Math.floor(t / 60) + ':' + (s < 10 ? '0' + s : s);
  }

  function bgmSync() {
    const a = bgmEl();
    const fill = $('#bgmFill');
    const time = $('#bgmTime');
    if (a && fill) {
      const dur = isFinite(a.duration) && a.duration > 0 ? a.duration : 0;
      const pct = dur ? Math.min(100, a.currentTime / dur * 100) : 0;
      fill.style.width = pct.toFixed(2) + '%';
      const track = $('#bgmTrack');
      if (track) track.setAttribute('aria-valuenow', String(Math.round(pct)));
      if (time) time.textContent = bgmClock(a.currentTime);
    }
    const play = $('#bgmPlay');
    if (play) {
      const on = !!(a && !a.paused);
      play.classList.toggle('on', on);
      play.setAttribute('aria-pressed', on ? 'true' : 'false');
      play.textContent = on ? '❚❚' : '▶';
    }
    const vlab = $('#bgmVlab');
    if (vlab) vlab.textContent = Math.round(BGM.vol) + '%';
  }

  function bgmStart() {
    const a = bgmEl();
    if (!a) return;
    a.loop = true;
    a.volume = Math.max(0, Math.min(1, BGM.vol / 100));
    const p = a.play();
    if (p && p.catch) p.catch(() => { bgmArmOnce(); });   // 자동재생 차단 → 첫 조작에서 재개
    bgmSync();
  }

  function bgmPause(reset) {
    const a = bgmEl();
    if (!a) return;
    try { a.pause(); if (reset) a.currentTime = 0; } catch (e) {}
    bgmSync();
  }

  function bgmArmOnce() {
    if (BGM.armed) return;
    BGM.armed = true;
    const resume = () => {
      document.removeEventListener('pointerdown', resume, true);
      document.removeEventListener('keydown', resume, true);
      BGM.armed = false;
      // [19차 id 262] 한 번 멈춘 뒤(사용자가 ❚❚)에는 재개하지 않는다 — 자동재생만 풀린 경우에 이어 튼다.
      if (BGM.want && BGM.auto) bgmStart();
    };
    document.addEventListener('pointerdown', resume, true);
    document.addEventListener('keydown', resume, true);
  }

  function bgmSetEnabled(on) {
    on = !!on;
    const was = BGM.want;
    BGM.want = on;
    bgmBar(on);
    if (!on) {
      if (was) bgmPause(true);            // 끄면 정지 + 처음으로
      return;
    }
    // 🏗️ [19차 id 262] 이미 켜져 있던 경우에는 다시 틀지 않는다 — 1초 폴링이 일시정지를 되살리던 원인
    // [v84.41.15b FixCode-0046] 일시정지를 기억한 상태면 켜져도 자동재생하지 않는다(재생 버튼으로만 해제)
    if (!was && !BGM.paused) { BGM.auto = true; bgmStart(); }
    else if (!was) { BGM.auto = false; bgmSync(); }
  }

  function bindBgm() {
    const a = bgmEl();
    const bar = $('#bgmBar');
    if (!a || !bar || bar._bgmBound) return;
    bar._bgmBound = true;
    a.loop = true;
    a.volume = Math.max(0, Math.min(1, BGM.vol / 100));
    $('#bgmPlay').addEventListener('click', () => {
      // 🏗️ [19차 id 262] ▶ = 재생, ❚❚ = 일시정지 (예전에는 늘 play() 만 불러 일시정지가 안 먹혔다)
      const el = bgmEl();
      if (el && !el.paused) { BGM.want = true; BGM.auto = false; BGM.paused = true; savePatch({ web_ahri_bgm_paused: true }); bgmPause(false); return; }
      BGM.want = true; BGM.auto = true; BGM.paused = false; savePatch({ web_ahri_bgm_paused: false }); bgmStart();
    });
    $('#bgmStop').addEventListener('click', () => { BGM.auto = false; BGM.paused = true; savePatch({ web_ahri_bgm_paused: true }); bgmPause(true); });
    const vol = $('#bgmVol');
    if (vol) {
      vol.value = String(BGM.vol);
      vol.addEventListener('input', (e) => {
        BGM.vol = Math.max(0, Math.min(100, Number(e.target.value) || 0));
        a.volume = BGM.vol / 100;
        bgmSync();
      });
    }
    const track = $('#bgmTrack');
    if (track) {
      track.addEventListener('click', (e) => {           // 진행 바를 누르면 그 위치로 이동
        const r = track.getBoundingClientRect();
        if (!r.width || !isFinite(a.duration) || !a.duration) return;
        a.currentTime = Math.max(0, Math.min(a.duration, (e.clientX - r.left) / r.width * a.duration));
        bgmSync();
      });
    }
    ['timeupdate', 'loadedmetadata', 'durationchange', 'play', 'pause'].forEach((ev) => a.addEventListener(ev, bgmSync));
    bar.hidden = !BGM.want;
    bgmSync();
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
    // FixCode-0118: 알 수 없는 팩은 다른 목소리로 대체하지 않는다(미리듣기 무음).
    const key = pack === 'gyeoul' ? 'winter' : pack;
    const dir = VOICE_DIRS[key];
    if (!dir) return '';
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
    const p = pack === 'gyeoul' ? 'winter' : pack;
    if (!VOICE_DIRS[p]) { toast('미리듣기 음성을 재생하지 못했어요'); return; }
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
    // 🖥 [아리 요청 1] 서랍 안에서는 '미리보기'로만 적용한다 — 저장은 「설정 저장」 버튼.
    //   (기본값 복원 후 저장하지 않고 닫으려 해도 같은 경고가 뜨도록 dirty 를 그대로 쓴다)
    if (S.drawerOpen) {
      clearTimeout(S.previewTimer);
      setDraft({ theme: 'default', web_accent: '', web_opacity: 78, web_glow: 70, web_font_scale: 100,
                 web_animation: true, web_side_art: false, web_yuumi_art: false, web_pos_view: true,
                 voice_pack: 'default', voice_volume: 100, brief_preset: 'normal',
                 minimap_brief: false, minimap_interval: 30, minimap_volume: 100, obj_brief_volume: 100,
                 brief_cannon: true, brief_crab: true, brief_grub: true,
                 brief_herald: true, brief_baron: true, brief_dragon: true,
                 web_start_tab: 'auto' });   // 🧭 [22차 id 275] 시작 탭도 기본(마지막 탭)으로
      toast('기본값을 미리 보여 드려요 — 「설정 저장」을 누르면 저장돼요', 3200);
      return;
    }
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
    setYuumiArt(false, false);
    const root = document.documentElement.style;
    root.setProperty('--op', '0.78'); root.setProperty('--glow', '0.7'); root.setProperty('--fs', '1');
    S.settings = Object.assign({}, S.settings || {}, DEMO_DEFAULTS);
    syncControls(S.settings);
    toast('기본값으로 되돌렸어요');
  }

  // 🖥 [23차 id 287] 창 크기 프리셋 5개 — 화면에만 먼저 적용(미리보기), 저장하면 config.json 에도 쓴다
  const WIN_SIZE = { min: [1024, 576], '1280x720': [1280, 720], '1600x900': [1600, 900], '1920x1080': [1920, 1080] };
  async function previewWinPreset(key) {
    const api = S.bridge;
    if (!api || !api.apply_win_preset) return;
    try { await api.apply_win_preset(key); } catch (e) { /* 미리보기 실패는 저장 때 다시 */ }
  }

  // 🔑 [21차 id 274-1] 스해분PRO 구독 토큰 저장/지우기 — 값은 서버로만 가고 화면엔 상태(등록 여부)만 남는다
  async function saveProToken(clear = false) {
    const api = S.bridge;
    if (!api) { toast('미리보기 모드에서는 저장할 수 없어요'); return; }
    const inp = $('#proTokenInput');
    const val = inp ? String(inp.value || '').trim() : '';
    if (!clear && !val) { toast('토큰을 입력해 주세요'); if (inp) inp.focus(); return; }
    const patch = clear ? { coach_token_clear: true } : { coach_token: val };
    try {
      const res = await api.apply_settings(patch, true);
      if (res && res.ok) {
        if (inp) inp.value = '';
        const st = (res.state && res.state.settings) || {};
        const pro = st.pro || {};
        setText($('#proState'), pro.has ? ('등록됨 · ' + (pro.hint || '')) : '미입력');
        const po = $('#proState'); if (po) po.classList.toggle('is-on', !!pro.has);
        toast(clear ? '저장된 토큰을 지웠어요' : (pro.has ? '스해분PRO 토큰을 저장했어요' : '저장했지만 형식이 비어 있는 것 같아요'));
      } else {
        toast('저장하지 못했어요');
      }
    } catch (e) { toast('저장하지 못했어요: ' + e); }
  }

  // ── 설정 서랍 열고 닫기 ─────────────────────────────────────────
  function openDrawer() {
    if (S.helpOpen) closeHelp();   // [v84.43.11b FixCode-0112] 설정·도움말 동시 열림 방지
    S.drawerOpen = true;
    S.savedSnapshot = settingsToDraft(settingsOf());   // 서랍을 연 순간의 '저장된' 설정
    S.draft = Object.assign({}, S.savedSnapshot);
    // 🏗️ [19차 id 260] 아리님 — "레드, 블루팀 멤버 상세 팝업창을 연 상태로 설정창을 열면 ...
    //  설정창 위에 얹혀버리는 현상". 설정창을 열 때 열려 있는 매치업 팝업·대기실 멤버 상세를 함께 닫는다.
    try { window.dispatchEvent(new CustomEvent('squad:closepanels')); } catch (e) {}
    if (window.__mpop && typeof window.__mpop.closeAllPanels === 'function') window.__mpop.closeAllPanels();
    show($('#drawer'), true);
    show($('#drawerScrim'), true);
    let lastTab = 'screen';
    try { lastTab = localStorage.getItem('sa-set-tab') || 'screen'; } catch (e) {}
    selectSetTab(lastTab);
    buildSwatches();
    buildAccentChips();
    syncControls(S.draft);
    updateDirtyUi();
  }
  function closeDrawer() {
    S.drawerOpen = false;
    clearTimeout(S.previewTimer);
    showWarn(false);
    show($('#drawer'), false);
    show($('#drawerScrim'), false);
  }

  // [v84.43.11b FixCode-0112] 도움말 모달 — 전 사용자, 저장 없음, 설정과 동시 열림 방지
  function openHelp() {
    if (S.drawerOpen) {
      if (isDirty()) { showWarn(true); return; }   // 저장 안 한 변경: 경고 후 도움말 미열림
      closeDrawer();
    }
    try { window.dispatchEvent(new CustomEvent('squad:closepanels')); } catch (e) {}
    if (window.__mpop && typeof window.__mpop.closeAllPanels === 'function') window.__mpop.closeAllPanels();
    S.helpOpen = true;
    show($('#helpModal'), true);
  }
  function closeHelp() {
    S.helpOpen = false;
    show($('#helpModal'), false);
  }

  // ── 메뉴 동작 ───────────────────────────────────────────────
  async function nav(name) {
    const api = S.bridge;
    if (name === 'positions') {
      // [v84.42.24b FixCode-0083] 아리 프리셋+구독이면 상단 토글 클릭을 저장하지 않고
      //   세션 값으로만 전환한다. 유미 프리셋·비구독의 포지션별/전체라인 저장은 기존 유지.
      if (ahriPresetOn()) {
        S.ahriTierSession = !ahriTierPosView();
        // [v84.42.29b FixCode-0088] 대기실 인원 리스트도 상단 토글과 즉시 연동
        if (S.snap && S.snap.settings) S.snap.settings.posView = S.ahriTierSession;
        syncControls(S.settings || {});
        if (S.snap) { try { window.dispatchEvent(new CustomEvent('squad:state', { detail: S.snap })); } catch (e) {} }
        if (S.snap && S.snap.teams) {
          renderTeam('blue', S.snap.teams.blue || {});
          renderTeam('red', S.snap.teams.red || {});
        }
        return;
      }
      const next = !(S.settings && S.settings.posView);
      savePatch({ web_pos_view: next });
      if (S.settings) S.settings.posView = next;
      syncControls(S.settings || {});
      // 🦊 [v84.42.16b FixCode-0073] 카드 배지도 다음 스냅샷을 기다리지 않고 즉시 전환
      if (S.snap && S.snap.settings) S.snap.settings.posView = next;
      if (S.snap && S.snap.teams) {
        renderTeam('blue', S.snap.teams.blue || {});
        renderTeam('red', S.snap.teams.red || {});
      }
      return;
    }
    if (name === 'squad') { openExternal(SITE); return; }
    if (name === 'draft') { openExternal(DRAFT_TOOL); return; }
    if (!api) { toast('미리보기 모드에서는 실행할 수 없어요'); return; }
    // 🎮 [22차 id 276·277] 팀초대·호출자초대·내전진행 — 코어 기능을 웹 패널로
    //   👑 [2026-12-26] 팀뽑선정은 내전진행 보드에 합쳤다(팀장 2인 뽑기) — 별도 탭·패널 없음
    if (name === 'invite') { doInvite(); return; }
    if (name === 'called') { openCalled(); return; }
    if (name === 'scrim') { openScrim(); return; }
    if (name === 'spectate') { openSpectate(); return; }  // [v84.45.22b FixCode-0140] 팀뽑관전(읽기 전용)
    try {
      const res = await api.action(name);
      if (res && res.open) { openExternal(res.open); return; }
      if (res && res.donate) { showDonate(res.donate); return; }
      if (res && res.panel) {                          // 코어가 '이 패널을 열어라' 라고 답한 경우
        if (res.panel === 'invite') { doInvite(); return; }
        if (res.panel === 'called') { openCalled(); return; }
        if (res.panel === 'scrim') { openScrim(); return; }
        if (res.panel === 'teampick') { openScrim(); return; }   // 팀뽑선정 요청도 내전진행 보드로
      }
      if (res && res.note) { toast(res.note, 3400); return; }
      if (res && res.ok === false && res.error) toast(res.error);
    } catch (e) { toast('실행하지 못했어요: ' + e); }
  }

  function openExternal(url) {
    if (S.bridge) { S.bridge.open_url(url); return; }
    window.open(url, '_blank');
  }

  // 💝 후원하기 — 창 크기와 무관하게 잘리지 않는다(21차 id 270)
  //   예전엔 인라인 스타일 카드 하나를 화면 가운데에 띄워, 창이 낮으면 위/아래가 잘렸다.
  //   지금은 스크림이 스크롤되고 카드가 max-height 안에서 스스로 스크롤된다(작은 창·큰 글씨 모두 안전).
  function showDonate(info) {
    const box = document.createElement('div');
    box.className = 'donate-scrim';
    box.setAttribute('role', 'dialog');
    box.setAttribute('aria-modal', 'true');
    box.setAttribute('aria-label', '후원하기');
    box.innerHTML = `
      <div class="donate-card" role="document">
        <div class="donate-head">
          <h2>💝 후원하기</h2>
          <button class="donate-x" data-copy="close" aria-label="닫기">✕</button>
        </div>
        <p class="donate-desc">분석기·SQUAD.GG·디스코드 봇은 클랜원 한 명이 사비로 굴리고 있어요.<br>AI 비용·서버비에 그대로 들어갑니다. 부담 갖지 마세요 🙏</p>
        <div class="donate-acct">
          <div class="dbank">${esc(info.bank || '')}</div>
          <div class="dnum">${esc(info.acct || '')}</div>
          <div class="dname">예금주 ${esc(info.name || '')}</div>
        </div>
        <div class="donate-btns">
          <button class="ghost" data-copy="acct">계좌번호 복사</button>
          <button class="ghost" data-copy="all">전체 복사</button>
          <button class="ghost donate-close" data-copy="close">닫기</button>
        </div>
      </div>`;
    document.body.appendChild(box);
    const card = box.querySelector('.donate-card');
    // 스크림·카드 어디를 눌러도 닫히되, 카드 안의 글자를 드래그하던 클릭은 무시한다
    box.addEventListener('click', (e) => {
      const b = e.target.closest('[data-copy]');
      if (!b) { if (!card.contains(e.target)) box.remove(); return; }
      const kind = b.dataset.copy;
      if (kind === 'close') { box.remove(); return; }
      const text = kind === 'all'
        ? `${info.bank || ''} ${info.acct || ''} ${info.name || ''}`
        : String(info.acct || '').replace(/-/g, '');
      if (S.bridge) S.bridge.copy_text(text);
      toast('복사했어요');
      setTimeout(() => box.remove(), 700);
    });
    document.addEventListener('keydown', function _esc(e) {
      if (e.key !== 'Escape') return;
      document.removeEventListener('keydown', _esc);
      box.remove();
    });
    // 카드가 화면보다 길면 스크롤 위치를 맨 위로(가운데 정렬 상태에서 위가 잘려 보이지 않게)
    try { card.scrollTop = 0; } catch (e) { /* noop */ }
  }

  // ══════════════════════════════════════════════════════════════════
  //  🎮 [22차 id 276·277] 상단 메뉴 — 팀초대 · 호출자초대 · 내전진행 · 팀뽑선정
  //   · 실행은 전부 코어가 한다(pywebview api.core_action → squad_analyzer._web_core_action).
  //     웹 UI 는 명단을 보여 주고 고르게 하고, 결과를 그린다.
  //   · 창은 후원 모달처럼 화면 위에 뜨고 스크롤된다(.act-scrim — styles.css).
  // ══════════════════════════════════════════════════════════════════
  const ACT = { el: null, poll: 0, inviteBusy: false };

  async function core(name, payload) {
    const api = S.bridge;
    if (!api || !api.core_action) return { ok: false, message: '미리보기 모드에서는 실행할 수 없어요' };
    try {
      return (await api.core_action(name, payload || {})) || { ok: false, message: '응답이 없어요' };
    } catch (e) {
      return { ok: false, message: '실행하지 못했어요: ' + e };
    }
  }

  function actClose() {
    clearInterval(ACT.poll);
    ACT.poll = 0;
    if (ACT.el) { try { ACT.el.remove(); } catch (e) {} ACT.el = null; }
  }

  // 공통 창 틀 — header/body/footer 를 돌려주고, data-act 버튼은 onAction 으로 보낸다.
  function actPanel(opts) {
    actClose();
    const box = document.createElement('div');
    box.className = 'act-scrim';
    box.setAttribute('role', 'dialog');
    box.setAttribute('aria-modal', 'true');
    box.setAttribute('aria-label', opts.title || '기능');
    box.innerHTML = `
      <div class="act-card${opts.wide ? ' is-wide' : ''}" role="document">
        <header class="act-head">
          <h2>${esc(opts.title || '')}</h2>
          ${opts.badge ? `<span class="act-badge">${esc(opts.badge)}</span>` : ''}
          <button class="act-x" type="button" data-act="close" aria-label="닫기">✕</button>
        </header>
        ${opts.sub ? `<p class="act-sub">${esc(opts.sub)}</p>` : ''}
        <div class="act-body"></div>
        <footer class="act-foot"></footer>
      </div>`;
    box.addEventListener('click', (e) => {
      if (e.target === box) { actClose(); return; }
      const b = e.target.closest('[data-act]');
      if (!b) return;
      if (b.dataset.act === 'close') { actClose(); return; }
      if (opts.onAction) opts.onAction(b.dataset.act, b, e);
    });
    document.body.appendChild(box);
    ACT.el = box;
    return { box, card: box.querySelector('.act-card'),
             body: box.querySelector('.act-body'), foot: box.querySelector('.act-foot') };
  }

  // 짧은 결과는 토스트로, 긴 안내(여러 줄)는 작은 창으로 보여 준다.
  function actResult(title, ok, msg) {
    const text = String(msg || (ok ? '보냈어요' : '실패했어요'));
    if (ok && text.length <= 46 && text.indexOf('\n') < 0) { toast(text); return; }
    const p = actPanel({ title: title, badge: ok ? '완료' : '확인 필요' });
    p.body.innerHTML = `<div class="act-msg ${ok ? 'is-ok' : 'is-warn'}">${esc(text).replace(/\n/g, '<br>')}</div>`;
    p.foot.innerHTML = '<button class="ghost" type="button" data-act="close">닫기</button>';
  }

  const normNm = (s) => String(s || '').replace(/\s/g, '').trim().toLowerCase();

  // ── 🎮 팀초대 ─────────────────────────────────────────────
  async function doInvite() {
    if (!S.bridge) { toast('미리보기 모드에서는 실행할 수 없어요'); return; }
    if (ACT.inviteBusy) { toast('🎮 팀초대를 보내는 중이에요 — 잠시만요'); return; }
    ACT.inviteBusy = true;
    toast('🎮 음성방 인원에게 로비 초대를 보내는 중이에요…', 5000);
    const r = await core('invite');
    ACT.inviteBusy = false;
    actResult('🎮 팀초대', !!r.ok, r.message || r.error || '');
  }

  // ── 📣 호출자초대 ────────────────────────────────────────
  async function openCalled() {
    if (!S.bridge) { toast('미리보기 모드에서는 실행할 수 없어요'); return; }
    const p = actPanel({ title: '📣 호출자초대', wide: true,
      sub: '웹 ⚔️내전출석의 📣 호출 확정 명단이에요. 체크한 사람에게 롤 로비 초대를 보냅니다.' });
    const state = { roster: [], me: '', picked: {} };
    const selCount = () => Object.keys(state.picked).filter((k) => state.picked[k]).length;

    const drawFoot = () => {
      const n = selCount();
      p.foot.innerHTML = `<button class="ghost" type="button" data-act="all">전체 선택</button>
        <button class="ghost" type="button" data-act="none">전체 해제</button>
        <button class="ghost" type="button" data-act="reload">다시 불러오기</button>
        <button class="ghost act-right" type="button" data-act="close">닫기</button>
        <button class="save-btn" type="button" data-act="go"${n ? '' : ' disabled'}>${n ? '선택한 ' + n + '명 초대' : '초대'}</button>`;
    };

    const draw = () => {
      if (!state.roster.length) {
        p.body.innerHTML = '<div class="act-empty">지금 📣 호출 확정 명단이 비어 있어요.<br>진행자가 웹 ⚔️내전출석에서 대기자를 호출하면 여기에 떠요.</div>';
        drawFoot();
        return;
      }
      p.body.innerHTML = `<div class="act-list">${state.roster.map((r, i) => {
        const mine = !!state.me && normNm(r.riot) === normNm(state.me);
        return `<label class="act-row${mine ? ' is-me' : ''}">
          <input type="checkbox" data-i="${i}"${state.picked[i] && !mine ? ' checked' : ''}${mine ? ' disabled' : ''}>
          <span class="act-nm">${esc(r.name || r.riot || '')}</span>
          <span class="act-riot">${esc(r.riot || '')}${mine ? ' · 나(초대 안 함)' : ''}</span>
          ${r.note ? `<span class="act-tag">${esc(r.note)}</span>` : ''}
        </label>`;
      }).join('')}</div>`;
      p.body.querySelectorAll('input[data-i]').forEach((cb) => cb.addEventListener('change', () => {
        state.picked[cb.dataset.i] = !!cb.checked;
        drawFoot();
      }));
      drawFoot();
    };

    const load = async () => {
      p.body.innerHTML = '<div class="act-empty">명단 불러오는 중…</div>';
      const r = await core('called_roster');
      state.roster = r.roster || [];
      state.me = r.me || '';
      state.picked = {};
      state.roster.forEach((row, i) => { state.picked[i] = !!row.riot && normNm(row.riot) !== normNm(state.me); });
      if (!r.ok && !state.roster.length) {
        p.body.innerHTML = `<div class="act-empty">${esc(r.message || '명단을 불러오지 못했어요')}</div>`;
        drawFoot();
        return;
      }
      draw();
    };

    ACT.el.addEventListener('click', async (e) => {
      const b = e.target.closest('[data-act]');
      if (!b) return;
      const act = b.dataset.act;
      if (act === 'close' || act === 'all' || act === 'none' || act === 'reload' || act === 'go') {
        if (act === 'close') { actClose(); return; }
        if (act === 'all') { Object.keys(state.picked).forEach((k) => { state.picked[k] = true; }); draw(); return; }
        if (act === 'none') { Object.keys(state.picked).forEach((k) => { state.picked[k] = false; }); draw(); return; }
        if (act === 'reload') { load(); return; }
        if (act === 'go') {
          const sel = Object.keys(state.picked).filter((k) => state.picked[k]).map((k) => state.roster[k].riot);
          if (!sel.length) { toast('초대할 사람을 한 명 이상 골라 주세요'); return; }
          b.disabled = true; b.textContent = '⏳ 보내는 중';
          const r = await core('called_invite', { selected: sel });
          actResult('📣 호출자초대', !!r.ok, r.message || r.error || '');
        }
      }
    });
    load();
  }

  // ── 🎲 내전진행 (👑 팀뽑선정 '팀장 2인 뽑기' 통합) ──────────────
  //   [2026-12-26 요청] 팀뽑선정 탭을 내전진행 버튼으로 합쳤다 — 팀장 2인 뽑기와
  //   가위바위보 → 선/후 → 진영 → 1-2-2-2-1 지명을 이 보드 하나에서 한 번에 진행한다.
  //   · 5:5 팀짜기·라인 추천은 뺐다(팀장 2인 뽑기만 유지).
  //   · 뽑은 팀장 2인은 scrim_start 의 captains 로 넘겨 가위바위보를 그 둘만 한다(이기면 선/후).
  const SCRIM_PHASE = { starting: '⏳ 로비 확인 중', running: '▶ 진행 중', rps: '✊ 가위바위보',
    side: '➡️ 선/후 선택', color: '🚩 진영 선택', draft: '📋 지명 진행',
    done: '🏁 종료', aborted: '⛔ 중단', error: '⚠️ 오류', idle: '대기' };

  // 🦊 [v84.40.11b FixCode-0026 → v84.40.12b FixCode-0029·0031①] 팀뽑선정 명단의 내부티어 —
  //   조건이면 아리티어(투명·티어색)로 교체, 비프리셋은 '프리셋 없음'
  const tpTier = (c) => (ahriPresetOn() && c && c.ahriTier)
    ? `<i class="tp-ahri${ahriTierCls(c.ahriTier)}" aria-label="아리티어">${esc(c.ahriTier)}</i>`
    : (ahriMissingOf(c)
      ? '<i class="tp-ahri is-nopreset" aria-label="아리티어 프리셋 없음">프리셋 없음</i>'
      : (c && c.tier ? `<i>${esc(c.tier)}</i>` : ''));

  // 👑 팀장 2인 뽑기 결과 카드 — 참가자 선택 화면 위에 붙는다
  function tpCaptainsHtml(tp) {
    if (!tp) {
      return `<div class="scrim-sec">
        <div class="scrim-sec-head"><b>👑 팀장 2인 뽑기</b><span>전투력차 1 이내에서 가장 비슷한 두 명을 팀장으로 (직전 판 팀장 회피)</span></div>
        <button class="scrim-cap-btn" type="button" data-act="caps"><b>👑 팀장 2인 뽑기</b><span>뽑은 두 팀장이 가위바위보로 선/후를 정해요</span></button>
      </div>`;
    }
    if (!tp.ok) {
      return `<div class="scrim-sec">
        <div class="scrim-sec-head"><b>👑 팀장 2인 뽑기</b></div>
        <div class="act-msg is-warn">${esc(tp.message || '뽑지 못했어요')}</div>
        <div class="scrim-cap-btns"><button class="ghost sm" type="button" data-act="caps-again">🔁 다시 뽑기</button></div>
      </div>`;
    }
    return `<div class="scrim-sec">
      <div class="scrim-sec-head"><b>👑 팀장 2인 뽑기</b><span>가위바위보로 선/후를 정해요</span></div>
      <div class="tp-caps">
        <div class="tp-cap"><i>팀장 A</i><b>${esc((tp.a.name || '').split('#')[0])}</b>
          <span>${tpTier(tp.a)}${(tp.a.tier || (ahriPresetOn() && (tp.a.ahriTier || tp.a.ahriPresetMissing))) ? ' · ' : ''}${esc(tp.a.pos || '')} · ⚔${esc(tp.a.pw)}</span></div>
        <div class="tp-vs">VS</div>
        <div class="tp-cap"><i>팀장 B</i><b>${esc((tp.b.name || '').split('#')[0])}</b>
          <span>${tpTier(tp.b)}${(tp.b.tier || (ahriPresetOn() && (tp.b.ahriTier || tp.b.ahriPresetMissing))) ? ' · ' : ''}${esc(tp.b.pos || '')} · ⚔${esc(tp.b.pw)}</span></div>
      </div>
      <p class="act-hint">${esc(tp.why || '')}</p>
      <div class="scrim-cap-btns">
        <button class="ghost sm" type="button" data-act="caps-again">🔁 다시 뽑기</button>
        <button class="ghost sm" type="button" data-act="announce">📢 로비에 알리기</button>
      </div>
    </div>`;
  }

  async function openScrim() {
    if (!S.bridge) { toast('미리보기 모드에서는 실행할 수 없어요'); return; }
    const p = actPanel({ title: '🎲 내전진행', wide: true,
      sub: '팀장 2인 뽑기 → 가위바위보(선/후) → 진영 → 1-2-2-2-1 지명까지 이 보드 안에서 한 번에 진행합니다.' });
    p.box._tp = null;            // 마지막 팀장 2인 뽑기 결과 { ok, a, b, why, announce }
    p.box._pick = null;          // 참가자 선택 화면 상태·동작(loadScrimPick 이 채운다)
    // 이 보드의 모든 버튼(상태 창·참가자 선택·팀장 뽑기)을 한 곳에서 받는다
    p.box.addEventListener('click', async (e) => {
      const b = e.target.closest('[data-act]');
      if (!b || !b.dataset.act) return;
      const act = b.dataset.act;
      if (act === 'mode') {
        const m = b.dataset.mode || '';
        const r = await core('scrim_mode', { mode: b.classList.contains('is-on') ? '' : m });
        if (r.status) { renderScrimStatus(r.status); }
        toast(r.message || (r.ok ? '게임 방식을 바꿨어요' : '바꾸지 못했어요'));
        return;
      }
      if (act === 'stop' || act === 'rec') { scrimAction(act); return; }
      if (act === 'pick' || act === 'again') {
        await core('scrim_stop');
        delete p.box._scrimPick;
        p.box._scrimSig = null;
        if (act === 'again') {
          const s = await core('scrim_status');
          if (s && s.ok && s.running) { renderScrimStatus(s); toast('중단하는 중… 잠시 후 다시 눌러 주세요'); return; }
        }
        p.box._tp = null;        // 새 판 — 팀장도 다시 뽑는다
        loadScrimPick(p);
        return;
      }
      if (act === 'caps' || act === 'caps-again') { await pickCaptains(p, b); return; }
      if (act === 'announce') {
        const tp = p.box._tp;
        if (!tp || !tp.announce) { toast('알릴 내용이 없어요'); return; }
        b.disabled = true;
        const r = await core('teampick', { kind: 'announce', text: tp.announce });
        b.disabled = false;
        toast(r.message || (r.ok ? '로비에 알렸어요' : '알리지 못했어요'));
        return;
      }
      const pk = p.box._pick;
      if (!pk) return;
      if (act === 'reload') { loadScrimPick(p); return; }
      if (act === 'dummy') { const inp = p.body.querySelector('#scrimDummy'); pk.addDummy(inp ? inp.value : ''); return; }
      if (act === 'undummy') { pk.state.dummies.splice(Number(b.dataset.i), 1); pk.draw(); return; }
      if (act === 'go') { pk.go(b); return; }
    });
    const st = await core('scrim_status');
    if (st && st.ok && (st.running || st.done || st.recPending)) { renderScrimStatus(st); return; }
    loadScrimPick(p);
  }

  // 👑 팀장 2인 뽑기 — 내전진행 보드 안에서 바로 (구 팀뽑선정 탭의 '팀장 2인 뽑기'만 남김)
  async function pickCaptains(p, btn) {
    if (btn) { btn.disabled = true; btn.textContent = '⏳ 뽑는 중…'; }
    const r = await core('teampick', { kind: 'captains' });
    p.box._tp = (r && r.ok)
      ? { ok: true, a: r.a || {}, b: r.b || {}, why: r.why || '', announce: r.announce || '' }
      : { ok: false, message: (r && (r.message || r.error)) || '뽑지 못했어요' };
    const pk = p.box._pick;
    if (pk) pk.draw();
    else toast(p.box._tp.ok ? '팀장을 뽑았어요' : p.box._tp.message);
  }

  function renderScrimStatus(st) {
    const p = ACT.el ? { box: ACT.el, body: ACT.el.querySelector('.act-body'), foot: ACT.el.querySelector('.act-foot') } : null;
    if (!p || !p.body) return;
    if (ACT.el) ACT.el._pick = null;      // 상태 화면에서는 참가자 선택 동작을 쓰지 않는다
    const sig = JSON.stringify([st.phase, st.headline, st.teams, st.remaining, st.dummies, st.mode,
                                st.error, st.done, st.recSent, st.alive, st.recPending]);
    if (p.box._scrimSig !== sig) {
      p.box._scrimSig = sig;
      const teams = st.teams || {};
      const blue = teams['블루'] || [];
      const red = teams['레드'] || [];
      const modes = (st.modes || []).map((m) => `<button type="button" class="gp-chip${st.mode === m ? ' is-on' : ''}" data-act="mode" data-mode="${esc(m)}">${esc(m)}</button>`).join('');
      const canRec = !!st.done && !st.recSent;
      const canStop = !!st.alive;
      p.body.innerHTML = `
        <div class="scrim-head">
          <b class="scrim-phase">${esc(SCRIM_PHASE[st.phase] || st.phase || '')}</b>
          <span class="scrim-line">${esc(st.headline || '')}</span>
        </div>
        ${st.error ? `<div class="act-msg is-warn">${esc(st.error)}</div>` : ''}
        <div class="scrim-teams">
          <div class="scrim-team is-blue"><h4>🔵 블루</h4><p>${blue.length ? blue.map(esc).join(' · ') : '—'}</p></div>
          <div class="scrim-team is-red"><h4>🔴 레드</h4><p>${red.length ? red.map(esc).join(' · ') : '—'}</p></div>
        </div>
        ${(st.remaining || []).length ? `<p class="scrim-meta">남은 인원: ${(st.remaining || []).map(esc).join(', ')}</p>` : ''}
        ${(st.dummies || []).length ? `<p class="scrim-meta">⏳ 아직 안 들어옴: ${(st.dummies || []).map(esc).join(', ')} — 들어오면 자동으로 맞춰요</p>` : ''}
        <div class="scrim-modes"><span>게임 방식</span>${modes || '<em>형탐·동탐·조율</em>'}</div>
        <pre class="scrim-log" id="scrimLog"></pre>`;
      p.foot.innerHTML = `<button class="save-btn" type="button" data-act="rec"${canRec ? '' : ' disabled'}>${st.recSent ? '✅ 기록 올림' : '📋 기록 올리기'}</button>
        <button class="ghost" type="button" data-act="stop"${canStop ? '' : ' disabled'}>⛔ 중단</button>
        <button class="ghost" type="button" data-act="pick">👥 참가자 고르기</button>
        <button class="ghost" type="button" data-act="again">🔁 다시 시작</button>
        <button class="ghost act-right" type="button" data-act="close">닫기</button>`;
    }
    const log = document.getElementById('scrimLog');
    if (log) {
      const lines = st.lines || [];
      if (log._n !== lines.length) { log._n = lines.length; log.textContent = lines.join('\n'); log.scrollTop = log.scrollHeight; }
    }
    if (!ACT.poll) {
      ACT.poll = setInterval(async () => {
        if (!ACT.el || ACT.el._scrimPick) { clearInterval(ACT.poll); ACT.poll = 0; return; }
        const s = await core('scrim_status');
        if (!s || !s.ok) return;
        if (!s.running && !s.done && !s.recPending) return;   // 판이 끝나 기록도 없으면 그대로 둔다
        renderScrimStatus(s);
      }, 1200);
    }
  }


  // ── 👀 [v84.45.22b FixCode-0140] 팀뽑관전 — 읽기 전용 관전 보드 ──────
  //   회의 결론(세션 49): 별도 렌더러 + 관전 전용 스냅샷(spectate_snapshot)만
  //   2.5초 폴링, 조작·드래그 전면 차단, 4단 구성(단계 배지/양 팀 5슬롯/
  //   남은 풀+관전 칩 띠/지명 로그), 완료 결과는 다음 팀뽑·닫기 전까지 유지.
  function spectateHtml(s) {
    // [v84.45.32b FixCode-0150] 세션ID·마지막 갱신·진행 상태·끊김 안내
    const meta = (x) => {
      if (!x) return '';
      const when = x.updated_at
        ? new Date(x.updated_at * 1000).toLocaleTimeString('ko-KR') : '-';
      const recv = x.last_recv_at
        ? new Date(x.last_recv_at * 1000).toLocaleTimeString('ko-KR') : '-';
      const bits = ['상태 ' + esc(x.relay_phase || '대기'),
        '마지막 갱신 ' + when, '마지막 수신 ' + recv];
      if (x.session_id) bits.push('세션 ' + esc(x.session_id));
      if (x.source === 'relay') bits.push('중계 수신');
      if (x.stale) bits.push('⚠ 120초 넘게 갱신이 없어요 — 진행자 송출이 끊겼거나 종료됐을 수 있어요');
      else if (x.relay_waiting) bits.push('중계 서버 연결 대기');
      return `<div class="spec-meta">${bits.join(' · ')}</div>`;
    };
    if (!s || !s.active) {
      // [v84.47.02b FixCode-0164] 정상 빈 방과 중계 오류/미연결 구분
      if (s && s.relay_state === 'error') {
        return '<div class="act-empty">⚠ 중계 서버 오류/미연결이에요'
          + (s.relay_error ? ' (' + esc(s.relay_error) + ')' : '')
          + '.<br>팀뽑이 진행 중이어도 지금은 받아오지 못하고 있어요. 연결이 돌아오면 자동으로 떠요.</div>'
          + meta(s);
      }
      return '<div class="act-empty">지금 진행 중인 팀뽑이 없어요.<br>팀뽑이 시작되면 여기서 실시간으로 볼 수 있어요.'
        + (s && s.relay_state === 'empty'
          ? '<br>중계 서버는 정상 연결됐고, 아직 송출 중인 방이 없어요.' : '')
        + (s && s.relay_waiting
          ? '<br>중계 서버 연결 대기 중이에요 — 진행자가 송출을 시작하면 자동으로 떠요.' : '')
        + '</div>' + meta(s);
    }
    const slots = (arr) => {
      const a = (arr || []).slice(0, 5);
      while (a.length < 5) a.push('');
      return a.map((n) => `<div class="spec-slot${n ? '' : ' is-empty'}">${n ? esc(n) : '—'}</div>`).join('');
    };
    const pool = (s.pool || []).map((n) => `<span class="spec-chip">${esc(n)}</span>`).join('');
    const specs = (s.spectators || []).map((n) => `<span class="spec-chip is-spec">👁 ${esc(n)}</span>`).join('');
    return `
      <div class="spec-board" aria-readonly="true">
        ${meta(s)}
        <div class="scrim-head"><b class="scrim-phase">${esc(s.turn || '')}</b>
          <span class="scrim-line">${esc(s.headline || '')}</span></div>
        <div class="scrim-teams">
          <div class="scrim-team is-blue"><h4>🔵 블루</h4><div class="spec-slots">${slots(s.blue)}</div></div>
          <div class="scrim-team is-red"><h4>🔴 레드</h4><div class="spec-slots">${slots(s.red)}</div></div>
        </div>
        <div class="spec-pool"><b>남은 풀</b>${pool || '<span class="spec-none">없음</span>'}</div>
        <div class="spec-pool is-specs"><b>관전 ${(s.spectators || []).length}명</b>${specs || '<span class="spec-none">없음</span>'}</div>
        <pre class="scrim-log">${esc((s.log || []).join('\n'))}</pre>
      </div>`;
  }

  async function openSpectate() {
    if (!S.bridge) { toast('미리보기 모드에서는 실행할 수 없어요'); return; }
    const p = actPanel({ title: '👀 팀뽑관전', wide: true, badge: '읽기 전용',
      sub: '팀 뽑는 과정을 구경만 하는 화면이에요. 조작은 진행자 보드에서 해요.' });
    p.foot.innerHTML = '<button class="ghost act-right" type="button" data-act="close">닫기</button>';
    const draw = async () => {
      const s = await core('spectate_snapshot');
      if (!ACT.el) return;
      p.body.innerHTML = spectateHtml(s && s.ok ? s : null);
      const log = p.body.querySelector('.scrim-log');
      if (log) log.scrollTop = log.scrollHeight;
    };
    await draw();
    clearInterval(ACT.poll);
    ACT.poll = setInterval(draw, 2500);
  }

  async function loadScrimPick(p) {
    clearInterval(ACT.poll); ACT.poll = 0;
    delete p.box._scrimPick;
    p.box._pick = null;
    p.body.innerHTML = '<div class="act-empty">로비 인원을 읽는 중…</div>';
    const r = await core('scrim_lobby');
    if (!r.ok) {
      p.body.innerHTML = `<div class="act-empty">${esc(r.message || '로비를 읽지 못했어요')}</div>`;
      p.foot.innerHTML = '<button class="ghost" type="button" data-act="reload">다시 읽기</button><button class="ghost act-right" type="button" data-act="close">닫기</button>';
      return;
    }
    const rows = r.rows || [];
    const target = Number(r.target || 10);
    const state = { rows: rows, picked: {}, dummies: [], busy: false };
    rows.forEach((row, i) => { state.picked[i] = !row.spectator; });
    const total = () => state.rows.length + state.dummies.length;
    const chosen = () => state.rows.filter((row, i) => state.picked[i]).map((row) => row.name).concat(state.dummies);
    const roomChosen = () => state.rows.filter((row, i) => state.picked[i]).map((row) => row.name);
    // 뽑아 둔 팀장 2인이 이번 참가자(방 인원)에 둘 다 있으면 넘긴다 — 가위바위보는 그 둘만
    const capsForStart = () => {
      const tp = p.box._tp;
      if (!tp || !tp.ok) return [];
      const rc = roomChosen();
      const hit = (nm) => rc.some((n) => normNm(n) === normNm(nm));
      return (tp.a && tp.b && hit(tp.a.name) && hit(tp.b.name)) ? [tp.a.name, tp.b.name] : [];
    };
    const capsHint = () => {
      const tp = p.box._tp;
      if (!tp || !tp.ok) return '';
      const caps = capsForStart();
      if (caps.length) {
        return `👑 ${String(caps[0]).split('#')[0]} vs ${String(caps[1]).split('#')[0]} — 뽑은 두 팀장만 가위바위보로 선/후를 가려요`;
      }
      return '뽑은 팀장이 참가자에 없어요 — 전체 참가자 가위바위보로 진행해요';
    };
    const ready = () => {
      const t = total(), s = chosen().length;
      return t >= target ? s === target : (s === t && t > 0);
    };
    const hint = () => {
      const t = total(), s = chosen().length;
      if (t <= 0) return '로비에 아무도 없어요';
      if (t >= target) {
        if (s === target) return `참가 ${s}명 — 시작할 수 있어요`;
        return s > target ? `참가 ${s}명 — ${s - target}명을 관전자로 체크해 주세요` : `참가 ${s}명 — ${target - s}명을 더 참가로 체크해 주세요`;
      }
      return s === t ? `참가 ${s}명 — 10명이 안 돼요. 늦는 사람을 아래에 넣어 자리를 미리 채울 수 있어요`
                     : `참가 ${s}/${t}명 — 10명이 안 되니 이 인원으로 시작합니다`;
    };
    const draw = () => {
      p.box._scrimPick = true;
      p.body.innerHTML = `
        ${tpCaptainsHtml(p.box._tp)}
        <div class="scrim-sec">
          <div class="scrim-sec-head"><b>참가자</b><span>방에 ${rows.length}명 있어요. 체크된 사람이 이번 내전 참가자입니다.</span></div>
          <div class="act-list">${state.rows.map((row, i) => `
            <label class="act-row"><input type="checkbox" data-i="${i}"${state.picked[i] ? ' checked' : ''}>
              <span class="act-nm">${esc(row.name || '')}</span>
              ${row.spectator ? '<span class="act-tag">관전 슬롯</span>' : ''}
            </label>`).join('')}</div>
          <div class="act-add">
            <span>➕ 늦는 사람</span>
            <input type="text" id="scrimDummy" placeholder="닉네임" autocomplete="off" spellcheck="false">
            <button class="ghost sm" type="button" data-act="dummy">추가</button>
          </div>
          ${state.dummies.length ? `<div class="act-list">${state.dummies.map((n, i) => `
            <div class="act-row is-dummy"><span class="act-nm">⏳ ${esc(n)}</span>
              <button class="ghost sm" type="button" data-act="undummy" data-i="${i}">✕</button></div>`).join('')}</div>` : ''}
        </div>
        <p class="act-hint">${esc(hint())}</p>
        ${capsHint() ? `<p class="act-hint">${esc(capsHint())}</p>` : ''}`;
      const inp = p.body.querySelector('#scrimDummy');
      if (inp) inp.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); addDummy(inp.value); } });
      p.body.querySelectorAll('input[data-i]').forEach((cb) => cb.addEventListener('change', () => {
        state.picked[cb.dataset.i] = !!cb.checked;
        draw();      // 참가자가 바뀌면 팀장 자격·시작 버튼 문구까지 다시 그린다
      }));
      const caps = capsForStart();
      p.foot.innerHTML = `<span class="act-count">${chosen().length}/${total()}명</span>
        <button class="ghost act-right" type="button" data-act="close">닫기</button>
        <button class="save-btn" type="button" data-act="go"${ready() ? '' : ' disabled'}>${caps.length ? '✊ 가위바위보 시작' : '시작'}</button>`;
    };
    const addDummy = async (typed) => {
      const v = String(typed || '').trim();
      if (!v) return;
      const m = await core('scrim_dummy', { name: v });
      const name = (m && m.name) || v;
      if (state.dummies.some((d) => normNm(d) === normNm(name))) { toast('이미 추가했어요'); return; }
      if (state.rows.some((row) => normNm(row.name) === normNm(name))) { toast(name + ' 님은 이미 방에 있어요'); return; }
      state.dummies.push(name);
      if (m && !m.ok) toast('클랜 기록이 없어 추천 없이 후보로만 나와요: ' + name, 3200);
      draw();
    };
    const go = async (b) => {
      if (!ready() || state.busy) return;
      state.busy = true; b.disabled = true; b.textContent = '⏳ 시작 중';
      const caps = capsForStart();
      const payload = { names: chosen(), dummies: state.dummies.slice(), total: total() };
      if (caps.length) payload.captains = caps;
      const res = await core('scrim_start', payload);
      if (!res.ok) { state.busy = false; b.disabled = false; b.textContent = '시작'; toast(res.message || '시작하지 못했어요'); return; }
      delete p.box._scrimPick;
      p.box._scrimSig = null;
      if (res.status) renderScrimStatus(res.status);
      else { const s = await core('scrim_status'); if (s && s.ok) renderScrimStatus(s); }
      toast(res.message || '내전진행을 시작했어요');
    };
    p.box._pick = { state, draw, addDummy, go };
    draw();
  }

  async function scrimAction(act) {
    if (act === 'stop') {
      const r = await core('scrim_stop');
      if (r.status) renderScrimStatus(r.status);
      toast(r.message || (r.ok ? '중단했어요' : '중단하지 못했어요'));
      return;
    }
    if (act === 'rec') {
      const r = await core('rec_send');
      actResult('📋 기록 올리기', !!r.ok, r.message || r.error || '');
      return;
    }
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
        if (r && r.state) { if (OVERLAY_MODE) dispatchOverlay(r.state); else render(r.state); }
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
      if (st) { if (OVERLAY_MODE) dispatchOverlay(st); else render(st); }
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
    $('#helpBtn').addEventListener('click', openHelp);
    $('#helpCloseX').addEventListener('click', closeHelp);
    $('#helpCloseBtn').addEventListener('click', closeHelp);
    $('#helpModal').addEventListener('click', (e) => { if (e.target && e.target.id === 'helpModal') closeHelp(); });
    // 🖥 [아리 요청 3] ×·백드롭·Esc 모두 같은 길로 — 저장 안 한 변경이 있으면 먼저 경고한다
    // 🎮 [22차 id 276·277] 코어 기능 패널 — ESC 는 다른 창보다 먼저 닫는다
    document.addEventListener('keydown', (e) => {
      if (e.key !== 'Escape') return;
      if (ACT.el) { e.stopPropagation(); actClose(); }
    }, true);

    $('#drawerClose').addEventListener('click', requestClose);
    document.querySelectorAll('[data-set-tab-btn]').forEach((b) => {
      b.addEventListener('click', () => selectSetTab(b.dataset.setTabBtn));
    });
    $('#drawerScrim').addEventListener('click', requestClose);
    document.addEventListener('keydown', (e) => {
      if (e.key !== 'Escape') return;
      if (S.warnOpen) { showWarn(false); return; }        // 경고창만 닫기(계속 편집)
      if (S.helpOpen) { closeHelp(); return; }            // [v84.43.11b FixCode-0112] 도움말 닫기
      if (S.drawerOpen) requestClose();
    });

    // 설정 저장·경고 버튼 — [v84.38.14b id 449] 설정 저장을 누르면 저장 후 설정창을 자동으로 닫는다
    $('#saveSettingsBtn').addEventListener('click', () => saveDraft(true));
    $('#warnCancel').addEventListener('click', () => showWarn(false));
    $('#warnDiscard').addEventListener('click', discardDraft);
    $('#warnSave').addEventListener('click', () => saveDraft(true));
    $('#closeWarn').addEventListener('click', (e) => { if (e.target && e.target.id === 'closeWarn') showWarn(false); });

    // id 179: 시너지 정보 숨기기 기능 제거 — 패널 숨김 버튼·복원 칩 없음
    // 🖼 [2026-12-17 아리 요청] 밴 추천 초상화 로드 실패(오프라인·신규 챔피언) → 이름 칩으로 폴백(error 는 버블 안 하므로 capture)
    document.addEventListener('error', (e) => {
      const img = e.target;
      if (!img || !img.classList || !img.classList.contains('ban-ico')) return;
      const span = document.createElement('span');
      span.className = 'ban-chip';
      span.textContent = img.dataset.name || img.alt || '';
      img.replaceWith(span);
    }, true);

    $('#animToggle').addEventListener('click', () => setAnim(!S.anim, true));
    // [v84.43.03b FixCode-0104] '초기화' — 수동 변경 해제 + 최신 LCU 동기화 재개
    const _manualReset = $('#manualResetBtn');
    if (_manualReset) _manualReset.addEventListener('click', resetManual);
    bindLobbyDrag();   // [v84.43.13b FixCode-0114] 리스트 → 카드 드래그
    $('#setAnim').addEventListener('change', (e) => {
      if (S.drawerOpen) { setDraft({ web_animation: e.target.checked }); return; }
      setAnim(e.target.checked, true);
    });
    $('#setSideArt').addEventListener('change', (e) => {
      if (S.drawerOpen) { setDraft({ web_side_art: e.target.checked }); return; }
      setSideArt(e.target.checked, true);
    });
    const yuumiCb = $('#setYuumiArt');
    if (yuumiCb) yuumiCb.addEventListener('change', (e) => {
      if (S.drawerOpen) { setDraft({ web_yuumi_art: e.target.checked }); return; }
      setYuumiArt(e.target.checked, true);
    });
    // [v84.42.04b FixCode-0060] 썸네일 클릭도 같은 토글 경로(초안·상호배타·일시정지 기억 유지)
    [['#ahriArtThumb', '#setSideArt'], ['#yuumiArtThumb', '#setYuumiArt']].forEach(([thumbSel, cbSel]) => {
      const thumb = $(thumbSel);
      if (!thumb) return;
      thumb.addEventListener('click', () => {
        const cb = $(cbSel);
        if (!cb) return;
        cb.checked = !cb.checked;
        cb.dispatchEvent(new Event('change', { bubbles: true }));
      });
    });
    bindBgm();                               // 🎵 [18차 id 256] BGM 바 연결
    bindYuumiBgm();                          // [v84.41.7b FixCode-0038] 유미 BGM 바 연결

    $('#modeSeg').addEventListener('click', (e) => {
      const b = e.target.closest('[data-mode]');
      if (!b) return;
      mark(b.dataset.mode, '#modeSeg button', 'data-mode');
      if (S.drawerOpen) { setDraft({ ui_mode: b.dataset.mode }); return; }
      savePatch({ ui_mode: b.dataset.mode });
    });
    $('#restartBtn').addEventListener('click', () => {
      if (S.bridge) S.bridge.restart_app();
      toast('분석기를 다시 시작합니다...');
    });

    // 🖥 [21차 id 274-2] 창 크기 — 누르면 미리보기로 바로 적용(설정 저장에서 config.json 에도 기록)
    $('#winSeg').addEventListener('click', (e) => {
      const b = e.target.closest('[data-win]');
      if (!b) return;
      const key = b.dataset.win;
      mark(key, '#winSeg button', 'data-win');
      if (S.draft) S.draft.winPreset = key;
      updateDirtyUi();
      previewWinPreset(key);
    });
    // 🧭 [22차 id 275] 시작 시 오른쪽 화면 탭 — 서랍 안 값이라 「설정 저장」으로만 확정된다
    const startSeg = $('#startTabSeg');
    if (startSeg) startSeg.addEventListener('click', (e) => {
      const b = e.target.closest('[data-start]');
      if (!b) return;
      const v = b.dataset.start;
      mark(v, '#startTabSeg button', 'data-start');
      if (S.drawerOpen) { setDraft({ web_start_tab: v }); return; }
      savePatch({ web_start_tab: v });
    });
    // [v84.45.17b FixCode-0135] 고스트 오버레이 토글
    [['#setGhostOverlay', 'web_ghost_overlay'], ['#setGhostOverlayTop', 'web_ghost_overlay_top'], ['#setLolpsCard', 'show_lolps_card']].forEach(([sel, key]) => {
      const cb = $(sel);
      if (cb) cb.addEventListener('change', (e) => {
        if (S.drawerOpen) { setDraft({ [key]: e.target.checked }); return; }
        savePatch({ [key]: e.target.checked });
      });
    });
    // 🔑 [21차 id 274-1] 스해분PRO 토큰 — 저장·지우기는 그 자리에서 바로(config.json)
    $('#proTokenSave').addEventListener('click', () => saveProToken());
    $('#proTokenClear').addEventListener('click', () => saveProToken(true));
    $('#proTokenInput').addEventListener('keydown', (e) => {
      if (e.key === 'Enter') { e.preventDefault(); saveProToken(); }
    });

    $('#posSeg').addEventListener('click', (e) => {
      const b = e.target.closest('[data-pos]');
      if (!b) return;
      S.ahriTierSession = null;   // [FixCode-0083] 설정 서랍에서 명시 변경하면 세션 토글 해제
      if (S.drawerOpen) { setDraft({ web_pos_view: b.dataset.pos === '1' }); return; }
      savePatch({ web_pos_view: b.dataset.pos === '1' });
    });
    $('#voiceSeg').addEventListener('click', (e) => {
      const b = e.target.closest('[data-voice]');
      if (!b) return;
      mark(b.dataset.voice, '#voiceSeg button', 'data-voice');
      if (S.drawerOpen) {
        setDraft({ voice_pack: b.dataset.voice });      // 미리듣기는 그대로 — 초안만 바뀐다
        playVoicePreview(b.dataset.voice);
        return;
      }
      savePatch({ voice_pack: b.dataset.voice });
      if (S.settings) S.settings.voicePack = b.dataset.voice;
      playVoicePreview(b.dataset.voice);
    });
    // 🗣 [아리 요청 5] 브리핑 프리셋 — 서랍 안 값이라 저장 버튼으로만 확정된다
    const briefSeg = $('#briefSeg');
    if (briefSeg) briefSeg.addEventListener('click', (e) => {
      const b = e.target.closest('[data-brief]');
      if (!b) return;
      mark(b.dataset.brief, '#briefSeg button', 'data-brief');
      if (S.drawerOpen) { setDraft({ brief_preset: b.dataset.brief }); return; }
      savePatch({ brief_preset: b.dataset.brief });
    });
    // 🏗️ [v84.38.02b #10] 표시 데이터 프리셋 — 서랍 안 값이라 저장 버튼으로만 확정된다
    const displaySeg = $('#displaySeg');
    if (displaySeg) displaySeg.addEventListener('click', (e) => {
      const b = e.target.closest('[data-display]');
      if (!b) return;
      mark(b.dataset.display, '#displaySeg button', 'data-display');
      if (S.drawerOpen) { setDraft({ display_preset: b.dataset.display }); return; }
      savePatch({ display_preset: b.dataset.display });
    });
    // 🗺 [2026-12-17 아리 요청] 미니맵 브리핑 — 서랍 안 값이라 저장 버튼으로만 확정된다
    const mmToggle = $('#setMinimap');
    if (mmToggle) mmToggle.addEventListener('change', (e) => {
      if (S.drawerOpen) { setDraft({ minimap_brief: e.target.checked }); return; }
      savePatch({ minimap_brief: e.target.checked });
    });
    // 🎙 [v84.42.09b FixCode-0065] 브리핑 항목별 토글 — 서랍 안 값이라 저장 버튼으로만 확정
    $$('[data-brief-item]').forEach((el) => el.addEventListener('change', (e) => {
      const patch = {}; patch[e.target.dataset.briefItem] = e.target.checked;
      if (S.drawerOpen) { setDraft(patch); return; }
      savePatch(patch);
    }));
    const mmRange = $('#setMinimapInt');
    if (mmRange) mmRange.addEventListener('input', () => {
      const n = Math.max(5, Math.min(60, Math.round(Number(mmRange.value) / 5) * 5));
      setText($('#minimapIntOut'), n + '초');
      if (S.drawerOpen) setDraft({ minimap_interval: n }); else savePatch({ minimap_interval: n });
    });
    const vpBtn = $('#voicePreviewBtn');
    if (vpBtn) vpBtn.addEventListener('click', () => {
      const on = $('#voiceSeg button.on');
      playVoicePreview((on && on.dataset.voice) || (S.draft && S.draft.voicePack) ||
                       (S.settings && S.settings.voicePack) || 'default');
    });
    const resetBtn = $('#resetSettingsBtn');
    if (resetBtn) resetBtn.addEventListener('click', resetSettings);

    const bindRange = (id, key, out) => {
      const el = $(id);
      if (!el) return;
      el.addEventListener('input', () => {
        setText($(out), el.value + '%');
        const patch = {}; patch[key] = Number(el.value);
        if (S.drawerOpen) setDraft(patch); else savePatch(patch);
      });
    };
    bindRange('#setOpacity', 'web_opacity', '#opOut');
    bindRange('#setGlow', 'web_glow', '#glowOut');
    bindRange('#setFont', 'web_font_scale', '#fsOut');
    bindRange('#setVoiceVol', 'voice_volume', '#voiceVolOut');
    // 🔊 [2026-12-17 아리 요청 6] 아리 프리셋 전용 볼륨 — 서랍 안 값이라 「설정 저장」으로만 확정된다
    bindRange('#setMinimapVol', 'minimap_volume', '#minimapVolOut');
    bindRange('#setObjVol', 'obj_brief_volume', '#objVolOut');
    const vvEl = $('#setVoiceVol');
    if (vvEl) vvEl.addEventListener('input', () => {
      const n = Math.max(0, Math.min(100, Number(vvEl.value)));
      if (S.drawerOpen) { if (S.draft) S.draft.voiceVolume = n; }
      else if (S.settings) S.settings.voiceVolume = n;
      if (S.voiceAudio) { S.voiceAudio.volume = n / 100; S.voiceAudio.muted = n <= 0; }
    });

    $('#setAccent').addEventListener('input', (e) => {
      if (S.drawerOpen) { setDraft({ web_accent: e.target.value }); return; }
      savePatch({ web_accent: e.target.value });
    });
    $('#accentReset').addEventListener('click', () => {
      if (S.drawerOpen) { setDraft({ web_accent: '' }); return; }
      savePatch({ web_accent: '' });
    });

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

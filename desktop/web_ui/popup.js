/* ─────────────────────────────────────────────────────────────
   멤버 상세 팝업 3창 · 오른쪽 패널 탭 · 그래프 확대
   (id 156: 2·3·4·5·6·7번 반영 · id 157: 레이더 색 노랑+보라 통일)

   ── 아리 요청 128) 팝업창 3개 분리 ───────────────────────────
   · 가운데 라벨창 : 지표명(KDA·DPM·KP·KP@15·CSD@15·GD@15 + 한글 부제),
                     POINT PICKS, 고승률 챔피언 — 공통 텍스트만.
   · 왼쪽(블루) 창 : 멤버 닉네임·티어·내부티어·주/부라인·판수, 6지표 수치+순위+네온 바,
                     POINT PICKS, 고승률 챔피언.
   · 오른쪽(레드) 창: 같은 내용을 좌우반전(가운데 창 쪽이 안쪽).
   · 둘 다 열면 3창(블루 | 라벨 | 레드), 한 팀만 열면 2창.
   ── 아리 요청 129) 오른쪽 패널 탭 ────────────────────────────
   · 탭 1 대기실 인원 리스트 : 통합 리스트(내부티어 순 · 내부티어+주/부포지션) + 6지표 육각형
   · 탭 2 시너지 정보       : 기존 고승률 시너지/역시너지/적팀 인간상성 + 라인 전투력 오각형
   ── 아리 요청 130) 그래프 더블클릭 확대 ──────────────────────
   · 라인 전투력(오각형)·6지표(육각형)를 더블클릭하면 큰 모달로 확대
   ── 데이터 ───────────────────────────────────────────────────
   · app.js 가 render(snap) 끝에 쏘는 window 'squad:state' 이벤트의 snap.members / snap.lobby /
     snap.radar 를 그대로 읽는다(상태를 따로 폴링하지 않는다).
   ───────────────────────────────────────────────────────────── */
(() => {
  'use strict';

  const POS_LABEL = { TOP: '탑', JUNGLE: '정글', MIDDLE: '미드', BOTTOM: '원딜', UTILITY: '서폿', ALL: '전라인', NONE: '없음' };
  // 리그 오브 레전드 공식 포지션 아이콘 (app.js 와 같은 도형)
  const POS_SVG = {
    TOP: '<svg viewBox="0 0 34 34" aria-hidden="true"><path opacity=".5" fill="currentColor" fill-rule="evenodd" d="M21,14H14v7h7V14Zm5-3V26L11.014,26l-4,4H30V7.016Z"/><polygon fill="currentColor" points="4 4 4.003 28.045 9 23 9 9 23 9 28.045 4.003 4 4"/></svg>',
    JUNGLE: '<svg viewBox="0 0 34 34" aria-hidden="true"><path fill="currentColor" fill-rule="evenodd" d="M25,3c-2.128,3.3-5.147,6.851-6.966,11.469A42.373,42.373,0,0,1,20,20a27.7,27.7,0,0,1,1-3C21,12.023,22.856,8.277,25,3ZM13,20c-1.488-4.487-4.76-6.966-9-9,3.868,3.136,4.422,7.52,5,12l3.743,3.312C14.215,27.917,16.527,30.451,17,31c4.555-9.445-3.366-20.8-8-28C11.67,9.573,13.717,13.342,13,20Zm8,5a15.271,15.271,0,0,1,0,2l4-4c0.578-4.48,1.132-8.864,5-12C24.712,13.537,22.134,18.854,21,25Z"/></svg>',
    MIDDLE: '<svg viewBox="0 0 34 34" aria-hidden="true"><path opacity=".5" fill="currentColor" fill-rule="evenodd" d="M30,12.968l-4.008,4L26,26H17l-4,4H30ZM16.979,8L21,4H4V20.977L8,17,8,8h8.981Z"/><polygon fill="currentColor" points="25 4 4 25 4 30 9 30 30 9 30 4 25 4"/></svg>',
    BOTTOM: '<svg viewBox="0 0 34 34" aria-hidden="true"><path opacity=".5" fill="currentColor" fill-rule="evenodd" d="M13,20h7V13H13v7ZM4,4V26.984l3.955-4L8,8,22.986,8l4-4H4Z"/><polygon fill="currentColor" points="29.997 5.955 25 11 25 25 11 25 5.955 29.997 30 30 29.997 5.955"/></svg>',
    UTILITY: '<svg viewBox="0 0 34 34" aria-hidden="true"><path fill="currentColor" fill-rule="evenodd" d="M26,13c3.535,0,8-4,8-4H23l-3,3,2,7,5-2-3-4h2ZM22,5L20.827,3H13.062L12,5l5,6Zm-5,9-1-1L13,28l4,3,4-3L18,13ZM11,9H0s4.465,4,8,4h2L7,17l5,2,2-7Z"/></svg>',
    // [v84.38.02b #8] 전라인(ALL) — 5분할 서클 링(간격 14도·바깥 39%·안쪽 21%) + 중앙 코어(10%), 단색 currentColor
    ALL: '<svg viewBox="0 0 34 34" aria-hidden="true"><path fill="currentColor" d="M18.62,3.84 A13.26,13.26 0 0 1 29.02,11.40 L23.47,13.98 A7.14,7.14 0 0 0 17.87,9.91 Z M30.02,14.47 A13.26,13.26 0 0 1 26.04,26.70 L21.87,22.22 A7.14,7.14 0 0 0 24.01,15.64 Z M23.43,28.60 A13.26,13.26 0 0 1 10.57,28.60 L13.54,23.24 A7.14,7.14 0 0 0 20.46,23.24 Z M7.96,26.70 A13.26,13.26 0 0 1 3.98,14.47 L9.99,15.64 A7.14,7.14 0 0 0 12.13,22.22 Z M4.98,11.40 A13.26,13.26 0 0 1 15.38,3.84 L16.13,9.91 A7.14,7.14 0 0 0 10.53,13.98 Z"/><circle cx="17" cy="17" r="3.4" fill="currentColor"/></svg>',
    NONE: ''
  };

  // 지표 정의 — 라벨, 설명, 게이지 최대값, 표시 형식
  const METRICS = [
    { k: 'kda', label: 'KDA', sub: '킬 · 데스 · 어시스트', max: 6, fmt: (v) => v.toFixed(2) },
    { k: 'dpm', label: 'DPM', sub: '분당 대미지', max: 900, fmt: (v) => Math.round(v).toLocaleString('ko-KR') },
    { k: 'kp', label: 'KP', sub: '킬 관여율', max: 100, fmt: (v) => v.toFixed(1) + '%' },
    { k: 'kp15', label: 'KP@15', sub: '15분 킬 관여율', max: 100, fmt: (v) => v.toFixed(1) + '%' },
    { k: 'csd15', label: 'CSD@15', sub: '15분 CS 차이', max: 15, fmt: signed(1) },
    { k: 'gd15', label: 'GD@15', sub: '15분 골드 차이', max: 500, fmt: signed(0) },
  ];

  // 육각형 레이더 축 — 6지표 (레이더는 축마다 최대값으로 정규화해 그린다)
  const RADAR6 = [
    { k: 'kda', label: 'KDA', sub: '킬·데스·어시', max: 5 },
    { k: 'dpm', label: 'DPM', sub: '분당 대미지', max: 800 },
    { k: 'kp', label: 'KP', sub: '킬 관여', max: 80 },
    { k: 'kp15', label: 'KP@15', sub: '15분 관여', max: 75 },
    { k: 'csd15', label: 'CSD@15', sub: '15분 CS', max: 12 },
    { k: 'gd15', label: 'GD@15', sub: '15분 골드', max: 400 },
  ];

  function signed(d) {
    return (v) => (v > 0 ? '+' : v < 0 ? '-' : '') + Math.abs(v).toFixed(d);
  }
  function hasNum(v) {
    return v !== null && v !== undefined && v !== '' && !Number.isNaN(Number(v)) && isFinite(Number(v));
  }
  // [v84.38.02b id 344] 내부티어 배지 색상 — 1티어 빨강 · 2티어 파랑 · 3티어 노랑
  // [v84.38.02b #9] 부포지션 목록(더미: 프싱 탑·미드 / 우거 탑·정글·원딜 / 맛동산장인 유미 전라인)
  function subListOf(m) {
    // [v84.41.2b FixCode-0033] 백엔드 정규화와 동일 순서로 프론트 방어:
    // ① 주라인 제거 → ② 중복 제거 → ③ ALL 포함 시 ['ALL'] → ④ 고유 4개 이상이면 ['ALL']
    const list = (m && Array.isArray(m.subPosList) && m.subPosList.length)
      ? m.subPosList : [m && m.subPos];
    const main = m && ({ MID: 'MIDDLE', ADC: 'BOTTOM', SUPPORT: 'UTILITY' }[String(m.mainPos || '').toUpperCase()] || m.mainPos);
    const out = [];
    list.forEach((raw) => {
      const k = ({ MID: 'MIDDLE', ADC: 'BOTTOM', SUPPORT: 'UTILITY' }[String(raw || '').toUpperCase()] || raw);
      if (!k || k === 'NONE' || POS_SVG[k] === undefined) return;
      if (k === main) return;
      if (out.indexOf(k) < 0) out.push(k);
    });
    if (out.indexOf('ALL') >= 0 || out.length >= 4) return ['ALL'];
    return out;
  }
  // [v84.38.03b id 143-3] 대기실 부라인 쌓기 순서 — 아래에서부터 서폿→원딜→미드→정글→탑
  const SUB_STACK = ['UTILITY', 'BOTTOM', 'MIDDLE', 'JUNGLE', 'TOP', 'ALL'];
  function subStackOf(m) {
    return subListOf(m).slice().sort((a, b) => SUB_STACK.indexOf(a) - SUB_STACK.indexOf(b));
  }
  // [v84.38.03b id 143] 표시 데이터 프리셋 — 유미는 고승률 챔피언 영역 표시, 아리는 제거 유지
  function displayPreset() {
    const st = S.snap && S.snap.settings;
    return st && st.displayPreset === 'ahri' ? 'ahri' : 'yumi';
  }
  // 🦊 [v84.40.11b FixCode-0023~0026] 아리전용내부티어 표시 조건 —
  //   고스트밴픽왕 구독(app.pro) + 아리 데이터 프리셋일 때만. 값은 스냅샷 ahriTier
  //   (백엔드 번들 매칭, 외부인은 빈 값). proUser 는 아래쪽 함수 선언이라 호이스팅된다.
  function ahriPresetOn() {
    return displayPreset() === 'ahri' && proUser();
  }
  function ahriTierOf(obj) {
    return (ahriPresetOn() && obj && obj.ahriTier) ? String(obj.ahriTier) : '';
  }
  // 🦊 [v84.40.12b FixCode-0029] 아리티어 배지 티어색 클래스 — 0 보라·1 빨강·2 파랑·3 노랑·4 초록
  function ahriTierCls(v) {
    const m = /^([0-4])/.exec(String(v || '').trim());
    return m ? ' ahri-t' + m[1] : '';
  }
  // [FixCode-0031①] 비프리셋은 빈칸이 아니라 '프리셋 없음'으로 표시한다(백엔드 판정 플래그)
  // [v84.41.6b FixCode-0037] 라인별 아리 내부티어 — ahriPresetOn()일 때만 주/부라인 태그 옆 표기
  function ahriLaneTierHtml(m, pos) {
    if (!ahriPresetOn() || !m || !m.ahriLineTiers) return '';
    const lt = m.ahriLineTiers[pos];
    const v = lt && lt.tier ? String(lt.tier) : '';
    return v ? `<span class="ahri-lane-tier${ahriTierCls(v)}" aria-label="라인 아리티어">${esc(v)}</span>` : '';
  }
  function ahriMissingOf(obj) {
    return !!(ahriPresetOn() && obj && !obj.ahriTier && obj.ahriPresetMissing);
  }
  // [v84.42.29b FixCode-0088] 대기실 리스트 전용 토글 제거 — 상단 아리티어 토글
  //  (#posViewTab, 스냅샷 settings.posView)과 연동한다. posView false면 내부티어 표시.
  function lobbyTierInner() {
    const st = S.snap && S.snap.settings;
    return ahriPresetOn() && !!st && st.posView === false;
  }
  // 🎙 [v84.40.6b id 544] 브리핑 프리셋(설정 brief_preset) — 브리핑 탭 표시/숨김은 오직
  //   이 값으로만 정한다(ahri=표시, normal=숨김). 표시 데이터 프리셋(displayPreset)이
  //   아리여도 브리핑 탭은 뜨지 않는다. 스냅샷 settings.briefPreset 으로 내려온다.
  function briefPreset() {
    const st = S.snap && S.snap.settings;
    return st && st.briefPreset === 'ahri' ? 'ahri' : 'normal';
  }
  function itierCls(v) {
    const m = /^([123])/.exec(String(v || '').trim());
    return m ? ' it' + m[1] : '';
  }
  function fmtMetric(k, v) {
    if (!hasNum(v)) return '—';
    const m = METRICS.find((x) => x.k === k);
    return m ? m.fmt(Number(v)) : String(v);
  }

  // ── 10차 id 193 ────────────────────────────────────────────
  //  · 2-1: 세부정보 지표 순위는 '1위/10' 대신 영어 서수(1st·2nd·3rd·4th …)
  //  · 1-1·1-2: 6지표 레이더는 10인 평균 = 반지름 50%, 10명 중 1위 = 100%
  //  · 2-2: 세부정보 지표 그래프도 0 ~ 1위 값(100%) 기준
  function ordinal(n) {
    const v = Math.round(Number(n) || 0);
    const s = ['th', 'st', 'nd', 'rd'];
    const m = v % 100;
    return v + (s[(m - 20) % 10] || s[m] || s[0]);
  }

  // ── 11차 id 195-2·3 ────────────────────────────────────────
  //  · 2: 세부정보 가로줄 게이지 = 10등(최솟값) 0% ~ 1등(최댓값) 100% — (v - min) / (max - min)
  //  · 3: 레이더 = 10등(최솟값) 중심 0% · 10명 평균 50% · 1등 100%
  //  값이 있는 대기실 인원만 세고, 한 명도 없으면 has:false (미수집 지표)
  function metricRange(k) {
    let mn = null, mx = null, n = 0;
    const members = (S.snap && S.snap.members) || {};
    Object.keys(members).forEach((nm) => {
      const v = members[nm] && members[nm].metrics ? members[nm].metrics[k] : null;
      if (!hasNum(v)) return;
      const x = Number(v);
      n += 1;
      if (mn === null || x < mn) mn = x;
      if (mx === null || x > mx) mx = x;
    });
    return { has: n > 0, min: mn === null ? 0 : mn, max: mx === null ? 0 : mx };
  }

  // 지표별 최고값(1위) — 없으면 0 (레이더 바깥 테두리 = 100%)
  function metricCeil(k) {
    return metricRange(k).max;
  }

  // [v84.42.03b FixCode-0059] 지표 가로줄 — 예전 11차 id 195-2 min-max 정규화로 원복.
  //   10등(최솟값) = 0% ~ 1등(최댓값) = 100%, (v - min) / (max - min).
  //   음수 지표(CSD@15·GD@15) 포함 6지표 동일 적용. 표본 없음 0%,
  //   전원 동일 값(max - min <= 0)은 0 나눗셈 방지로 가운데 50% (axisPos와 동일).
  function metricPct(k, v) {
    if (!hasNum(v)) return 0;
    const r = metricRange(k);
    if (!r.has) return 0;
    const span = r.max - r.min;
    if (span <= 0) return 50;
    return Math.max(0, Math.min(100, ((Number(v) - r.min) / span) * 100));
  }

  // 10등(최솟값) → 0%, 10명 평균 → 50%, 1등(최댓값) → 100% (0 나눗셈 방지)
  function axisPos(v, minV, avgV, maxV) {
    if (!hasNum(v) || !hasNum(minV) || !hasNum(avgV) || !hasNum(maxV)) return 0;
    const a = Number(v);
    const mn = Number(minV);
    const av = Number(avgV);
    const mx = Number(maxV);
    if (mx - mn <= 0) return 0.5;             // 모두 같은 값 — 가운데(0 나눗셈 방지)
    if (a <= av) {
      const lo = av - mn;
      if (lo <= 0) return 0.5;
      return Math.max(0, Math.min(0.5, 0.5 * ((a - mn) / lo)));
    }
    const hi = mx - av;
    if (hi <= 0) return 0.5;
    return Math.max(0.5, Math.min(1, 0.5 + 0.5 * ((a - av) / hi)));
  }

  function allMetricMax() {
    const out = {};
    RADAR6.forEach((ax) => { out[ax.k] = metricCeil(ax.k); });
    return out;
  }

  function allMetricMin() {
    const out = {};
    RADAR6.forEach((ax) => { out[ax.k] = metricRange(ax.k).min; });
    return out;
  }

  // [14차 id 213] 오른쪽 탭 기본값 — 저장된 탭이 없으면 '일반=대기실 인원 리스트 / 스해분PRO=고스트밴픽왕'.
  //  view 는 첫 상태가 오기 전까지 null 로 두고(그동안은 index.html 의 대기실 기본 화면),
  //  스냅샷이 오면 savedView() → defaultView() 순서로 정한다.
  const OVERLAY_MODE = /[?&]overlay=1/.test(location.search);  // [v84.45.31b FixCode-0149]
  const S = { blue: null, red: null, snap: null, stage: null, view: null, viewReady: false,
              modalKind: null, sig: '',
              gtab: null, gcat: 'all', gpos: 'ALL', gmem: '', gsearch: '',  // [v84.45.25b FixCode-0143] 검색 탭 검색어
              lane: null, laneMain: false,          // [15차 id 229] 대기실 라인 탭 · 주라인 탭
              ghostAutoOpened: false, ghostAutoTurn: null,  // [v84.45.12b FixCode-0130] 밴픽 자동 오픈 1회·자동 전환 추적
              lobbySort: null,                      // [v84.45.11b FixCode-0129] 정렬 토글(티어순 기본·팀순, localStorage 기억)
              abcScope: 'A',                        // [v84.38.14b id 455-2] 아리 프리셋 A/B/C 기준
              collapsed: false, radarHover: null, radarPick: null };
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.prototype.slice.call(r.querySelectorAll(s));
  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => (
    { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  function slotOf(side, idx) {
    const t = S.snap && S.snap.teams && S.snap.teams[side];
    return t && t.slots ? t.slots[idx] : null;
  }
  function slotsOf(side) {
    return $$(side === 'blue' ? '#blueSlots .slot' : '#redSlots .slot');
  }
  function teamOf(side) {
    return $(side === 'blue' ? '#teamBlue' : '#teamRed');
  }

  // ── 12차 id 207·208: 고승률 챔피언 = 20판 이상·승률 55%↑ / 포인트 픽 = 30판 이상 ──
  //  · 백엔드(_web_member_details)가 이미 걸러서 주지만, 멤버 상세가 없어 슬롯 요약으로
  //    대신 채우는 폴백 경로도 같은 기준을 지킨다(같은 화면에서 기준이 갈리지 않게).
  const BEST_MIN_GAMES = 20;
  const BEST_MIN_WR = 55;
  const PICK_MIN_GAMES = 30;

  function fallbackDetail(slot) {
    const champs = ((slot && slot.most) || [])
      .filter((c) => c.count == null || Number(c.count) >= PICK_MIN_GAMES)
      .map((c) => ({
        name: c.name, icon: c.icon, games: c.count == null ? null : c.count, wins: null, losses: null,
      }));
    const best = ((slot && slot.op) || [])
      .filter((c) => c.count == null || Number(c.count) >= BEST_MIN_GAMES)
      .map((c) => ({
        name: c.name, icon: c.icon, games: c.count == null ? null : c.count, winRate: c.wr == null ? null : c.wr,
      }));
    return {
      tier: (slot && slot.tier) || 'UNRANKED', tierLabel: (slot && slot.tierLabel) || '', lp: (slot && slot.lp) || 0,
      internalTier: '', ahriTier: (slot && slot.ahriTier) || '',
      ahriPresetMissing: !!(slot && slot.ahriPresetMissing),
      mainPos: (slot && slot.pos) || 'NONE', mainPosLabel: (slot && slot.posLabel) || '',
      subPos: 'NONE', subPosLabel: '', laneGames: null,
      metrics: { kda: null, dpm: null, kp: null, kp15: null, csd15: null, gd15: null },
      ranks: {}, most: champs.slice(0, 5), best: best.slice(0, 3),
    };
  }

  function detailOf(slot) {
    const nm = slot && slot.name;
    const m = S.snap && S.snap.members && nm ? S.snap.members[nm] : null;
    if (!m) return fallbackDetail(slot);
    const base = fallbackDetail(slot);
    const d = Object.assign(base, m, { metrics: Object.assign({}, base.metrics, m.metrics || {}) });
    // [v84.41.8b FixCode-0039] 큰 아이콘(.mpop-role)만 배정 포지션(slot.pos,
    //   롤 클라이언트 대기실 포지션) 기준이고, 작은 배지(.mpop-lane)는 선언
    //   주라인(m.mainPos/mainPosLabel)과 그 판수(lanes[declared].games)로 되돌린다.
    const assigned = String((slot && slot.pos) || '').toUpperCase();
    const declared = String(m.mainPos || '').toUpperCase();
    d.declaredMainPos = declared || 'NONE';
    if (assigned && POS_LABEL[assigned] !== undefined) {
      d.pos = assigned;
      d.posLabel = (slot && slot.posLabel) || POS_LABEL[assigned] || '';
    }
    if (declared && POS_LABEL[declared] !== undefined) {
      const lane = (m.lanes && m.lanes[declared]) || null;
      d.mainPos = declared;
      d.mainPosLabel = m.mainPosLabel || POS_LABEL[declared] || '';
      d.laneGames = lane && Number(lane.games) > 0 ? Number(lane.games)
        : (m.laneGames ? m.laneGames : null);
    }
    return d;
  }

  // ═══════════════════════════════════════════════════════════
  //  팝업 3창
  // ═══════════════════════════════════════════════════════════
  function ensureStage() {
    const board = $('.board');
    if (!board) return null;
    if (!S.stage || !board.contains(S.stage)) {
      S.stage = document.createElement('div');
      S.stage.className = 'mpop-stage';
      board.appendChild(S.stage);
    }
    return S.stage;
  }

  // ── 12차 id 206-3: 3창 DOM 유지 ────────────────────────────
  //  · 무대는 [블루 칸][가운데 칸][레드 칸] 3칸을 한 번만 만들고, 칸 안의 창만 갈아 끼운다.
  //  · 이미 열려 있는 창은 DOM 을 그대로 두어 등장 애니메이션을 다시 붙이지 않는다(깜빡임 제거).
  //  · 칸(.mpop-cell)마다 overflow/clip-path 를 걸어 레드 창이 가운데 오른쪽 경계 밖(블루 진영)으로 새지 않게 한다.
  const MP = { dom: { blue: null, red: null, center: null }, timers: [], closing: null };

  function mpClearTimers() {
    MP.timers.forEach((t) => clearTimeout(t));
    MP.timers = [];
  }

  function mpShell(stage) {
    let shell = stage.querySelector('.mpop-slots');
    if (!shell) {
      shell = document.createElement('div');
      shell.className = 'mpop-slots';
      ['blue', 'center', 'red'].forEach((side) => {
        const cell = document.createElement('div');
        cell.className = 'mpop-cell mpop-ghost' + (side === 'center' ? ' is-center' : '');
        cell.dataset.side = side;
        cell.setAttribute('aria-hidden', 'true');
        shell.appendChild(cell);
      });
      stage.appendChild(shell);
    }
    return shell;
  }

  function mpCell(stage, side) {
    return stage ? stage.querySelector('.mpop-cell[data-side="' + side + '"]') : null;
  }

  // 3-1: 가운데 점에서 위아래로 뻗는 빛나는 초록 세로선
  // [14차 id 214-1] 점과 선을 따로 그린다 — 선의 scaleY 에 점이 같이 늘어나
  //  가로로 넓적해지며 선 밖으로 삐져나오던 문제를 없앤다(점 = 선과 같은 2px 심 + 발광).
  function mpDrawLine(stage) {
    $$('.mpop-draw, .mpop-dot', stage).forEach((e) => e.remove());
    const draw = document.createElement('i');
    draw.className = 'mpop-draw';
    draw.setAttribute('aria-hidden', 'true');
    const dot = document.createElement('i');
    dot.className = 'mpop-dot';
    dot.setAttribute('aria-hidden', 'true');
    stage.appendChild(draw);
    stage.appendChild(dot);
    stage.classList.add('is-draw');
    MP.timers.push(setTimeout(() => {
      draw.remove(); dot.remove(); stage.classList.remove('is-draw');
    }, 600));
  }

  function mpCenterFlags(el) {
    if (!el) return;
    const b = el.querySelector('[data-crest="blue"]');
    const r = el.querySelector('[data-crest="red"]');
    if (b) b.classList.toggle('is-off', !S.blue);
    if (r) r.classList.toggle('is-off', !S.red);
  }

  // ⚔️ 상대 전적 상태 — 한쪽 창만 열렸으면 '정보 없음', 양쪽 열렸으면 ① 현재 포지션 ② 포지션 무관.
  function vsStateOf(side, d) {
    const oppSide = side === 'blue' ? 'red' : 'blue';
    const oppOpen = S[oppSide];
    const oppSlot = oppOpen ? slotOf(oppSide, oppOpen.idx) : null;
    const vsRec = oppSlot && d.vs ? d.vs[oppSlot.name] : null;
    // [v84.38.15b id 461] 상대 전적 퍼센트 색 — 60% 이상 파랑 · 40% 이하 빨강 · 그 사이는 중립
    // [v84.40.8b FixCode-0015·0016] 60%↑ 진한 파랑 · 55~59.9% 연한 파랑 · 40.1~45% 연한 빨강 · 40%↓ 빨강
    const vsWrCls = (v) => {
      if (v == null) return '';
      const n = Number(v);
      return n >= 60 ? ' is-high' : (n >= 55 ? ' is-high-soft' : (n <= 40 ? ' is-low' : (n <= 45 ? ' is-low-soft' : '')));
    };
    const vsRow = (label, r) => r
      ? `<div class="mpop-vs-row${label === '현재 포지션' ? ' is-pos' : ''}"><span class="k">${label}</span>`
        + `<b class="wl"><i class="w">${r.w}</i><u>승</u> <i class="l">${r.l}</i><u>패</u></b>`
        + `<span class="wr${vsWrCls(r.wr)}"><b>${r.wr != null ? Number(r.wr).toFixed(1) + '%' : '—'}</b><em>${r.g}판</em></span></div>`
      : `<div class="mpop-vs-row is-none"><span class="k">${label}</span><span class="none">기록 없음</span></div>`;
    const has = !!(oppSlot && vsRec && (vsRec.all || vsRec.pos));
    //    [v84.38.14b id 447-2] 라벨은 알약 칩 · 승률·판수는 한 줄로 정리(두 행 모두 높이 안에 들어오게).
    const html = has
      ? `<div class="mpop-vs">${vsRow('현재 포지션', vsRec.pos)}${vsRow('포지션 무관', vsRec.all)}</div>`
      : '<div class="mpop-vs-none">정보 없음</div>';
    // [회의 id 228] vsKey = 상대 멤버 + 전적 데이터 서명. 이 값이 실제로
    //   바뀔 때만 상대전적 칸을 갈아 끼우고 크로스페이드를 1회 실행한다.
    //   '정보 없음'은 상대가 닫혔든 기록이 없든 같은 내용이라 키도 하나로 둔다.
    const recSig = (r) => (r ? `${r.w}-${r.l}-${r.wr}-${r.g}` : '-');
    const key = has ? `${oppSlot.name}|${recSig(vsRec.pos)}|${recSig(vsRec.all)}` : 'none';
    return { has, html, key };
  }

  // 🦊 [v84.40.3b id 512] 상대전적 '정보 없음' ↔ 전적 전환 크로스 페이드 (양방향) —
  //    이미 열려 있던 창에서 상태가 바뀌면 옛 내용을 겹쳐 사라지게 한다.
  //    [v84.40.6b id 531] 사라지는 중인 클론(.mpop-vs-xfade-out)은 '옛 내용'으로 다시 잡지
  //    않는다 — 닫고 바로 다시 열면 클론을 현재 상태로 오인해 엉뚱한 페이드가 겹쳐 깜빡였다.
  function captureVsClone(art, vs) {
    const sec = art ? art.querySelector('.mpop-sec.best') : null;
    if (!sec || !animOn()) return null;
    $$('.mpop-vs-xfade-out', sec).forEach((e) => e.remove());   // 지난 클론 잔재 정리
    const old = sec.querySelector('.mpop-vs:not(.mpop-vs-xfade-out), .mpop-vs-none:not(.mpop-vs-xfade-out)');
    // [회의 id 228] vsKey 가 같으면 페이드 없음. 전적↔전적(상대 교체)도
    //   키가 다르면 크로스페이드한다 — 예전 has 비교는 이 경우를 놓쳤다.
    if (!old || sec.dataset.vsKey === vs.key) return null;
    const clone = old.cloneNode(true);
    // [회의 id 228] 옛 내용이 아직 나타나는 중(xfade-in)이었다면 클론이 그
    //   클래스를 복사해 사라지는 대신 다시 나타나는 애니메이션을 재생했다(CSS 에서
    //   xfade-in 규칙이 뒤에 있어 이긴다) — 닫고 바로 다시 열 때 깜빡임의 원인.
    clone.classList.remove('mpop-vs-xfade-in');
    return clone;
  }
  function playVsXfade(art, _oldVsClone) {
    if (!_oldVsClone) return;
    const sec = art.querySelector('.mpop-sec.best');
    const cur = sec && sec.querySelector('.mpop-vs:not(.mpop-vs-xfade-out), .mpop-vs-none:not(.mpop-vs-xfade-out)');
    if (!sec || !cur) return;
    cur.classList.remove('mpop-vs-xfade-in');
    void cur.offsetWidth;   // 애니메이션 재시작을 확실히 한다
    cur.classList.add('mpop-vs-xfade-in');
    _oldVsClone.classList.remove('mpop-vs-xfade-in');
    _oldVsClone.classList.add('mpop-vs-xfade-out');
    _oldVsClone.setAttribute('aria-hidden', 'true');
    // [v84.40.5b id 522-2] 위치 오류 수정 — 고정 inset(26px) 대신 새 내용과
    //   정확히 같은 자리·크기에 겹친다(해상도·배율마다 어긋나던 문제).
    _oldVsClone.style.left = cur.offsetLeft + 'px';
    _oldVsClone.style.top = cur.offsetTop + 'px';
    _oldVsClone.style.width = cur.offsetWidth + 'px';
    _oldVsClone.style.height = cur.offsetHeight + 'px';
    sec.appendChild(_oldVsClone);
    // [회의 id 228] 타이머는 창(팀)별로 격리한다 — 연속 토글 시 이전
    //   타이머를 취소해 새 클론이 옛 타이머에 지워지지 않게 한다.
    if (art._vsXfadeTimer) clearTimeout(art._vsXfadeTimer);
    art._vsXfadeTimer = setTimeout(() => { _oldVsClone.remove(); art._vsXfadeTimer = null; }, 340);
  }

  // [v84.40.6b id 531] 반대쪽 창만 열리고 닫힐 때는 상대전적 칸만 갈아 끼운다 —
  //   창 전체 innerHTML 을 다시 쓰면 티어·챔피언 이미지가 재로딩돼 기존 세부창이 깜빡였다.
  function updateVsOnly(side, idx, art) {
    const slot = slotOf(side, idx);
    if (!slot || slot.empty || !art) return false;
    const sec = art.querySelector('.mpop-sec.best');
    if (!sec) return false;
    const vs = vsStateOf(side, detailOf(slot));
    // [회의 id 228] vsKey 가 같으면 상대전적 DOM 을 아예 건드리지 않는다 —
    //   반대쪽 창 토글·폴링 재렌더로 같은 내용이 재생성돼 깜빡이는 것을 막는다.
    if (sec.dataset.vsKey === vs.key
        && sec.querySelector('.mpop-vs:not(.mpop-vs-xfade-out), .mpop-vs-none:not(.mpop-vs-xfade-out)')) return true;
    const clone = captureVsClone(art, vs);
    sec.innerHTML = '<div class="mpop-sec-head is-ghost" aria-hidden="true"></div>' + vs.html;
    sec.dataset.vsKey = vs.key;
    playVsXfade(art, clone);
    return true;
  }

  // ── 좌/우 창 본문 ──────────────────────────────────────────
  //  art 를 넘기면 그 DOM 을 그대로 채운다(이미 열린 창을 다시 그릴 때 애니메이션이 처음부터
  //  재생되지 않도록 요소를 새로 만들지 않는다 — 12차 id 206-3-4).
  function buildSide(side, idx, art) {
    const slot = slotOf(side, idx);
    if (!slot || slot.empty) return null;
    const name = slot.name || '';
    const d = detailOf(slot);
    const [nick, tag] = name.split('#');
    // 🩹 [v84.38.18b id 469] 이미 열려 있는 옆 창을 다시 채울 때는 className 을 통째로 새로 쓰지 않는다 —
    //   is-in-side(등장 애니메이션 표식)가 지워지면 기본 .mpop 의 mpopIn(투명도 35% → 100%)이 다시 재생돼
    //   먼저 열려 있던 창이 반대쪽을 열 때마다 반투명해졌다가 돌아왔다(아리님 실기: 팀 카드 전환 흐림).
    const _reuse = !!art;
    art = art || document.createElement('section');
    if (_reuse) art.classList.add('mpop', 'mpop-side'); else art.className = 'mpop mpop-side';
    art.dataset.side = side;
    art.dataset.name = name;
    art.setAttribute('role', 'dialog');
    art.setAttribute('aria-modal', 'false');
    art.setAttribute('aria-label', nick + (side === 'blue' ? ' 블루팀' : ' 레드팀') + ' 멤버 상세');

    const tierKey = String(d.tier || 'UNRANKED').toUpperCase();
    const tierImg = `<img class="mpop-tier" src="../${esc(tierKey)}.png" alt="${esc(d.tierLabel || '')}" onerror="this.style.visibility='hidden'">`;

    // 1열 6행 — 수치·순위·네온 바 (가운데 라벨창 쪽 = 안쪽)
    const rows = METRICS.map((m) => {
      const has = hasNum((d.metrics || {})[m.k]);
      const v = has ? Number(d.metrics[m.k]) : 0;
      // [11차 id 195-2] 10등(최솟값) = 0%(안 참) ~ 1등 = 100%(가로줄 꽉 참)
      const pct = has ? metricPct(m.k, v) : 0;
      const cls = has ? (v < 0 ? 'dim' : '') : 'is-nodata';
      const rk = d.ranks && d.ranks[m.k];
      let rankHtml = '';
      if (has && rk && rk.rank) {
        rankHtml = `<em class="mpop-rank${rk.rank === 1 ? ' is-first' : ''}" aria-label="대기실 ${rk.total}명 중 ${rk.rank}위">`
          + `<b>${ordinal(rk.rank)}</b></em>`;
      } else if (!has) {
        rankHtml = '<em class="mpop-rank is-nodata">표본 없음</em>';
      }
      return `<div class="mpop-metric">
        <span class="mpop-vline">${rankHtml}<span class="mpop-v ${cls}">${has ? m.fmt(v) : '—'}</span></span>
        <span class="mpop-bar${has ? '' : ' is-nodata'}" aria-hidden="true"><s style="--w:${pct.toFixed(1)}%"></s></span>
      </div>`;
    }).join('');

    // [v84.38.03b id 143] → [v84.38.08b id 422] '상대 전적' 양 옆 데이터(판수·승률 행) 제거, 두 프리셋 같은 디자인·위치
    const preset = displayPreset();
    // [v84.38.02b id 341-1] 고승률 목록에도 있는 챔피언은 포인트 픽에서 테두리 강조
    const bestNames = new Set(((d.best || []).slice(0, 3)).map((c) => String(c.name || '').trim()).filter(Boolean));
    // [v84.42.01b FixCode-0057] 아리 프리셋 포인트 픽 개편 — 백엔드가 계산한
    //   ahriPicks(맨 앞 초록 원챔 → 노란 고승률 → 일반, 최대 5칸)를 그대로 표시한다.
    //   유미 프리셋은 기존 most + bestNames 강조 그대로. ahriPicks 필드가 아예 없는
    //   옛 스냅샷(정적 미리보기 등)만 기존 most 로 폴백한다.
    const useAhriPicks = preset === 'ahri' && Array.isArray(d.ahriPicks);
    const pickList = useAhriPicks ? d.ahriPicks.slice(0, 5) : (d.most || []).slice(0, 5);
    const picks = pickList.map((c) => {
      const rec = (c.wins != null && c.losses != null)
        ? `<b class="w">${c.wins}</b>W <b class="l">${c.losses}</b>L`
        : (c.games ? `${c.games}판` : '—');
      const isBest = useAhriPicks ? c.group === 'yellow'
        : bestNames.has(String(c.name || '').trim());
      const isOtp = useAhriPicks && c.group === 'green';
      return `
      <div class="mpop-champ${isBest ? ' is-best' : ''}${isOtp ? ' is-otp' : ''}">
        <span class="tile"><i>${esc((c.name || '?').slice(0, 1))}</i>${c.icon ? `<img src="${esc(c.icon)}" alt="${esc(c.name)}" loading="lazy" onerror="this.remove()">` : ''}</span>
        <span class="nm">${esc(c.name)}</span>
        <span class="rec">${rec}</span>
      </div>`;
    }).join('');

    art.dataset.preset = preset;
    // [v84.41.8b FixCode-0039] 큰 아이콘은 배정 라인(d.pos), 작은 배지는 주라인(d.mainPos)
    const roleKey = d.pos && POS_SVG[d.pos] !== undefined ? d.pos
      : (d.mainPos && POS_SVG[d.mainPos] !== undefined ? d.mainPos : 'NONE');
    const mainKey = d.mainPos && POS_SVG[d.mainPos] !== undefined ? d.mainPos : 'NONE';
    const mainLbl = d.mainPosLabel || POS_LABEL[mainKey] || '선택';
    const subList = subListOf(d);
    // [v84.38.03b id 143-2] 부라인은 한 박스에 몰지 않고 개수만큼 개별 박스로
    // [v84.38.04b id 392] 부라인 박스 통일 — 개수 무관 같은 크기, 글자 없이 아이콘만 크게
    const subBoxes = subList.length
      ? subList.map((k) => `<div class="mpop-lane sub" data-sub="${esc(k)}" aria-label="부라인 ${esc(POS_LABEL[k])}">
              <span class="ico">${POS_SVG[k]}</span>
            </div>`).join('')
      : `<div class="mpop-lane sub is-none" aria-label="부라인 없음"><span class="ico"></span></div>`;
    const inner = d.internalTier ? esc(d.internalTier) : '—';
    // 🦊 [v84.41.20b FixCode-0051] 아리 프리셋+구독 시 닉네임 옆 아리티어 배지는 제거하고,
    //   하단 내부티어 자리를 아리티어(투명 배경·티어색 글자·테두리만)로 교체한다.
    //   호버하면 기존 내부티어 정보·디자인으로 바뀌고, 벗어나면 아리티어로 복원된다.
    const _ahriT = ahriTierOf(d);
    const _ahriMissing = ahriMissingOf(d);
    const _ahriVal = _ahriT || (_ahriMissing ? '프리셋 없음' : '—');
    const tierBadge = ahriPresetOn()
      ? `<em class="mpop-inner ahri${ahriTierCls(_ahriT)}${_ahriMissing ? ' is-nopreset' : ''}" aria-label="아리티어" data-ahri-tier="${esc(_ahriVal)}" data-orig-tier="${esc(d.internalTier || '')}"><i>아리티어</i>${esc(_ahriVal)}</em>`
      : `<em class="mpop-inner${itierCls(d.internalTier)}"><i>내부티어</i>${inner}</em>`;

    // ⚔️ [v84.38.10b id 424] 상대 전적 실제 데이터 표기
    const _vs = vsStateOf(side, d);
    const vsHtml = _vs.html;
    // [회의 id 228] 창 전체를 다시 그려도 vsKey 가 같으면 상대전적 칸
    //   DOM 노드를 그대로 살려 둔다(고정 DOM) — 재생성으로 인한 깜빡임 차단.
    const _oldSec = _reuse ? art.querySelector('.mpop-sec.best') : null;
    const _keepSec = (_oldSec && _oldSec.dataset.vsKey === _vs.key) ? _oldSec : null;
    const _oldVsClone = (_reuse && !_keepSec) ? captureVsClone(art, _vs) : null;

    art.innerHTML = `
      <div class="mpop-top">
        <img class="mpop-crest" src="assets/team_${side}.png" alt="">
        <span class="mpop-team">${side === 'blue' ? 'BLUE TEAM' : 'RED TEAM'}</span>
        <button class="mpop-x" type="button" data-close aria-label="닫기">✕</button>
      </div>

      <div class="mpop-body">
        <section class="mpop-hero">
          <span class="mpop-role">${POS_SVG[roleKey] || ''}<i>${esc(POS_LABEL[roleKey] || '선택')}</i></span>
          <div class="mpop-id">
            <div class="mpop-name"><b>${esc(nick)}</b>${tag ? `<span>#${esc(tag)}</span>` : ''}</div>
            <div class="mpop-tierline">
              ${tierImg}
              <b>${esc(d.tierLabel || '언랭')}</b>
              <em>${d.lp} LP</em>
              ${tierBadge}
            </div>
          </div>
          <div class="mpop-lanes">
            <div class="mpop-lane">
              <span class="ico">${POS_SVG[mainKey] || ''}</span>
              <span class="tx"><i>주라인</i><b>${esc(mainLbl)}</b></span>
              ${d.laneGames ? `<em class="g">${d.laneGames}판</em>` : ''}
            </div>
            <div class="mpop-sublanes">${subBoxes}</div>
          </div>
        </section>

        <section class="mpop-sec metrics">
          <div class="mpop-sec-head"><h4>최근 내전 지표</h4></div>
          <div class="mpop-metrics">${rows}</div>
        </section>

        <section class="mpop-sec picks">
          <!-- id 156 3-1: 제목은 가운데 라벨창에만 있다 — 높이 맞춤용 빈 자리(ghost)만 둔다 -->
          <div class="mpop-sec-head is-ghost" aria-hidden="true"></div>
          <div class="mpop-picks">${picks}</div>
        </section>
        <section class="mpop-sec best" data-vs-key="${esc(_vs.key)}">
          <div class="mpop-sec-head is-ghost" aria-hidden="true"></div>
          ${vsHtml}
        </section>

      </div>

      `;
    if (_keepSec) {
      const _newSec = art.querySelector('.mpop-sec.best');
      if (_newSec && _newSec !== _keepSec) _newSec.replaceWith(_keepSec);
    }
    playVsXfade(art, _oldVsClone);
    // 🦊 [v84.41.20b FixCode-0051] 아리티어 호버 -> 기존 내부티어 정보·디자인, 벗어나면 복원
    const _tierEl = art.querySelector('.mpop-inner.ahri[data-orig-tier]');
    if (_tierEl) {
      const _ahriCls = _tierEl.className;
      const _ahriHtml = _tierEl.innerHTML;
      _tierEl.addEventListener('mouseenter', () => {
        _tierEl.className = 'mpop-inner' + itierCls(_tierEl.dataset.origTier);
        _tierEl.innerHTML = '<i>내부티어</i>' + esc(_tierEl.dataset.origTier || '—');
        _tierEl.setAttribute('aria-label', '내부티어');
      });
      _tierEl.addEventListener('mouseleave', () => {
        _tierEl.className = _ahriCls;
        _tierEl.innerHTML = _ahriHtml;
        _tierEl.setAttribute('aria-label', '아리티어');
      });
    }
    return art;
  }

  // ── 가운데 라벨창 (공통 텍스트만) ──────────────────────────
  function buildCenter(open) {
    const art = document.createElement('section');
    art.className = 'mpop mpop-center';
    art.dataset.side = 'center';
    art.setAttribute('role', 'dialog');
    art.setAttribute('aria-modal', 'false');
    art.setAttribute('aria-label', '지표 라벨');

    const rows = METRICS.map((m) => `
      <div class="mpop-metric">
        <span class="mpop-k"><b>${m.label}</b><i>${m.sub}</i></span>
      </div>`).join('');

    // id 156 3-2: POINT PICKS 밑에 있던 공백 사각형(.mc-void) 제거
    art.innerHTML = `
      <div class="mpop-top"><span class="mc-kick">MATCH UP</span></div>
      <div class="mpop-body">
        <section class="mpop-hero mpop-vs">
          <img class="mp-vs-crest${open.blue ? '' : ' is-off'}" data-crest="blue" src="assets/team_blue.png" alt="블루팀">
          <span class="vs-badge">VS</span>
          <img class="mp-vs-crest${open.red ? '' : ' is-off'}" data-crest="red" src="assets/team_red.png" alt="레드팀">
        </section>

        <section class="mpop-sec metrics">
          <div class="mpop-sec-head is-ghost" aria-hidden="true"></div>  <!-- [v84.38.06b id 414-4] 6 METRICS 텍스트·상자 제거, 높이 맞춤용 빈 자리만 -->
          <div class="mpop-metrics">${rows}</div>
        </section>

        <section class="mpop-sec picks">
          <div class="mpop-sec-head"><h4>POINT PICKS</h4></div>
        </section>
        <section class="mpop-sec best">
          <div class="mpop-sec-head"><h4>상대 전적</h4></div>  <!-- [v84.38.07b id 417] 라벨 변경 · [v84.38.08b id 422] 두 프리셋 공통 -->
        </section>

      </div>
      `;
    return art;
  }

  // ── 무대 배치 (id 174): 무대는 항상 BLUE~RED 전체 폭 — 가운데 라벨창은 경계 정중앙 고정 ──
  //    한 팀만 열면 그 팀 쪽 칸에 창, 반대쪽 칸은 빈 자리(placeholder).
  function layout() {
    const stage = S.stage;
    if (!stage) return;
    const board = $('.board');
    if (!board || !(S.blue || S.red)) return;
    const br = board.getBoundingClientRect();
    const tb = teamOf('blue').getBoundingClientRect();
    const tr = teamOf('red').getBoundingClientRect();
    const both = !!(S.blue && S.red);
    stage.style.left = Math.round(tb.left - br.left) + 'px';
    stage.style.top = Math.round(tb.top - br.top) + 'px';
    stage.style.width = Math.round(tr.right - tb.left) + 'px';
    stage.style.height = Math.round(tb.height) + 'px';
    stage.dataset.mode = both ? 'both' : (S.blue ? 'blue' : 'red');
  }

  // ── 11차 id 196 → 12차 id 206-3: 매치업 3창 등장/닫기 애니메이션 ──
  //  · 처음 열 때: 가운데 점에서 위아래로 빛나는 초록 세로선 → 가운데 MATCH UP 이 좌우로 펼쳐지고
  //    → 그 뒤 옆 창(블루/레드)이 가운데 경계에서 바깥으로 스윽- 밀려 나온다(총 ~0.74초).
  //  · 닫을 때는 역순: 옆 창이 MATCH UP 뒤로 들어가고, 모두 닫히면 MATCH UP 이 접히며 사라진다.
  //  · [✨ 애니메이션] 토글이 꺼져 있으면(html[data-anim="off"]) 즉시 열리고 즉시 닫힌다.
  function animOn() {
    try { return document.documentElement.getAttribute('data-anim') !== 'off'; } catch (e) { return true; }
  }

  function render() {
    if (!(S.blue || S.red)) { mpStageClose(); return; }
    const stage = ensureStage();
    if (!stage) return;
    mpClearTimers();
    MP.closing = null;
    mpShell(stage);
    // 가운데 라벨창 — 처음 여는 순간에만 세로선 + 좌우 펼침을 재생한다.
    const fresh = !MP.dom.center || MP.preset !== displayPreset();
    if (fresh && MP.dom.center) { MP.dom.center.el.remove(); MP.dom.center = null; }
    MP.preset = displayPreset();
    if (fresh) {
      $$('.mpop-draw, .mpop-dot', stage).forEach((e) => e.remove());   // 닫히던 선이 남아 있으면 정리
      const cell = mpCell(stage, 'center');
      $$('.mpop', cell).forEach((e) => e.remove());
      const el = buildCenter({ blue: !!S.blue, red: !!S.red });
      if (animOn()) el.classList.add('is-in-center');
      cell.appendChild(el);
      cell.classList.remove('mpop-ghost');     // [18차 id 254] 가운데 창이 포인터를 받는다 — 예전엔 통과돼 클릭이 안 닿았다
      MP.dom.center = { el };
      if (animOn()) mpDrawLine(stage);
    } else {
      mpCenterFlags(MP.dom.center.el);
    }
    mpSyncSide('blue', stage, fresh);
    mpSyncSide('red', stage, fresh);
    // id 178 → 16차 id 241 → 🏗️ [18차 id 254] 아리님 — "매치업 팝업은 MATCH UP 가운데 창을 말하는 거야.
    //  이걸 눌렀을 때만 팝업 전부가 꺼지는 형태로" — 닫히는 곳을 **가운데 MATCH UP 창(.mpop-center) 내부**로
    //  좁힌다. 좌우 창·반대편 슬롯·대기실 인원 리스트·탭 등 다른 곳을 눌러도 매치업 팝업은 그대로 남아,
    //  대기실 멤버 상세(.mdp)를 동시에 열어 볼 수 있다(창별 ✕·ESC 닫기는 그대로).
    stage.onclick = (e) => {
      const x = e.target.closest('.mpop-x');               // [18차 id 254] 창의 ✕ = 그 창만 닫기(그대로 유지)
      if (x) {
        e.stopPropagation();
        const w = x.closest('.mpop');
        const side = w && w.dataset.side;
        if (side === 'blue' || side === 'red') close(side, true);
        else closeAll();
        return;
      }
      // 🏗️ [19차 id 258] 아리님 — "좌우 팀 멤버 상세 창 클릭 시 클릭한 그 창만 닫히는 기능 복구".
      //  블루·레드 팀 창 안(본문·아이콘·글자 포함)을 누르면 **그 팀 창만** 접힌다. ✕ 와 같은 동작.
      const ws = e.target.closest('.mpop[data-side="blue"], .mpop[data-side="red"]');
      if (ws) {
        e.stopPropagation();
        close(ws.dataset.side, true);
        return;
      }
      const w = e.target.closest('.mpop-center');
      if (!w) return;
      e.stopPropagation();
      closeAll();
    };
    layout();
  }

  // 한쪽 창만 상태에 맞춘다 — 없으면 만들고(새로 열린 창만 등장 애니메이션), 닫히면 역재생 후 제거.
  function mpSyncSide(side, stage, fresh) {
    const cell = mpCell(stage, side);
    if (!cell) return;
    const want = S[side];
    const cur = MP.dom[side];
    if (!want) {
      cell.classList.add('mpop-ghost');
      if (!cur) { $$('.mpop', cell).forEach((e) => e.remove()); return; }
      MP.dom[side] = null;
      if (!animOn()) { cur.el.remove(); return; }
      cur.el.classList.remove('is-in-side');
      cur.el.style.animationDelay = '0s';        // 등장 지연(.44s)이 닫기까지 끌려가지 않게
      cur.el.classList.add('is-out-side');
      MP.timers.push(setTimeout(() => { cur.el.remove(); layout(); }, 300));
      return;
    }
    cell.classList.remove('mpop-ghost');
    const _opp = S[side === 'blue' ? 'red' : 'blue'];
    // [v84.42.01b FixCode-0057] 멤버 상세의 ahriPicks 변경도 재렌더 대상에 넣는다
    const _slot0 = slotOf(side, want.idx) || null;
    const _mem0 = (S.snap && S.snap.members && _slot0 && _slot0.name)
      ? S.snap.members[_slot0.name] : null;
    const slotSig = JSON.stringify([_slot0, displayPreset(), ahriPresetOn(),
      (_mem0 && _mem0.ahriPicks) || null]);
    const sig = JSON.stringify([slotSig, _opp ? _opp.idx : null]);   // [v84.38.10b id 424] 반대쪽 창 열림/닫힘도 다시 그린다
    if (cur) {
      // 이미 열려 있는 창 — 내용만 갱신하고 등장 애니메이션은 다시 붙이지 않는다.
      if (cur.idx === want.idx && cur.sig === sig) return;
      cur.el.classList.remove('is-out-side');
      // [v84.40.6b id 531] 내 슬롯 내용은 그대로고 반대쪽 열림/닫힘만 바뀌면 상대전적
      //   칸만 갈아 끼운다(창 전체 재렌더 = 이미지 재로딩 깜빡임 방지).
      if (!(cur.idx === want.idx && cur.slotSig === slotSig && updateVsOnly(side, want.idx, cur.el))) {
        buildSide(side, want.idx, cur.el);
      }
      cur.idx = want.idx; cur.sig = sig; cur.slotSig = slotSig;
      return;
    }
    $$('.mpop', cell).forEach((e) => e.remove());       // 닫히던 창이 남아 있으면 정리
    const el = buildSide(side, want.idx);
    if (!el) { cell.classList.add('mpop-ghost'); return; }
    if (animOn()) {
      el.classList.add('is-in-side');
      el.style.animationDelay = fresh ? '.44s' : '0s';
    }
    cell.appendChild(el);
    MP.dom[side] = { el, idx: want.idx, sig, slotSig };
  }

  // 모두 닫힘 — 옆 창 → MATCH UP 순서로 역재생하고 무대를 걷는다(12차 id 206-3-6).
  function mpStageClose() {
    const stage = S.stage;
    if (!stage || MP.closing === stage) return;
    const center = MP.dom.center;
    const sides = ['blue', 'red'].map((s) => MP.dom[s]).filter(Boolean);
    MP.dom = { blue: null, red: null, center: null };
    mpClearTimers();
    if ((!center && !sides.length) || !animOn()) {
      MP.closing = null;
      stage.remove(); S.stage = null;
      return;
    }
    MP.closing = stage;
    const wait = sides.length ? 220 : 0;
    sides.forEach((d) => {
      d.el.classList.remove('is-in-side');
      d.el.style.animationDelay = '0s';           // 등장 지연(.44s)이 닫기까지 끌려가지 않게
      d.el.classList.add('is-out-side');
    });
    MP.timers.push(setTimeout(() => {
      if (center) { center.el.classList.remove('is-in-center'); center.el.classList.add('is-out-center'); }
    }, wait));
    // [14차 id 214-1] 가운데가 가로로 접힌 뒤 — 세로선이 가운데 점으로 모이고(선 → 점) 점이 사라진다.
    const foldEnd = center ? wait + 260 : wait;
    if (center) {
      MP.timers.push(setTimeout(() => {
        $$('.mpop-draw, .mpop-dot', stage).forEach((e) => e.remove());
        const line = document.createElement('i');
        line.className = 'mpop-draw is-undraw';
        line.setAttribute('aria-hidden', 'true');
        const dot = document.createElement('i');
        dot.className = 'mpop-dot is-undraw';
        dot.setAttribute('aria-hidden', 'true');
        stage.appendChild(line);
        stage.appendChild(dot);
      }, foldEnd));
    }
    MP.timers.push(setTimeout(() => {
      MP.closing = null;
      if (S.stage === stage) { stage.remove(); S.stage = null; }
    }, foldEnd + (center ? 340 : 300)));
  }

  function slotEl(side, idx) {
    return slotsOf(side)[idx] || null;
  }

  function open(side, idx) {
    const slot = slotOf(side, idx);
    if (!slot || slot.empty || !slot.name || slot.name === '대기 중...') return false;
    if (S[side]) { const old = slotEl(side, S[side].idx); if (old) old.classList.remove('is-picked'); }
    S[side] = { idx };
    const el = slotEl(side, idx);
    if (el) el.classList.add('is-picked');
    render();
    return true;
  }

  function close(side, quiet) {
    const cur = S[side];
    if (!cur) return;
    const el = slotEl(side, cur.idx);
    if (el) el.classList.remove('is-picked');
    S[side] = null;
    render();
    if (!quiet) window.dispatchEvent(new CustomEvent('mpop:closed', { detail: { side } }));
  }

  function closeAll() {
    ['blue', 'red'].forEach((s) => {
      if (S[s]) { const el = slotEl(s, S[s].idx); if (el) el.classList.remove('is-picked'); }
      S[s] = null;
    });
    render();
  }

  // ═══════════════════════════════════════════════════════════
  //  🎨 대기실 멤버 상세 팝업 (단일 창 · id 188)
  //  — 오른쪽 대기실 인원 리스트 행을 누르면 왼쪽 BLUE TEAM·RED TEAM 영역 전체를
  //    덮는 하나의 큰 팝업. 팀 카드 클릭의 기존 매치업 3창 팝업과는 별개다.
  //    헤더(이름·티어·내부티어·주/부라인·최근 10판·전적·승률·총 KDA)
  //    · 왼쪽 라인별 플레이 비중 · 오른쪽 라인별 모스트픽/고승률픽 · 하단 6지표 카드
  // ═══════════════════════════════════════════════════════════
  const POS_ORDER = ['TOP', 'JUNGLE', 'MIDDLE', 'BOTTOM', 'UTILITY'];
  const MDP = { name: null, row: null, opt: null, stage: null, timer: 0, lineTimer: 0, pending: null,
                sig: null, forceLayout: false, cachedName: null };
  // [v84.38.16b id 471] 상세(.mdp)·시너지(.synpop) 공통 가로선·점 연출 타이밍 — 14b 열기/닫기 애니메이션 복구
  //   · 열기: 본체는 처음부터 바로 보이고, 그 위로 가로선(0.86s+0.06s 지연)과 점이 38%(약 0.39s)에 사라질 때까지 그어진다
  //   · 닫기: 본체는 즉시 숨고, 같은 자리에서 선·점이 첫 프레임부터 가운데로 줄어들며 사라진다(0.62s)
  const MDP_LINE_MS = 1040;   // 열기 선·점 제거 시점 — 0.86s + 0.06s 지연 + 여유(14b 와 동일)
  const MDP_CLOSE_MS = 640;
  const MDP_SWAP_WAIT_MS = 160;   // [v84.38.17b id 469] 전환 시 새 창 이미지 디코딩 대기 상한
  function mdpLinePair() {
    const line = document.createElement('i');
    line.className = 'mdp-draw';
    line.setAttribute('aria-hidden', 'true');
    const dot = document.createElement('i');
    dot.className = 'mdp-dot';
    dot.setAttribute('aria-hidden', 'true');
    return [line, dot];
  }
  // ─────────────────────────────────────────────────────────────
  // 🩹 [v84.38.17b id 469·471] 펼침/접힘을 CSS 애니메이션이 아니라 매 프레임 인라인 clip-path 로 그린다.
  //   실측(CDP LayerTree): 11b 이전의 mdpSpread/mdpFold(CSS animation + will-change:clip-path,opacity + opacity)는
  //   팝업 본체를 '애니메이션 중에만' 별도 합성 레이어로 올렸다 → WebView2(125% 배율 등 LCD 글자 모드)가
  //   그 동안 글자를 그레이스케일·저해상도로 그렸다가 끝나면 다시 그려 '순간 흐릿 → 복구'가 생겼다.
  //   14b~16b 는 그 원인을 피하려고 펼침 자체를 없앴다(=애니메이션 소실).
  //   여기서는 requestAnimationFrame 으로 clip-path 값만 바꾼다 — 합성 애니메이션·will-change·opacity·transform 이
  //   하나도 없어 본체는 열고 닫는 내내 원래 레이어에 그대로 그려진다(글자 래스터 방식이 바뀌지 않는다).
  //   타이밍·모양은 11b(24차 id 331)와 같다: 열기 = 가로선 다 그어진 32% → 38%부터 위아래로 펼침,
  //   닫기 = 62%까지 위아래로 접혀 가로줄 → 가로줄이 가운데로 수축.
  function cssBezier(x1, y1, x2, y2) {
    const cx = 3 * x1, bx = 3 * (x2 - x1) - cx, ax = 1 - cx - bx;
    const cy = 3 * y1, by = 3 * (y2 - y1) - cy, ay = 1 - cy - by;
    const fx = (t) => ((ax * t + bx) * t + cx) * t;
    const fy = (t) => ((ay * t + by) * t + cy) * t;
    const dx = (t) => (3 * ax * t + 2 * bx) * t + cx;
    return (x) => {
      if (x <= 0) return 0;
      if (x >= 1) return 1;
      let t = x;
      for (let i = 0; i < 8; i++) {
        const e = fx(t) - x; const d = dx(t);
        if (Math.abs(e) < 1e-5) break;
        if (Math.abs(d) < 1e-6) break;
        t -= e / d;
      }
      if (t < 0 || t > 1) {             // 뉴턴법이 벗어나면 이분법
        let lo = 0, hi = 1; t = x;
        for (let i = 0; i < 24; i++) { if (fx(t) < x) lo = t; else hi = t; t = (lo + hi) / 2; }
      }
      return fy(t);
    };
  }
  const EASE_SPREAD = cssBezier(.22, .8, .28, 1);   // 11b mdpSpread
  const EASE_FOLD = cssBezier(.4, 0, .6, 1);        // 11b mdpFold
  const MDP_SPREAD_MS = 860, MDP_SPREAD_DELAY = 60, MDP_FOLD_MS = 620;
  const CLIP_PAD = 110;                               // .mdp/.synpop 바깥 그림자 0 30px 80px 를 덮는 여유
  function clipStop(el) {
    if (el && el._clipRaf) { cancelAnimationFrame(el._clipRaf); el._clipRaf = 0; }
  }
  function clipReset(el) {
    if (!el) return;
    clipStop(el);
    el.style.clipPath = '';
    el.classList.remove('is-veil');
  }
  // mode 'open' | 'close' — 진행률 p(0~1)에 맞춰 clip-path 만 바꾼다. done 은 끝나면 한 번.
  function clipRun(el, mode, done) {
    clipStop(el);
    const open = mode === 'open';
    const dur = open ? MDP_SPREAD_MS : MDP_FOLD_MS;
    const delay = open ? MDP_SPREAD_DELAY : 0;
    const t0 = performance.now() + delay;
    const frame = (now) => {
      const h = el.offsetHeight || 1; const w = el.offsetWidth || 1;
      const half = Math.max(0, h / 2 - 1);
      const p = Math.min(1, Math.max(0, (now - t0) / dur));
      if (open) {
        if (p < 0.32) el.style.clipPath = 'inset(50% 0 50% 0)';                    // 선이 그어지는 동안 본체는 없다
        else if (p < 0.38) el.style.clipPath = `inset(${half}px 0 ${half}px 0)`;   // 선 자리를 본체 가로줄이 이어받음
        else {
          // 펼쳐지는 동안 바깥 그림자·발광(최대 ~110px)도 같이 드러나게 가장자리만큼 넓혀 간다 — 끝에서 그림자가 툭 생기지 않게
          const e = EASE_SPREAD((p - 0.38) / 0.62);
          const k = half * (1 - e) - CLIP_PAD * e;
          el.style.clipPath = `inset(${k.toFixed(2)}px -${CLIP_PAD}px ${k.toFixed(2)}px -${CLIP_PAD}px)`;
        }
      } else {
        if (p < 0.62) {
          const e = EASE_FOLD(p / 0.62);
          const k = half * e - CLIP_PAD * (1 - e);
          const sx = -CLIP_PAD * (1 - e);
          el.style.clipPath = `inset(${k.toFixed(2)}px ${sx.toFixed(2)}px ${k.toFixed(2)}px ${sx.toFixed(2)}px)`;
        } else {
          const k = (w / 2) * EASE_FOLD((p - 0.62) / 0.38);
          el.style.clipPath = `inset(${half}px ${k.toFixed(2)}px ${half}px ${k.toFixed(2)}px)`;
        }
        // 가로줄이 된 뒤 창 속 글자가 2px 띠에 비치지 않게 팀 색으로 덮는다(11b 17차 id 248 — 단, opacity 애니메이션 없이 단번에)
        if (p >= 0.54) el.classList.add('is-veil');
      }
      if (p < 1) { el._clipRaf = requestAnimationFrame(frame); return; }
      el._clipRaf = 0;
      if (open) el.style.clipPath = '';
      if (done) done();
    };
    if (open) el.style.clipPath = 'inset(50% 0 50% 0)';   // 첫 프레임부터 완성된 창이 번쩍이지 않게
    el._clipRaf = requestAnimationFrame(frame);
  }

  // 🏗️ [22차 id 278] sig = 같은 내용 재그리기 방지
  // 🏗️ [23차 id 289] cachedName = 닫은 뒤에도 남겨 둔 팝업 DOM의 주인(재사용 판단)

  // [v84.45.25b FixCode-0143] 고스트 검색 풀 — 스냅샷 memberDir(클랜 전체 상세) 우선,
  //   없으면(미리보기 등) 대기실 members 로 폴백한다.
  function ghostSearchPool() {
    const dir = S.snap && S.snap.memberDir;
    if (dir && typeof dir === 'object' && Object.keys(dir).length) return dir;
    return (S.snap && S.snap.members) || {};
  }
  function ghostSearchNorm(s) {
    return String(s == null ? '' : s).replace(/\s+/g, '').toLowerCase();
  }
  function ghostSearchMatches(query, pool) {
    const q = ghostSearchNorm(query);
    if (!q) return [];
    // [v84.45.29b FixCode-0147] 대표 이름 + aliases(구닉·부계 별칭) 모두 매칭 — 1인 1항목
    return Object.keys(pool || {}).filter((name) => {
      const m = (pool || {})[name] || {};
      const aliases = Array.isArray(m.aliases) ? m.aliases : [];
      return [name].concat(aliases).some((alias) =>
        ghostSearchNorm(alias).indexOf(q) >= 0
        || ghostSearchNorm(String(alias).split('#')[0]).indexOf(q) >= 0);
    }).sort((a, b) => String(a).localeCompare(String(b), 'ko'));
  }
  // [v84.45.34b FixCode-0152] 대기실 인원 리스트와 같은 .rr-inner 티어 배지 —
  //   검색 결과도 같은 로직(아리티어/프리셋 없음/내부티어 모드·호버 반전 데이터)을 쓴다.
  function tierBadgeHtml(m, dormant) {
    const _ahriIt = ahriTierOf(m);
    const _missing = ahriMissingOf(m);
    const _ahriVal = _ahriIt || (_missing ? '프리셋 없음' : '');
    const _innerMode = lobbyTierInner() && !!_ahriVal;
    const _orig = (m && m.internalTier) || '';
    const it = _innerMode ? _orig : (_ahriVal || _orig || (dormant ? '휴면' : ''));
    const _itV = _orig === '휴면' ? '' : _orig;
    const _itCls = (_ahriVal && !_innerMode) ? '' : ((/^0/.test(_itV) ? ' is-high' : '') + (/^1/.test(_itV) ? ' it1' : '') + (/^2/.test(_itV) ? ' it2' : '') + (/^3/.test(_itV) ? ' it3' : ''));
    return `<span class="rr-inner${_itCls}${it && it !== '휴면' ? '' : ' is-none'}${(_ahriVal && !_innerMode) ? ' ahri' + ahriTierCls(_ahriIt) : ''}${(_missing && !_innerMode) ? ' is-nopreset' : ''}"${_ahriVal ? ` aria-label="${_innerMode ? '내부티어' : ('아리티어' + (_missing ? ' 프리셋 없음' : ''))}" data-ahri-tier="${esc(_ahriVal)}" data-orig-tier="${esc(_orig)}" data-tier-mode="${_innerMode ? 'inner' : 'ahri'}"` : ''}>${esc(it || '—')}</span>`;
  }
  // [v84.45.34b FixCode-0152] 행 전체 hover 시 내부티어↔아리티어 반전 공통 바인딩
  //   (대기실 .lobby-row · 검색 .gp-search-item 공용, 행마다 개별이라 단체 반전 없음)
  function bindTierHover(root, rowSel) {
    if (!root) return;
    root.querySelectorAll('.rr-inner[data-orig-tier][data-ahri-tier]').forEach((badge) => {
      if (badge._tierBound) return;
      const row = badge.closest(rowSel);
      if (!row) return;
      badge._tierBound = true;
      let shown = false;
      const showSide = (side) => {
        if (side === 'inner') {
          badge.textContent = badge.dataset.origTier || '—';
          badge.classList.remove('ahri', 'is-nopreset', 'ahri-t0', 'ahri-t1', 'ahri-t2', 'ahri-t3', 'ahri-t4');
          const _ov = badge.dataset.origTier || '';
          badge.classList.toggle('is-high', /^0/.test(_ov));
          badge.classList.toggle('it1', /^1/.test(_ov));
          badge.classList.toggle('it2', /^2/.test(_ov));
          badge.classList.toggle('it3', /^3/.test(_ov));
          badge.classList.toggle('is-none', !badge.dataset.origTier || badge.dataset.origTier === '휴면');
          badge.setAttribute('aria-label', '내부티어');
        } else {
          badge.textContent = badge.dataset.ahriTier || '—';
          badge.classList.add('ahri');
          badge.classList.remove('ahri-t0', 'ahri-t1', 'ahri-t2', 'ahri-t3', 'ahri-t4');
          const _tc = ahriTierCls(badge.dataset.ahriTier).trim();
          if (_tc) badge.classList.add(_tc);
          badge.classList.remove('is-high', 'it1', 'it2', 'it3');
          badge.classList.toggle('is-nopreset', badge.dataset.ahriTier === '프리셋 없음');
          badge.classList.remove('is-none');
          badge.setAttribute('aria-label',
            badge.dataset.ahriTier === '프리셋 없음' ? '아리티어 프리셋 없음' : '아리티어');
        }
      };
      const base = badge.dataset.tierMode === 'inner' ? 'inner' : 'ahri';
      const hover = base === 'inner' ? 'ahri' : 'inner';   // 상호 반전
      row.addEventListener('mouseenter', () => { if (!shown) { shown = true; showSide(hover); } });
      row.addEventListener('mouseleave', () => { if (shown) { shown = false; showSide(base); } });
    });
  }
  // [FixCode-0147] 별칭·휴면만 바뀌어도 검색 목록이 다시 그려지게 하는 서명
  function ghostSearchSig() {
    const pool = ghostSearchPool();
    // [v84.45.34b FixCode-0152] 프리셋·아리티어/내부티어 토글·아리 주석이 바뀌면 배지도 다시 그린다
    return displayPreset() + '|' + (lobbyTierInner() ? 'inner' : 'ahri') + '\n'
      + Object.keys(pool).map((name) => {
        const m = pool[name] || {};
        return name + '|' + (Array.isArray(m.aliases) ? m.aliases.join(',') : '')
          + '|' + (m.dormant || m.badge === '휴면' ? '1' : '0')
          + '|' + (m.internalTier || '') + '|' + (m.ahriTier || '')
          + '|' + (m.ahriPresetMissing ? '1' : '0');
      }).join('\n');
  }
  function ghostSearchListHtml(query) {
    if (!ghostSearchNorm(query)) return '<p class="gp-search-note">닉네임을 입력하세요</p>';
    const pool = ghostSearchPool();
    const hits = ghostSearchMatches(query, pool);
    if (!hits.length) return '<p class="gp-search-note">검색 결과가 없어요</p>';
    const item = (name) => {
      const m = pool[name] || {};
      const nick = String(name).split('#')[0] || name;
      const tag = String(name).split('#')[1] || '';
      // [v84.45.29b FixCode-0147] 휴면 인원은 검색에 포함하되 배지로 구분
      const dormant = !!(m.dormant || m.badge === '휴면');
      // [v84.45.34b FixCode-0152] 내부티어 평문 제거 — 대기실과 같은 .rr-inner 배지,
      //   sub엔 티어라벨·전적만(휴면은 배지 '휴면' 표기 유지)
      const sub = [m.tierLabel && m.tierLabel !== '언랭' ? m.tierLabel : '',
                   m.games ? m.games + '전' : ''].filter(Boolean).join(' · ');
      return `<button class="gp-search-item" type="button" role="option" data-gsearch-pick="${esc(name)}"><b>${esc(nick)}</b>${tag ? `<span class="gp-search-tag">#${esc(tag)}</span>` : ''}${tierBadgeHtml(m, dormant)}${sub ? `<span class="gp-search-sub">${esc(sub)}</span>` : ''}</button>`;
    };
    return hits.slice(0, 20).map(item).join('')
      + (hits.length > 20 ? `<p class="gp-search-note">외 ${hits.length - 20}명</p>` : '');
  }

  function mdpMember(name) {
    if (!name || !S.snap) return null;
    return (S.snap.members && S.snap.members[name]) || ghostSearchPool()[name] || null;
  }

  function mdpEnsure() {
    const board = $('.board');
    if (!board) return null;
    if (!MDP.stage || !board.contains(MDP.stage)) {
      MDP.stage = document.createElement('div');
      MDP.stage.className = 'mdp-stage';
      MDP.stage.hidden = true;
      board.appendChild(MDP.stage);
    }
    return MDP.stage;
  }

  function mdpLayout() {
    const st = MDP.stage; const b = $('.board');
    if (!st || !b) return;
    // 🏗️ [22차 id 278] 처음 열 때는 '보이기 전에' 자리를 잡는다(MDP.forceLayout) — 좌상단이 한 프레임 번쩍이던 현상
    if (st.hidden && !MDP.forceLayout) return;
    const tb = $('#teamBlue'); const tr = $('#teamRed');
    if (!tb || !tr) return;
    const br = b.getBoundingClientRect();
    const a = tb.getBoundingClientRect(); const c = tr.getBoundingClientRect();
    st.style.left = Math.round(a.left - br.left) + 'px';
    st.style.top = Math.round(a.top - br.top) + 'px';
    st.style.width = Math.round(c.right - a.left) + 'px';
    st.style.height = Math.round(a.height) + 'px';
  }

  function mdpLaneBadge(pos, kind, list) {
    let keys = (Array.isArray(list) && list.length)
      ? list.filter((k, i) => k && k !== 'NONE' && POS_SVG[k] !== undefined
          && list.indexOf(k) === i)
      : (pos && pos !== 'NONE' ? [pos] : []);
    // [FixCode-0033] 상세 팝업 배지도 ALL/4개 축약(주라인 제거는 호출부 subListOf)
    if (kind === 'sub' && (keys.indexOf('ALL') >= 0 || keys.length >= 4)) keys = ['ALL'];
    if (!keys.length) return '';
    // [v84.38.03b id 143-2] 부라인이 여러 개면 배지도 개수만큼 개별 박스로
    return keys.map((k) => `<span class="bd bd-lane${kind === 'sub' ? ' sub' : ''}"${kind === 'sub' ? ` data-sub="${esc(k)}"` : ''}>${POS_SVG[k]}
      <i>${kind === 'sub' ? '부라인' : '주라인'}</i>${esc(POS_LABEL[k] || '선택')}</span>`).join('');
  }

  function mdpLaneOf(m, pos) {
    return (m.lanes && m.lanes[pos]) || { games: 0, pct: 0, wr: null, most: [], best: [] };
  }

  function mdpLaneRow(m, pos) {
    const L = mdpLaneOf(m, pos);
    const cls = m.mainPos === pos ? ' is-main' : ((subListOf(m).indexOf(pos) >= 0 || subListOf(m).indexOf('ALL') >= 0) ? ' is-sub' : '');
    const off = L.games ? '' : ' is-off';
    const tag = m.mainPos === pos ? '<em>주라인</em>' : ((subListOf(m).indexOf(pos) >= 0 || subListOf(m).indexOf('ALL') >= 0) ? '<em class="sub">부라인</em>' : '');
    const wrCls = L.wr == null ? 'none' : (L.wr >= 55 ? 'good' : (L.wr < 45 ? 'bad' : ''));
    const pct = Math.max(0, Math.min(100, Number(L.pct) || 0));
    return `<div class="mdp-row${cls}${off}" data-pos="${pos}">
      <div class="ln-id">
        <span class="ln-ico">${POS_SVG[pos] || ''}</span>
        <span class="ln-tx"><b>${esc(POS_LABEL[pos])}</b>${tag}${ahriLaneTierHtml(m, pos)}</span>
      </div>
      <span class="ln-bar" aria-hidden="true"><i style="width:${pct.toFixed(1)}%"></i></span>
      <span class="ln-pct">${L.games ? pct.toFixed(1) : '0.0'}<s>%</s></span>
      <span class="ln-meta">
        <span class="ln-games"><b>${L.games}</b>판<em>${L.games ? L.wins + '승 ' + (L.games - L.wins) + '패' : '기록 없음'}</em></span>
        <span class="ln-kpis">
          <span class="kpi"><i>KDA</i><b>${hasNum(L.kda) ? Number(L.kda).toFixed(2) : '—'}</b></span>
          <span class="kpi"><i>DPM</i><b>${hasNum(L.dpm) ? Math.round(L.dpm).toLocaleString('ko-KR') : '—'}</b></span>
          <span class="kpi"><i>KP</i><b>${hasNum(L.kp) ? Number(L.kp).toFixed(1) + '%' : '—'}</b></span>
        </span>
      </span>
      <span class="ln-wr ${wrCls}">${L.wr == null ? '승률 —' : '승률 <b>' + Number(L.wr).toFixed(1) + '%</b>'}</span>
    </div>`;
  }

  function mdpChip(c, kind) {
    const pt = c.icon
      ? `<span class="pt"><img src="${esc(c.icon)}" alt="${esc(c.name)}" loading="lazy"
            onerror="this.parentNode.classList.add('is-empty'); this.remove();"></span>`
      : '<span class="pt is-empty">?</span>';
    const wr = hasNum(c.wr) ? Number(c.wr) : 0;
    const w = wr.toFixed(wr % 1 === 0 ? 0 : 1);
    // [v84.38.02b #6] 챔피언 이름 제거 — 윗줄 승률, 아랫줄 판수 (이름은 aria-label 로만)
    return `<span class="chip" aria-label="${esc(c.name)} · ${c.games || 0}판 · 승률 ${w}%">
      ${pt}<span class="tx"><span class="wr"><b>${w}%</b></span><span class="rec">${c.games || 0}판</span></span></span>`;
  }

  // 🏷 [v84.38.14b id 455-2 (id 439 적용)] 아리 프리셋 전용 — 라인별 모스트픽·고승률픽 A/B/C 기준
  //   A 내전만 · B 내전+올해 솔·자랭 · C 내전+올해·작년 솔·자랭 (각각 최대 5개)
  // [v84.40.8b FixCode-0013] hover 툴팁 문구 — A 내전 · B 내전+올해 솔랭 · C 내전+올해 솔랭+작년 솔랭
  const ABC_SCOPES = { A: '내전', B: '내전+올해 솔랭', C: '내전+올해 솔랭+작년 솔랭' };
  function abcScope() {
    return ['A', 'B', 'C'].indexOf(S.abcScope) >= 0 ? S.abcScope : 'A';
  }
  function mdpAbcHtml() {
    if (displayPreset() !== 'ahri') return '';       // 유미 프리셋에는 노출하지 않는다
    const cur = abcScope();
    return '<div class="mdp-abc" role="group" aria-label="모스트픽·고승률픽 데이터 기준">'
      + ['A', 'B', 'C'].map((k) => `<button class="mdp-abc-btn${k === cur ? ' on' : ''}" type="button" data-abc="${k}" aria-pressed="${k === cur}">${k}</button>`).join('')
      + '</div>';
  }
  // 🦊 [v84.38.16.1b] 솔랭·자랭 전적(AHRI_RANK100) 수집 상태 안내 — B·C(랭크 합산) 기준에서만
  //   · collecting = 지금 수집 중(백그라운드 완료 시 1초 폴링으로 자동 최신화)
  //   · missing    = 아직 미수집 — [v84.38.18b] 아리님 지시로 안내 줄을 없앴다(빈칸도 남기지 않는다)
  function mdpRankNoteHtml(m) {
    if (displayPreset() !== 'ahri' || abcScope() === 'A') return '';
    const rs = String((m && m.rankState) || '');
    if (rs !== 'collecting') return '';
    return `<div class="mdp-ranknote is-collecting" data-rank-state="${esc(rs)}" role="status">솔랭·자랭 전적 수집 중… 완료되면 자동으로 반영돼요</div>`;
  }
  function mdpScopeLane(m, pos) {
    if (displayPreset() !== 'ahri') return null;
    const sc = m && m.champScopes && m.champScopes[abcScope()];
    const L = sc && sc[pos];
    return L && typeof L === 'object' ? L : null;
  }
  // [v84.38.16b id 478] B·C 기준의 전포지션 합산 판수 — 블록 머리 비중(%) 계산용
  function mdpScopeTotal(m) {
    const sc = m && m.champScopes && m.champScopes[abcScope()];
    if (!sc) return 0;
    let t = 0;
    POS_ORDER.forEach((p) => { const L = sc[p]; if (L && hasNum(L.games)) t += Number(L.games) || 0; });
    return t;
  }

  function mdpLaneBlock(m, pos) {
    const L = mdpLaneOf(m, pos);
    const cls = m.mainPos === pos ? ' is-main' : ((subListOf(m).indexOf(pos) >= 0 || subListOf(m).indexOf('ALL') >= 0) ? ' is-sub' : '');
    const tag = m.mainPos === pos ? '<em>주라인</em>' : ((subListOf(m).indexOf(pos) >= 0 || subListOf(m).indexOf('ALL') >= 0) ? '<em class="sub">부라인</em>' : '');
    // [v84.38.14b id 455-2] 아리 프리셋은 A/B/C 스코프의 모스트·고승률 목록(최대 5개)을 쓴다.
    //   유미 프리셋은 기존 그대로(모스트 4개 · 고승률 3개).
    const SL = mdpScopeLane(m, pos);
    const mostRaw = SL ? (SL.most || []) : (L.most || []);
    const bestRaw = SL ? (SL.best || []) : (L.best || []);
    const mostList = SL ? mostRaw.slice(0, 5) : mostRaw.slice(0, 4);
    const bestList = SL ? bestRaw.slice(0, 5) : bestRaw.slice(0, 3);
    // [v84.38.16b id 478] B·C 기준이면 블록 머리의 판수·비중·라인 승률도 합산 기준으로 바꾼다
    //   (15b 까지는 내전 수치가 남아 '원딜 0판 · 0.0%' 옆에 픽이 보이는 모순이 있었다).
    const scopeHead = !!(SL && abcScope() !== 'A' && hasNum(SL.games) && Number(SL.games) > 0);
    const headGames = scopeHead ? Number(SL.games) : (L.games || 0);
    const headPct = scopeHead ? (() => { const tot = mdpScopeTotal(m); return tot > 0 ? (100 * Number(SL.games) / tot) : 0; })() : (Number(L.pct) || 0);
    const headWr = scopeHead ? SL.wr : L.wr;
    const off = headGames ? '' : ' is-off';
    const most = mostList.map((c) => mdpChip(c, 'most')).join('')
      || '<span class="bk-empty">기록 없음</span>';
    const bestEmpty = SL ? '기준 충족 픽 없음' : '표본 부족 · 20판 이상·승률 55% 기준';
    const best = bestList.map((c) => mdpChip(c, 'best')).join('')
      || `<span class="bk-empty">${bestEmpty}</span>`;
    return `<div class="mdp-block${cls}${off}" data-pos="${pos}">
      <div class="bk-head">
        <span class="bk-ico">${POS_SVG[pos] || ''}</span>
        <b>${esc(POS_LABEL[pos])}</b>
        <em>${headGames}판 · ${headPct.toFixed(1)}%</em>
        ${tag}${ahriLaneTierHtml(m, pos)}
        <u>${headWr == null ? '승률 —' : '라인 승률 ' + Number(headWr).toFixed(1) + '%'}</u>
      </div>
      <div class="bk-row most">
        <span class="bk-lab"><b>모스트픽</b></span>
        <span class="bk-chips">${most}</span>
      </div>
      <div class="bk-row best">
        <span class="bk-lab"><b>고승률픽</b></span>
        <span class="bk-chips">${best}</span>
      </div>
    </div>`;
  }

  function mdpMetricCard(m, mt, opt) {  // [v84.45.26b FixCode-0144] hideRankBar=검색 상세 순위 배지·가로 바 숨김
    const hide = !!(opt && opt.hideRankBar);
    const raw = (m.metrics || {})[mt.k];
    const rank = (m.ranks || {})[mt.k];
    if (!hasNum(raw)) {
      return `<div class="mdp-mcard is-null" data-metric="${mt.k}">
        <div class="mc-top"><b>${mt.label}</b><span>표본 없음</span></div>
        <div class="mc-val"><b>—</b><i>${mt.sub}</i></div>
        ${hide ? '' : '<div class="mc-bar" aria-hidden="true"><i style="width:0%"></i></div>'}
      </div>`;
    }
    const v = Number(raw);
    // [11차 id 195-2] 10등(최솟값) = 0% ~ 1등 = 100% — 대기실 상세 팝업도 같은 기준
    const pct = metricPct(mt.k, v);
    const rk = rank && rank.rank ? ordinal(rank.rank) : '';
    return `<div class="mdp-mcard" data-metric="${mt.k}">
      <div class="mc-top"><b>${mt.label}</b>${!hide && rk ? `<span aria-label="대기실 ${rank.total}명 중 ${rank.rank}위">${rk}</span>` : ''}</div>
      <div class="mc-val"><b>${mt.fmt(v)}</b><i>${mt.sub}</i></div>
      ${hide ? '' : `<div class="mc-bar" aria-hidden="true"><i style="width:${pct.toFixed(1)}%"></i></div>`}
    </div>`;
  }

  function mdpHtml(m, opt) {  // [v84.45.25b FixCode-0143]
    const [nick, tag] = String(m.name || '').split('#');
    const side = m.side === 'red' ? 'red' : 'blue';
    const tierKey = String(m.tier || 'UNRANKED');
    const tierImg = `<img class="mdp-tierimg" src="../${esc(tierKey)}.png" alt="${esc(m.tierLabel || '')}"
      onerror="this.style.visibility='hidden'">`;
    const tierTxt = `${esc(m.tierLabel || '언랭')}${m.lp != null ? ' ' + m.lp + ' LP' : ''}`;
    const rec = m.records || '';
    const wr = (rec.match(/\(([\d.]+)%\)/) || [])[1];
    const games = (rec.match(/(\d+)전/) || [])[1] || m.laneSum || '-';
    const detail = (rec.match(/(\d+승\s*\d+패)/) || [])[1] || '';
    const kda = hasNum((m.metrics || {}).kda) ? Number(m.metrics.kda).toFixed(2) : '—';
    const recent = Array.isArray(m.recent) ? m.recent : [];
    const rw = recent.filter((r) => r.win).length;
    const form = recent.length ? `<span class="mdp-form" aria-label="최근 ${recent.length}판 ${rw}승 ${recent.length - rw}패">
            <i>최근 ${recent.length}판</i>
            <span class="dots">${recent.map((r) => `<s class="${r.win ? 'w' : 'l'}" aria-label="${esc(r.champ)} · ${r.win ? '승리' : '패배'}${r.pos ? ' · ' + esc(r.pos) : ''}"></s>`).join('')}</span>
            <em>${rw}승 ${recent.length - rw}패</em>
          </span>` : '';

    return `<section class="mdp" data-side="${side}" data-name="${esc(m.name)}" role="dialog" aria-modal="false"
                     aria-label="${esc(nick)} 멤버 상세">
      <header class="mdp-head">
        <div class="mdp-hrow">
          <img class="mdp-crest" src="assets/team_${side}.png" alt="">
          <span class="mdp-team">${side === 'blue' ? 'BLUE TEAM' : 'RED TEAM'}</span>
          <button class="mdp-x" type="button" data-close aria-label="닫기">✕</button>
        </div>
        <div class="mdp-idrow">
          <span class="mdp-name"><b>${esc(nick)}</b>${tag ? `<span>#${esc(tag)}</span>` : ''}</span>
          <span class="mdp-badges">
            ${tierImg}
            <span class="bd bd-soft">${tierTxt}</span>
            ${(ahriTierOf(m) || ahriMissingOf(m) || m.internalTier) ? `<span class="bd-stack">${ahriTierOf(m) ? `<span class="bd bd-ahri${ahriTierCls(ahriTierOf(m))}" aria-label="아리티어"><i>아리티어</i>${esc(ahriTierOf(m))}</span>` : (ahriMissingOf(m) ? '<span class="bd bd-ahri is-nopreset" aria-label="아리티어 프리셋 없음"><i>아리티어</i>프리셋 없음</span>' : '')}${m.internalTier ? `<span class="bd bd-inner${itierCls(m.internalTier)}"><i>내부티어</i>${esc(m.internalTier)}</span>` : ''}</span>` : ''}
            ${mdpLaneBadge(m.mainPos, 'main')}
            ${mdpLaneBadge(m.subPos, 'sub', subListOf(m))}
          </span>
          <span class="mdp-hstats">
            ${form}
            <span class="mdp-stat"><i>내전 전적</i><b>${esc(games)}전<em>${esc(detail)}</em></b></span>
            <span class="mdp-stat hl"><i>승률</i><b>${wr ? esc(wr) + '%' : '—'}</b></span>
            <span class="mdp-stat hl"><i>총 KDA</i><b>${kda}</b></span>
          </span>
        </div>
      </header>

      <div class="mdp-body">
        <div class="mdp-col">
          <div class="mdp-sh"><h4>라인별 플레이 비중</h4></div> <!-- [v84.38.13b id 438] 우측 부제 제거 -->
          <div class="mdp-rows">${POS_ORDER.map((p) => mdpLaneRow(m, p)).join('')}</div>
        </div>
        <div class="mdp-col">
          <div class="mdp-sh"><h4>라인별 모스트픽 · 고승률픽</h4>${mdpAbcHtml()}</div> <!-- [v84.38.13b id 438] 우측 부제 제거 · [v84.38.14b id 455-2] 아리 프리셋 A/B/C -->
          ${mdpRankNoteHtml(m)} <!-- [v84.38.16.1b] 솔랭·자랭 전적 수집 중/미수집 안내 -->
          <div class="mdp-blocks">${POS_ORDER.map((p) => mdpLaneBlock(m, p)).join('')}</div>
        </div>
      </div>

      <div class="mdp-mstrip">${METRICS.map((mt) => mdpMetricCard(m, mt, opt)).join('')}</div>
      <!-- [v84.38.14b id 455-1] 하단 안내 푸터 영역 통째로 제거 -->
    </section>`;
  }

  // 🏗️ [22차 id 278] 지표 숫자만 바뀐 경우 — 카드 6장만 갈아 끼운다(창·이미지·레이아웃은 그대로)
  function mdpPatchMetrics(m, opt) {  // [v84.45.26b FixCode-0144] opt 전달(폴링에서 순위·바 부활 방지)
    const strip = MDP.stage && !MDP.stage.hidden ? MDP.stage.querySelector('.mdp-mstrip') : null;
    if (!strip) return false;
    METRICS.forEach((mt) => {
      const card = strip.querySelector('.mdp-mcard[data-metric="' + mt.k + '"]');
      if (!card) return;
      const html = mdpMetricCard(m, mt, opt === undefined ? MDP.opt : opt);
      if (card.outerHTML !== html) card.outerHTML = html;
    });
    return true;
  }

  function mdpRender() {
    const m = mdpMember(MDP.name);
    if (!m) { mdpClose(true); return; }
    const st = mdpEnsure();
    if (!st) return;
    const force = !!MDP.force;
    MDP.force = false;
    // 🏗️ [22차 id 278] 깜빡임 제거 — 예전에는 상태가 바뀰 때마다(1초 폴링) innerHTML 을 통째로 갈아 끼우고
    //   열림 애니메이션(가로줄 → 펼침)을 다시 재생해, 팝업이 매번 다시 열리는 것처럼 깜빡였다.
    //   · 같은 내용이면 다시 그리지 않는다(시그너처).
    //   · 지표 숫자만 바뀌었으면 카드 6장만 갈아 끼운다(이미지 다시 읽기·레이아웃 재구성 없음).
    //   · 정말 바뀌었으면 창은 그대로 두고 내용만 바꿔 끼운다(열림 애니메이션 재생 안 함).
    //   · 처음 열 때는 '숨긴 채로 내용·자리를 먼저 잡고' → 보인다(빈 창이 번쩍이지 않는다).
    const sig = JSON.stringify([m, displayPreset(), abcScope(), ahriPresetOn(), MDP.opt || null], (k, v) => (k === 'metrics' || k === 'ranks') ? undefined : v);
    const prev = st.querySelector('.mdp');
    // 🏗️ [23차 id 289] 계속 켰다 껐다 하면 전체 화면이 깜빡이던 문제 — 닫을 때 DOM을
    //   통째로 버리면 다시 열 때마다 챔피언 이미지 수십 장과 큰 팝업 레이아웃을 새로
    //   만들고 디코딩해 WebView 전체가 다시 그려졌다. 닫은 DOM은 숨긴 채 남겨 두고,
    //   같은 사람·같은 내용이면 그대로 재사용한다(다른 사람·바뀐 내용만 숨긴 채 교체).
    const reopen = !!(prev && st.hidden);
    const fresh = !prev || reopen;
    const reuse = reopen && !force && MDP.cachedName === MDP.name && MDP.sig === sig;
    if (!fresh && !force && MDP.sig === sig) {
      mdpPatchMetrics(m, MDP.opt);
      return;
    }
    MDP.sig = sig;
    MDP.cachedName = MDP.name;
    st.dataset.side = m.side === 'red' ? 'red' : 'blue';
    if (fresh) {
      if (reuse) {
        // 남은 가로줄·접힘 상태를 숨긴 상태에서 지운다 — 보이기와 열림 애니메이션 시작이
        // 같은 프레임이라 완성된 팝업이 한 프레임 번쩍이지 않는다.
        $$('.mdp-draw, .mdp-dot', st).forEach((e) => e.remove());
        prev.classList.remove('is-closing', 'is-opening', 'is-update');
      } else {
        st.innerHTML = mdpHtml(m, MDP.opt);
        // [v84.38.17b id 471] 펼쳐지는 동안 초상화가 뒤늦게 튀어나오지 않게 — 숨긴 무대 안의 lazy 이미지는 보일 때까지 받지 않는다
        $$('.mdp img', st).forEach((im) => { im.loading = 'eager'; });
      }
      MDP.forceLayout = true;             // 보이기 전에 자리를 잡는다
      mdpLayout();
      MDP.forceLayout = false;
      clearTimeout(MDP.lineTimer);
      $$('.mdp-draw, .mdp-dot', st).forEach((e) => e.remove());
      // [v84.38.16b id 471] 열기 애니메이션 — 14b 처럼 본체는 처음부터 바로 보인다.
      //   [v84.38.14b id 447-1] 본체(.mdp)에는 clip-path·opacity·transform·filter·will-change 를 걸지 않는다
      //   (WebView2 합성 레이어로 승격되면 글자가 잠깐 흐릿해진다).
      //   그 위로 팀 색 가로선·점이 가운데에서 양옆으로 그어졌다가 38%(약 0.39초)에 사라진다.
      //   선·점은 0.86s + 0.06s 지연 뒤 제거한다(14b 와 동일).
      st.classList.remove('is-waiting');
      const body = st.querySelector('.mdp');
      clipReset(body);
      // [v84.38.17b id 471] 11b 펼침 복구 — 보이기 '전에' 첫 클립(완전히 접힘)을 걸어 완성된 창이 한 프레임도 번쩍이지 않게
      if (body && animOn()) clipRun(body, 'open');
      st.hidden = false;
      if (reuse) mdpPatchMetrics(m, MDP.opt);      // 🏗️ [23차 id 289] 재사용해도 지표 숫자는 최신으로
      if (animOn()) {
        // 🏗️ [16차 id 239-4-4] 가로선 가운데에 빛나는 점(선과 분리한 별도 요소 — scaleX 에 찌그러지지 않는다)
        const pair = mdpLinePair();
        st.appendChild(pair[0]);
        st.appendChild(pair[1]);
        MDP.lineTimer = setTimeout(() => { pair[0].remove(); pair[1].remove(); }, MDP_LINE_MS);
      }
    } else {
      // 이미 열린 창 — 내용만 교체하고 열림 애니메이션은 다시 재생하지 않는다(.is-update)
      //   열림 대기(is-waiting) 중이면 그 상태는 stage 클래스라 그대로 유지된다.
      const hold = document.createElement('div');
      hold.innerHTML = mdpHtml(m, MDP.opt);
      const next = hold.firstElementChild;
      if (next) {
        next.classList.add('is-update');
        // 🩹 [v84.38.17b id 469] 바꿔 끼울 새 창의 초상화·티어 이미지를 '붙이기 전에' 디코딩해 둔다 —
        //   그냥 붙이면 WebView2 가 이미지 없이 한 번 그리고(빈 칸·뭉개진 칸) 디코딩 뒤 다시 그려 전환 순간이 흐릿해 보였다.
        //   최대 160ms 만 기다린다(느린 이미지가 있어도 전환이 늦어지지 않게). 그 사이 또 바뀌면 마지막 것만 붙인다.
        const tok = (MDP.swapTok = (MDP.swapTok || 0) + 1);
        const imgs = Array.prototype.slice.call(next.querySelectorAll('img'));
        imgs.forEach((im) => { im.loading = 'eager'; });   // loading=lazy 는 붙이기 전엔 받지도 않는다(디코딩 대기가 헛돈다)
        const ready = Promise.all(imgs.map((im) => (im.decode ? im.decode().catch(() => null) : null)));
        const swap = () => {
          if (tok !== MDP.swapTok || !st.isConnected) return;
          const cur = st.querySelector('.mdp');
          if (!cur || cur === next) return;
          clipReset(cur);
          // 🩹 [v84.38.17b id 469] 창 요소(.mdp) 자체는 바꾸지 않고 속만 갈아 끼운다 — 요소를 통째로 바꾸면
          //   WebView2 가 그 창의 그림판(합성 레이어·타일)을 새로 만들며 첫 프레임을 거칠게 그릴 수 있다.
          //   같은 요소를 유지하면 그림판은 그대로이고 바뀐 글자만 다시 칠한다.
          for (const a of Array.prototype.slice.call(cur.attributes)) if (!next.hasAttribute(a.name)) cur.removeAttribute(a.name);
          for (const a of Array.prototype.slice.call(next.attributes)) if (a.name !== 'style') cur.setAttribute(a.name, a.value);
          cur.replaceChildren.apply(cur, Array.prototype.slice.call(next.childNodes));
        };
        if (!imgs.length) swap();
        else Promise.race([ready, new Promise((r) => setTimeout(r, MDP_SWAP_WAIT_MS))]).then(swap);
      }
      st.hidden = false;
    }
    st.onclick = (e) => {
      // [v84.38.15b id 460-2] 아무 데나 클릭 시 닫히던 기능 제거 — ✕ 버튼만 닫는다(ESC·행 재클릭은 기존 유지)
      if (e.target.closest('.mdp-x')) { e.stopPropagation(); mdpClose(); }
    };
    // 🏗️ [23차 id 289] 팝업이 덮은 팀 카드의 숨쉬기(box-shadow) 애니메이션은 보이지도
    //   않으면서 매 프레임 전체 화면을 다시 칠하게 한다 — 열려 있는 동안만 멈춘다.
    const board = $('.board');
    if (board) board.classList.add('mdp-open');
    mdpLayout();
  }

  function mdpMarkRow(row) {
    if (MDP.row) MDP.row.classList.remove('is-picked');
    MDP.row = row || null;
    if (MDP.row) MDP.row.classList.add('is-picked');
  }

  // [15차 id 231] 다른 인물을 골랐을 때는 '내용만 갈아 끼우지' 않는다 —
  //  지금 창을 닫는 애니메이션(접힘 → 팀 색 선이 가운데로 수축)을 끝까지 재생한 뒤
  //  새 인물의 창을 처음부터(가로선 → 펼침) 다시 연다.
  function mdpLiveEl() {
    return MDP.stage && !MDP.stage.hidden ? MDP.stage.querySelector('.mdp') : null;
  }

  function mdpOpen(name, row, opt) {  // [v84.45.25b FixCode-0143] opt={hideRankBar:true} 검색 상세
    if (!mdpMember(name)) return false;
    const live = mdpLiveEl();
    const closing = !!(live && live.classList.contains('is-closing'));
    if (closing || MDP.pending) {
      // 닫히는 중에 또 눌렀다 — 마지막에 고른 사람으로 다시 연다(닫힘 애니메이션은 그대로 끝까지)
      MDP.pending = { name: name, row: row || null, opt: opt || null };
      mdpMarkRow(row || null);
      return true;
    }
    // [v84.38.16b id 469] 이미 열려 있는 상세 창에서 다른 멤버를 누르면 닫기/열기 애니메이션을 다시 재생하지
    //   않고 내용만 즉시 바꿔 끼운다 — 14b~15b 는 닫힘 → 열림 애니메이션을 거치며 본체를 숨겼다 보여 줘
    //   WebView2 실기에서 글자가 순간 흐릿해졌다. 전환 중에는 어떤 애니메이션·합성 클래스도 거치지 않는다.
    if (live) {
      mdpMarkRow(row || null);
      if (MDP.name === name) {                     // 같은 사람 — 옵션만 바뀌면 다시 그린다
        if (JSON.stringify(MDP.opt || null) !== JSON.stringify(opt || null)) {
          MDP.opt = opt || null; mdpRender();
        }
        return true;
      }
      clearTimeout(MDP.timer);
      clearTimeout(MDP.lineTimer);
      if (MDP.stage) {
        MDP.stage.classList.remove('is-waiting');
        $$('.mdp-draw, .mdp-dot', MDP.stage).forEach((e) => e.remove());
      }
      MDP.pending = null;
      MDP.name = name;
      MDP.opt = opt || null;
      mdpRender();
      return true;
    }
    MDP.pending = null;
    clearTimeout(MDP.timer);
    MDP.name = name;
    MDP.opt = opt || null;
    mdpMarkRow(row || null);
    mdpRender();
    return true;
  }

  function mdpClose(quiet) {
    abcTipHide();                       // [v84.38.16b id 472] A/B/C 1초 설명 툴팁도 팝업과 함께 즉시 닫는다
    const closingName = MDP.name;
    const finish = () => {
      // 🏗️ [23차 id 289] DOM을 버리지 않고 숨기기만 한다 — 같은 사람을 다시 열면
      //   이미지·레이아웃을 새로 만들지 않고 그대로 재사용해 전체 화면 깜빡임을 없앤다.
      if (MDP.stage) {
        MDP.stage.hidden = true;
        $$('.mdp-draw, .mdp-dot', MDP.stage).forEach((e) => e.remove());
        const cached = MDP.stage.querySelector('.mdp');
        if (cached) { cached.classList.remove('is-closing', 'is-opening'); clipReset(cached); }
      }
      if (closingName) MDP.cachedName = closingName;
      const pend = MDP.pending;                    // [15차 id 231] 닫힌 뒤 다시 열 사람
      MDP.pending = null;
      MDP.opt = null;                             // [v84.45.26b FixCode-0144] 검색 옵션 물려받지 않게 해제
      if (!pend) {
        const board = $('.board');
        if (board) board.classList.remove('mdp-open');
      }
      if (!quiet && !pend) window.dispatchEvent(new CustomEvent('mdp:closed'));
      if (pend && mdpMember(pend.name)) {
        MDP.name = pend.name;
        MDP.opt = pend.opt || null;
        mdpMarkRow(pend.row || null);
        requestAnimationFrame(() => { if (MDP.name === pend.name) mdpRender(); });
      }
    };
    const el = MDP.stage && !MDP.stage.hidden ? MDP.stage.querySelector('.mdp') : null;
    MDP.name = null;
    mdpMarkRow(null);
    clearTimeout(MDP.timer);
    clearTimeout(MDP.lineTimer);
    // [11차 id 197] 닫기는 역재생 — 접히며 가운데 가로줄로 모인 뒤 가로줄이 가운데로 수축
    // [14차 id 214-2] 접히는 동안에도 팀 색(파랑/빨강) 가로선이 살아 있고, 그 선이 가운데로 줄어들며 끝난다.
    // [v84.38.15b id 459] 본체는 즉시 숨기고(14b id 447-1), 가로선·점은 첫 프레임부터 보이며 바로
    //   가운데로 줄어든다 — 14b 처럼 0.35초 동안 빈 화면 뒤에 선이 튀어나오던 오류를 없앴다.
    if (el && animOn() && !el.classList.contains('is-closing')) {
      el.classList.remove('is-opening');   // 🏗️ [23차 id 289] 펼치는 중에 닫으면 두 애니메이션이 겹치지 않게
      el.classList.add('is-closing');
      MDP.swapTok = (MDP.swapTok || 0) + 1;      // [v84.38.17b id 469] 대기 중인 내용 교체는 버린다
      clipRun(el, 'close');                      // [v84.38.17b id 471] 11b 접힘 복구 — 위아래로 접혀 가로줄 → 가운데로 수축
      const st = MDP.stage;
      if (st) {
        $$('.mdp-draw, .mdp-dot', st).forEach((e) => e.remove());
        const pair = mdpLinePair();
        pair[0].classList.add('is-folding');
        pair[1].classList.add('is-folding');       // [16차 id 239-4-4] 접힐 때도 가운데 빛이 함께 사라진다
        st.appendChild(pair[0]);
        st.appendChild(pair[1]);
        MDP.lineTimer = setTimeout(() => { pair[0].remove(); pair[1].remove(); }, 700);   // [17차 id 247] 접힉 선 0.62s
      }
      MDP.timer = setTimeout(finish, MDP_CLOSE_MS);                                // [17차 id 247] 접힉 0.62s + 여유
      return;
    }
    finish();
  }

  // ═══════════════════════════════════════════════════════════
  //  🦊 [v84.38.14b id 451] 아리 프리셋 전용 — 시너지 3종 전용 팝업창
  //  · 고승률 시너지 · 역시너지 경보 · 인간상성 카드를 누르면 열린다
  //  · 크기는 대기실 인원 상세 팝업(.mdp)과 동일 — 같은 무대 좌표(블루~레드 팀 영역)를 덮는다
  //  · 닫기 버튼 · ESC · 바깥 클릭으로 닫힘
  // ═══════════════════════════════════════════════════════════
  const SP = { kind: null, stage: null, timer: 0, lineTimer: 0, pending: null, closing: false,
               tab: 'all', member: null, sort: 'wr' };   // [v84.38.15b id 467] 통합 탭 · 선택 멤버 · [FixCode-0042] 정렬(판수/승률)
  const SYN_ICO = {
    flame: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><path d="M12 3c3 4 5 6 5 9a5 5 0 0 1-10 0c0-2 1-3 2-4 0 2 1 3 2 3 0-3 1-6 1-8z"/></svg>',
    warn: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><path d="M12 4 2.5 20h19L12 4z"/><path d="M12 10v4"/><circle cx="12" cy="17" r=".8" fill="currentColor"/></svg>',
    swords: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><path d="M4 4l7 7M20 4l-7 7"/><path d="M4 4h3v3M20 4h-3v3"/><path d="M8 20l4-4 4 4"/><path d="M12 16v-4"/></svg>',
  };
  const SYNPOP_META = {
    good: { title: '고승률 시너지', crit: '같은 팀 · 20판 이상 · 승률 65% 이상', icon: SYN_ICO.flame },
    bad: { title: '역시너지 경보', crit: '같은 팀 · 20판 이상 · 승률 35% 이하', icon: SYN_ICO.warn },
    nemesis: { title: '인간상성', crit: '다른 팀 · 20판 이상 · 밀리는 쪽 승률 25% 이하 (1:3 이상 열세)', icon: SYN_ICO.swords },
  };

  function synpopEnsure() {
    const board = $('.board');
    if (!board) return null;
    if (!SP.stage || !board.contains(SP.stage)) {
      SP.stage = document.createElement('div');
      SP.stage.className = 'synpop-stage';
      SP.stage.hidden = true;
      board.appendChild(SP.stage);
    }
    return SP.stage;
  }

  function synpopLayout() {
    const st = SP.stage; const b = $('.board');
    if (!st || !b) return;
    const tb = $('#teamBlue'); const tr = $('#teamRed');
    if (!tb || !tr) return;
    const br = b.getBoundingClientRect();
    const a = tb.getBoundingClientRect(); const c = tr.getBoundingClientRect();
    st.style.left = Math.round(a.left - br.left) + 'px';
    st.style.top = Math.round(a.top - br.top) + 'px';
    st.style.width = Math.round(c.right - a.left) + 'px';
    st.style.height = Math.round(a.height) + 'px';
  }

  // ═══════════════════════════════════════════════════════════
  //  🦊 [v84.38.14b id 451 → v84.38.15b id 467] 시너지 통합 팝업 (아리 프리셋 전용)
  //  · 고승률 시너지 · 역시너지 경보 · 인간상성 — 어느 카드를 눌러도 하나의 통합 팝업이 열린다
  //  · 탭: 통합 시너지(3섹션 모두) · 개인별 시너지 · 상대전적
  //  · 개인별 시너지·상대전적 탭: 대기실 10명 선택 칩 → 파트너별 기록(승률 내림차순 · 동률 판수 순)
  // ═══════════════════════════════════════════════════════════
  const SP_TABS = [
    { k: 'all', label: '통합 시너지' },
    { k: 'personal', label: '개인별 시너지' },
    { k: 'h2h', label: '상대전적' },
  ];
  function synpopTab() {
    return SP_TABS.some((t) => t.k === SP.tab) ? SP.tab : 'all';
  }

  // [v84.38.15b id 468] 닉네임 옆 #태그는 표기하지 않는다 — 순수 게임명만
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

  function synpopPairRow(p, kind) {
    const wr = Math.max(0, Math.min(100, Number(p.wr) || 0));
    const w = wr.toFixed(wr % 1 === 0 ? 0 : 1);
    const a = synShort(p.a), b = synShort(p.b);
    // [v84.38.16b id 474] 인간상성 표기 통일 — 'vs' 형식 (불리한 쪽 a 가 항상 앞 — id 465)
    const names = kind === 'nemesis'
      ? `<b>${esc(a)}</b><i>vs</i><b>${esc(b)}</b>`
      : `<b>${esc(a)}</b><i>·</i><b>${esc(b)}</b>`;
    return `<div class="synpop-row"><span class="p">${names}</span>`
      + `<span class="g">${p.games || 0}판</span>`
      + `<span class="wl"><b class="w">${p.wins || 0}</b>승 <b class="l">${p.losses == null ? 0 : p.losses}</b>패</span>`
      + `<span class="wr"><span class="bar"><s style="width:${wr.toFixed(1)}%"></s></span>${w}%</span></div>`;
  }

  // [id 467] 개인별 시너지 · 상대전적 행 — 파트너 한 명과의 기록
  function synpopPartnerRow(r, label) {
    const wr = Math.max(0, Math.min(100, Number(r.wr) || 0));
    const w = wr.toFixed(wr % 1 === 0 ? 0 : 1);
    // [v84.41.4b FixCode-0035] 0판 행은 중립 스타일 — 실제 1판 0승 1패 0%와 구분
    const zeroCls = (Number(r.games) || 0) === 0 ? ' is-zero' : '';
    return `<div class="synpop-row is-personal${zeroCls}"><span class="p"><i class="tag">${esc(label)}</i><b>${esc(synShort(r.name || ''))}</b></span>`
      + `<span class="g">${r.games || 0}판</span>`
      + `<span class="wl"><b class="w">${r.wins || 0}</b>승 <b class="l">${r.losses == null ? 0 : r.losses}</b>패</span>`
      + `<span class="wr"><span class="bar"><s style="width:${wr.toFixed(1)}%"></s></span>${w}%</span></div>`;
  }

  function synpopPersonalData() {
    const sa = (S.snap && S.snap.synergy_ahri) || {};
    const per = sa.personal || {};
    let members = Array.isArray(per.members) ? per.members.slice() : [];
    if (!members.length) {
      // 폴백 — 스냅샷에 personal 이 없으면 대기실 10명(블루 5 → 레드 5)
      const lob = ((S.snap && S.snap.lobby) || []).map((r) => ({ name: r.name, side: r.side }));
      members = lob.filter((m) => m.side === 'blue').concat(lob.filter((m) => m.side !== 'blue'));
    }
    return { members: members, syn: per.syn || {}, h2h: per.h2h || {} };
  }

  function synpopMember() {
    const per = synpopPersonalData();
    const names = per.members.map((m) => m.name);
    if (SP.member && names.indexOf(SP.member) >= 0) return SP.member;
    return names[0] || '';
  }

  // [v84.41.11b FixCode-0042] 개인별 시너지·상대전적 정렬 — 판수순/승률순, 0판은 항상 하단
  function synpopSort() {
    return SP.sort === 'games' ? 'games' : 'wr';
  }
  function synpopRowsSorted(list) {
    const byGames = synpopSort() === 'games';
    return (Array.isArray(list) ? list.slice() : []).sort((a, b) => {
      const ga = Number(a.games) || 0, gb = Number(b.games) || 0;
      if ((ga === 0) !== (gb === 0)) return ga === 0 ? 1 : -1;   // 0판 하단
      if (byGames) {
        return gb - ga
          || (Number(b.wr) || 0) - (Number(a.wr) || 0)
          || String(a.name || '').localeCompare(String(b.name || ''));
      }
      return (Number(b.wr) || 0) - (Number(a.wr) || 0)
        || gb - ga
        || String(a.name || '').localeCompare(String(b.name || ''));
    });
  }
  function synpopSortHtml() {
    const cur = synpopSort();
    const btn = (k, label) => `<button class="synpop-sortbtn${cur === k ? ' on' : ''}" type="button" data-synsort="${k}" aria-pressed="${cur === k}">${label}</button>`;
    return `<div class="synpop-sort" role="group" aria-label="정렬순">${btn('games', '판수')}${btn('wr', '승률')}</div>`;
  }

  function synpopAllTabHtml(sa) {
    return ['good', 'bad', 'nemesis'].map((kind) => {
      const meta = SYNPOP_META[kind];
      const pairs = (sa[kind] && Array.isArray(sa[kind].pairs)) ? sa[kind].pairs : [];
      const sorted = pairs.slice().sort((x, y) => (Number(y.games) || 0) - (Number(x.games) || 0)
        || String(x.a || '').localeCompare(String(y.a || '')) || String(x.b || '').localeCompare(String(y.b || '')));
      const rows = sorted.length
        ? sorted.map((p) => synpopPairRow(p, kind)).join('')
        : `<div class="synpop-empty-line">해당 기준에 맞는 ${kind === 'nemesis' ? '상성' : '시너지'}가 없어요</div>`;
      // [v84.38.15b id 468] 앞에 붙던 점 아이콘(<i>) 제거
      return `<section class="synpop-team synpop-sec is-${kind}" data-sec="${kind}">`
        + `<h5>${esc(meta.title)}</h5>${rows}</section>`;
    }).join('');
  }

  function synpopMemberChipsHtml(sel) {
    const per = synpopPersonalData();
    return `<div class="synpop-members" role="group" aria-label="대기실 인원 선택">`
      + per.members.map((m) => {
          const short = String(m.name || '').split('#')[0] || m.name || '';
          const side = m.side === 'red' ? 'red' : 'blue';
          return `<button class="synpop-mchip is-${side}${m.name === sel ? ' on' : ''}" type="button" data-synmember="${esc(m.name)}" aria-pressed="${m.name === sel}">${esc(short)}</button>`;
        }).join('')
      + `</div>`;
  }

  function synpopPartnerTabHtml(key, label, emptyTxt) {
    const per = synpopPersonalData();
    const sel = synpopMember();
    // [v84.41.4b FixCode-0035] 이중 방어 — 백엔드가 빠뜨려도 대기실 나머지 전원을 0판으로 채운다
    const have = new Set((per[key][sel] || []).map((r) => synShort(r.name || '')));
    const filled = (per[key][sel] || []).slice();
    per.members.forEach((m) => {
      if (m.name === sel || have.has(synShort(m.name || ''))) return;
      filled.push({ name: m.name, games: 0, wins: 0, losses: 0, wr: 0 });
    });
    const rows = synpopRowsSorted(filled);
    const body = rows.length
      ? rows.map((r) => synpopPartnerRow(r, label)).join('')
      : `<div class="synpop-empty-line">${emptyTxt}</div>`;
    return `<div class="synpop-memberrow">${synpopMemberChipsHtml(sel)}${synpopSortHtml()}</div><div class="synpop-list">${body}</div>`;
  }

  function synpopInnerHtml() {
    const kind = SYNPOP_META[SP.kind] ? SP.kind : 'good';
    const sa = (S.snap && S.snap.synergy_ahri) || {};
    const tab = synpopTab();
    const tabs = `<div class="synpop-tabs" role="tablist" aria-label="시너지 보기">`
      + SP_TABS.map((t) => `<button class="synpop-tab${t.k === tab ? ' on' : ''}" type="button" role="tab" aria-selected="${t.k === tab}" data-syntab="${t.k}">${t.label}</button>`).join('')
      + `</div>`;
    let body;
    if (tab === 'personal') body = synpopPartnerTabHtml('syn', '시너지', '함께한 기록이 없어요');
    else if (tab === 'h2h') body = synpopPartnerTabHtml('h2h', '상대', '맞대결 기록이 없어요');
    else body = synpopAllTabHtml(sa);
    // [v84.38.15b id 462·464] 아리님 요청 — 상단 기준 알약과 'N쌍' 텍스트 전부 제거
    return `<header class="synpop-head">
        <span class="synpop-ico">${SYN_ICO.swords}</span>
        <h3 class="synpop-title">시너지 정보</h3>
        <button class="synpop-x" type="button" data-synpop-close aria-label="닫기">✕</button>
      </header>${tabs}<div class="synpop-body">${body}</div>`;
  }

  function synpopHtml() {
    const kind = SYNPOP_META[SP.kind] ? SP.kind : 'good';
    return `<section class="synpop" data-kind="${kind}" role="dialog" aria-modal="false" aria-label="시너지 정보 전체 목록">${synpopInnerHtml()}</section>`;
  }

  // 탭·멤버 전환 — 팝업을 다시 열지 않고 내용만 바꾼다(열기 애니메이션 없음)
  function synpopUpdate() {
    const st = SP.stage;
    const el = st && !st.hidden ? st.querySelector('.synpop') : null;
    if (!el || el.classList.contains('is-closing')) return;
    if (SYNPOP_META[SP.kind]) el.dataset.kind = SP.kind;
    el.innerHTML = synpopInnerHtml();
  }

  // [v84.38.16b id 471 · 460-1 · 475·476] 시너지 전용 팝업도 .mdp 와 같은 14b 열기/닫기 애니메이션을 쓴다 —
  //   열기: 본체는 바로 보이고 그 위로 노란색 가로선·점이 그어졌다가 사라진다(색은 종류·테마와 무관하게 고정).
  //   닫기: 본체 즉시 숨김 + 선·점이 첫 프레임부터 가운데로 수축.
  function synpopRender() {
    const st = synpopEnsure();
    if (!st) return;
    const kind = SP.kind;
    if (!SYNPOP_META[kind]) return;
    st.dataset.kind = kind;
    clearTimeout(SP.lineTimer);
    $$('.mdp-draw, .mdp-dot', st).forEach((e) => e.remove());
    st.innerHTML = synpopHtml();
    const cached = st.querySelector('.synpop');
    if (cached) cached.classList.remove('is-closing');
    synpopLayout();                     // 숨긴 채 자리를 먼저 잡는다
    st.classList.remove('is-waiting');
    if (cached && animOn()) clipRun(cached, 'open');   // [v84.38.17b id 471] .mdp 와 같은 펼침(합성 레이어 없음)
    st.hidden = false;
    if (animOn()) {
      const pair = mdpLinePair();
      st.appendChild(pair[0]);
      st.appendChild(pair[1]);
      SP.lineTimer = setTimeout(() => { pair[0].remove(); pair[1].remove(); }, MDP_LINE_MS);
    }
  }

  function synpopOpen(kind) {
    if (displayPreset() !== 'ahri') return false;
    if (!SYNPOP_META[kind]) return false;
    const st = synpopEnsure();
    if (!st) return false;
    if (SP.closing || SP.pending) {
      SP.pending = kind;                // 닫히는 중에 카드를 눌렀다 — 닫힘 뒤 그 카드로 연다
      return true;
    }
    const live = !st.hidden ? st.querySelector('.synpop') : null;
    if (live && !live.classList.contains('is-closing')) {
      // [id 467] 이미 통합 팝업이 열려 있음 — 다른 카드를 눌러도 같은 팝업, 통합 탭으로 전환
      SP.kind = kind;
      SP.tab = 'all';
      synpopUpdate();
      return true;
    }
    clearTimeout(SP.timer);
    SP.kind = kind;
    SP.tab = 'all';
    SP.member = null;                   // 기본 = 대기실 첫 번째 멤버
    synpopRender();
    return true;
  }

  function synpopClose(quiet) {
    const st = SP.stage;
    if (!st || st.hidden) { SP.kind = null; SP.pending = null; SP.closing = false; return; }
    if (SP.closing) return;
    const finish = () => {
      SP.closing = false;
      clearTimeout(SP.lineTimer);
      st.hidden = true;
      $$('.mdp-draw, .mdp-dot', st).forEach((e) => e.remove());
      const cached = st.querySelector('.synpop');
      if (cached) { cached.classList.remove('is-closing'); clipReset(cached); }
      SP.kind = null;
      const pend = SP.pending;          // 닫힌 뒤 다시 열 카드
      SP.pending = null;
      if (pend && SYNPOP_META[pend] && displayPreset() === 'ahri') {
        SP.kind = pend;
        SP.tab = 'all';
        SP.member = null;
        requestAnimationFrame(() => { if (SP.kind === pend) synpopRender(); });
      }
    };
    const el = st.querySelector('.synpop');
    if (el && animOn() && !el.classList.contains('is-closing')) {
      SP.closing = true;
      el.classList.add('is-closing');   // [v84.38.17b id 471] 본체를 숨기지 않고 접는다
      clipRun(el, 'close');
      clearTimeout(SP.lineTimer);
      $$('.mdp-draw, .mdp-dot', st).forEach((e) => e.remove());
      const pair = mdpLinePair();
      pair[0].classList.add('is-folding');
      pair[1].classList.add('is-folding');
      st.appendChild(pair[0]);
      st.appendChild(pair[1]);
      SP.lineTimer = setTimeout(() => { pair[0].remove(); pair[1].remove(); }, 700);
      SP.timer = setTimeout(finish, MDP_CLOSE_MS);
      return;
    }
    finish();
  }

  // 🏷 [v84.38.14b id 455-2] A/B/C 버튼 1초 hover 설명 툴팁
  const ABCTIP = { el: null, timer: 0, btn: null };
  function abcTipEl() {
    if (ABCTIP.el && document.body.contains(ABCTIP.el)) return ABCTIP.el;
    const el = document.createElement('div');
    el.className = 'abc-tip';
    el.id = 'abcTip';
    el.hidden = true;
    document.body.appendChild(el);
    ABCTIP.el = el;
    return el;
  }
  function abcTipHide() {
    clearTimeout(ABCTIP.timer);
    ABCTIP.timer = 0;
    ABCTIP.btn = null;
    // [v84.40.8b FixCode-0014] 사라질 때도 페이드 아웃 후 숨긴다
    if (ABCTIP.el && !ABCTIP.el.hidden) {
      const el = ABCTIP.el;
      el.classList.remove('is-on');
      clearTimeout(ABCTIP.hideTimer);
      ABCTIP.hideTimer = setTimeout(() => { if (!el.classList.contains('is-on')) el.hidden = true; }, 190);
    }
  }
  function abcTipShow(btn) {
    const k = btn && btn.dataset ? btn.dataset.abc : '';
    const msg = ABC_SCOPES[k];
    if (!msg) return;
    const el = abcTipEl();
    el.textContent = msg;
    clearTimeout(ABCTIP.hideTimer);
    el.hidden = false;
    el.classList.remove('is-on');
    void el.offsetWidth;   // [FixCode-0014] 페이드 인 재시작
    el.classList.add('is-on');
    const r = btn.getBoundingClientRect();
    const w = el.offsetWidth, h = el.offsetHeight;
    let left = r.left + r.width / 2 - w / 2;
    left = Math.max(8, Math.min((window.innerWidth || 1200) - w - 8, left));
    let top = r.bottom + 10;
    if (top + h > (window.innerHeight || 800) - 8) top = Math.max(8, r.top - h - 10);
    el.style.left = Math.round(left) + 'px';
    el.style.top = Math.round(top) + 'px';
  }
  function abcHoverArm(btn) {
    if (!btn || !ABC_SCOPES[btn.dataset.abc]) return;
    abcTipHide();
    ABCTIP.btn = btn;
    ABCTIP.timer = setTimeout(() => {
      if (ABCTIP.btn === btn && document.body.contains(btn)) abcTipShow(btn);
    }, 1000);
  }

  // ═══════════════════════════════════════════════════════════
  //  오른쪽 패널 — 탭 · 대기실 인원 · 6지표 육각형
  // ═══════════════════════════════════════════════════════════
  // [v84.41.21b FixCode-0052] 전체 탭 = 기존 내전 티어(내부티어) 높은 순.
  //  internalRank 가 빠진 행(동적 더미 등)은 internalTier 문자열에서 순서를 복원하고,
  //  그래도 없으면 맨 뒤(99). 아리 프리셋 표시값(ahriTier)은 정렬에 쓰지 않는다.
  const INTERNAL_TIER_RANK = { '0': 0, '1上': 1, '1中': 2, '1下': 3, '2上': 4, '2中': 5,
                               '2下': 6, '3上': 7, '3中': 8, '3下': 9 };
  function internalRankOf(r) {
    const n = Number(r && r.internalRank);
    if (r && r.internalRank != null && r.internalRank !== '' && Number.isFinite(n)) return n;
    const k = String((r && r.internalTier) || '').trim();
    return INTERNAL_TIER_RANK[k] == null ? 99 : INTERNAL_TIER_RANK[k];
  }
  // [v84.43.01b FixCode-0102] 대기실 플레이어 카드(블루/레드 슬롯) 10명 미만이면
  //  구독 여부와 무관하게, 인원 리스트에서 카드에 없는 인원(기존 관전자 포함)을
  //  맨 위에 배치한다(FixCode-0098 규칙을 미구독 시에도 적용). 카드가 10명 다
  //  차면 기존 36b 규칙(관전자 맨 밑) 유지.
  // [v84.43.06b FixCode-0107] 단일 매칭 키 — 백엔드 matchKey(PUUID 우선,
  //  없으면 공백·태그 정규화 Riot ID)를 그대로 쓰고, 없을 때만 같은 규칙으로 폴백.
  function lobbyKeyOf(x) {
    if (!x) return '';
    if (x.matchKey) return String(x.matchKey);
    if (x.puuid) return 'puuid:' + String(x.puuid).trim().toLowerCase();
    const nm = String(x.name || '').replace(/\s+/g, '').toLowerCase();
    return nm ? 'name:' + nm : '';
  }
  function lobbyCardInfo() {
    const teams = (S.snap && S.snap.teams) || {};
    const keys = new Set();
    const byKey = {};
    let count = 0;
    ['blue', 'red'].forEach((side) => {
      const slots = (teams[side] && teams[side].slots) || [];
      slots.forEach((s, i) => {
        if (s && !s.empty && s.name) {
          keys.add(lobbyKeyOf(s));
          byKey[lobbyKeyOf(s)] = { side: side, idx: i };
          count += 1;
        }
      });
    });
    return { keys: keys, byKey: byKey, count: count, top: count < 10 };
  }
  // [v84.43.13b FixCode-0114] 리스트 행 소속은 카드 상태(effectiveSlots)에서 파생 —
  //   카드에 있으면 그 팀 색, 없으면 회색. 수동 방출 멤버(unassigned)는 관전자와
  //   구분해 맨 위 그룹, 관전자는 카드 10명 다 차면 맨 밑(36b) 유지.
  function lobbyEffectiveRow(r, info) {
    const hit = info.byKey[lobbyKeyOf(r)];
    if (hit) {
      return Object.assign({}, r, { side: hit.side, idx: hit.idx,
                                    spectator: false, unassigned: false });
    }
    return Object.assign({}, r, { side: 'spec', unassigned: !r.spectator });
  }
  function lobbyGroupOf(r, info) {
    if (r && r.unassigned) return 0;          // 방출 멤버 맨 위(아리 확정)
    if (info.top) return (r && r.spectator) ? 0 : 1;   // 카드 없는 인원 맨 위
    return (r && r.spectator) ? 2 : 1;        // [36b FixCode-0095] 관전자 맨 밑
  }
  // [v84.42.40b FixCode-0099] 대기실 인원 리스트 정렬은 내부티어 순서가 기본이다.
  //  예외는 36b(관전자 맨 밑)·39b/43.01b(카드 10명 미만이면 카드 없는 인원 맨 위)
  //  그룹 규칙뿐이고, 그룹 안에서는 내부티어 높은 순으로만 정렬한다.
  //  동순위는 백엔드 lobby_json과 같은 블루→레드, 슬롯 순서로 고정한다.
  //  표시 모드(아리/내부)와 무관하게 내부티어 기준이다(FixCode-0084 유지).
  // [v84.45.11b FixCode-0129] 정렬 토글 — 기본 티어순, 팀순.
  // [v84.45.19b FixCode-0137] 티어순은 그룹 분리 없이 전체 내부티어 높은 순,
  //  팀순은 팀 없는 인원(spec) → blue 0~4 → red 0~4.
  const LOBBY_SORT_KEY = 'squad_lobby_sort_v1';
  function lobbySortMode() {
    if (S.lobbySort !== 'team' && S.lobbySort !== 'tier') {
      S.lobbySort = memoRead(LOBBY_SORT_KEY) === 'team' ? 'team' : 'tier';
    }
    return S.lobbySort;
  }
  function lobbySideRank(r) {
    // [v84.45.19b FixCode-0137] 팀순: 팀 없는 인원 0 · 블루 1 · 레드 2
    return r && r.side === 'blue' ? 1 : (r && r.side === 'red' ? 2 : 0);
  }
  function lobbySort(a, b, info) {
    if (lobbySortMode() === 'team') {
      return (lobbySideRank(a) - lobbySideRank(b))
        || ((Number(a.idx) || 0) - (Number(b.idx) || 0))
        || (internalRankOf(a) - internalRankOf(b));
    }
    return (internalRankOf(a) - internalRankOf(b))
      || ((a.side === 'blue' ? 0 : 1) - (b.side === 'blue' ? 0 : 1))
      || ((Number(a.idx) || 0) - (Number(b.idx) || 0));
  }
  function markLobbySort() {
    const mode = lobbySortMode();
    $$('#lobbySort .lsort-btn').forEach((b) => {
      const on = b.dataset.lobbySort === mode;
      b.classList.toggle('is-on', on);
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
  }
  function lobbyRows() {
    const info = lobbyCardInfo();
    const rows = ((S.snap && Array.isArray(S.snap.lobby)) ? S.snap.lobby : [])
      .map((r) => lobbyEffectiveRow(r, info));
    rows.sort((a, b) => lobbySort(a, b, info));
    return rows;
  }

  // ── [15차 id 229] 대기실 인원 리스트 하위 탭 — 탑 · 정글 · 미드 · 원딜 · 서폿 + 주라인 ──
  //  · 라인 탭 5개는 하나만 고를 수 있고, 같은 탭을 다시 누르면 해제(전체 표시)된다.
  //  · '주라인' 탭만 따로 겹쳐 켤 수 있다(라인 탭 + 주라인 동시 선택 가능).
  //  · 라인 탭을 고르면 그 라인이 주라인·부라인인 사람을 모아 내부티어 높은 순으로
  //    정렬한다([v84.42.40b FixCode-0099] 주라인→부라인 이어붙이기 없음).
  //  · '주라인' 탭을 함께 켜면 부라인 사람은 숨기고, 둘 다 아닌 사람은 표시하지 않는다.
  const LANE_TABS = [
    { k: 'TOP', l: '탑' }, { k: 'JUNGLE', l: '정글' }, { k: 'MIDDLE', l: '미드' },
    { k: 'BOTTOM', l: '원딜' }, { k: 'UTILITY', l: '서폿' },
  ];
  const LANE_LABEL = { TOP: '탑', JUNGLE: '정글', MIDDLE: '미드', BOTTOM: '원딜', UTILITY: '서폿' };
  // 롤(솔로랭크) 티어 순서 — 아이언 0 … 챌린저 9, 언랭은 그 아래(-1)
  const LOL_TIER_RANK = { UNRANKED: -1, IRON: 0, BRONZE: 1, SILVER: 2, GOLD: 3, PLATINUM: 4,
                          EMERALD: 5, DIAMOND: 6, MASTER: 7, GRANDMASTER: 8, CHALLENGER: 9 };

  function laneSel() {
    const k = String(S.lane || '').toUpperCase();
    return { lane: LANE_TABS.some((t) => t.k === k) ? k : null, main: !!S.laneMain };
  }
  // [v84.41.21b FixCode-0052] 라인 키 별칭(MID/ADC/SUPPORT)도 탭 키로 정규화해
  //  주·부라인 판정이 표기 차이로 탈락하지 않게 한다.
  const LANE_ALIAS = { MID: 'MIDDLE', ADC: 'BOTTOM', SUPPORT: 'UTILITY' };
  function laneKeyOf(v) {
    const k = String(v || 'NONE').toUpperCase();
    return LANE_ALIAS[k] || k;
  }
  function laneOf(r, key) {
    return laneKeyOf(r && r[key]);
  }

  function lobbyShown() {
    const all = lobbyRows();                        // 내부티어 순(기본)
    const f = laneSel();
    if (!f.lane && !f.main) return { rows: all, total: all.length, mode: 'all', mains: 0, subs: 0 };
    if (!f.lane) {                                  // '주라인'만 켠 경우 — 주라인이 정해진 사람
      const rows = all.filter((r) => LANE_TABS.some((t) => t.k === laneOf(r, 'mainPos')));
      return { rows: rows, total: all.length, mode: 'main', mains: rows.length, subs: 0 };
    }
    const mains = all.filter((r) => laneOf(r, 'mainPos') === f.lane);
    const subs = f.main ? [] : all.filter((r) => {
      const sl = subListOf(r);   // [v84.38.03b id 143-3] 부라인 목록 전체로 라인 탭 판정(전라인 포함)
      return (sl.indexOf(f.lane) >= 0 || sl.indexOf('ALL') >= 0)
        && laneOf(r, 'mainPos') !== f.lane;
    });
    // [v84.42.40b FixCode-0099] 주·부라인을 합쳐 내부티어순으로 정렬(36b/39b 그룹 유지)
    const info = lobbyCardInfo();
    const rows = mains.concat(subs).sort((a, b) => lobbySort(a, b, info));
    return { rows: rows, total: all.length, mode: 'lane', mains: mains.length, subs: subs.length };
  }
  function markLaneTabs() {
    const f = laneSel();
    $$('#lobbyLanes .lane-tab').forEach((b) => {
      const on = b.dataset.lane === 'MAIN' ? f.main : (f.lane === b.dataset.lane);
      b.classList.toggle('on', on);
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
  }

  // 🎨 id 156 7번: 팀 구분 없이 통합 리스트 · 내부티어 순 · 내부티어+주/부포지션 표기
  function buildLobby() {
    const box = $('#lobbyList');
    if (!box) return;
    const shown = lobbyShown();
    const rows = shown.rows;
    const f = laneSel();
    const cnt = $('#lobbyCount');
    if (cnt) {
      cnt.textContent = shown.mode === 'all'
        ? shown.total + '명 접속'
        : rows.length + '명 / ' + shown.total + '명';
    }
    markLaneTabs();
    markLobbySort();   // [v84.45.11b FixCode-0129]
    const filtered = shown.mode !== 'all';
    // 필터로 인원이 줄어도 줄 높이는 그대로 — 필터 전 10명 줄 높이를 재서 고정한다(늘어나거나 눌리지 않게)
    if (!filtered && rows.length) {
      const probe = box.querySelector('.lobby-row');
      if (probe) box.style.setProperty('--lrow-h', probe.getBoundingClientRect().height.toFixed(1) + 'px');
    } else if (filtered) {
      // [v84.38.06b id 414-8] 창 축소 때 잰 줄 높이가 복원 후에도 남아 리스트가 눌리던 문제 —
      // 필터 상태에서도 현재 목록 높이 기준 10명분으로 다시 잰다.
      const h = (box.clientHeight - 45) / 10;
      if (h > 20) box.style.setProperty('--lrow-h', h.toFixed(1) + 'px');
    }
    box.classList.toggle('is-filtered', filtered);
    const sig = JSON.stringify([rows, filtered, f, ahriPresetOn(), lobbyTierInner(), lobbySortMode()]);
    if (box._sig === sig) return;
    box._sig = sig;
    if (!rows.length) {
      box.innerHTML = '<div class="lobby-empty">' + (filtered ? '이 라인에 해당하는 인원이 없어요' : '대기실에 인원이 없어요') + '</div>';
      return;
    }
    box.innerHTML = rows.map((r) => {
      const [nick, tag] = String(r.name || '대기 중...').split('#');
      const _ahriIt = ahriTierOf(r);   // [FixCode-0026] 조건이면 아리티어 값·디자인으로 교체
      const _missing = ahriMissingOf(r);   // [FixCode-0031①] 비프리셋은 '프리셋 없음'
      const _ahriVal = _ahriIt || (_missing ? '프리셋 없음' : '');
      const _innerMode = lobbyTierInner() && !!_ahriVal;
      const it = _innerMode ? (r.internalTier || '') : (_ahriVal || (r.internalTier || ''));
      // [v84.42.26b FixCode-0085] 내부티어 표시 시 카드 .itier 와 같은 티어별 클래스
      const _itV = String(r.internalTier || '');
      const _itCls = (_ahriVal && !_innerMode) ? '' : ((/^0/.test(_itV) ? ' is-high' : '') + (/^1/.test(_itV) ? ' it1' : '') + (/^2/.test(_itV) ? ' it2' : '') + (/^3/.test(_itV) ? ' it3' : ''));
      const mainKey = r.mainPos && POS_SVG[r.mainPos] !== undefined ? r.mainPos : 'NONE';
      const subStack = subStackOf(r);   // 아래→위: 서폿·원딜·미드·정글·탑
      const subKey = subStack.length ? subStack[0] : 'NONE';
      // 🏗️ [20차 id 263] 닉네임 아래 서브라인(주/부포지션 · 솔랭)은 없앴다 — 오른쪽 칸에 솔로랭크 티어를 적는다.
      const tierKey = String(r.tier || 'UNRANKED').toUpperCase();
      const tierLbl = r.tierLabel || (tierKey === 'UNRANKED' ? '언랭' : '');
      const lpTxt = tierKey !== 'UNRANKED' && r.lp != null ? (r.lp + ' LP') : '';
      return `<div class="lobby-row" data-side="${esc(r.side)}" data-idx="${r.idx}" data-name="${esc(r.name)}" data-match-key="${esc(r.matchKey || '')}"${r.unassigned ? ' data-unassigned="1"' : ''}
                   data-tier="${esc(tierKey)}" data-tier-label="${esc(tierLbl)}"
                   data-main="${esc(mainKey)}" data-sub="${esc(subStack.join(','))}" role="button" tabindex="0">
        <span class="rr-team" aria-hidden="true"></span>
        <span class="rr-inner${_itCls}${it ? '' : ' is-none'}${(_ahriVal && !_innerMode) ? ' ahri' + ahriTierCls(_ahriIt) : ''}${(_missing && !_innerMode) ? ' is-nopreset' : ''}"${_ahriVal ? ` aria-label="${_innerMode ? '내부티어' : ('아리티어' + (_missing ? ' 프리셋 없음' : ''))}" data-ahri-tier="${esc(_ahriVal)}" data-orig-tier="${esc(r.internalTier || '')}" data-tier-mode="${_innerMode ? 'inner' : 'ahri'}"` : ''}>${esc(it || '—')}</span>
        <span class="rr-role">${POS_SVG[mainKey] || POS_SVG.NONE}<span class="rr-subs" data-count="${subStack.length}">${subStack.map((k) => `<i class="rr-sub" data-sub="${esc(k)}" aria-label="부라인 ${esc(POS_LABEL[k])}">${POS_SVG[k]}</i>`).join('')}</span></span>
        <span class="rr-id">
          <span class="rr-name">${esc(nick)}${tag ? `<span class="rr-tag"> #${esc(tag)}</span>` : ''}</span>
        </span>
        <span class="rr-tier${tierKey === 'UNRANKED' ? ' is-unranked' : ''}"
              aria-label="솔로랭크 ${esc(tierLbl)}${lpTxt ? ' · ' + esc(lpTxt) : ''}">
          <img class="rr-emblem" src="../${esc(tierKey)}.png" alt="" onerror="this.style.visibility='hidden'">
          <span class="rr-tx"><b>${esc(tierLbl)}</b>${lpTxt ? `<i>${esc(lpTxt)}</i>` : ''}</span>
        </span>
      </div>`;
    }).join('');
    // 🦊 [v84.40.12b FixCode-0029 → v84.42.28b FixCode-0087] 대기실 아리티어 배지는 카드와 동일 디자인 —
    //   hover 하면 즉시 원래 내부티어로 바뀌고, 벗어나면 아리티어로 복원된다.
    // [v84.43.02b FixCode-0103] 배지 근처(좌우 30px)가 아니라 멤버 카드(.lobby-row)
    //   전체에 마우스를 올리면 반대 모드 티어가 보이도록 호버 범위를 넓힌다.
    //   행마다 개별 바인딩이라 다른 행까지 단체로 바뀌지 않는다. 행 클릭 팝업은 그대로.
    bindTierHover(box, '.lobby-row');
  }

  // 팀 평균 6지표 (값이 있는 사람만 셈, 없는 지표는 null)
  function teamMetrics(side) {
    const acc = {}; const cnt = {};
    lobbyRows().filter((r) => r.side === side).forEach((r) => {
      const m = S.snap && S.snap.members && S.snap.members[r.name] && S.snap.members[r.name].metrics;
      if (!m) return;
      METRICS.forEach((x) => {
        if (hasNum(m[x.k])) {
          acc[x.k] = (acc[x.k] || 0) + Number(m[x.k]);
          cnt[x.k] = (cnt[x.k] || 0) + 1;
        }
      });
    });
    const out = {};
    METRICS.forEach((x) => { out[x.k] = cnt[x.k] ? acc[x.k] / cnt[x.k] : null; });
    return out;
  }

  // id 177: 대기실 10명 전체 평균 6지표(값이 있는 사람만) — 기준 정육각형
  function allMetrics() {
    const acc = {}; const cnt = {};
    lobbyRows().forEach((r) => {
      const m = S.snap && S.snap.members && S.snap.members[r.name] && S.snap.members[r.name].metrics;
      if (!m) return;
      METRICS.forEach((x) => {
        if (hasNum(m[x.k])) {
          acc[x.k] = (acc[x.k] || 0) + Number(m[x.k]);
          cnt[x.k] = (cnt[x.k] || 0) + 1;
        }
      });
    });
    const out = {};
    METRICS.forEach((x) => { out[x.k] = cnt[x.k] ? acc[x.k] / cnt[x.k] : null; });
    return out;
  }

  function metricsTip(label, m) {
    return label + ' — ' + RADAR6.map((ax) => ax.label + ' ' + (hasNum(m && m[ax.k]) ? fmtMetric(ax.k, m[ax.k]) : '-')).join(' · ');
  }

  const HEX = { cx: 160, cy: 94, r: 68 };
  function hexPoint(i, n, r) {
    const a = (-90 + i * 360 / n) * Math.PI / 180;
    return [HEX.cx + Math.cos(a) * r, HEX.cy + Math.sin(a) * r];
  }
  function hexShape(vals) {
    const n = RADAR6.length;
    return vals.map((v, i) => {
      const k = Math.max(0, Math.min(1, v));   // [11차 id 195-3] 10등(최솟값)은 중심(0%)
      return hexPoint(i, n, HEX.r * k).map((x) => x.toFixed(1)).join(',');
    }).join(' ');
  }


  // [v84.41.19b FixCode-0050] 라인별 전투력 지표 — 아리 프리셋+고스트 구독 시 하단 2탭
  const RADAR_LINE = [
    { k: 'TOP', label: '탑' }, { k: 'JUNGLE', label: '정글' }, { k: 'MIDDLE', label: '미드' },
    { k: 'BOTTOM', label: '원딜' }, { k: 'UTILITY', label: '서폿' },
  ];
  function radarTab() {
    return (ahriPresetOn() && S.radarTab === 'line') ? 'line' : 'hex';
  }
  function syncRadarTabs() {
    const tabs = $('#radar6Tabs');
    const on = ahriPresetOn();
    if (tabs) {
      tabs.hidden = !on;
      tabs.querySelectorAll('[data-radar-tab]').forEach((b) => {
        const sel = b.dataset.radarTab === radarTab();
        b.classList.toggle('is-on', sel);
        b.setAttribute('aria-selected', sel ? 'true' : 'false');
      });
    }
    const title = $('#radar6Title');
    if (title) title.textContent = radarTab() === 'line' ? '라인별 전투력 지표' : '전투력 지표';
  }
  function linePowerOf(obj, k) {
    const lt = obj && obj.ahriLineTiers && obj.ahriLineTiers[k];
    const v = lt ? Number(lt.power) : NaN;
    return Number.isFinite(v) ? Math.max(0, v) : null;  // 음수는 0 표기, 10 이상은 그대로 돌출
  }
  // [v84.43.14b FixCode-0115] 카드 이름(slot.name)과 members 키·인원 리스트 이름이
  //   공백·태그·대소문자 차이로 어긋나도 그래프에 표기되도록 정규화 매칭으로
  //   실제 members 키를 찾는다. 못 찾으면 원래 이름을 그대로 둔다.
  function radarNameOf(name) {
    if (!name || !S.snap) return name || null;
    const members = S.snap.members || {};
    if (members[name]) return name;
    const norm = (s) => String(s || '').replace(/\s+/g, '').toLowerCase();
    const want = norm(name);
    const wantTagless = norm(String(name).split('#')[0]);
    const keys = Object.keys(members);
    let hit = keys.find((k) => norm(k) === want);
    if (!hit) {
      const tagless = keys.filter((k) => norm(String(k).split('#')[0]) === wantTagless);
      if (tagless.length === 1) hit = tagless[0];
    }
    if (hit) return hit;
    const row = (S.snap.lobby || []).find((r) => r && norm(r.name) === want);
    return row ? row.name : name;
  }
  function drawLineRadar(svg) {
    const n = RADAR_LINE.length;
    let g = '';
    [0.25, 0.5, 0.75, 1].forEach((k) => {
      const pts = [];
      for (let i = 0; i < n; i++) pts.push(hexPoint(i, n, HEX.r * k).map((v) => v.toFixed(1)).join(','));
      g += `<polygon class="gm-ring-stub" points="${pts.join(' ')}" fill="none" stroke="color-mix(in srgb, var(--line-strong) 70%, transparent)" stroke-width=".7"></polygon>`;
    });
    for (let i = 0; i < n; i++) {
      const [x, y] = hexPoint(i, n, HEX.r);
      g += `<line x1="${HEX.cx}" y1="${HEX.cy}" x2="${x.toFixed(1)}" y2="${y.toFixed(1)}" stroke="color-mix(in srgb, var(--line-strong) 55%, transparent)" stroke-width=".6"></line>`;
    }
    RADAR_LINE.forEach((ax, i) => {
      const [x, y] = hexPoint(i, n, HEX.r + 17);
      const anchor = Math.abs(x - HEX.cx) < 8 ? 'middle' : (x > HEX.cx ? 'start' : 'end');
      g += `<text x="${x.toFixed(1)}" y="${y.toFixed(1)}" fill="var(--sub)" font-size="8.4" font-weight="700" text-anchor="${anchor}" dominant-baseline="middle" font-family="'Squad Tech','Squad Kr',sans-serif">${ax.label}</text>`;
    });
    // 대기실 10명(프리셋 보유자) 각 라인 전투력 평균 — 노란색
    const rows = lobbyRows();
    const rawAvg = {};
    RADAR_LINE.forEach((ax) => {
      const vals = rows.map((r) => linePowerOf(r, ax.k)).filter((v) => v != null);
      rawAvg[ax.k] = vals.length ? vals.reduce((a, b) => a + b, 0) / vals.length : null;
    });
    const shape = (vals) => vals.map((v, i) => hexPoint(i, n, HEX.r * Math.max(0, v || 0)).map((x) => x.toFixed(1)).join(',')).join(' ');
    const navg = RADAR_LINE.map((ax) => (rawAvg[ax.k] == null ? 0 : rawAvg[ax.k] / 10));
    const tip = (label, obj) => label + ' — ' + RADAR_LINE.map((ax) => ax.label + ' ' + (obj[ax.k] == null ? '-' : Number(obj[ax.k]).toFixed(1))).join(' · ');
    g += `<polygon class="radar-shape radar-blue radar-avg rx-fill" data-series="avg" points="${shape(navg)}" aria-label="${esc(tip('10인 평균', rawAvg))}"></polygon>`;
    const cand = radarNameOf(S.radarHover || S.radarPick);
    const selM = cand && S.snap && S.snap.members ? S.snap.members[cand] : null;
    const sel = selM ? cand : null;
    let rawSel = null; let nsel = null;
    if (sel) {
      rawSel = {};
      RADAR_LINE.forEach((ax) => { rawSel[ax.k] = linePowerOf(selM, ax.k); });
      nsel = RADAR_LINE.map((ax) => (rawSel[ax.k] == null ? 0 : rawSel[ax.k] / 10));
      g += `<polygon class="radar-shape radar-red radar-picked rx-fill" data-series="member" data-name="${esc(sel)}" points="${shape(nsel)}" aria-label="${esc(tip(sel, rawSel))}"></polygon>`;
    }
    svg.innerHTML = g;
    svg.dataset.sel = sel || '';
    svg.dataset.avg = RADAR_LINE.map((ax) => (rawAvg[ax.k] == null ? '' : rawAvg[ax.k].toFixed(2))).join(',');
    svg.dataset.avgpos = navg.map((v) => Number(v).toFixed(4)).join(',');
    svg.dataset.selpos = (nsel || []).map((v) => Number(v).toFixed(4)).join(',');
    return { avg: navg, sel: nsel, rawAvg, rawSel, selName: sel, line: true };
  }

  // id 177: 평상시에는 10인 평균 정육각형(기준)만, 멤버 hover/클릭 시 그 멤버 폴리곤을 함께
  function drawHex() {
    const svg = $('#radar6');
    if (!svg) return null;
    syncRadarTabs();
    if (radarTab() === 'line') return drawLineRadar(svg);
    const n = RADAR6.length;
    let g = '';
    [0.25, 0.5, 0.75, 1].forEach((k) => {
      const pts = [];
      for (let i = 0; i < n; i++) pts.push(hexPoint(i, n, HEX.r * k).map((v) => v.toFixed(1)).join(','));
      g += `<polygon class="gm-ring-stub" points="${pts.join(' ')}" fill="none" stroke="color-mix(in srgb, var(--line-strong) 70%, transparent)" stroke-width=".7"></polygon>`;
    });
    for (let i = 0; i < n; i++) {
      const [x, y] = hexPoint(i, n, HEX.r);
      g += `<line x1="${HEX.cx}" y1="${HEX.cy}" x2="${x.toFixed(1)}" y2="${y.toFixed(1)}" stroke="color-mix(in srgb, var(--line-strong) 55%, transparent)" stroke-width=".6"></line>`;
    }
    // 축 라벨 — 아직 아무도 값이 없는 지표(15분 지표 등)는 흐리게 표시한다
    const pend = RADAR6.map((ax) => !(allMetricMax()[ax.k] > 0));
    RADAR6.forEach((ax, i) => {
      const [x, y] = hexPoint(i, n, HEX.r + 17);
      const anchor = Math.abs(x - HEX.cx) < 8 ? 'middle' : (x > HEX.cx ? 'start' : 'end');
      g += `<text x="${x.toFixed(1)}" y="${y.toFixed(1)}" fill="var(--sub)" font-size="8.4" font-weight="700" text-anchor="${anchor}" dominant-baseline="middle" font-family="'Squad Tech','Squad Kr',sans-serif"${pend[i] ? ' opacity=".42"' : ''}${pend[i] ? ` aria-label="${esc(ax.label)} — 아직 수집되지 않는 지표"` : ''}>${ax.label}</text>`;
    });

    const avg = allMetrics();
    const cand = radarNameOf(S.radarHover || S.radarPick);
    const sel = cand && S.snap && S.snap.members && S.snap.members[cand] ? cand : null;
    const selM = sel ? (S.snap.members[sel].metrics || {}) : null;
    // [11차 id 195-3] 축 스케일 — 10등(최솟값) = 중심 0%, 10명 평균 = 링 50%, 1등 = 링 100%
    //  · 아무도 값이 없는 지표(15분 지표 등)는 기준 육각형이 무너지지 않도록 50% 에 둔다(미수집 표시)
    const axisMax = allMetricMax();
    const axisMin = allMetricMin();
    const pending = RADAR6.map((ax) => !(metricRange(ax.k).has));
    const navg = RADAR6.map((ax, i) => (pending[i] ? 0.5 : axisPos(avg[ax.k], axisMin[ax.k], avg[ax.k], axisMax[ax.k])));
    g += `<polygon class="radar-shape radar-blue radar-avg rx-fill" data-series="avg" points="${hexShape(navg)}" aria-label="${esc(metricsTip('10인 평균', avg))}"></polygon>`;
    let nsel = null;
    if (sel) {
      nsel = RADAR6.map((ax, i) => (pending[i] ? 0.5 : axisPos(selM[ax.k], axisMin[ax.k], avg[ax.k], axisMax[ax.k])));
      g += `<polygon class="radar-shape radar-red radar-picked rx-fill" data-series="member" data-name="${esc(sel)}" points="${hexShape(nsel)}" aria-label="${esc(metricsTip(sel, selM))}"></polygon>`;
    }
    svg.innerHTML = g;
    svg.dataset.sel = sel || '';
    svg.dataset.avg = RADAR6.map((ax) => (hasNum(avg[ax.k]) ? Number(avg[ax.k]).toFixed(2) : '')).join(',');
    svg.dataset.max = RADAR6.map((ax) => (axisMax[ax.k] ? Number(axisMax[ax.k]).toFixed(2) : '')).join(',');
    svg.dataset.min = RADAR6.map((ax) => (metricRange(ax.k).has ? Number(axisMin[ax.k]).toFixed(2) : '')).join(',');
    // [12차 id 206-4-3] 확대 레이더가 '같은 계산'을 쓰도록 정규화된 6축 좌표를 그대로 넘긴다
    svg.dataset.avgpos = navg.map((v) => Number(v).toFixed(4)).join(',');
    svg.dataset.selpos = (nsel || []).map((v) => Number(v).toFixed(4)).join(',');
    return { avg: navg, sel: nsel, rawAvg: avg, rawSel: selM, axisMax, axisMin, pending, selName: sel };
  }

  function setRadarHover(name) {
    name = radarNameOf(name);
    if (S.radarHover === name) return;
    S.radarHover = name || null;
    drawHex();
    // [10차 id 193 1-4] 확대 레이더가 떠 있는 동안에도 우측 대기실 hover 가 바로 반영된다
    if (S.modalKind === 'hex') openGraphModal('hex');
  }

  // ── [14차 id 213-2·3] 오른쪽 패널 기본 탭 ─────────────────────
  //  · 탭을 직접 고르면 이 PC(localStorage)에 기억한다 — 다음에 켤 때는 그 탭으로.
  //  · 저장된 탭이 없으면(처음 시작) 스해분PRO(고스트밴픽왕) 권한자는 '고스트밴픽왕',
  //    일반 유저는 '대기실 인원 리스트'가 기본이다(예전엔 늘 '시너지 정보'였다).
  const SIDE_VIEW_KEY = 'squad_side_view_v1';
  const SIDE_VIEWS = ['lobby', 'synergy', 'search', 'ghost'];  // [v84.46.03b FixCode-0160] 검색 상위 탭
  function savedView() {
    const v = memoRead(SIDE_VIEW_KEY);
    return SIDE_VIEWS.indexOf(v) >= 0 ? v : null;
  }
  function proUser() {
    const a = S.snap && S.snap.app;
    return !!(a && a.pro);
  }
  function defaultView() {
    // 👻 [v84.41 긴급 핫픽스] 스해분PRO 라도 고스트밴픽왕 데이터가 준비 전(ready=false)이면
    //    빈 탭 대신 대기실로 연다 — 추천이 실려 오면 그때 고스트 탭으로 넘어갈 수 있다.
    const sn = S.snap;
    return proUser() && sn && sn.ghost && sn.ghost.ready ? 'ghost' : 'lobby';
  }

  function setTab(view) {
    // [FixCode-0160] 대기실·시너지·검색·스해분PRO 4개 상위 탭
    const v = SIDE_VIEWS.indexOf(view) >= 0 ? view : 'synergy';
    if (S.view === v && !S.collapsed) {
      // id 182-1: 활성 탭을 한 번 더 클릭하면 내용을 접어 뒷배경만 보이게(토글)
      S.collapsed = true; applyTabView(); return;
    }
    S.view = v;
    memoWrite(SIDE_VIEW_KEY, v);                  // [14차 id 213-2] 고른 탭을 기억
    S.collapsed = false;
    applyTabView();
  }

  function applyTabView() {
    $$('#sideTabs .side-tab').forEach((b) => {
      const on = b.dataset.view === S.view;
      b.classList.toggle('on', on && !S.collapsed);
      b.setAttribute('aria-selected', on && !S.collapsed ? 'true' : 'false');
    });
    // [FixCode-0160] 검색·스해분PRO는 같은 고스트 패널을 공유 — 검색이면 gtab=search 고정,
    // 스해분PRO로 돌아오면 검색 모드를 풀어 밴/픽 추천으로 복귀한다.
    if (S.view === 'search') S.gtab = 'search';
    else if (S.view === 'ghost' && S.gtab === 'search') S.gtab = null;
    const views = { lobby: $('#viewLobby'), synergy: $('#viewSynergy') };
    Object.keys(views).forEach((k) => { if (views[k]) views[k].hidden = S.collapsed || S.view !== k; });
    const gv = $('#viewGhost');
    if (gv) gv.hidden = S.collapsed || (S.view !== 'ghost' && S.view !== 'search');
    const side = $('#side');
    if (side) side.classList.toggle('is-collapsed', !!S.collapsed);
    applyMemo();                                   // [11차 id 201] 접힌 뒷배경 모드 = 메모
    if (S.collapsed) return;
    if (S.view === 'lobby') { buildLobby(); drawHex(); }
    if (S.view === 'ghost' || S.view === 'search') renderGhost(S.snap && S.snap.ghost);
  }

  // ═══════════════════════════════════════════════════════════
  //  🗒 메모 (11차 id 201·202 → 14차 id 213-1)
  //  — 오른쪽 패널에서 아무 탭도 안 눌린 '뒷배경 모드'에서는 **빈 화면이 기본**이다.
  //    메모는 '🗒 메모 열기' 버튼(또는 빈 화면 클릭)으로 직접 열 때만 뜨고,
  //    글은 이 PC(localStorage)에 자동 저장된다.
  // ═══════════════════════════════════════════════════════════
  const MEMO_KEY = 'squad_memo_v1';
  const MEMO_OPEN_KEY = 'squad_memo_open_v1';     // '1' = 사용자가 직접 열어 둔 상태
  let memoTimer = 0;
  let memoRestored = false;   // [v84.41.17b FixCode-0048] config 복원은 첫 스냅샷에서 한 번만
  let memoDirty = false;
  function memoRead(k) { try { return window.localStorage.getItem(k); } catch (e) { return null; } }
  function memoWrite(k, v) { try { window.localStorage.setItem(k, v); } catch (e) { /* 저장 불가 환경 무시 */ } }
  // [v84.41.17b FixCode-0048] 메모는 config.json(web_memo_text/web_memo_open)에 영속 저장한다.
  //   localStorage 만으로는 WebView 프로필이 바뀌면 사라져 껐다 켜면 메모가 없어졌다.
  function memoSaveConfig(patch) {
    const api = window.pywebview && window.pywebview.api;
    if (api && api.apply_settings) {
      try { const r = api.apply_settings(patch); if (r && r.catch) r.catch(() => {}); } catch (e) { /* 폴백은 localStorage */ }
    }
  }
  function memoFlush() {
    const ta = $('#memoText');
    if (!ta || !memoDirty) return;
    clearTimeout(memoTimer);
    memoWrite(MEMO_KEY, ta.value);
    memoSaveConfig({ web_memo_text: ta.value });
    memoDirty = false;
    const st = $('#memoState');
    if (st) st.textContent = '자동 저장됨';
  }
  function memoSetOpen(open) {
    memoWrite(MEMO_OPEN_KEY, open ? '1' : '0');
    memoSaveConfig({ web_memo_open: !!open });
    applyMemo();
  }
  // 첫 스냅샷 settings 에서 메모 복원 — config 가 비어 있고 옛 localStorage 메모가 있으면 이관한다.
  function memoRestoreFromSettings() {
    if (memoRestored) return;
    const st = (S.snap && S.snap.settings) || null;
    if (!st) return;
    memoRestored = true;
    const ta = $('#memoText');
    const cfgText = typeof st.memoText === 'string' ? st.memoText : '';
    const localText = memoRead(MEMO_KEY) || '';
    if (ta && !memoDirty) {
      if (cfgText) { if (ta.value !== cfgText) ta.value = cfgText; memoWrite(MEMO_KEY, cfgText); }
      else if (localText) { ta.value = localText; memoSaveConfig({ web_memo_text: localText }); }
    }
    if (st.memoOpen && String(st.startTab || 'auto').toLowerCase() !== 'none') memoWrite(MEMO_OPEN_KEY, '1');
    applyMemo();
  }

  function applyMemo() {
    const side = $('#side');
    const box = $('#sideMemo');
    const btn = $('#memoShow');
    if (!side || !box) return;
    const collapsed = side.classList.contains('is-collapsed');
    const opened = memoRead(MEMO_OPEN_KEY) === '1';   // 기본값 = 닫힘(빈 화면)
    box.hidden = !(collapsed && opened);
    if (btn) btn.hidden = !(collapsed && !opened);
  }

  function bindMemo() {
    const ta = $('#memoText');
    if (ta && !ta._bound) {
      ta._bound = true;
      const saved = memoRead(MEMO_KEY);
      if (saved != null && ta.value !== saved) ta.value = saved;
      ta.addEventListener('input', () => {
        memoDirty = true;
        const st = $('#memoState');
        if (st) st.textContent = '저장 중…';
        clearTimeout(memoTimer);
        memoTimer = setTimeout(memoFlush, 250);
      });
      // [v84.41.17b FixCode-0048] 종료 직전 플러시 — debounce 대기 중 꺼도 마지막 입력이 남는다
      window.addEventListener('beforeunload', memoFlush);
      document.addEventListener('visibilitychange', () => { if (document.hidden) memoFlush(); });
    }
    memoRestoreFromSettings();
    const hide = $('#memoHide');
    if (hide && !hide._bound) {
      hide._bound = true;
      hide.addEventListener('click', () => { memoFlush(); memoSetOpen(false); });
    }
    const showBtn = $('#memoShow');
    if (showBtn && !showBtn._bound) {
      showBtn._bound = true;
      showBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        memoSetOpen(true);
      });
    }
    // [12차 id 206-6-1 → 14차 id 213-1] 뒷배경 모드에서 오른쪽 빈 화면을 누르면 메모가 열린다
    //  (기존 방식 유지 — 단 '탭을 전부 끈 기본 상태'는 빈 화면이고, 눌렀을 때만 메모가 뜬다)
    const sideEl = $('#side');
    if (sideEl && !sideEl._memoTapBound) {
      sideEl._memoTapBound = true;
      sideEl.addEventListener('click', (e) => {
        if (!sideEl.classList.contains('is-collapsed')) return;
        if (memoRead(MEMO_OPEN_KEY) === '1') return;
        if (e.target.closest('button, textarea, #sideTabs, #sideMemo, .memo-open')) return;
        memoSetOpen(true);
      });
    }
  }

  // ═══════════════════════════════════════════════════════════
  //  👻 고스트밴픽왕 (스해분PRO · id 163 + id 182-2)
  //  — 밴/픽 탭 · 기준(전체/포지션별/적팀 멤버별) 필터 · 최대 10개 추천 카드
  // ═══════════════════════════════════════════════════════════
  function confClass(c) { return c === '상' ? 'high' : (c === '중' ? 'mid' : 'low'); }

  const GP_POS = [
    { k: 'ALL', l: '전체' }, { k: 'TOP', l: '탑' }, { k: 'JUNGLE', l: '정글' },
    { k: 'MIDDLE', l: '미드' }, { k: 'BOTTOM', l: '원딜' }, { k: 'UTILITY', l: '서폿' },
  ];

  function ghostEnemies(g) {
    if (g && Array.isArray(g.enemies) && g.enemies.length) return g.enemies;
    const t = S.snap && S.snap.teams && S.snap.teams.red;
    return (((t && t.slots) || []).filter((s) => s && !s.empty && s.name))
      .map((s) => ({ name: s.name, pos: s.pos || 'NONE', posLabel: s.posLabel || POS_LABEL[s.pos] || '' }));
  }


  // 🎙 [v84.40.1b 아리님 지시] 고스트밴픽왕 하위 탭 '브리핑' — 인게임 시작부터
  //    어떤 브리핑이 언제 나올지 타이머로 표시한다. 시각 표는 코어 아리 프리셋
  //    젠 브리핑 상수(AHRI_OBJ_*·AHRI_CRAB_FIRST·AHRI_CANNON_TIMES)와 같은 값이다.
  const BRIEF_LEADS = [[90, '1분 30초'], [60, '1분'], [30, '30초'], [10, '10초']];
  const BRIEF_SPAWNS = [
    ['바위게', 175, 'crab'], ['용', 300, 'dragon'], ['유충', 480, 'grub'],
    ['전령', 900, 'herald'], ['바론', 1200, 'baron'],
  ];
  const BRIEF_CANNON = [90, 180, 270, 360, 450, 540, 630, 720, 810, 865];
  // 🎙 [v84.40.4b id 516] 브리핑 하위 탭 · 기본 '전체'
  // 🎙 [v84.40.5b id 522-1] '대포라인' 탭 추가 — 미니맵과 바위게 사이, 파란색
  const BRIEF_TABS = [
    ['all', '전체'], ['minimap', '미니맵'], ['cannon', '대포라인'], ['crab', '바위게'],
    ['grub', '유충'], ['herald', '전령'], ['baron', '바론'], ['dragon', '용'],
  ];
  const BRIEF_START = 45;   // [id 516-3] 아리 프리셋 브리핑은 게임 45초부터
  const BRIEF_END = 3600;   // [v84.40.10b FixCode-0021 · 원 FixCode-0005] 브리핑 일정은 게임 60분까지

  function briefSchedule() {
    const items = [];
    // 🎙 [v84.42.09b FixCode-0065] 꺼진 브리핑 항목은 일정에서 제외(기본 켬)
    const _bst = (S.snap && S.snap.settings) || {};
    const briefOn = (cat) => _bst[{ cannon: 'briefCannon', crab: 'briefCrab', grub: 'briefGrub',
      herald: 'briefHerald', baron: 'briefBaron', dragon: 'briefDragon' }[cat]] !== false;
    // [v84.40.11b FixCode-0028] 사전 일정은 고정 첫 젠만(바위게 2:55·첫 용 5:00·유충 8:00·
    //   전령 15:00·첫 바론 20:00) — 두 번째 용·바론 이후는 처치 이벤트로 확정된
    //   타이머(ghost.briefing.dynTimers)만 카운트다운을 만든다. 하드코딩 반복 젠 제거.
    BRIEF_SPAWNS.forEach(([name, spawn, cat]) => {
      if (!briefOn(cat)) return;
      BRIEF_LEADS.forEach(([lead, lbl]) => {
        if (spawn - lead <= BRIEF_END) items.push({ at: spawn - lead, label: name + ' ' + lbl, kind: 'obj', cat, cats: [cat], spawn, parts: [{ label: name + ' ' + lbl, cat }] });
      });
    });
    const dyn = ((S.snap && S.snap.ghost && S.snap.ghost.briefing
                  && S.snap.ghost.briefing.dynTimers) || []);
    dyn.forEach((d) => {
      if (!d || !d.cat || !d.label) return;
      if (!briefOn(d.cat)) return;
      if (d.spawn == null) {
        // 타입 미상 용 처치 — '용'만 표기하고 리젠 카운트다운은 만들지 않는다
        const at = Number(d.killAt);
        if (isFinite(at) && at >= BRIEF_START && at <= BRIEF_END) {
          items.push({ at, label: d.label + ' 처치', kind: 'obj', cat: d.cat, cats: [d.cat], spawn: at, parts: [{ label: d.label + ' 처치', cat: d.cat }] });
        }
        return;
      }
      const sp = Number(d.spawn);
      if (!isFinite(sp)) return;
      BRIEF_LEADS.forEach(([lead, lbl]) => {
        if (sp - lead <= BRIEF_END) items.push({ at: sp - lead, label: d.label + ' ' + lbl, kind: 'obj', cat: d.cat, cats: [d.cat], spawn: sp, parts: [{ label: d.label + ' ' + lbl, cat: d.cat }] });
      });
    });
    // [v84.41.23b FixCode-0054] 대포라인: 15분 전 10회만 — 15분 이후(>=900초) 제거
    const cannonTimes = briefOn('cannon') ? BRIEF_CANNON.slice() : [];
    cannonTimes.forEach((t) => items.push({ at: t, label: '대포라인', kind: 'cannon', cat: 'cannon', cats: ['cannon'], spawn: t, parts: [{ label: '대포라인', cat: 'cannon' }] }));
    const st = (S.snap && S.snap.settings) || {};
    if (st.minimapBrief) {
      const iv = Math.max(5, Math.min(60, Number(st.minimapInterval) || 30));
      for (let t = BRIEF_START; t <= BRIEF_END; t += iv) {
        items.push({ at: t, label: '미니맵', kind: 'minimap', cat: 'minimap', cats: ['minimap'], spawn: t, parts: [{ label: '미니맵', cat: 'minimap' }] });
      }
    }
    // [id 516-8] 45초 전 제외, 오브젝트·대포 앞뒤 5초 미니맵 제외(코어 규칙과 동일).
    // [v84.40.11b FixCode-0027] 같은 시각 항목은 '·'로 한 줄 병합하지 않고 각각 개별 줄로
    //   분리 표기한다(대포라인·확정 타이머가 겹쳐도 마찬가지). 완전히 같은 항목만 중복 제거.
    const prio = { obj: 0, cannon: 1, minimap: 2 };
    const kept = items.filter((it) => it.at >= BRIEF_START).filter((it) => {
      if (it.kind !== 'minimap') return true;
      return !items.some((o) => o.kind !== 'minimap' && Math.abs(o.at - it.at) <= 5);
    }).sort((a, b) => a.at - b.at || prio[a.kind] - prio[b.kind] || a.spawn - b.spawn);
    const seen = new Set();
    return kept.filter((it) => {
      const k = it.at + '|' + it.label;
      if (seen.has(k)) return false;
      seen.add(k);
      return true;
    });
  }

  function briefAllowed() {
    // 🛡 [2026-12-22 정책 안전 조치] 브리핑 탭·타이머는 커스텀(내전) 게임에서만 —
    //   솔랭·일반 등 비커스텀 게임 진행 중에는 탭과 타이머를 숨긴다(백엔드 is_valid_game 판정 = briefing.validGame).
    //   validGame 이 없으면(구버전 스냅샷·미리보기) 기존처럼 허용하고, 로비/비인게임 상태도 기존 그대로 둔다.
    const g = (S.snap && S.snap.ghost) || {};
    const bf = g.briefing || {};
    return !(bf.isInGame && bf.validGame === false);
  }

  function briefGameSec() {
    // [회의 id 212] 타이머 판정은 백엔드 단일 출처(ghost.briefing.isInGame/source/startedAt)만 읽는다.
    //   상태 문구·phase 정규식 추측은 쓰지 않는다(1인 설정·매칭 게임에서 문구가 달라 멈추던 원인).
    //   source=live 면 실게임 시각, source=demo 면 진입 시각(startedAt) 기준 합성 시계.
    const g = (S.snap && S.snap.ghost) || {};
    const bf = g.briefing || {};
    const now = Date.now();
    if (!bf.isInGame) return { sec: 0, live: false, waiting: true };
    const _at = Number(bf.gameTimeAt) || 0;
    if (bf.source === 'live' && bf.gameTime != null && Number.isFinite(Number(bf.gameTime))
        && _at && (now / 1000 - _at) <= 15) {
      return { sec: Math.max(0, Number(bf.gameTime) + (now / 1000 - _at)), live: true };
    }
    const started = Number(bf.startedAt) || 0;
    if (started) return { sec: Math.max(0, now / 1000 - started), live: true };
    return { sec: 0, live: true };
  }

  function briefClockText(sec) {
    const t = Math.max(0, Math.round(sec));
    return Math.floor(t / 60) + ':' + String(t % 60).padStart(2, '0');
  }

  function briefSel() {
    const cur = Array.isArray(S.gbrief) ? S.gbrief.filter((k) => BRIEF_TABS.some(([t]) => t === k)) : [];
    return cur.length ? cur : ['all'];
  }

  // [v84.40.10b FixCode-0021 · 원 FixCode-0001] 합쳐진 줄은 대포라인 글자만 파란색, 나머지는 오브젝트 색 유지
  function briefLabelHtml(it) {
    const parts = (it && it.parts && it.parts.length) ? it.parts : [{ label: (it && it.label) || '', cat: it && it.cat }];
    return parts.map((pt) => pt.cat === 'cannon'
      ? `<span class="gb-cannon-text">${esc(pt.label)}</span>` : esc(pt.label)).join(' · ');
  }

  function briefItems() {
    const sel = briefSel();
    const all = briefSchedule();
    return sel.indexOf('all') >= 0 ? all
      : all.filter((it) => it.cats.some((c) => sel.indexOf(c) >= 0));
  }

  function briefHeadHtml(clock, next) {
    return clock.waiting
      ? `게임 시작 전 — 브리핑은 게임 ${briefClockText(BRIEF_START)}부터 나와요`
      : (next
        ? `다음 브리핑 <b>${briefLabelHtml(next)}</b> · 게임 ${briefClockText(next.at)} · <b>-${briefClockText(next.at - clock.sec)}</b>`
        : '예정된 브리핑을 모두 지났어요');
  }

  // [v84.40.10b FixCode-0021 · 원 FixCode-0003·0004] 1초 갱신은 DOM을 다시 만들지 않는다 —
  //   머리말·시계·남은 시간·is-next/is-done만 바꾸고, 다음 브리핑이 바뀔 때만 가운데로 이동한다.
  function briefTickUpdate(box) {
    const body = box.querySelector('.gb-body');
    const head = box.querySelector('.gb-head-main');
    const clockEl = box.querySelector('.gb-clock');
    if (!body || !head || !clockEl) return false;
    const clock = briefGameSec();
    const items = briefItems();
    const next = items.find((it) => it.at > clock.sec) || null;
    head.innerHTML = briefHeadHtml(clock, next);
    clockEl.textContent = (clock.live ? '인게임' : '대기 중') + ' ' + briefClockText(clock.sec);
    let nextRow = null;
    body.querySelectorAll('.gb-row').forEach((row) => {
      const at = Number(row.getAttribute('data-brief-at'));
      const left = at - clock.sec;
      const isNext = !!next && at === next.at;
      row.classList.toggle('is-next', isNext);
      row.classList.toggle('is-done', !isNext && left <= 0 && !clock.waiting);
      const leftEl = row.querySelector('.gb-left');
      if (leftEl) leftEl.textContent = clock.waiting ? '대기' : (left <= 0 ? '완료' : ('-' + briefClockText(left)));
      if (isNext) nextRow = row;
    });
    const key = next ? String(next.at) : '';
    if (nextRow && box._briefNext !== key) {
      box._briefNext = key;
      body.scrollTop = Math.max(0, nextRow.offsetTop - (body.clientHeight - nextRow.offsetHeight) / 2);
    } else if (!next) box._briefNext = '';
    return true;
  }

  function briefBodyHtml() {
    const clock = briefGameSec();
    // [v84.40.8b FixCode-0010] 하위 탭 다중 선택 — '전체'만 단독, 나머지는 토글로 합산 표시
    const sel = briefSel();
    const items = briefItems();
    const nextIdx = items.findIndex((it) => it.at > clock.sec);
    const rows = items.map((it, i) => {
      const left = it.at - clock.sec;
      const cls = i === nextIdx ? ' is-next' : (left <= 0 && !clock.waiting ? ' is-done' : '');
      const leftTxt = clock.waiting ? '대기' : (left <= 0 ? '완료' : ('-' + briefClockText(left)));
      // 🎙 [v84.40.6b id 531] 오브젝트와 대포라인 타이밍이 겹쳐 한 줄로 합쳐지면
      //   표시 색상은 오브젝트 색상 — 색상 클래스는 하나만 붙인다(전부 붙이면 CSS 뒤쪽
      //   대포라인 파란색이 오브젝트 색을 덮었다). 탭 필터용 cats 는 그대로 둔다.
      const colorCat = it.cats.find((c) => c !== 'cannon' && c !== 'minimap') || it.cats[0];
      const colorCls = colorCat ? ' gb-' + colorCat : '';
      return `<div class="gb-row${cls}${colorCls}" data-brief-at="${it.at}">`
        + `<span class="gb-at">${briefClockText(it.at)}</span>`
        + `<b class="gb-label">${briefLabelHtml(it)}</b>`
        + `<span class="gb-left">${leftTxt}</span></div>`;
    }).join('');
    const next = nextIdx >= 0 ? items[nextIdx] : null;
    const head = briefHeadHtml(clock, next);
    // [v84.42.08b FixCode-0066] 오브젝트 6종 칩에만 카테고리 클래스 — 전체·미니맵은 기존 금색 유지
    const subTabs = BRIEF_TABS.map(([k, l]) => {
      const chipCls = ['cannon', 'crab', 'grub', 'herald', 'baron', 'dragon'].indexOf(k) >= 0 ? ' gb-chip-' + k : '';
      return `<button class="gp-chip${chipCls}${sel.indexOf(k) >= 0 ? ' is-on' : ''}" type="button" data-gbrief="${k}" aria-pressed="${sel.indexOf(k) >= 0}">${l}</button>`;
    }).join('');
    return `<div class="gp-chips gb-tabs" role="tablist" aria-label="브리핑 종류">${subTabs}</div>`
      + `<p class="gp-objective gb-head"><span class="gb-head-main">${head}</span><span class="gb-clock">${clock.live ? '인게임' : '대기 중'} ${briefClockText(clock.sec)}</span></p>`
      + `<div class="gp-body gb-body">${rows || '<div class="gh-empty"><p>이 종류의 브리핑이 없어요</p></div>'}</div>`;
  }

  function renderGhost(g) {
    const box = $('#ghostPanel');
    if (!box) return;
    // 🎙 [v84.40.2b id 510 아리님 긴급 지시] 상대 5명 미확정(ready=False·1인 설정 게임 포함)에도
    //    브리핑 하위 탭·타이머는 항상 열리고 작동한다 — 패널 전체를 빈 화면으로 막지 않는다.
    const ready = !!(g && g.ready !== false);
    if (!g) g = { ready: false, title: '고스트밴픽왕', note: '밴픽 화면에서 상대 5명이 확정되면 추천이 표시됩니다.' };
    const ahriPreset = briefPreset() === 'ahri' && briefAllowed();   // [v84.40.6b id 544] 브리핑 탭은 설정 브리핑 프리셋(아리) 전용 — 데이터 프리셋 무관 · 비커스텀 인게임은 숨김
    const mode = ((S.gtab === 'brief' && ahriPreset) || S.gtab === 'pick' || S.gtab === 'ban' || (S.gtab === 'search' && !OVERLAY_MODE))  // [v84.45.31b] 오버레이는 focus=False라 검색 타이핑 불가 — 기본 숨김  // [v84.45.24b FixCode-0142] 검색 탭
      ? S.gtab : (ready ? (g.mode || 'ban') : (ahriPreset ? 'brief' : 'ban'));
    const cat = S.gcat === 'pos' || S.gcat === 'member' ? S.gcat : 'all';
    const pos = S.gpos || 'ALL';
    const mem = S.gmem || '';
    const enemies = ghostEnemies(g);
    const _st = (S.snap && S.snap.settings) || {};
    // [v84.40.10b FixCode-0021 · 원 FixCode-0003·0004·0006] 구조 서명에는 초 단위 시각을 넣지 않는다.
    //   브리핑 모드에서는 briefing 휘발 필드도 빼서 1초마다 innerHTML을 다시 만들지 않고,
    //   미니맵 간격·ON/OFF는 넣어 설정 저장 즉시 목록이 다시 그려지게 한다.
    // [FixCode-0028] briefing 휘발 필드(시계)는 빼되 확정 타이머(dynTimers)는 서명에 남겨
    //   처치가 확정되는 순간 일정이 다시 그려지게 한다.
    const gSig = mode === 'brief'
      ? Object.assign({}, g, { briefing: { dynTimers: (g.briefing && g.briefing.dynTimers) || [] } })
      : g;
    const sig = JSON.stringify([gSig, mode, cat, pos, mem, mode === 'search' ? ghostSearchSig() : '', enemies, briefSel().join(','), ahriPreset, !!_st.minimapBrief, Number(_st.minimapInterval) || 30, _st.briefCannon, _st.briefCrab, _st.briefGrub, _st.briefHerald, _st.briefBaron, _st.briefDragon]);
    if (box._sig === sig) {
      if (mode === 'brief') briefTickUpdate(box);
      return;
    }
    box._sig = sig;
    // [11차 id 195-4] 밴·픽·포지션별·적팀 멤버별 — 어느 탭/필터를 눌러도 최소 5개는 보여 준다
    //  · 전체 탭은 9차 계약대로 10개까지 · 필터 탭은 걸러 낸 카드가 5개보다 적으면 남은 추천으로 채운다(보조 표시)
    const ALL_MAX = 10;
    const MIN_CARDS = 5;
    const cardsFor = (m) => {
      const base = m === 'pick' ? (g.picks || []) : (g.bans || []);
      let out;
      // [v84.45.37b FixCode-0155] 기여 상대·포지션 복수 매칭 — 2번째 기여자도 정식 카드
      if (cat === 'pos' && pos !== 'ALL') out = base.filter((c) => String(c.pos || '').toUpperCase() === pos
        || (c.positions || []).map((x) => String(x).toUpperCase()).indexOf(pos) >= 0);
      else if (cat === 'member' && mem) out = base.filter((c) => String(c.target || '') === mem
        || (c.targets || []).indexOf(mem) >= 0);
      else out = base.slice(0, ALL_MAX);
      if (cat !== 'all' && out.length < MIN_CARDS) {
        const extra = base.filter((c) => out.indexOf(c) < 0).slice(0, MIN_CARDS - out.length)
          .map((c) => Object.assign({}, c, { _pad: true }));
        out = out.concat(extra);
      }
      return out;
    };
    const cards = cardsFor(mode);
    const banN = cardsFor('ban').length, pickN = cardsFor('pick').length;
    const obj = (g.objective || {})[mode] || '';
    const cardHtml = (c) => {
      const r = Number(c.rank) || 1;
      const posLbl = POS_LABEL[String(c.pos || '').toUpperCase()] || '';
      const catTags = (posLbl ? `<span class="tg cat">${esc(posLbl)}</span>` : '')
        + (c.target ? `<span class="tg vs">vs ${esc(c.target)}</span>` : '')
        + (c._pad ? '<span class="tg weak">보조</span>' : '');
      const tags = (c.tags || []).map((t) => `<span class="tg ${esc(t.k || 'sig')}">${esc(t.t)}</span>`).join('');
      const icon = c.icon
        ? `<img src="${esc(c.icon)}" alt="${esc(c.champ || '')}" loading="lazy" onerror="this.remove()">`
        : `<i>${esc((c.champ || '?').slice(0, 1))}</i>`;
      return `<article class="gcard r${r}" data-rank="${r}">
        <div class="gcard-top">
          <span class="grank r${r}">${r}</span>
          <span class="pick-icon">${icon}</span>
          <div class="gname"><b>${esc(c.champ || '')}</b><span>${esc(c.context || '')}</span></div>
          <span class="conf ${confClass(c.confidence)}">확신도 ${esc(c.confidence || '하')}</span>
        </div>
        <div class="gtags">${catTags}${tags}</div>
      </article>`;
    };
    const nb = g.noban;
    const posChips = GP_POS.map((p) => `<button class="gp-chip${pos === p.k ? ' is-on' : ''}" type="button" data-gpos="${p.k}">${p.l}</button>`).join('');
    const memChips = enemies.map((e) => {
      const lbl = (String(e.name || '').split('#')[0] || e.name || '') + (e.posLabel ? ' · ' + e.posLabel : '');
      return `<button class="gp-chip${mem === e.name ? ' is-on' : ''}" type="button" data-gmem="${esc(e.name || '')}">${esc(lbl)}</button>`;
    }).join('');
    const filterLabel = cat === 'pos'
      ? ('포지션별 · ' + ((GP_POS.find((p) => p.k === pos) || {}).l || '전체'))
      : (cat === 'member' ? ('적팀 멤버별 · ' + (mem ? mem.split('#')[0] : '전체')) : '전체');
    // [v84.40.10b FixCode-0021 · 원 FixCode-0003·0004] 1초 재렌더가 스크롤을 맨 위로 되돌리던 문제 —
    //   이전 스크롤 위치를 잡아 두고, 다음 브리핑이 바뀔 때만 가운데로 이동한다.
    const _prevBody = box.querySelector('.gb-body');
    const _prevScroll = _prevBody ? _prevBody.scrollTop : null;
    // [v84.47.01b FixCode-0163] 검색 탭은 검색란만 — 헤더·추천 탭·상중하 범례 미출력
    const headHtml = `
      <header class="gh-head${OVERLAY_MODE ? ' pywebview-drag-region' : '' }">
        <span class="gh-mark" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M5 20V11a7 7 0 0 1 14 0v9l-2.4-2-2.3 2-2.3-2-2.3 2L7.4 18 5 20z"/><circle cx="9.4" cy="10.6" r="1.15"/><circle cx="14.6" cy="10.6" r="1.15"/><path d="M10.6 14.4h2.8"/></svg></span>
        <b class="gh-title">${esc(g.title || '고스트밴픽왕')}</b>
        <span class="gp-pro">스해분PRO</span>
        <span class="gh-meta">${esc(g.meta || '')}</span>
      </header>
      <div class="gp-tabs" role="tablist" aria-label="추천 종류">
        <button class="gp-tab${mode === 'ban' ? ' is-on' : ''}" type="button" data-gtab="ban" role="tab" aria-selected="${mode === 'ban'}">밴 추천<span class="gp-n">${banN}</span></button>
        <button class="gp-tab${mode === 'pick' ? ' is-on' : ''}" type="button" data-gtab="pick" role="tab" aria-selected="${mode === 'pick'}">픽 추천<span class="gp-n">${pickN}</span></button>
        <!-- [FixCode-0160] 검색은 상위 탭으로 이동 — 하위 중복 버튼 제거 -->
        ${ahriPreset ? `<button class="gp-tab${mode === 'brief' ? ' is-on' : ''}" type="button" data-gtab="brief" role="tab" aria-selected="${mode === 'brief'}">브리핑</button>` : ''}
        ${g.remainingBans != null ? `<span class="gp-turn">남은 밴 <b>${esc(g.remainingBans)}</b></span>` : ''}
      </div>`;
    const footHtml = `
      <footer class="gh-foot">
        <span class="conf high">상</span><span class="conf mid">중</span><span class="conf low">하</span>
        ${g.logId ? `<span class="gh-log">로그 #${esc(g.logId)}</span>` : ''}
      </footer>`;
    box.innerHTML = (mode === 'search' ? '' : headHtml) + `
      ${mode === 'search' ? `<div class="gp-search-wrap"><input type="search" class="gp-search" data-gsearch placeholder="닉네임 검색" autocomplete="off" spellcheck="false" aria-label="클랜원 닉네임 검색" value="${esc(S.gsearch || '')}"></div><div class="gp-search-list" role="listbox" aria-label="검색 결과">${ghostSearchListHtml(S.gsearch || '')}</div>` : mode === 'brief' ? briefBodyHtml() : (!ready
        ? `<div class="gh-empty"><div class="gh-empty-card"><span class="gh-mark" aria-hidden="true">👻</span><b>고스트밴픽왕</b><span class="gp-pro">스해분PRO</span><p>${esc(g.note || '밴픽 화면에서 상대 5명이 확정되면 추천이 표시됩니다.')}</p></div></div>`
        : `
      <div class="gp-cats" role="group" aria-label="추천 기준">
        <button class="gp-cat${cat === 'all' ? ' is-on' : ''}" type="button" data-gcat="all">전체</button>
        <button class="gp-cat${cat === 'pos' ? ' is-on' : ''}" type="button" data-gcat="pos">포지션별</button>
        <button class="gp-cat${cat === 'member' ? ' is-on' : ''}" type="button" data-gcat="member">적팀 멤버별</button>
      </div>
      ${cat === 'pos' ? `<div class="gp-chips" role="group" aria-label="포지션 선택">${posChips}</div>` : ''}
      ${cat === 'member' ? `<div class="gp-chips" role="group" aria-label="적팀 멤버 선택"><button class="gp-chip${mem === '' ? ' is-on' : ''}" type="button" data-gmem="">전체</button>${memChips}</div>` : ''}
      ${cat !== 'all' ? `<p class="gp-filter-note">${esc(filterLabel)} — 추천 <b>${cards.length}</b>개</p>` : ''}
      ${obj ? `<p class="gp-objective">${esc(obj)}</p>` : ''}
      <div class="gp-body">
        ${cards.map((c, i) => cardHtml(Object.assign({}, c, { rank: i + 1 }))).join('') || '<div class="gh-empty"><p>이 기준에 맞는 추천이 없어요</p></div>'}
        ${(mode === 'ban' && nb) ? `<p class="gp-noban">🚫 <b>${esc(nb.champ)}</b> — ${esc(nb.why || '')}</p>` : ''}
      </div>`)}
      ` + (mode === 'search' ? '' : footHtml);
    // [id 516-4 + v84.40.10b FixCode-0021 · 원 FixCode-0003·0004] 다음 브리핑을 가운데로 자동 스크롤하되,
    //   같은 브리핑이 이어지는 동안은 재렌더 후에도 스크롤 위치를 그대로 복원한다(맨 위 고정 방지).
    if (mode === 'brief') {
      const body = box.querySelector('.gb-body');
      const nx = box.querySelector('.gb-row.is-next');
      const key = nx ? nx.getAttribute('data-brief-at') : '';
      if (body && nx && box._briefNext !== key) {
        box._briefNext = key;
        body.scrollTop = Math.max(0, nx.offsetTop - (body.clientHeight - nx.offsetHeight) / 2);
      } else if (body && _prevScroll != null) {
        body.scrollTop = _prevScroll;
      }
    } else box._briefNext = '';
    // [v84.45.34b FixCode-0152] 검색 결과 행 호버 반전 바인딩(재렌더마다 새 행)
    if (mode === 'search') bindTierHover(box, '.gp-search-item');
  }

  // ═══════════════════════════════════════════════════════════
  //  그래프 확대 모달 (더블클릭)
  // ═══════════════════════════════════════════════════════════
  function graphConfig(kind) {
    if (kind === 'hex' && radarTab() === 'line') {
      const line = drawHex() || {};
      return {
        title: '라인별 전투력 지표 · 확대' + (line.selName ? ' — ' + line.selName : ''),
        member: null,
        axes: RADAR_LINE.map((ax) => ({ label: ax.label, sub: '라인 전투력' })),
        blue: line.avg || RADAR_LINE.map(() => 0),
        red: line.sel || RADAR_LINE.map(() => 0),
        blueText: RADAR_LINE.map((ax) => (line.rawAvg && line.rawAvg[ax.k] != null ? Number(line.rawAvg[ax.k]).toFixed(1) : '-')),
        redText: RADAR_LINE.map((ax) => (line.rawSel && line.rawSel[ax.k] != null ? Number(line.rawSel[ax.k]).toFixed(1) : null)),
        hasRed: !!line.sel,
        hidePercent: true,   // FixCode-0063: 라인별 지표(0~10)는 % 눈금·범례 표기 제거
      };
    }
    if (kind === 'hex') {
      // id 177: 10인 평균(노랑) + 선택 멤버(보라) — 선택 없으면 평균만
      // id 193 1-1·1-2: 확대 레이더도 같은 기준 — 평균 50%, 10명 중 1위 100%
      // [12차 id 206-4-3] 작은 레이더와 '100% 같은 좌표' — 작은 레이더가 계산한 정규화 좌표(avg/sel)를
      //  그대로 받아 쓴다(미수집 축 50% 처리까지 동일). 여기서 다시 계산하지 않는다.
      const hex = drawHex() || {};
      const avg = hex.rawAvg || {};
      const selM = hex.rawSel || null;
      const scale = hex.axisMax || {};
      const floor = hex.axisMin || {};
      const n = RADAR6.length;
      const fallback = (v, k) => (scale[k] > 0 ? axisPos(v, floor[k], avg[k], scale[k]) : 0.5);
      const smallBlue = Array.isArray(hex.avg) ? hex.avg : RADAR6.map((ax) => fallback(avg[ax.k], ax.k));
      const smallRed = Array.isArray(hex.sel)
        ? hex.sel
        : (selM ? RADAR6.map((ax) => (hasNum(selM[ax.k]) ? fallback(selM[ax.k], ax.k) : 0)) : null);
      return {
        title: '전투력 지표 · 확대' + (hex.selName ? ' — ' + hex.selName : ''),
        member: (() => {
          // 👤 [14차 id 226-3] 확대한 멤버의 내부티어·롤티어·주/부라인 (10인 평균만일 땐 null)
          const m = hex.selName && S.snap && S.snap.members ? S.snap.members[hex.selName] : null;
          if (!m) return null;
          return {name: m.name || hex.selName, internalTier: m.internalTier || '',
                  ahriTier: m.ahriTier || '', ahriPresetMissing: !!m.ahriPresetMissing,
                  tierLabel: m.tierLabel || '', tier: m.tier || '', lp: m.lp,
                  mainLabel: m.mainPosLabel || '', subLabel: m.subPosLabel || '',
                  mainPos: m.mainPos || '', subPos: m.subPos || ''};
        })(),
        axes: RADAR6.map((ax) => ({ label: ax.label, sub: ax.sub })),
        blue: RADAR6.map((ax, i) => smallBlue[i]),
        red: smallRed ? RADAR6.map((ax, i) => smallRed[i]) : RADAR6.map(() => 0),
        blueText: RADAR6.map((ax) => fmtMetric(ax.k, avg[ax.k])),
        redText: RADAR6.map((ax) => (selM ? fmtMetric(ax.k, selM[ax.k]) : null)),
        hasRed: !!selM,
        scaleText: RADAR6.map((ax) => ({ min: fmtMetric(ax.k, floor[ax.k]), avg: fmtMetric(ax.k, avg[ax.k]), max: fmtMetric(ax.k, scale[ax.k]) })),
      };
    }
    const radar = (S.snap && S.snap.radar) || {};
    const labels = radar.labels || ['탑', '정글', '미드', '원딜', '서폿'];
    const max = radar.max || 12;
    return {
      title: '라인 전투력 · 확대',
      member: null,
      axes: labels.map((l) => ({ label: l, sub: '라인 전투력' })),
      blue: (radar.blue || []).map((v) => (v == null ? 0 : v / max)),
      red: (radar.red || []).map((v) => (v == null ? 0 : v / max)),
      blueText: (radar.blue || []).map((v) => (v == null ? '-' : Number(v).toFixed(1))),
      redText: (radar.red || []).map((v) => (v == null ? '-' : Number(v).toFixed(1))),
      hasRed: true,
    };
  }

  function graphSvg(cfg) {
    const W = 720, H = 520, cx = 360, cy = 258, R = 180, n = cfg.axes.length;
    const pt = (i, r) => {
      const a = (-90 + i * 360 / n) * Math.PI / 180;
      return [cx + Math.cos(a) * r, cy + Math.sin(a) * r];
    };
    let g = '';
    [0.25, 0.5, 0.75, 1].forEach((k) => {
      const pts = [];
      for (let i = 0; i < n; i++) pts.push(pt(i, R * k).map((v) => v.toFixed(1)).join(','));
      g += `<polygon class="gm-ring" points="${pts.join(' ')}"></polygon>`;
    });
    for (let i = 0; i < n; i++) {
      const [x, y] = pt(i, R);
      g += `<line class="gm-spoke" x1="${cx}" y1="${cy}" x2="${x.toFixed(1)}" y2="${y.toFixed(1)}"></line>`;
    }
    const shape = (vals) => vals.map((v, i) => {
      const k = Math.max(0, v || 0);   // [11차 id 195-3] 최솟값은 중심(0%) · FixCode-0050 10 이상 돌출 허용

      return pt(i, R * k).map((x) => x.toFixed(1)).join(',');
    }).join(' ');
    g += cfg.hasRed !== false ? `<polygon class="gm-r" points="${shape(cfg.red)}"></polygon>` : '';
    g += `<polygon class="gm-b" points="${shape(cfg.blue)}"></polygon>`;
    // 눈금(%)·축 라벨은 도형 위에 올려 항상 읽히게 (FixCode-0063: 라인별 지표는 % 눈금 제거)
    if (!cfg.hidePercent) [0.25, 0.5, 0.75, 1].forEach((k) => {
      g += `<text class="gm-scale" x="${cx + 7}" y="${(cy - R * k + 11).toFixed(1)}">${Math.round(k * 100)}%</text>`;
    });
    cfg.axes.forEach((ax, i) => {
      const [x, y] = pt(i, R + 40);
      const anchor = Math.abs(x - cx) < 8 ? 'middle' : (x > cx ? 'start' : 'end');
      g += `<text class="gm-axis" x="${x.toFixed(1)}" y="${(y - 4).toFixed(1)}" text-anchor="${anchor}">${esc(ax.label)}</text>`;
      g += `<text class="gm-sub" x="${x.toFixed(1)}" y="${(y + 13).toFixed(1)}" text-anchor="${anchor}">${esc(ax.sub)}</text>`;
    });
    return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(cfg.title)}">${g}</svg>`;
  }

  function graphTable(cfg) {
    return `<div class="gm-table">${cfg.axes.map((ax, i) => `
      <div class="gm-col">
        <b>${esc(ax.label)}</b>
        <span class="v"><s class="vb">${esc(cfg.blueText[i] == null ? '-' : cfg.blueText[i])}</s><s class="vr">${esc(cfg.redText[i] == null ? '-' : cfg.redText[i])}</s></span>
      </div>`).join('')}</div>`;
  }

  // [10차 id 193 1-3] 6지표 레이더 확대는 왼쪽 팀 영역 위에만 띄운다 —
  //  우측 대기실 인원 리스트(.side)에는 블러·오버레이를 깔지 않는다(그대로 선명하게, hover 도 그대로 산다).
  function placeHexModal() {
    const modal = $('#graphModal');
    const tb = $('#teamBlue'); const tr = $('#teamRed');
    if (!modal || !tb || !tr) return;
    const a = tb.getBoundingClientRect(); const c = tr.getBoundingClientRect();
    modal.style.inset = 'auto';
    modal.style.left = Math.round(a.left) + 'px';
    modal.style.top = Math.round(a.top) + 'px';
    modal.style.width = Math.round(c.right - a.left) + 'px';
    modal.style.height = Math.round(a.height) + 'px';
    modal.classList.add('is-board');
  }

  function resetModalPlace() {
    const modal = $('#graphModal');
    if (!modal) return;
    modal.classList.remove('is-board');
    modal.style.inset = '0';
    modal.style.left = ''; modal.style.top = ''; modal.style.width = ''; modal.style.height = '';
  }

  // [11차 id 198] 작은 카드에서 확대창으로 커지며 열리고, 닫을 때는 작아지며 사라진다.
  //  · 확대 기준점은 누른 카드(6지표 레이더·라인 전투력)의 중심 — 그 자리에서 자라난다.
  //  · [✨ 애니메이션] 토글 OFF 면 즉시(animOn() false).
  //  · [12차 id 206-4-1] 뒤 검은 먹은 카드와 '같은 곡선·같은 시간'으로 서서히 깔리고 걷힌다.
  const GM = { timer: 0, closing: false };
  function playModalIn(kind) {
    const modal = $('#graphModal');
    const box = modal ? $('.gmodal', modal) : null;
    if (!modal || !box || !animOn()) return;
    const card = $(kind === 'hex' ? '#radar6Card' : '#radarCard');
    const mr = box.getBoundingClientRect();
    const cr = card ? card.getBoundingClientRect() : null;
    let ox = 50, oy = 50;
    if (cr && mr.width > 0 && mr.height > 0) {
      ox = Math.max(0, Math.min(100, ((cr.left + cr.width / 2) - mr.left) / mr.width * 100));
      oy = Math.max(0, Math.min(100, ((cr.top + cr.height / 2) - mr.top) / mr.height * 100));
    }
    box.style.transformOrigin = ox.toFixed(1) + '% ' + oy.toFixed(1) + '%';
    box.classList.remove('is-collapsing', 'is-expanding');
    void box.offsetWidth;                       // 애니메이션 재시작
    box.classList.add('is-expanding');
  }
  function openGraphModal(kind) {
    const modal = $('#graphModal');
    if (!modal) return false;
    const box = $('.gmodal', modal);
    // [12차 id 206-4-2] 닫히는 중에 다시 열어도 멈추지 않게 — 예약된 숨김을 취소하고 이어서 연다.
    const wasCollapsing = !!(box && box.classList.contains('is-collapsing'));
    clearTimeout(GM.timer);
    GM.closing = false;
    const wasHidden = modal.hidden || wasCollapsing;
    const cfg = graphConfig(kind === 'hex' ? 'hex' : 'pent');
    $('#graphModalTitle').textContent = cfg.title;
    // 👤 [14차 id 226-3] 선택 멤버의 내부티어 · 롤티어 · 주/부라인 배지 (없으면 숨김)
    const meta = $('#graphModalMeta');
    if (meta) {
      const m = cfg.member;
      if (m) {
        const lanes = [m.mainLabel || POS_LABEL[m.mainPos] || '', m.subLabel || POS_LABEL[m.subPos] || '']
          .filter((x, i, a) => x && x !== '없음' && a.indexOf(x) === i);
        const _gmAhri = ahriTierOf(m);   // [FixCode-0026→0029] 조건이면 아리티어(투명·티어색)로 교체
        meta.innerHTML = (_gmAhri ? `<span class="gm-badge ahri${ahriTierCls(_gmAhri)}" aria-label="아리티어"><i>아리티어</i>${esc(_gmAhri)}</span>`
          : (ahriMissingOf(m) ? '<span class="gm-badge ahri is-nopreset" aria-label="아리티어 프리셋 없음"><i>아리티어</i>프리셋 없음</span>'
            : (m.internalTier ? `<span class="gm-badge it${itierCls(m.internalTier)}"><i>내부티어</i>${esc(m.internalTier)}</span>` : '')))
          + `<span class="gm-badge tier"><i>롤티어</i>${esc(m.tierLabel || '언랭')}${m.lp != null ? ' ' + esc(m.lp) + 'LP' : ''}</span>`
          + (lanes.length ? `<span class="gm-badge lane"><i>라인</i>${esc(lanes.join(' · '))}</span>` : '');
        meta.hidden = false;
      } else {
        meta.innerHTML = '';
        meta.hidden = true;
      }
    }
    const la = $('#gmLegA'); const lb = $('#gmLegB');
    if (la) la.textContent = kind === 'hex' ? (radarTab() === 'line' ? '10인 평균' : '10인 평균 (50%)') : '블루';   // FixCode-0063
    if (lb) lb.textContent = kind === 'hex' ? '선택 멤버' : '레드';
    const body = $('.gmodal-body', modal);
    body.innerHTML = graphSvg(cfg) + graphTable(cfg);
    if (box) box.classList.remove('is-collapsing');
    // [12차 id 206-4-1] 검은 먹은 '보이기 전에' 자리를 잡고(투명) → 다음 프레임에 옅게 켜서
    //  카드가 커지는 것과 같은 곡선으로 깔린다(먼저 새까매지거나 늦게 걷히지 않게).
    //  이미 열려 있는 창(대기실 hover 로 내용만 갱신)은 먹을 건드리지 않는다 — 깜빡임 방지.
    if (wasHidden) modal.classList.remove('is-shown');
    if (kind === 'hex') placeHexModal(); else resetModalPlace();
    modal.hidden = false;
    S.modalKind = kind;
    if (kind === 'hex') {
      if (!wasHidden) modal.classList.add('is-shown');
      else if (animOn()) requestAnimationFrame(() => { if (S.modalKind === 'hex') modal.classList.add('is-shown'); });
      else modal.classList.add('is-shown');
    }
    if (wasHidden) playModalIn(kind);            // [11차 id 198] 카드 자리에서 커지며 열림
    window.dispatchEvent(new CustomEvent('mpop:graph', { detail: { kind } }));
    return true;
  }
  function closeGraphModal() {
    const modal = $('#graphModal');
    const box = modal ? $('.gmodal', modal) : null;
    if (!modal || modal.hidden) { S.modalKind = null; GM.closing = false; return; }
    if (GM.closing) return;                      // 이미 접히는 중 — 두 번 접지 않는다
    clearTimeout(GM.timer);
    S.modalKind = null;
    const done = () => {
      GM.closing = false;
      if (modal) { modal.hidden = true; modal.classList.remove('is-shown'); resetModalPlace(); }
      if (box) box.classList.remove('is-collapsing');
    };
    // [11차 id 198] 닫기는 역재생 — 작아지며 사라진 뒤 숨긴다
    // [12차 id 206-4-1] 검은 먹도 같이 걷힌다(카드 축소가 끝나는 순간 같이 사라짐)
    if (box && animOn()) {
      GM.closing = true;
      modal.classList.remove('is-shown');
      box.classList.remove('is-expanding');
      box.classList.add('is-collapsing');
      GM.timer = setTimeout(done, 260);
      return;
    }
    done();
  }

  // ═══════════════════════════════════════════════════════════
  //  상태 반영 — app.js 의 'squad:state' 이벤트
  // ═══════════════════════════════════════════════════════════
  function applyState(snap) {
    if (!snap || snap.ok === false) return;
    S.snap = snap;
    applyInitialTab();                            // [14차 id 213-2·3] 처음 시작 기본 탭
    autoGhostPhase(snap);                         // [v84.45.12b FixCode-0130] 밴픽 자동 오픈·전환
    const names = new Set((snap.lobby || []).map((r) => r.name));
    // [FixCode-0115] 카드 호버 이름이 인원 리스트에 없어도 members·카드 슬롯에 있으면
    //   폴링마다 지우지 않는다(카드 호버 그래프 표기가 1초 만에 사라지는 경로 차단).
    const known = (nm) => !!nm && (names.has(nm)
      || !!(snap.members && snap.members[nm])
      || ['blue', 'red'].some((side) => (((snap.teams || {})[side] || {}).slots || [])
        .some((s) => s && !s.empty && s.name === nm)));
    if (S.radarPick && !known(S.radarPick)) S.radarPick = null;
    if (S.radarHover && !known(S.radarHover)) S.radarHover = null;
    if (MDP.name && !mdpMember(MDP.name)) mdpClose(true);  // [v84.45.25b FixCode-0143] 검색 풀 멤버 보존
    const sig = JSON.stringify([
      snap.members || null, snap.memberDir ? Object.keys(snap.memberDir) : null, snap.lobby || null, snap.radar || null, snap.ghost || null,
      (snap.teams && snap.teams.blue && snap.teams.blue.slots || []).map((s) => s && (s.name || '')),
      (snap.teams && snap.teams.red && snap.teams.red.slots || []).map((s) => s && (s.name || '')),
      displayPreset(), abcScope(), !!(snap.app && snap.app.pro),
      snap.app ? [snap.app.phase, snap.app.draftTurn] : null,   // [v84.45.12b FixCode-0130]
      // [v84.40.10b FixCode-0021 · 원 FixCode-0006] 설정 저장만으로 스냅샷이 와도 브리핑 탭이 즉시 다시 그려지게
      snap.settings ? [snap.settings.briefPreset, snap.settings.minimapBrief, snap.settings.minimapInterval, snap.settings.briefCannon, snap.settings.briefCrab, snap.settings.briefGrub, snap.settings.briefHerald, snap.settings.briefBaron, snap.settings.briefDragon, snap.settings.posView, snap.settings.ghostOverlay, snap.settings.ghostOverlayTop] : null,
    ]);
    const changed = sig !== S.sig;
    S.sig = sig;
    bind();
    if (!changed) return;
    if (S.blue || S.red) render();
    buildLobby();
    drawHex();
    if (MDP.name) mdpRender();
    if (SP.kind && !SP.closing) synpopUpdate();   // [v84.38.15b id 467] 탭·멤버 선택 유지한 채 내용만 갱신
    renderGhost(S.snap && S.snap.ghost);
    if (S.modalKind) openGraphModal(S.modalKind);
  }

  // [14차 id 213-2·3] 첫 스냅샷에서 오른쪽 패널 기본 탭을 정한다 — 설정(시작 탭) > 저장된 탭 > 권한별 기본값.
  // 🧭 [22차 id 275] 설정 서랍의 '시작 시 오른쪽 화면 탭'(config web_start_tab)이 가장 우선이다.
  //   lobby/synergy/ghost = 그 탭 · memo = 접힌 빈 화면 + 메모 열림 · none = 접힌 빈 화면(닫힘) · auto = 예전처럼.
  function serverStartTab() {
    const st = (S.snap && S.snap.settings) || {};
    const v = String(st.startTab || 'auto').toLowerCase();
    return ['lobby', 'synergy', 'ghost', 'memo', 'none'].indexOf(v) >= 0 ? v : 'auto';
  }

  function applyInitialTab() {
    if (OVERLAY_MODE) {  // [v84.45.31b FixCode-0149] 오버레이 창은 고스트 뷰 고정
      S.viewReady = true; S.view = 'ghost'; S.collapsed = false; applyTabView(); return;
    }
    if (S.viewReady) return;
    S.viewReady = true;
    const want = serverStartTab();
    if (want === 'memo' || want === 'none') {
      S.view = savedView() || defaultView();
      S.collapsed = true;
      memoWrite(MEMO_OPEN_KEY, want === 'memo' ? '1' : '0'); memoSaveConfig({ web_memo_open: want === 'memo' });
      applyTabView();
      return;
    }
    S.view = want === 'auto' ? (savedView() || defaultView()) : want;
    applyTabView();
  }

  // 👻 [v84.45.12b FixCode-0130] 고스트 밴픽왕 구독 시 밴픽 진입 때 탭 자동 오픈(1회) +
  //    밴/픽 차례(draftTurn)가 바뀔 때 추천 하위 탭 자동 전환. 저장된 탭은 덮어쓰지 않고,
  //    밴픽 중 사용자가 다른 탭을 누르면 그대로 존중한다(자동 오픈은 진입 때 한 번만).
  function autoGhostPhase(snap) {
    const app = (snap && snap.app) || {};
    if (app.phase !== 'CHAMPSELECT') {
      if (S.ghostAutoOpened || S.ghostAutoTurn) { S.gtab = null; }
      S.ghostAutoOpened = false; S.ghostAutoTurn = null;
      return;
    }
    if (!proUser()) return;                       // 비구독자는 종전 그대로
    if (!S.ghostAutoOpened) {
      S.ghostAutoOpened = true;
      if (S.view !== 'search') {                  // [FixCode-0160] 검색 중이면 탭을 뺏지 않는다
        S.view = 'ghost'; S.collapsed = false;    // memoWrite(SIDE_VIEW_KEY) 금지 — 저장 탭 보존
        applyTabView();
      }
    }
    const turn = app.draftTurn === 'ban' || app.draftTurn === 'pick' ? app.draftTurn : null;
    if (turn && turn !== S.ghostAutoTurn) {
      S.ghostAutoTurn = turn;
      if (S.gtab !== 'search') { S.gtab = turn; }  // [v84.45.24b FixCode-0142] 검색 탭 보호
      renderGhost(snap && snap.ghost);
    }
  }

  // ═══════════════════════════════════════════════════════════
  //  이벤트
  // ═══════════════════════════════════════════════════════════
  function bind() {
    bindMemo();                                   // [11차 id 201·202] 메모 입력·숨기기 버튼
    ['blue', 'red'].forEach((side) => {
      const box = $(side === 'blue' ? '#blueSlots' : '#redSlots');
      if (!box || box._mpopBound) return;
      box._mpopBound = true;
      box.addEventListener('click', (e) => {
        if (e.target.closest('.tool')) return;
        const slot = e.target.closest('.slot');
        if (!slot) return;
        const idx = slotsOf(side).indexOf(slot);
        if (idx < 0) return;
        if (S[side] && S[side].idx === idx) close(side);
        else open(side, idx);
      });
    });

    const bars = $('#sideTabs');
    if (bars && !bars._bound) {
      bars._bound = true;
      bars.addEventListener('click', (e) => {
        const b = e.target.closest('[data-view]');
        if (b) setTab(b.dataset.view);
      });
    }

    const lanes = $('#lobbyLanes');
    if (lanes && !lanes._bound) {
      lanes._bound = true;
      lanes.addEventListener('click', (e) => {
        const b = e.target.closest('[data-lane]');
        if (!b) return;
        if (b.dataset.lane === 'MAIN') {
          S.laneMain = !S.laneMain;               // [15차 id 229] '주라인'만 겹쳐 켜기/끄기
        } else {
          S.lane = laneSel().lane === b.dataset.lane ? null : b.dataset.lane;   // 라인은 하나만 · 재클릭 = 해제
        }
        buildLobby();
      });
    }

    const sortBox = $('#lobbySort');
    if (sortBox && !sortBox._bound) {
      sortBox._bound = true;
      sortBox.addEventListener('click', (e) => {
        const b = e.target.closest('[data-lobby-sort]');
        if (!b) return;
        S.lobbySort = b.dataset.lobbySort === 'team' ? 'team' : 'tier';
        memoWrite(LOBBY_SORT_KEY, S.lobbySort);   // [v84.45.11b FixCode-0129] 선택 기억
        buildLobby();
      });
    }

    const list = $('#lobbyList');
    if (list && !list._bound) {
      list._bound = true;
      list.addEventListener('click', (e) => {
        const row = e.target.closest('.lobby-row');
        if (!row) return;
        // id 177: 클릭한 멤버를 레이더에 고정 표시
        // id 188: 대기실 행 클릭 = 왼쪽 팀 영역 전체를 덮는 멤버 상세 팝업(기존 매치업 창과 별개)
        const nm = row.dataset.name || '';
        S.radarPick = nm || null;
        drawHex();
        // FixCode-0063: 라인별 지표 확대 중 멤버 클릭 = 확대 닫고 상세 팝업(.mdp) 바로 열기
        if (S.modalKind === 'hex' && radarTab() === 'line') closeGraphModal();
        else if (S.modalKind === 'hex') { openGraphModal('hex'); return; }
        // [11차 id 199] 이미 열린 같은 사람을 한 번 더 누르면 상세지표창을 닫는다(토글)
        if (MDP.name && MDP.name === nm) { mdpClose(); return; }
        mdpOpen(nm, row);
      });
      list.addEventListener('mouseover', (e) => {
        const row = e.target.closest('.lobby-row');
        if (!row) return;
        setRadarHover(row.dataset.name || null);
      });
      list.addEventListener('mouseout', (e) => {
        const row = e.target.closest('.lobby-row');
        if (!row) return;
        const to = e.relatedTarget && e.relatedTarget.closest ? e.relatedTarget.closest('.lobby-row') : null;
        if (to === row) return;
        setRadarHover(null);
      });
      list.addEventListener('focusin', (e) => {
        const row = e.target.closest('.lobby-row');
        if (row) setRadarHover(row.dataset.name || null);
      });
      list.addEventListener('focusout', (e) => {
        const row = e.target.closest('.lobby-row');
        if (row) setRadarHover(null);
      });
      list.addEventListener('keydown', (e) => {
        if (e.key !== 'Enter' && e.key !== ' ') return;
        const row = e.target.closest('.lobby-row');
        if (row) {
          e.preventDefault();
          const nm = row.dataset.name || '';
          S.radarPick = nm || null;
          drawHex();
          if (S.modalKind === 'hex' && radarTab() === 'line') closeGraphModal();   // FixCode-0063
          if (MDP.name && MDP.name === nm) { mdpClose(); return; }   // [11차 id 199] 토글 닫기
          mdpOpen(nm, row);
        }
      });
    }

    // 하단 그래프 **한 번 클릭** → 확대 (14차 id 225 — 예전 더블클릭)
    const r6 = $('#radar6Card');
    if (r6 && !r6._bound) {
      r6._bound = true;
      // [11차 id 200] 확대창이 열려 있을 때 작은 레이더를 한 번 더 누르면 확대창이 꺼진다(토글)
      //  · 확대 버튼(#radar6Expand)은 자기 토글이 있으니 카드 클릭에서는 뺀다(이중 토글 방지)
      r6.addEventListener('click', (e) => {
        if (e.target.closest('#radar6Expand')) return;
        if (e.target.closest('#radar6Tabs')) return;
        if (S.modalKind === 'hex') closeGraphModal(); else openGraphModal('hex');
      });
    }
    const r5 = $('#radarCard');
    if (r5 && !r5._bound) {
      r5._bound = true;
      r5.addEventListener('click', (e) => {
        if (e.target.closest('button')) return;          // 다른 버튼은 방해하지 않는다
        if (S.modalKind === 'pent') closeGraphModal(); else openGraphModal('pent');
      });
    }
    const rtabs = $('#radar6Tabs');
    if (rtabs && !rtabs._bound) {
      rtabs._bound = true;
      rtabs.addEventListener('click', (e) => {
        const b = e.target.closest('[data-radar-tab]');
        if (!b) return;
        S.radarTab = b.dataset.radarTab === 'line' ? 'line' : 'hex';
        drawHex();
        if (S.modalKind === 'hex') openGraphModal('hex');
      });
    }
    const exp = $('#radar6Expand');
    if (exp && !exp._bound) {
      exp._bound = true;
      // [11차 id 200] 확대 버튼도 토글 — 열려 있으면 닫는다
      exp.addEventListener('click', () => { if (S.modalKind === 'hex') closeGraphModal(); else openGraphModal('hex'); });
    }

    const gp = $('#ghostPanel');
    if (gp && !gp._bound) {
      gp._bound = true;
      gp.addEventListener('click', (e) => {
        const gb = e.target.closest('[data-gbrief]');
        if (gb) {
          // [FixCode-0010] '전체'는 단독 선택, 그 외 탭은 다중 토글(전부 끄면 전체로 복귀)
          const k = gb.dataset.gbrief || 'all';
          if (k === 'all') S.gbrief = ['all'];
          else {
            const cur = briefSel().filter((x) => x !== 'all');
            S.gbrief = cur.indexOf(k) >= 0 ? cur.filter((x) => x !== k) : cur.concat(k);
            if (!S.gbrief.length) S.gbrief = ['all'];
          }
          renderGhost(S.snap && S.snap.ghost); return;
        }
        const sp = e.target.closest('[data-gsearch-pick]');
        if (sp) { mdpOpen(sp.getAttribute('data-gsearch-pick') || '', null, { hideRankBar: true }); return; }
        const gt = e.target.closest('[data-gtab]');
        if (gt) { S.gtab = ['pick', 'brief', 'search'].indexOf(gt.dataset.gtab) >= 0 ? gt.dataset.gtab : 'ban'; renderGhost(S.snap && S.snap.ghost); return; }
        const gc = e.target.closest('[data-gcat]');
        if (gc) {
          S.gcat = gc.dataset.gcat === 'pos' || gc.dataset.gcat === 'member' ? gc.dataset.gcat : 'all';
          if (S.gcat === 'pos') S.gpos = 'ALL';
          if (S.gcat === 'member') S.gmem = '';
          renderGhost(S.snap && S.snap.ghost);
          return;
        }
        const gpo = e.target.closest('[data-gpos]');
        if (gpo) { S.gpos = gpo.dataset.gpos || 'ALL'; renderGhost(S.snap && S.snap.ghost); return; }
        const gm2 = e.target.closest('[data-gmem]');
        if (gm2) { S.gmem = gm2.getAttribute('data-gmem') || ''; renderGhost(S.snap && S.snap.ghost); return; }
      });
      // [v84.45.25b FixCode-0143] 검색 입력 — 한글 IME 보호: 전체 innerHTML 재렌더 없이
      //   결과 목록(.gp-search-list)만 교체한다(조합 중 글자 끊김·포커스 소실 방지).
      gp.addEventListener('input', (e) => {
        const si = e.target.closest('[data-gsearch]');
        if (!si) return;
        S.gsearch = si.value || '';
        const lst = gp.querySelector('.gp-search-list');
        if (lst) {
          lst.innerHTML = ghostSearchListHtml(S.gsearch);
          bindTierHover(lst, '.gp-search-item');   // [FixCode-0152] innerHTML 교체 뒤 재바인딩
        }
      });
    }

    const gm = $('#graphModal');
    if (gm && !gm._bound) {
      gm._bound = true;
      gm.addEventListener('click', (e) => {
        // [11차 id 200] 확대된 창 자체나 바깥을 눌러도 닫힌다(✕·ESC 와 동일).
        //  우측 대기실 리스트는 이 스크림 밖에 있어 hover·클릭이 그대로 살아 있다.
        if (e.target.closest('#side') && !e.target.closest('.gmodal')) return;
        closeGraphModal();
      });
    }

    if (!window._mpopKeys) {
      window._mpopKeys = true;
      document.addEventListener('keydown', (e) => {
        if (e.key !== 'Escape') return;
        if (SP.kind) { synpopClose(); return; }             // 🦊 [v84.38.14b id 451] 시너지 전용 팝업 먼저 닫기
        if (MDP.name) { mdpClose(); return; }
        if (S.modalKind) { closeGraphModal(); return; }
        if (S.blue || S.red) closeAll();
      });
      // 🏗️ [19차 id 261] 아리님 — "바깥 클릭해도 사라지는 기능도 빠졌어 그것도 다시 구현해줘".
      //  18차에서 전부 지웠던 바깥 클릭 닫기를, 대기실 인원 행(id 254: 매치업 유지 + 상세 동시 열림)을
      //  건드리지 않는 선에서 되살린다.
      //   · 매치업 창(.mpop) 안 → 위 stage.onclick 이 판단(가운데=전체, 좌우=그 창만)
      //   · 팀 슬롯 · 대기실 인원 리스트 · 대기실 상세(.mdp) · 지표 모달 · 설정 서랍 → 매치업 유지
      //   · 그 밖의 화면(빈 배경·보드 여백·상단/사이드바·탭) → 매치업 닫힘
      document.addEventListener('click', (e) => {
        const t = e.target;
        // 🦊 [v84.38.14b id 451] 시너지 전용 팝업 바깥 클릭 = 닫기 (같은 카드 재클릭은 카드 핸들러가 토글)
        if (SP.kind) {
          const keepSp = t.closest('.synpop') || t.closest('#synGood') || t.closest('#synBad') || t.closest('#synNemesis');
          if (!keepSp) synpopClose();
        }
        // [v84.38.16b id 470] 대기실 상세(.mdp) 바깥 클릭 = 닫기 복구 (15b id 460-2 에서 제거했던 기능).
        //   · 팝업창(.mdp) 내부 클릭은 닫지 않는다 — ✕ 버튼만 닫는다(id 460-2 유지)
        //   · 대기실 인원 행(.lobby-row) 클릭은 닫지 않고 그 멤버로 전환(id 469)
        //   · 지표 확대 모달·설정 서랍은 각자 닫힘을 담당하므로 유지
        //   · 고스트 패널 검색 결과 클릭은 닫지 않는다 [v84.45.28b FixCode-0146]
        if (MDP.name) {
          const keep = t.closest('.mdp') || t.closest('.lobby-row') || t.closest('.lobby-list') || t.closest('.ghost-panel')
            || t.closest('#graphModal') || t.closest('#drawer') || t.closest('#drawerScrim');
          if (!keep) mdpClose();
        }
        // 매치업 팝업 바깥 클릭 = 매치업 닫기
        if (!S.blue && !S.red) return;
        const keepMp = t.closest('.mpop')                    // 창 안 — stage.onclick 담당
          || t.closest('#blueSlots') || t.closest('#redSlots')  // 팀 슬롯(반대편 창 열기/닫기)
          || t.closest('.lobby-row') || t.closest('.lobby-list') // 대기실 인원(상세를 연다)
          || t.closest('.mdp-stage')                          // 대기실 상세
          || t.closest('#graphModal')                         // 지표 확대 모달
          || t.closest('#drawer') || t.closest('#drawerScrim'); // 설정 서랍
        if (!keepMp) closeAll();
      });
      // 🏗️ [19차 id 260] 설정창을 열면 매치업 팝업·대기실 상세를 함께 닫는다(app.js openDrawer 가 알린다).
      window.addEventListener('squad:closepanels', () => { closeAll(); if (MDP.name) mdpClose(); synpopClose(); abcTipHide(); });
      window.addEventListener('resize', () => {
        layout(); mdpLayout(); if (SP.kind) synpopLayout(); abcTipHide(); if (S.modalKind === 'hex') placeHexModal();
        // [v84.38.06b id 414-8] 크기 변경 후 대기실 줄 높이를 현재 창 기준으로 다시 잰다
        const lb = $('#lobbyList');
        if (lb) { lb.style.removeProperty('--lrow-h'); lb._sig = null; buildLobby(); }
      });
    }

    // 🦊 [v84.38.14b id 451·455-2] 시너지 카드 클릭(아리 프리셋 전용 팝업) · A/B/C 전환 · 1초 hover 툴팁
    if (!window._synpopKeys) {
      window._synpopKeys = true;
      const synGroup = $('#synGroup');
      if (synGroup) {
        synGroup.addEventListener('click', (e) => {
          if (displayPreset() !== 'ahri') return;       // 유미 프리셋은 기존 그대로(클릭 없음)
          const card = e.target.closest('#synGood, #synBad, #synNemesis');
          if (!card) return;
          const kind = card.id === 'synGood' ? 'good' : (card.id === 'synBad' ? 'bad' : 'nemesis');
          if (SP.kind === kind) { synpopClose(); return; }   // 같은 카드를 다시 누르면 닫기
          synpopOpen(kind);
        });
      }
      document.addEventListener('click', (e) => {
        const t = e.target;
        const ab = t.closest && t.closest('.mdp-abc-btn');
        if (ab) {
          S.abcScope = (ab.dataset.abc === 'B' || ab.dataset.abc === 'C') ? ab.dataset.abc : 'A';
          abcTipHide();
          if (MDP.name) mdpRender();
          return;
        }
        if (t.closest && t.closest('[data-synpop-close]')) synpopClose();
        // [v84.38.15b id 467] 통합 팝업 탭 전환 · 개인별 시너지/상대전적 멤버 선택
        const stb = t.closest && t.closest('.synpop-tab');
        if (stb) { SP.tab = stb.getAttribute('data-syntab') || 'all'; synpopUpdate(); return; }
        const ssb = t.closest && t.closest('[data-synsort]');
        if (ssb) { SP.sort = ssb.getAttribute('data-synsort') === 'games' ? 'games' : 'wr'; synpopUpdate(); return; }
        const smb = t.closest && t.closest('[data-synmember]');
        if (smb) { SP.member = smb.getAttribute('data-synmember') || ''; synpopUpdate(); return; }
      });
      document.addEventListener('mouseover', (e) => {
        const ab = e.target.closest && e.target.closest('.mdp-abc-btn');
        if (ab) abcHoverArm(ab);
      });
      document.addEventListener('mouseout', (e) => {
        const ab = e.target.closest && e.target.closest('.mdp-abc-btn');
        if (ab && ABCTIP.btn === ab) abcTipHide();
      });
      document.addEventListener('mouseleave', () => abcTipHide());
    }
  }

  window.addEventListener('squad:state', (e) => applyState(e && e.detail));
  // 🎙 [v84.40.1b] 브리핑 탭 카운트다운 — 1초마다 다시 그린다(탭이 열려 있을 때만)
  setInterval(() => {
    if (S.view === 'ghost' && !S.collapsed && briefAllowed() && (S.gtab === 'brief' || document.querySelector('.gb-body'))) renderGhost(S.snap && S.snap.ghost);  // [v84.40.5b id 522-4] 기본 표시(미확정) 때도 1초 갱신
  }, 1000);

  window.__mpop = {
    open, close, closeAll, setTab, openGraphModal, closeGraphModal, drawHex, buildLobby, applyState, setRadarHover, // [v84.43.09b FixCode-0110] 카드 호버 연동
    // 🏗️ [19차 id 260] 설정창을 열 때 팝업을 전부 닫는 통로(검사·다른 화면에서도 호출)
    closeAllPanels: () => { closeAll(); if (MDP.name) mdpClose(); },
    ordinal, axisPos, metricCeil, mdpOpen,
    renderGhost, briefSchedule, setGhostTab: (t) => { S.gtab = ['pick', 'brief', 'search'].indexOf(t) >= 0 ? t : 'ban'; renderGhost(S.snap && S.snap.ghost); },
    setLane: (lane, main) => {                       // [15차 id 229] 검사용 — 탭 상태를 직접 세팅
      const k = String(lane || '').toUpperCase();
      S.lane = LANE_TABS.some((t) => t.k === k) ? k : null;
      S.laneMain = !!main;
      buildLobby();
    },
    state: () => ({
      blue: S.blue && S.blue.idx,
      red: S.red && S.red.idx,
      mode: S.stage ? S.stage.dataset.mode : null,
      windows: S.stage ? $$('.mpop', S.stage).length : 0,
      view: S.view,
      viewDefault: defaultView(),
      pro: proUser(),
      collapsed: !!S.collapsed,
      modal: S.modalKind || null,
      gcat: S.gcat, gpos: S.gpos, gmem: S.gmem,
      radarSel: (S.radarHover || S.radarPick) || null,
      lane: laneSel().lane, laneMain: laneSel().main,
      lobby: (() => {
        const s = lobbyShown();
        return { n: s.rows.length, mode: s.mode, mains: s.mains, subs: s.subs,
                 names: s.rows.map((r) => r.name), filtered: s.mode !== 'all' };
      })(),
      radarPick: S.radarPick || null,
      detail: MDP.name,
      detailBox: MDP.stage && !MDP.stage.hidden ? (() => {
        const r = MDP.stage.getBoundingClientRect();
        return { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) };
      })() : null,
    }),
  };

  window.__mdp = { open: mdpOpen, close: () => mdpClose(), state: () => ({ open: !!MDP.name, name: MDP.name }),
    setAbc: (k) => { S.abcScope = (k === 'B' || k === 'C') ? k : 'A'; if (MDP.name) mdpRender(); return S.abcScope; } };
  window.__synpop = { open: synpopOpen, close: synpopClose, state: () => ({ kind: SP.kind, open: !!(SP.stage && !SP.stage.hidden) }) };
  window.__memo = { apply: applyMemo, read: () => memoRead(MEMO_KEY), open: () => memoRead(MEMO_OPEN_KEY) === '1',
    set: (v) => { memoWrite(MEMO_OPEN_KEY, v ? '1' : '0'); applyMemo(); } };

  // 혹시 app.js 보다 먼저 상태가 준비돼 이벤트를 놓쳤다면, 첫 폴링을 기다리지 않고 한 번 읽어 온다.
  function lateState() {
    if (S.snap) return;
    try {
      const api = window.pywebview && window.pywebview.api;
      if (api && api.get_state) api.get_state().then((st) => { if (st && !S.snap) applyState(st); }).catch(() => {});
    } catch (e) { /* 무시 */ }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', () => setTimeout(lateState, 1500));
  else setTimeout(lateState, 1500);
  // [14차 id 213] 첫 화면 — 저장된 탭이 있으면 바로 그 탭, 없으면 대기실(권한자는 스냅샷이 오면 고스트로).
  S.view = savedView() || 'lobby';
  applyTabView();
  setTimeout(buildLobby, 200);
  setTimeout(drawHex, 200);
  setTimeout(() => { bindMemo(); applyMemo(); }, 260);   // [11차 id 201] 첫 화면부터 메모 상태 반영
})();

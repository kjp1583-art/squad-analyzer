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
  function fmtMetric(k, v) {
    if (!hasNum(v)) return '—';
    const m = METRICS.find((x) => x.k === k);
    return m ? m.fmt(Number(v)) : String(v);
  }

  const S = { blue: null, red: null, snap: null, stage: null, view: 'synergy', modalKind: null, sig: '',
              gtab: null, gcat: 'all', gpos: 'ALL', gmem: '',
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

  function fallbackDetail(slot) {
    const champs = ((slot && slot.most) || []).map((c) => ({
      name: c.name, icon: c.icon, games: c.count == null ? null : c.count, wins: null, losses: null,
    }));
    const best = ((slot && slot.op) || []).map((c) => ({
      name: c.name, icon: c.icon, games: c.count == null ? null : c.count, winRate: c.wr == null ? null : c.wr,
    }));
    return {
      tier: (slot && slot.tier) || 'UNRANKED', tierLabel: (slot && slot.tierLabel) || '', lp: (slot && slot.lp) || 0,
      internalTier: '', mainPos: (slot && slot.pos) || 'NONE', mainPosLabel: (slot && slot.posLabel) || '',
      subPos: 'NONE', subPosLabel: '', laneGames: null,
      metrics: { kda: null, dpm: null, kp: null, kp15: null, csd15: null, gd15: null },
      ranks: {}, most: champs.slice(0, 5), best: best.slice(0, 3),
    };
  }

  function detailOf(slot) {
    const nm = slot && slot.name;
    const m = S.snap && S.snap.members && nm ? S.snap.members[nm] : null;
    if (m) {
      const base = fallbackDetail(slot);
      return Object.assign(base, m, { metrics: Object.assign({}, base.metrics, m.metrics || {}) });
    }
    return fallbackDetail(slot);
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

  // ── 좌/우 창 본문 ──────────────────────────────────────────
  function buildSide(side, idx) {
    const slot = slotOf(side, idx);
    if (!slot || slot.empty) return null;
    const name = slot.name || '';
    const d = detailOf(slot);
    const [nick, tag] = name.split('#');
    const art = document.createElement('section');
    art.className = 'mpop mpop-side';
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
      const pct = has ? Math.max(0, Math.min(100, (Math.abs(v) / m.max) * 100)) : 0;
      const cls = has ? (v < 0 ? 'dim' : '') : 'is-nodata';
      const rk = d.ranks && d.ranks[m.k];
      let rankHtml = '';
      if (has && rk && rk.rank) {
        rankHtml = `<em class="mpop-rank${rk.rank === 1 ? ' is-first' : ''}" title="대기실 ${rk.total}명 중 ${rk.rank}위">`
          + `<b>${rk.rank}위</b><i>/${rk.total}</i></em>`;
      } else if (!has) {
        rankHtml = '<em class="mpop-rank is-nodata" title="아직 수집되지 않는 지표">표본 없음</em>';
      }
      return `<div class="mpop-metric">
        <span class="mpop-vline">${rankHtml}<span class="mpop-v ${cls}">${has ? m.fmt(v) : '—'}</span></span>
        <span class="mpop-bar${has ? '' : ' is-nodata'}" aria-hidden="true"><s style="--w:${pct.toFixed(1)}%"></s></span>
      </div>`;
    }).join('');

    const picks = ((d.most || []).slice(0, 5)).map((c) => {
      const rec = (c.wins != null && c.losses != null)
        ? `<b class="w">${c.wins}</b>W <b class="l">${c.losses}</b>L`
        : (c.games ? `${c.games}판` : '—');
      return `
      <div class="mpop-champ">
        <span class="tile"><i>${esc((c.name || '?').slice(0, 1))}</i>${c.icon ? `<img src="${esc(c.icon)}" alt="${esc(c.name)}" loading="lazy" onerror="this.remove()">` : ''}</span>
        <span class="nm">${esc(c.name)}</span>
        <span class="rec">${rec}</span>
      </div>`;
    }).join('');

    const best = ((d.best || []).slice(0, 3)).map((c) => `
      <div class="mpop-best-row">
        <span class="tile"><i>${esc((c.name || '?').slice(0, 1))}</i>${c.icon ? `<img src="${esc(c.icon)}" alt="${esc(c.name)}" loading="lazy" onerror="this.remove()">` : ''}</span>
        <b class="n">${esc(c.name)}</b>
        <span class="val"><b>${hasNum(c.winRate) ? Number(c.winRate).toFixed(1) + '%' : '—'}</b><i>${c.games != null ? c.games + '판' : ''}</i></span>
        <span class="bar"><s style="width:${hasNum(c.winRate) ? Math.max(0, Math.min(100, Number(c.winRate))) : 0}%"></s></span>
      </div>`).join('');

    const mainKey = d.mainPos && POS_SVG[d.mainPos] !== undefined ? d.mainPos : 'NONE';
    const subKey = d.subPos && POS_SVG[d.subPos] !== undefined ? d.subPos : 'NONE';
    const mainLbl = d.mainPosLabel || POS_LABEL[mainKey] || '선택';
    const subLbl = d.subPosLabel || POS_LABEL[subKey] || '없음';
    const inner = d.internalTier ? esc(d.internalTier) : '—';

    art.innerHTML = `
      <div class="mpop-top">
        <img class="mpop-crest" src="assets/team_${side}.png" alt="">
        <span class="mpop-team">${side === 'blue' ? 'BLUE TEAM' : 'RED TEAM'}</span>
        <span class="mpop-topsep"></span>
        <span class="mpop-kicker">멤버 상세</span>
        <button class="mpop-x" type="button" data-close aria-label="닫기">✕</button>
      </div>

      <div class="mpop-body">
        <section class="mpop-hero">
          <span class="mpop-role">${POS_SVG[mainKey] || ''}<i>${esc(POS_LABEL[mainKey] || '선택')}</i></span>
          <div class="mpop-id">
            <span class="mpop-picked"><s></s>선택한 멤버</span>
            <div class="mpop-name"><b>${esc(nick)}</b>${tag ? `<span>#${esc(tag)}</span>` : ''}</div>
            <div class="mpop-tierline">
              ${tierImg}
              <b>${esc(d.tierLabel || '언랭')}</b>
              <em>${d.lp} LP</em>
              <em class="mpop-inner" title="내부티어"><i>내부티어</i>${inner}</em>
            </div>
          </div>
          <div class="mpop-lanes">
            <div class="mpop-lane">
              <span class="ico">${POS_SVG[mainKey] || ''}</span>
              <span class="tx"><i>주라인</i><b>${esc(mainLbl)}</b></span>
              ${d.laneGames ? `<em class="g">${d.laneGames}판</em>` : ''}
            </div>
            <div class="mpop-lane sub">
              <span class="ico">${POS_SVG[subKey] || ''}</span>
              <span class="tx"><i>부라인</i><b>${esc(subLbl)}</b></span>
            </div>
          </div>
        </section>

        <section class="mpop-sec metrics">
          <div class="mpop-sec-head"><h4>최근 내전 지표</h4><span>내전 누적 기준</span></div>
          <div class="mpop-metrics">${rows}</div>
        </section>

        <section class="mpop-sec picks">
          <!-- id 156 3-1: 제목은 가운데 라벨창에만 있다 — 높이 맞춤용 빈 자리(ghost)만 둔다 -->
          <div class="mpop-sec-head is-ghost" aria-hidden="true"></div>
          <div class="mpop-picks">${picks}</div>
        </section>

        <section class="mpop-sec best">
          <div class="mpop-sec-head is-ghost" aria-hidden="true"></div>
          <div class="mpop-best">${best || '<div class="mpop-best-row is-empty"><b class="n">표본이 부족해요</b></div>'}</div>
        </section>
      </div>

      <div class="mpop-foot"><b>ESC</b> 또는 바깥 클릭으로 닫기<span>${esc(nick)} 님의 내전 기록</span></div>`;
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

    // id 156 3-2: POINT PICKS·고승률 챔피언 밑에 있던 공백 사각형(.mc-void) 제거
    art.innerHTML = `
      <div class="mpop-top"><span class="mc-kick">MATCH UP</span></div>
      <div class="mpop-body">
        <section class="mpop-hero mpop-vs">
          <img class="mp-vs-crest${open.blue ? '' : ' is-off'}" src="assets/team_blue.png" alt="블루팀">
          <span class="vs-badge">VS</span>
          <img class="mp-vs-crest${open.red ? '' : ' is-off'}" src="assets/team_red.png" alt="레드팀">
        </section>

        <section class="mpop-sec metrics">
          <div class="mpop-sec-head"><h4>6 METRICS</h4></div>
          <div class="mpop-metrics">${rows}</div>
        </section>

        <section class="mpop-sec picks">
          <div class="mpop-sec-head"><h4>POINT PICKS</h4></div>
        </section>

        <section class="mpop-sec best">
          <div class="mpop-sec-head"><h4>고승률 챔피언</h4></div>
        </section>
      </div>
      <div class="mpop-foot"><span>SQUAD MATCHUP</span></div>`;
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

  function render() {
    if (!(S.blue || S.red)) {
      if (S.stage) { S.stage.remove(); S.stage = null; }
      return;
    }
    const stage = ensureStage();
    if (!stage) return;
    const open = { blue: !!S.blue, red: !!S.red };
    stage.innerHTML = '';
    // 3칸 그리드: [블루 칸] [가운데 라벨] [레드 칸] — 한쪽만 열면 반대쪽은 빈 자리
    { const w = S.blue ? buildSide('blue', S.blue.idx) : null;
      if (w) stage.appendChild(w);
      else { const g = document.createElement('div'); g.className = 'mpop-ghost'; g.setAttribute('aria-hidden', 'true'); stage.appendChild(g); } }
    stage.appendChild(buildCenter(open));
    { const w = S.red ? buildSide('red', S.red.idx) : null;
      if (w) stage.appendChild(w);
      else { const g = document.createElement('div'); g.className = 'mpop-ghost'; g.setAttribute('aria-hidden', 'true'); stage.appendChild(g); } }
    // id 178: 팝업 창 자체를 클릭해도 닫힌다(✕·바깥 클릭·ESC 와 동일). 가운데 창 클릭 → 전체 닫기
    stage.onclick = (e) => {
      const w = e.target.closest('.mpop');
      if (!w) return;
      e.stopPropagation();
      if (w.dataset.side === 'center') closeAll();
      else close(w.dataset.side, true);
    };
    layout();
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
  //  오른쪽 패널 — 탭 · 대기실 인원 · 6지표 육각형
  // ═══════════════════════════════════════════════════════════
  function lobbyRows() {
    const rows = (S.snap && Array.isArray(S.snap.lobby)) ? S.snap.lobby.slice() : [];
    rows.sort((a, b) => ((a.internalRank == null ? 99 : a.internalRank) - (b.internalRank == null ? 99 : b.internalRank)));
    return rows;
  }

  // 🎨 id 156 7번: 팀 구분 없이 통합 리스트 · 내부티어 순 · 내부티어+주/부포지션 표기
  function buildLobby() {
    const box = $('#lobbyList');
    if (!box) return;
    const rows = lobbyRows();
    const cnt = $('#lobbyCount');
    if (cnt) cnt.textContent = rows.length + '명 접속';
    const sig = JSON.stringify(rows);
    if (box._sig === sig) return;
    box._sig = sig;
    if (!rows.length) {
      box.innerHTML = '<div class="lobby-empty">대기실에 인원이 없어요</div>';
      return;
    }
    box.innerHTML = rows.map((r) => {
      const [nick, tag] = String(r.name || '대기 중...').split('#');
      const it = r.internalTier || '';
      const mainKey = r.mainPos && POS_SVG[r.mainPos] !== undefined ? r.mainPos : 'NONE';
      const subKey = r.subPos && POS_SVG[r.subPos] !== undefined ? r.subPos : 'NONE';
      const mainLbl = r.mainPosLabel || POS_LABEL[mainKey] || '선택';
      const subLbl = r.subPosLabel || (subKey !== 'NONE' ? POS_LABEL[subKey] : '') || '없음';
      const tierLine = [r.tierLabel || '', r.lp != null ? (r.lp + ' LP') : ''].filter(Boolean).join(' ');
      return `<div class="lobby-row" data-side="${esc(r.side)}" data-idx="${r.idx}" data-name="${esc(r.name)}" role="button" tabindex="0"
                   title="${esc(r.name)} — 눌러서 멤버 팝업 열기">
        <span class="rr-team" aria-hidden="true"></span>
        <span class="rr-inner${it ? '' : ' is-none'}" title="내부티어">${esc(it || '—')}</span>
        <span class="rr-role">${POS_SVG[mainKey] || POS_SVG.NONE}<i class="rr-sub${subKey !== 'NONE' ? '' : ' is-none'}">${POS_SVG[subKey] || ''}</i></span>
        <span class="rr-id">
          <span class="rr-name">${esc(nick)}${tag ? `<span style="color:var(--mut)"> #${esc(tag)}</span>` : ''}</span>
          <span class="rr-meta">${esc(mainLbl)} / ${esc(subLbl)}${tierLine ? ' · ' + esc(tierLine) : ''}</span>
        </span>
        <span class="rr-tier"><b>${esc(POS_LABEL[mainKey] || mainLbl)}</b><i>${r.games ? r.games + '판' : ''}</i></span>
      </div>`;
    }).join('');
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
      const k = Math.max(0.09, Math.min(1, v));
      return hexPoint(i, n, HEX.r * k).map((x) => x.toFixed(1)).join(',');
    }).join(' ');
  }

  // id 177: 평상시에는 10인 평균 정육각형(기준)만, 멤버 hover/클릭 시 그 멤버 폴리곤을 함께
  function drawHex() {
    const svg = $('#radar6');
    if (!svg) return null;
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
    // 축 라벨
    RADAR6.forEach((ax, i) => {
      const [x, y] = hexPoint(i, n, HEX.r + 17);
      const anchor = Math.abs(x - HEX.cx) < 8 ? 'middle' : (x > HEX.cx ? 'start' : 'end');
      g += `<text x="${x.toFixed(1)}" y="${y.toFixed(1)}" fill="var(--sub)" font-size="8.4" font-weight="700" text-anchor="${anchor}" dominant-baseline="middle" font-family="'Squad Tech','Squad Kr',sans-serif">${ax.label}</text>`;
    });

    const avg = allMetrics();
    const cand = S.radarHover || S.radarPick;
    const sel = cand && S.snap && S.snap.members && S.snap.members[cand] ? cand : null;
    const selM = sel ? (S.snap.members[sel].metrics || {}) : null;
    // 축별 스케일 — 10인 평균·선택 멤버 중 큰 쪽이 링의 82%에 닿도록(값이 없는 축은 0)
    const axisMax = RADAR6.map((ax) => {
      const a = hasNum(avg[ax.k]) ? Math.abs(avg[ax.k]) : 0;
      const b = selM && hasNum(selM[ax.k]) ? Math.abs(selM[ax.k]) : 0;
      const m = Math.max(a, b) * 1.22;
      return m || ax.max;
    });
    const navg = RADAR6.map((ax, i) => (hasNum(avg[ax.k]) ? Math.min(1, Math.abs(avg[ax.k]) / axisMax[i]) : 0));
    g += `<polygon class="radar-shape radar-blue radar-avg rx-fill" data-series="avg" points="${hexShape(navg)}"><title>${esc(metricsTip('10인 평균', avg))}</title></polygon>`;
    let nsel = null;
    if (sel) {
      nsel = RADAR6.map((ax, i) => (hasNum(selM[ax.k]) ? Math.min(1, Math.abs(selM[ax.k]) / axisMax[i]) : 0));
      g += `<polygon class="radar-shape radar-red radar-picked rx-fill" data-series="member" data-name="${esc(sel)}" points="${hexShape(nsel)}"><title>${esc(metricsTip(sel, selM))}</title></polygon>`;
    }
    svg.innerHTML = g;
    svg.dataset.sel = sel || '';
    const hint = $('#radar6Hint');
    if (hint) {
      const txt = sel
        ? `선택: ${sel} — 노랑 10인 평균 · 보라 선택 멤버`
        : '멤버에 마우스를 올리거나 클릭하면 개인 레이더가 표시돼요 · 노랑 10인 평균 대비';
      if (hint.textContent !== txt) hint.textContent = txt;
    }
    return { avg: navg, sel: nsel, rawAvg: avg, rawSel: selM, axisMax, selName: sel };
  }

  function setRadarHover(name) {
    if (S.radarHover === name) return;
    S.radarHover = name || null;
    drawHex();
  }

  function setTab(view) {
    const v = view === 'lobby' ? 'lobby' : (view === 'ghost' ? 'ghost' : 'synergy');
    if (S.view === v && !S.collapsed) {
      // id 182-1: 활성 탭을 한 번 더 클릭하면 내용을 접어 뒷배경만 보이게(토글)
      S.collapsed = true; applyTabView(); return;
    }
    S.view = v;
    S.collapsed = false;
    applyTabView();
  }

  function applyTabView() {
    $$('#sideTabs .side-tab').forEach((b) => {
      const on = b.dataset.view === S.view;
      b.classList.toggle('on', on && !S.collapsed);
      b.setAttribute('aria-selected', on && !S.collapsed ? 'true' : 'false');
    });
    const views = { lobby: $('#viewLobby'), synergy: $('#viewSynergy'), ghost: $('#viewGhost') };
    Object.keys(views).forEach((k) => { if (views[k]) views[k].hidden = S.collapsed || S.view !== k; });
    const side = $('#side');
    if (side) side.classList.toggle('is-collapsed', !!S.collapsed);
    if (S.collapsed) return;
    if (S.view === 'lobby') { buildLobby(); drawHex(); }
    if (S.view === 'ghost') renderGhost(S.snap && S.snap.ghost);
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

  function renderGhost(g) {
    const box = $('#ghostPanel');
    if (!box) return;
    if (!g || g.ready === false) {
      const txt = (g && g.note) || '밴픽 화면에서 상대 5명이 확정되면 추천이 표시됩니다.';
      const sig = 'none:' + txt;
      if (box._sig === sig) return;
      box._sig = sig;
      box.innerHTML = `<div class="gh-empty"><span class="gh-mark" aria-hidden="true">👻</span><b>고스트밴픽왕</b>`
        + `<span class="gp-pro">스해분PRO</span><p>${esc(txt)}</p></div>`;
      return;
    }
    const mode = S.gtab || g.mode || 'ban';
    const cat = S.gcat === 'pos' || S.gcat === 'member' ? S.gcat : 'all';
    const pos = S.gpos || 'ALL';
    const mem = S.gmem || '';
    const enemies = ghostEnemies(g);
    const sig = JSON.stringify([g, mode, cat, pos, mem, enemies]);
    if (box._sig === sig) return;
    box._sig = sig;
    const base = mode === 'pick' ? (g.picks || []) : (g.bans || []);
    let cards = base;
    if (cat === 'pos' && pos !== 'ALL') cards = base.filter((c) => String(c.pos || '').toUpperCase() === pos);
    if (cat === 'member' && mem) cards = base.filter((c) => String(c.target || '') === mem);
    const obj = (g.objective || {})[mode] || '';
    const cardHtml = (c) => {
      const r = Number(c.rank) || 1;
      const posLbl = POS_LABEL[String(c.pos || '').toUpperCase()] || '';
      const catTags = (posLbl ? `<span class="tg cat">${esc(posLbl)}</span>` : '')
        + (c.target ? `<span class="tg vs">vs ${esc(c.target)}</span>` : '');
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
      return `<button class="gp-chip${mem === e.name ? ' is-on' : ''}" type="button" data-gmem="${esc(e.name || '')}" title="${esc(e.name || '')}">${esc(lbl)}</button>`;
    }).join('');
    const filterLabel = cat === 'pos'
      ? ('포지션별 · ' + ((GP_POS.find((p) => p.k === pos) || {}).l || '전체'))
      : (cat === 'member' ? ('적팀 멤버별 · ' + (mem ? mem.split('#')[0] : '전체')) : '전체');
    box.innerHTML = `
      <header class="gh-head">
        <span class="gh-mark" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M5 20V11a7 7 0 0 1 14 0v9l-2.4-2-2.3 2-2.3-2-2.3 2L7.4 18 5 20z"/><circle cx="9.4" cy="10.6" r="1.15"/><circle cx="14.6" cy="10.6" r="1.15"/><path d="M10.6 14.4h2.8"/></svg></span>
        <b class="gh-title">${esc(g.title || '고스트밴픽왕')}</b>
        <span class="gp-pro">스해분PRO</span>
        <span class="gh-meta">${esc(g.meta || '')}</span>
      </header>
      <div class="gp-tabs" role="tablist" aria-label="추천 종류">
        <button class="gp-tab${mode === 'ban' ? ' is-on' : ''}" type="button" data-gtab="ban" role="tab" aria-selected="${mode === 'ban'}">밴 추천<span class="gp-n">${(g.bans || []).length}</span></button>
        <button class="gp-tab${mode === 'pick' ? ' is-on' : ''}" type="button" data-gtab="pick" role="tab" aria-selected="${mode === 'pick'}">픽 추천<span class="gp-n">${(g.picks || []).length}</span></button>
        ${g.remainingBans != null ? `<span class="gp-turn">남은 밴 <b>${esc(g.remainingBans)}</b></span>` : ''}
      </div>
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
        ${cards.map(cardHtml).join('') || '<div class="gh-empty"><p>이 기준에 맞는 추천이 없어요</p></div>'}
        ${(mode === 'ban' && nb) ? `<p class="gp-noban">🚫 <b>${esc(nb.champ)}</b> — ${esc(nb.why || '')}</p>` : ''}
      </div>
      <footer class="gh-foot">
        <span class="conf high">상</span><span class="conf mid">중</span><span class="conf low">하</span>
        <em>확신도 = 표본 수 · Top1 격차 · 근거 일치도</em>
        ${g.logId ? `<span class="gh-log">로그 #${esc(g.logId)}</span>` : ''}
      </footer>`;
  }

  // ═══════════════════════════════════════════════════════════
  //  그래프 확대 모달 (더블클릭)
  // ═══════════════════════════════════════════════════════════
  function graphConfig(kind) {
    if (kind === 'hex') {
      // id 177: 10인 평균(노랑) + 선택 멤버(보라) — 선택 없으면 평균만
      const hex = drawHex() || {};
      const avg = hex.rawAvg || {};
      const selM = hex.rawSel || null;
      const scale = hex.axisMax || RADAR6.map((ax) => ax.max);
      const val = (i, v) => (hasNum(v) ? Math.min(1, Math.abs(v) / scale[i]) : 0);
      return {
        title: '6지표 레이더 · 확대' + (hex.selName ? ' — ' + hex.selName : ''),
        axes: RADAR6.map((ax) => ({ label: ax.label, sub: ax.sub })),
        blue: RADAR6.map((ax, i) => val(i, avg[ax.k])),
        red: RADAR6.map((ax, i) => (selM && hasNum(selM[ax.k]) ? val(i, selM[ax.k]) : 0)),
        blueText: RADAR6.map((ax) => fmtMetric(ax.k, avg[ax.k])),
        redText: RADAR6.map((ax) => (selM ? fmtMetric(ax.k, selM[ax.k]) : null)),
        hasRed: !!selM,
      };
    }
    const radar = (S.snap && S.snap.radar) || {};
    const labels = radar.labels || ['탑', '정글', '미드', '원딜', '서폿'];
    const max = radar.max || 12;
    return {
      title: '라인 전투력 · 확대',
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
      const k = Math.max(0.06, Math.min(1, v || 0));
      return pt(i, R * k).map((x) => x.toFixed(1)).join(',');
    }).join(' ');
    g += cfg.hasRed !== false ? `<polygon class="gm-r" points="${shape(cfg.red)}"></polygon>` : '';
    g += `<polygon class="gm-b" points="${shape(cfg.blue)}"></polygon>`;
    // 눈금(%)·축 라벨은 도형 위에 올려 항상 읽히게
    [0.25, 0.5, 0.75, 1].forEach((k) => {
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

  function openGraphModal(kind) {
    const modal = $('#graphModal');
    if (!modal) return false;
    const cfg = graphConfig(kind === 'hex' ? 'hex' : 'pent');
    $('#graphModalTitle').textContent = cfg.title;
    const la = $('#gmLegA'); const lb = $('#gmLegB');
    if (la) la.textContent = kind === 'hex' ? '10인 평균' : '블루';
    if (lb) lb.textContent = kind === 'hex' ? '선택 멤버' : '레드';
    const body = $('.gmodal-body', modal);
    body.innerHTML = graphSvg(cfg) + graphTable(cfg);
    modal.hidden = false;
    S.modalKind = kind;
    window.dispatchEvent(new CustomEvent('mpop:graph', { detail: { kind } }));
    return true;
  }
  function closeGraphModal() {
    const modal = $('#graphModal');
    if (modal) modal.hidden = true;
    S.modalKind = null;
  }

  // ═══════════════════════════════════════════════════════════
  //  상태 반영 — app.js 의 'squad:state' 이벤트
  // ═══════════════════════════════════════════════════════════
  function applyState(snap) {
    if (!snap || snap.ok === false) return;
    S.snap = snap;
    const names = new Set((snap.lobby || []).map((r) => r.name));
    if (S.radarPick && !names.has(S.radarPick)) S.radarPick = null;
    if (S.radarHover && !names.has(S.radarHover)) S.radarHover = null;
    const sig = JSON.stringify([
      snap.members || null, snap.lobby || null, snap.radar || null, snap.ghost || null,
      (snap.teams && snap.teams.blue && snap.teams.blue.slots || []).map((s) => s && (s.name || '')),
      (snap.teams && snap.teams.red && snap.teams.red.slots || []).map((s) => s && (s.name || '')),
    ]);
    const changed = sig !== S.sig;
    S.sig = sig;
    bind();
    if (!changed) return;
    if (S.blue || S.red) render();
    buildLobby();
    drawHex();
    renderGhost(S.snap && S.snap.ghost);
    if (S.modalKind) openGraphModal(S.modalKind);
  }

  // ═══════════════════════════════════════════════════════════
  //  이벤트
  // ═══════════════════════════════════════════════════════════
  function bind() {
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

    const list = $('#lobbyList');
    if (list && !list._bound) {
      list._bound = true;
      list.addEventListener('click', (e) => {
        const row = e.target.closest('.lobby-row');
        if (!row) return;
        // id 177: 클릭한 멤버를 레이더에 고정 표시 + 멤버 팝업 열기
        S.radarPick = row.dataset.name || null;
        drawHex();
        open(row.dataset.side, Number(row.dataset.idx));
      });
      list.addEventListener('mouseover', (e) => {
        const row = e.target.closest('.lobby-row');
        if (row) setRadarHover(row.dataset.name || null);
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
          S.radarPick = row.dataset.name || null;
          drawHex();
          open(row.dataset.side, Number(row.dataset.idx));
        }
      });
    }

    // 하단 그래프 더블클릭 → 확대 (요청 130)
    const r6 = $('#radar6Card');
    if (r6 && !r6._bound) { r6._bound = true; r6.addEventListener('dblclick', () => openGraphModal('hex')); }
    const r5 = $('#radarCard');
    if (r5 && !r5._bound) { r5._bound = true; r5.addEventListener('dblclick', () => openGraphModal('pent')); }
    const exp = $('#radar6Expand');
    if (exp && !exp._bound) { exp._bound = true; exp.addEventListener('click', () => openGraphModal('hex')); }

    const gp = $('#ghostPanel');
    if (gp && !gp._bound) {
      gp._bound = true;
      gp.addEventListener('click', (e) => {
        const gt = e.target.closest('[data-gtab]');
        if (gt) { S.gtab = gt.dataset.gtab === 'pick' ? 'pick' : 'ban'; renderGhost(S.snap && S.snap.ghost); return; }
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
    }

    const gm = $('#graphModal');
    if (gm && !gm._bound) {
      gm._bound = true;
      gm.addEventListener('click', (e) => {
        if (e.target === gm || e.target.closest('#graphModalClose')) closeGraphModal();
      });
    }

    if (!window._mpopKeys) {
      window._mpopKeys = true;
      document.addEventListener('keydown', (e) => {
        if (e.key !== 'Escape') return;
        if (S.modalKind) { closeGraphModal(); return; }
        if (S.blue || S.red) closeAll();
      });
      document.addEventListener('click', (e) => {
        if (!(S.blue || S.red)) return;
        if (e.target.closest('.mpop') || e.target.closest('.slot') || e.target.closest('.lobby-row')) return;
        if (e.target.closest('#sideTabs') || e.target.closest('#viewLobby') || e.target.closest('#viewSynergy')) return;
        if (e.target.closest('#graphModal')) return;
        closeAll();
      });
      window.addEventListener('resize', () => layout());
    }
  }

  window.addEventListener('squad:state', (e) => applyState(e && e.detail));

  window.__mpop = {
    open, close, closeAll, setTab, openGraphModal, closeGraphModal, drawHex, buildLobby, applyState,
    renderGhost, setGhostTab: (t) => { S.gtab = t === 'pick' ? 'pick' : 'ban'; renderGhost(S.snap && S.snap.ghost); },
    state: () => ({
      blue: S.blue && S.blue.idx,
      red: S.red && S.red.idx,
      mode: S.stage ? S.stage.dataset.mode : null,
      windows: S.stage ? $$('.mpop', S.stage).length : 0,
      view: S.view,
      collapsed: !!S.collapsed,
      modal: S.modalKind || null,
      gcat: S.gcat, gpos: S.gpos, gmem: S.gmem,
      radarSel: (S.radarHover || S.radarPick) || null,
      radarPick: S.radarPick || null,
    }),
  };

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
  setTimeout(buildLobby, 200);
  setTimeout(drawHex, 200);
})();

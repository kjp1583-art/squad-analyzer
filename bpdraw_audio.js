/* bpdraw_audio.js — 혈압 레이스 추첨 BGM + 효과음 (전부 Web Audio 합성 · 외부 음원 없음 · 저작권 걱정 없음)
 *
 * 전역 BPAudio:
 *   unlock()            첫 클릭에서 부른다(그 전에는 AudioContext 를 만들지 않는다)
 *   bgm(on)             레이스 BGM 켜기/끄기(140BPM 신스 루프 · 4마디 화음 진행)
 *   heat(0..1)          긴장도 — 마지막 바퀴로 갈수록 하이햇이 촘촘해지고 필터가 열린다
 *   duck(sec)           컷씬 동안 BGM 을 낮춘다
 *   sfx(name)           count go warn cannon bolt hole spit banana slip warp ice rocket boom magnet
 *                       ult meteor flip dragon crown zero finish first win
 *   setMuted(b) · muted()
 */
(function (global) {
  'use strict';
  var AC = global.AudioContext || global.webkitAudioContext;
  var ctx = null, master = null, bgmBus = null, sfxBus = null, duckG = null, lp = null, nbuf = null;
  var mutedF = false, playing = false, heatV = 0, nextT = 0, step = 0, timer = 0;
  try { mutedF = global.localStorage && localStorage.getItem('bp_mute') === '1'; } catch (e) { }
  var BPM = 140, S16 = 60 / BPM / 4;
  function mtof(m) { return 440 * Math.pow(2, (m - 69) / 12); }

  function init() {
    if (ctx || !AC) return !!ctx;
    try { ctx = new AC(); } catch (e) { return false; }
    master = ctx.createGain(); master.gain.value = mutedF ? 0 : 0.8;
    var comp = ctx.createDynamicsCompressor(); comp.threshold.value = -14; comp.ratio.value = 4;
    master.connect(comp); comp.connect(ctx.destination);
    bgmBus = ctx.createGain(); bgmBus.gain.value = 0.42;
    duckG = ctx.createGain(); duckG.gain.value = 1;
    lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 2400; lp.Q.value = 0.8;
    bgmBus.connect(lp); lp.connect(duckG); duckG.connect(master);
    sfxBus = ctx.createGain(); sfxBus.gain.value = 0.9; sfxBus.connect(master);
    var n = ctx.sampleRate * 1.5; nbuf = ctx.createBuffer(1, n, ctx.sampleRate);
    var d = nbuf.getChannelData(0); for (var i = 0; i < n; i++) d[i] = Math.random() * 2 - 1;
    document.addEventListener('visibilitychange', function () { if (!ctx) return; if (document.hidden) ctx.suspend(); else ctx.resume(); });
    return true;
  }

  /* ---------- 소리 조각 ---------- */
  function env(g, t, a, peak, dec, end) {
    g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(peak, t + a);
    g.gain.exponentialRampToValueAtTime(0.0001, t + a + dec); if (end) end(t + a + dec + 0.05);
  }
  function tone(bus, type, f0, f1, t, dur, vol, a) {
    var o = ctx.createOscillator(), g = ctx.createGain(); o.type = type;
    o.frequency.setValueAtTime(f0, t); if (f1 && f1 !== f0) o.frequency.exponentialRampToValueAtTime(f1, t + dur);
    o.connect(g); g.connect(bus); o.start(t); env(g, t, a || 0.005, vol, dur, function (e) { o.stop(e); });
    return o;
  }
  function noise(bus, t, dur, vol, ftype, f0, f1, q, a) {
    var s = ctx.createBufferSource(); s.buffer = nbuf; s.loop = true;
    var f = ctx.createBiquadFilter(); f.type = ftype || 'bandpass'; f.frequency.setValueAtTime(f0 || 1000, t);
    if (f1) f.frequency.exponentialRampToValueAtTime(f1, t + dur); f.Q.value = q || 1;
    var g = ctx.createGain(); s.connect(f); f.connect(g); g.connect(bus);
    s.start(t, Math.random()); env(g, t, a || 0.004, vol, dur, function (e) { s.stop(e); });
  }

  /* ---------- BGM: 140BPM · Am-F-C-G · 킥/클랩/햇/베이스/아르페지오/패드 ---------- */
  var PROG = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]];   // Am F C G
  var BASS = [45, 41, 36, 43];
  var ARP = [0, 1, 2, 1, 0, 2, 1, 2];
  function bar16(t, st) {
    var b = Math.floor(st / 16) % 4, s = st % 16, ch = PROG[b], h = heatV;
    if (s % 4 === 0) { tone(bgmBus, 'sine', 150, 42, t, 0.22, 0.9); }                       // 킥
    if (s === 4 || s === 12) noise(bgmBus, t, 0.14, 0.35, 'bandpass', 1800, 900, 0.9);     // 클랩
    if (s % 2 === 0 || h > 0.55) noise(bgmBus, t, 0.035, (s % 4 === 2 ? 0.16 : 0.08) * (0.6 + h), 'highpass', 7000, 0, 0.7); // 햇
    if (s % 2 === 0) { var bn = BASS[b] + (s % 8 === 6 ? 12 : 0); tone(bgmBus, 'sawtooth', mtof(bn), 0, t, S16 * 1.7, 0.16); }
    if (h > 0.25 || s % 2 === 0) { var nn = ch[ARP[s % 8]] + 12 + (s >= 8 && h > 0.6 ? 12 : 0); tone(bgmBus, 'square', mtof(nn), 0, t, S16 * 0.9, 0.05 + 0.04 * h); }
    if (s === 0) for (var i = 0; i < 3; i++) tone(bgmBus, 'triangle', mtof(ch[i]), 0, t, S16 * 15, 0.05, 0.08);
  }
  function pump() {
    if (!ctx || !playing) return;
    var ahead = ctx.currentTime + 0.25;
    while (nextT < ahead) { bar16(nextT, step); step++; nextT += S16; }
    lp.frequency.setTargetAtTime(1400 + 4200 * heatV, ctx.currentTime, 0.4);
  }

  /* ---------- 효과음 ---------- */
  var FX = {
    count: function (t) { tone(sfxBus, 'square', 660, 0, t, 0.12, 0.25); },
    go: function (t) { tone(sfxBus, 'square', 1320, 0, t, 0.35, 0.28); tone(sfxBus, 'square', 990, 0, t, 0.35, 0.18); noise(sfxBus, t, 0.8, 0.25, 'bandpass', 1200, 3000, 0.6, 0.05); },
    warn: function (t) { tone(sfxBus, 'square', 880, 0, t, 0.06, 0.05); tone(sfxBus, 'square', 880, 0, t + 0.14, 0.06, 0.05); },
    cannon: function (t) { tone(sfxBus, 'sine', 120, 35, t, 0.35, 0.8); noise(sfxBus, t, 0.3, 0.45, 'lowpass', 1600, 200, 0.7); },
    bolt: function (t) { for (var i = 0; i < 4; i++) noise(sfxBus, t + i * 0.05, 0.08, 0.5, 'highpass', 2500, 0, 0.5); tone(sfxBus, 'sawtooth', 1800, 80, t, 0.4, 0.22); },
    hole: function (t) { tone(sfxBus, 'sine', 420, 40, t, 1.1, 0.5, 0.05); noise(sfxBus, t, 1.1, 0.25, 'bandpass', 1800, 120, 2, 0.1); },
    spit: function (t) { tone(sfxBus, 'sine', 120, 900, t, 0.18, 0.3); },
    banana: function (t) { for (var i = 0; i < 4; i++) tone(sfxBus, 'triangle', 500 + i * 120, 0, t + i * 0.06, 0.08, 0.18); },
    slip: function (t) { tone(sfxBus, 'triangle', 900, 160, t, 0.25, 0.25); },
    warp: function (t) { tone(sfxBus, 'sine', 200, 2400, t, 0.35, 0.3); tone(sfxBus, 'sine', 2400, 300, t + 0.3, 0.3, 0.25); },
    ice: function (t) { for (var i = 0; i < 7; i++) tone(sfxBus, 'sine', 2000 + Math.random() * 2400, 0, t + i * 0.045, 0.3, 0.09); noise(sfxBus, t, 0.6, 0.15, 'highpass', 6000, 0, 0.5); },
    rocket: function (t) { noise(sfxBus, t, 0.9, 0.35, 'bandpass', 300, 3000, 0.8, 0.08); },
    boom: function (t) { tone(sfxBus, 'sine', 90, 30, t, 0.5, 0.8); noise(sfxBus, t, 0.6, 0.55, 'lowpass', 3000, 150, 0.6); },
    magnet: function (t) { var o = tone(sfxBus, 'sawtooth', 110, 0, t, 0.7, 0.18, 0.03); var l = ctx.createOscillator(), lg = ctx.createGain(); l.frequency.value = 14; lg.gain.value = 40; l.connect(lg); lg.connect(o.frequency); l.start(t); l.stop(t + 0.8); },
    ult: function (t) {   // 컷씬 시작: 정적 → 상승 → 쾅
      noise(sfxBus, t, 1.6, 0.35, 'bandpass', 200, 5000, 1.2, 1.2); tone(sfxBus, 'sawtooth', 110, 880, t, 1.6, 0.12, 1.0);
      tone(sfxBus, 'sine', 70, 30, t + 0.35, 0.9, 0.9); noise(sfxBus, t + 0.35, 0.5, 0.45, 'lowpass', 2500, 200, 0.6);
      [0, 4, 7, 12].forEach(function (s, i) { tone(sfxBus, 'square', mtof(69 + s), 0, t + 0.45 + i * 0.07, 0.4, 0.08); });
    },
    meteor: function (t) { noise(sfxBus, t, 0.5, 0.5, 'bandpass', 4000, 300, 0.8, 0.3); FX.boom(t + 0.25); FX.boom(t + 0.4); },
    flip: function (t) { tone(sfxBus, 'sine', 1600, 120, t, 0.5, 0.35); tone(sfxBus, 'sine', 120, 1600, t + 0.35, 0.5, 0.35); },
    dragon: function (t) { noise(sfxBus, t, 1.4, 0.6, 'lowpass', 600, 2400, 0.5, 0.15); tone(sfxBus, 'sawtooth', 90, 55, t, 1.2, 0.25, 0.1); },
    crown: function (t) { [0, 4, 7, 12, 16].forEach(function (s, i) { tone(sfxBus, 'triangle', mtof(72 + s), 0, t + i * 0.08, 0.5, 0.2); }); },
    zero: function (t) { tone(sfxBus, 'sine', 880, 55, t, 1.2, 0.3); for (var i = 0; i < 5; i++) tone(sfxBus, 'square', 2200, 0, t + 0.25 + i * 0.22, 0.03, 0.08); },
    finish: function (t) { tone(sfxBus, 'triangle', 1320, 0, t, 0.18, 0.12); },
    first: function (t) { [0, 4, 7].forEach(function (s, i) { tone(sfxBus, 'square', mtof(76 + s), 0, t + i * 0.09, 0.3, 0.14); }); noise(sfxBus, t, 1.8, 0.2, 'bandpass', 900, 1400, 0.4, 0.3); },
    win: function (t) {
      [[72, 0], [76, 0.14], [79, 0.28], [84, 0.42], [79, 0.62], [84, 0.76]].forEach(function (n) { tone(sfxBus, 'square', mtof(n[0]), 0, t + n[1], 0.32, 0.16); tone(sfxBus, 'triangle', mtof(n[0] - 12), 0, t + n[1], 0.32, 0.18); });
      noise(sfxBus, t, 2.6, 0.3, 'bandpass', 800, 1500, 0.35, 0.4);   // 함성
    }
  };

  var last = {};
  global.BPAudio = {
    unlock: function () { if (!init()) return; if (ctx.state === 'suspended') ctx.resume(); },
    bgm: function (on) {
      if (!init()) return;
      if (on && !playing) { playing = true; step = 0; nextT = ctx.currentTime + 0.08; pump(); timer = setInterval(pump, 90); }
      else if (!on && playing) { playing = false; clearInterval(timer); }
    },
    heat: function (v) { heatV = Math.max(0, Math.min(1, v || 0)); },
    duck: function (sec) { if (!ctx) return; var t = ctx.currentTime; duckG.gain.cancelScheduledValues(t); duckG.gain.setTargetAtTime(0.18, t, 0.05); duckG.gain.setTargetAtTime(1, t + (sec || 2), 0.25); },
    sfx: function (name) {
      if (!ctx || mutedF || !FX[name]) return;
      var now = ctx.currentTime; if (last[name] && now - last[name] < 0.07) return; last[name] = now;   // 같은 소리 겹침 방지
      try { FX[name](now + 0.01); } catch (e) { }
    },
    setMuted: function (b) { mutedF = !!b; try { localStorage.setItem('bp_mute', mutedF ? '1' : '0'); } catch (e) { } if (master) master.gain.setTargetAtTime(mutedF ? 0 : 0.8, ctx.currentTime, 0.05); },
    muted: function () { return mutedF; }
  };
})(typeof window !== 'undefined' ? window : this);

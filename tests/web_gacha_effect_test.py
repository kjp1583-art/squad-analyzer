# -*- coding: utf-8 -*-
"""✨ 뽑기 한정 이펙트 시험 — 개인 전적창 머리 카드 연출 (2026-11-30 사장님
   「십이귀월 되면 얻는 이펙트효과같은것도 뽑기에 추가해줘」)

실제 index.html 을 합성 시트로 열고 GACHA_EQ(공개 장착 목록)를 직접 세워 확인한다.
합성 시트의 가짜 닉네임만 쓴다 — 실제 클랜원 닉네임은 넣지 않는다.

  A 이펙트 5종 — ge-prof ge-* 클래스 · 후광 링(.ge-halo) · 회전 빛살(.ge-rays) · 큰 글씨(.ge-kj)
    · 상승 입자 12개 · 입장 섬광(.ge-flash) · 이름 빛남 · 테마 테두리색
  B 이펙트가 없으면 예전 그대로 — 상현은 kz-up, 연출은 kzp-fx 하나뿐
  C 상현인데 이펙트를 끼면 이펙트가 이긴다(빙결 월광) → 빼면 상현 연출로 돌아온다
  D 일반 클랜원 — 상현/하현이 아니어도 이펙트만으로 연출이 붙는다
  E '동작 줄이기'면 테두리·빛살·입자·섬광이 전부 멈춘다
  F 뽑기 팝업 — 보유 이펙트 수 · 「이펙트 끄기」 카드 · 확률표 이펙트 줄 · 테마 미리보기
  G 페이지 오류 0 · 가로 넘침 0

  LD_LIBRARY_PATH=/workspace/work/pwlibs/root/usr/lib/x86_64-linux-gnu python3 tests/web_gacha_effect_test.py
"""
import asyncio, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'web_replay'))
import replay as R
from web_kisatsu_recent_test import build_xlsx, CAST_A

SANGHYUN_1 = '상현01#T'
PLAIN = '최근강자#T'

# 이펙트 키 -> (CSS 클래스, 카드 큰 글씨, 테두리 rgb)
THEMES = {
    'ge_sakura':   ('ge-sakura',   '櫻', '255, 150, 195'),
    'ge_frost':    ('ge-frost',    '霜', '168, 224, 255'),
    'ge_thunder':  ('ge-thunder',  '雷', '190, 150, 255'),
    'ge_ember':    ('ge-ember',    '焰', '255, 96, 72'),
    'ge_radiance': ('ge-radiance', '聖', '255, 205, 110'),
}

# 공개 장착 목록을 직접 세운다(e = 이펙트 키) — gachaEqLoad 는 네트워크를 타므로 막는다
SET = r"""((nm, e)=>{
  window.gachaEqLoad = function(){ return Promise.resolve(); };
  GACHA_EQ = new Map([[tnorm(nm), {b: '', t: '', e: e}]]);
  GACHA_EQ_AT = Date.now(); GACHA_EQ_PAINTED = 0;
})"""

PROF = r"""((nm)=>{
  go('player', nm);
  const c=document.querySelector('.card.kz-prof');
  if(!c) return {ok:false};
  const cs=getComputedStyle(c), fx=c.querySelector('.ge-fx'), rays=c.querySelector('.ge-rays'),
        halo=c.querySelector('.ge-halo'), kj=c.querySelector('.ge-kj'), nmEl=c.querySelector('.pname');
  const fl=c.querySelector('.ge-flash');
  return {ok:true, cls:c.className, border:cs.borderColor, anim:cs.animationName,
    fx:!!fx, fxBg:fx?getComputedStyle(fx).backgroundImage:'',
    rays:!!rays, raysBg:rays?getComputedStyle(rays).backgroundImage:'', raysAnim:rays?getComputedStyle(rays).animationName:'',
    halo:!!halo, haloBorder:halo?getComputedStyle(halo).borderTopColor:'',
    kj:kj?kj.textContent:'', kjColor:kj?getComputedStyle(kj).color:'',
    kzKj:(c.querySelector('.kzp-kj')||{}).textContent||'',
    flash:!!fl, flashAnim:fl?getComputedStyle(fl).animationName:'',
    particles:c.querySelectorAll('.ge-fx i').length,
    partAnim:(c.querySelector('.ge-fx i')?getComputedStyle(c.querySelector('.ge-fx i')).animationName:''),
    nameShadow:nmEl?getComputedStyle(nmEl).textShadow:'',
    kzp:!!c.querySelector('.kzp-fx'), kzpFlash:!!c.querySelector('.kzp-flash'),
    overflow:{sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth}};
})"""

MODAL = r"""(()=>{
  const pool = [
    ...GACHA_BORDERS.map(x=>({kind:"border", key:x.k, name:x.n, tier:x.tier, emoji:"🖼️", odds:5, refund:6, desc:x.d})),
    ...GACHA_TITLES.map(x=>({kind:"title",  key:x.k, name:x.n, tier:x.tier, emoji:x.e, odds:3, refund:6, desc:"한정 칭호"})),
    ...GACHA_EFFECTS.map(x=>({kind:"effect",key:x.k, name:x.n, tier:x.tier, emoji:"✨", odds:3, refund:6, desc:x.d})),
    {kind:"pts", key:"p3", name:"3P", tier:"포인트", emoji:"💰", odds:40, pts:3, desc:""}
  ];
  GACHA.open = true; GACHA.name = "상현01#T"; GACHA.me = "상현01#T"; GACHA.note = ""; GACHA.err = "";
  GACHA.pool = pool;
  GACHA.st = {ok:true, pts:250, cost:{1:10,5:45},
    have:{border:["gb_neon"], title:["gt_star"], effect:["ge_frost","ge_radiance"]},
    equip:{border:"gb_neon", title:"gt_star", effect:"ge_frost"},
    equip_name:{border:"네온 사이버", title:"🌌 별을 뽑는 자", effect:"빙결 월광"},
    rolls:12, total_border:5, total_title:8, total_effect:5, pool:pool};
  gachaPaint();
  const host=document.querySelector('#gachaModal');
  const txt=host.textContent.replace(/\s+/g,' ');
  const odds=[...host.querySelectorAll('.gcm-odds tbody tr')].map(tr=>tr.textContent.replace(/\s+/g,' ').trim());
  const eqBtns=[...host.querySelectorAll('.gpv .eq')].map(b=>b.getAttribute('onclick')||'');
  const offBtn=[...host.querySelectorAll('.gpv')].find(b=>/이펙트 끄기/.test(b.textContent));
  const r={ok:true, txt:txt, odds:odds,
    pfxs:[...host.querySelectorAll('.gpv .pp.pfx')].map(e=>e.className),
    eqBtns:eqBtns,
    offOnclick: offBtn? (offBtn.getAttribute('onclick')||'') : null,
    hasEquipEffectBadge: /✨ 빙결 월광/.test(txt),
    preview: gachaPreview("effect","ge_ember")};
  gachaClose();
  return r;
})()"""

fails = []
def ok(c, m):
    print(('  ok   ' if c else '  FAIL ') + m)
    if not c: fails.append(m)


async def main():
    with tempfile.TemporaryDirectory() as td:
        x = os.path.join(td, 's.xlsx'); build_xlsx(x, CAST_A)

        async def scene(pg):
            o = {}
            await pg.evaluate("()=>{try{localStorage.setItem('sgg_welcome_off','1')}catch(e){}}")
            await pg.evaluate("()=>go('home')"); await pg.wait_for_timeout(900)
            o['hasFn'] = await pg.evaluate("()=>[typeof gachaEffectOf, typeof gachaEffectCls, typeof gachaPreview, typeof GACHA_EF]")
            # A — 이펙트 5종 (상현인 사람에게 끼워 kz 연출이 확실히 덮이는지까지 본다)
            o['eff'] = {}
            for k in THEMES:
                await pg.evaluate(SET + "('" + SANGHYUN_1 + "','" + k + "')")
                o['eff'][k] = await pg.evaluate(PROF + "('" + SANGHYUN_1 + "')")
            # B — 이펙트 없음(예전 그대로)
            await pg.evaluate(SET + "('" + SANGHYUN_1 + "','')")
            o['none'] = await pg.evaluate(PROF + "('" + SANGHYUN_1 + "')")
            # C — 이펙트를 빼면 상현 연출 복귀
            await pg.evaluate(SET + "('" + SANGHYUN_1 + "','ge_frost')")
            o['back_in'] = await pg.evaluate(PROF + "('" + SANGHYUN_1 + "')")
            await pg.evaluate(SET + "('" + SANGHYUN_1 + "','')")
            o['back_out'] = await pg.evaluate(PROF + "('" + SANGHYUN_1 + "')")
            # D — 일반 클랜원에게 이펙트만
            await pg.evaluate(SET + "('" + PLAIN + "','ge_radiance')")
            o['plain'] = await pg.evaluate(PROF + "('" + PLAIN + "')")
            # E — 동작 줄이기
            await pg.emulate_media(reduced_motion='reduce'); await pg.wait_for_timeout(200)
            await pg.evaluate(SET + "('" + SANGHYUN_1 + "','ge_thunder')")
            o['rm'] = await pg.evaluate(PROF + "('" + SANGHYUN_1 + "')")
            await pg.emulate_media(reduced_motion='no-preference'); await pg.wait_for_timeout(200)
            # F — 뽑기 팝업
            o['modal'] = await pg.evaluate(MODAL)
            return o

        res = await R.replay(os.path.join(HERE, '..', 'index.html'), xlsx=x, now='2026-11-27T10:00:00',
                             cats=('rift',), shots=False, quiet=True, viewport=(1280, 900), after=scene, timeout_s=300)
    o, log = res['after'], res['meta']['log']
    print('  함수:', o['hasFn'])

    ok(o['hasFn'] == ['function', 'function', 'function', 'object'], 'A 이펙트 도우미·상품 표가 실려 있다')

    for k, (cls, kj, rgb) in THEMES.items():
        p = o['eff'][k]
        ok(p['ok'] and 'ge-prof' in p['cls'] and cls in p['cls'], 'A %s 카드 클래스 %s' % (k, p['ok'] and p['cls']))
        ok(p['fx'] and p['rays'] and p['halo'] and p['flash'], 'A %s 후광·빛살·섬광 %s' % (k, {x: p[x] for x in ('fx', 'rays', 'halo', 'flash')}))
        ok(p['particles'] == 12, 'A %s 상승 입자 12개 (%s)' % (k, p['particles']))
        ok(p['kj'] == kj, 'A %s 카드 큰 글씨 %r' % (k, p['kj']))
        ok(rgb in p['border'], 'A %s 테두리색 %s' % (k, p['border']))
        ok('conic-gradient' in (p['raysBg'] or ''), 'A %s 회전 빛살 %s' % (k, (p['raysBg'] or '')[:48]))
        ok(('gradient' in (p['fxBg'] or '')), 'A %s 후광 그라데이션 %s' % (k, (p['fxBg'] or '')[:48]))
        ok(p['nameShadow'] not in ('', 'none'), 'A %s 이름 빛남 %s' % (k, p['nameShadow'][:44]))
        ok('gepc' in p['anim'], 'A %s 테두리 맥동 %s' % (k, p['anim']))
        ok(not p['kzp'] and not p['kzpFlash'], 'A %s 십이귀월 연출은 빠진다' % k)
        ok(p['overflow']['sw'] <= p['overflow']['cw'] + 1, 'A %s 가로 넘침 0 %s' % (k, p['overflow']))

    n = o['none']
    ok(n['ok'] and 'kz-up' in n['cls'] and 'ge-prof' not in n['cls'], 'B 이펙트가 없으면 상현 그대로 %s' % n['cls'])
    ok(n['kzp'] and not n['fx'] and n['kzKj'] == 'WEST', 'B 연출은 kzp-fx 하나 %r' % n['kzKj'])
    ok(n['particles'] == 0, 'B 이펙트 입자는 0개 (%s)' % n['particles'])

    bi, bo = o['back_in'], o['back_out']
    ok(bi['ok'] and 'ge-frost' in bi['cls'] and 'kz-up' not in bi['cls'] and not bi['kzp'], 'C 이펙트가 상현 연출을 덮는다 %s' % bi['cls'])
    ok(bo['ok'] and 'kz-up' in bo['cls'] and 'ge-prof' not in bo['cls'] and bo['kzp'], 'C 이펙트를 빼면 상현 연출 복귀 %s' % bo['cls'])

    pl = o['plain']
    ok(pl['ok'] and 'ge-prof' in pl['cls'] and 'ge-radiance' in pl['cls'], 'D 일반 클랜원도 이펙트가 붙는다 %s' % pl['cls'])
    ok(pl['kj'] == '聖' and pl['particles'] == 12, 'D 일반 클랜원 이펙트 연출 %r/%s' % (pl['kj'], pl['particles']))

    rm = o['rm']
    ok(rm['ok'] and rm['anim'] in ('none', ''), 'E 동작 줄이기면 테두리 맥동 끔 %s' % rm['anim'])
    ok(rm['raysAnim'] in ('none', '') and rm['partAnim'] in ('none', '') and rm['flashAnim'] in ('none', ''),
       'E 빛살·입자·섬광도 멈춤 %s/%s/%s' % (rm['raysAnim'], rm['partAnim'], rm['flashAnim']))

    m = o['modal']
    ok(m['ok'], 'F 뽑기 팝업이 그려진다')
    ok('✨ 이펙트 2/5' in m['txt'], 'F 보유 이펙트 수 표시')
    ok('이펙트 끄기' in m['txt'] and m['offOnclick'] == "gachaEquip('effect','')", 'F 「이펙트 끄기」 카드 %r' % m['offOnclick'])
    ok(any('이펙트' in x for x in m['odds']), 'F 확률표에 이펙트 줄 %s' % [x for x in m['odds'] if '이펙트' in x][:1])
    ok(len([x for x in m['odds'] if '이펙트' in x]) == 5, 'F 확률표 이펙트 5종 (%s)' % len([x for x in m['odds'] if '이펙트' in x]))
    ok(any('pe-ember' in c for c in m['pfxs']), 'F 테마 미리보기 카드 %s' % m['pfxs'][:6])
    ok("gachaEquip('effect','ge_radiance')" in m['eqBtns'] and m['eqBtns'].count("gachaEquip('effect','')") >= 1,
       'F 보유 이펙트 장착 버튼(끼지 않은 것=장착·끼고 있는 것=해제) %s' % m['eqBtns'][:6])
    ok(m['hasEquipEffectBadge'], 'F 장착 중인 이펙트 배지')
    ok('pe-ember' in m['preview'] and '焰' in m['preview'], 'F 미리보기 헬퍼 %s' % m['preview'][:70])

    ok(not log['pageerror'] and not log['console'], 'G 페이지 오류·콘솔 0 %s %s' % (log['pageerror'][:1], log['console'][:1]))

    print('\n전부 통과' if not fails else '\n실패 %d건' % len(fails))
    sys.exit(1 if fails else 0)

asyncio.run(main())

# -*- coding: utf-8 -*-
"""✨ 뽑기 꾸미기 — 동명이인 베이스닉도 자기 것을 찾는지 (2026-12-01 사장님 제보)
   「허거덩만 테두리·칭호·이펙트가 안 보인다」 — 같은 베이스닉('허거덩')을 쓰는 다른 사람(지나가던 상대) 때문에
   베이스닉이 동명이인(AMBIG_BASE)이 되고, aliasKeysOf 가 그 키를 빼 버려 포인트로 산 꾸미기 3종이 안 보였다.

합성 시트(가짜 닉네임·PUUID)만 쓴다 — 실제 클랜원 닉네임은 넣지 않는다.
두 사람의 베이스닉을 일부러 같게 만들어(태그만 다름) 그 상황을 그대로 재현한다.

  A 동명이인 재현 — 베이스닉이 같고 태그·PUUID 가 다르면 AMBIG_BASE 에 오르고 임자는 비어 있다
  B 둘 다 클랜 내전을 뛰는 사람(내부티어 기준 판수 이상)이면 **아무에게도** 꾸미기를 주지 않는다
  C 한 명만 그 기준을 넘으면 그 사람에게만 준다(실제 케이스: 다른 한 명은 2판짜리 지나가던 상대)
  D 봇이 태그까지 실어 주면 태그가 같은 그 사람에게만 정확히 준다
  E 정상 클랜원은 예전 그대로 — 베이스닉 키로도, 과거 닉(별칭) 키로도 찾는다
  F 화면에 실제로 그려진다 — 프로필 머리 카드에 .gbw(테두리)·.pc-gt(한정 칭호)·.ge-fx(이펙트) 각 1개 이상
  G 페이지 오류 0

  LD_LIBRARY_PATH=/workspace/work/pwlibs/root/usr/lib/x86_64-linux-gnu python3 tests/web_gacha_ambig_test.py
"""
import asyncio, os, sys, tempfile, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'web_replay'))
import replay as R
from web_kisatsu_recent_test import build_xlsx

# 두 사람의 태그만 다른 닉 — 같은 베이스닉을 쓴다
BOTH_A = '가짜동명#가'     # 클랜원 (12판)
BOTH_B = '가짜동명#나'     # 같은 베이스닉의 다른 클랜원 (10판) → 둘 다 진짜면 아무에게도 안 준다
ONE_A = '다른동명#가'      # 클랜원 (12판) → 이 사람이 임자
ONE_B = '다른동명#나'      # 같은 베이스닉, 지나가던 상대 (2판)
NORMAL = '정상닉#T'        # 동명이인이 아닌 보통 클랜원
OLDNICK = '옛닉#T'         # NORMAL 의 과거 닉(같은 PUUID)
CAST = [
    {'n': BOTH_A, 'g': 12, 'w': 8, 'last': 0, 'step': 1.2, 'lane': '탑'},
    {'n': BOTH_B, 'g': 10, 'w': 4, 'last': 0, 'step': 1.4, 'lane': '정글'},
    {'n': ONE_A, 'g': 12, 'w': 9, 'last': 0, 'step': 1.1, 'lane': '원딜'},
    {'n': ONE_B, 'g': 2, 'w': 1, 'last': 0, 'step': 1.0, 'lane': '서폿'},
    {'n': NORMAL, 'g': 10, 'w': 6, 'last': 1, 'step': 1.5, 'lane': '미드'},
]

# 공개 장착 목록을 직접 세운다(gachaEqLoad 는 네트워크를 타므로 막는다)
SETUP = r"""(()=>{
  window.gachaEqLoad = function(){ return Promise.resolve(); };
  const V = () => ({b:'gb_blood', t:'gt_gacha', e:'ge_thunder'});
  window.__setEq = rows => { GACHA_EQ = new Map(rows.map(([k]) => [k, V()])); GACHA_EQ_AT = Date.now(); _GACHA_OWN_KEY = ''; };
  window.__setEqFull = rows => { GACHA_EQ_FULL = new Map(rows.map(([k]) => [k, V()])); _GACHA_OWN_KEY = ''; };
  window.__cls = n => gachaBorderCls(n);
  window.__fx  = n => gachaEffectCls(n);
  window.__ttl = n => { const d=document.createElement('div'); d.innerHTML=gachaTitleHtml(n)||''; const im=d.querySelector('img'); return im? im.alt.trim() : d.textContent.trim(); };   // 2026-12-02 칭호가 명판 그림이면 alt 로 읽는다
})()"""

CHECK_T = r"""(()=>{
  const out = {};
  const A='__BA__', B='__BB__', C='__OA__', D='__OB__', N='__N__';
  out.ambig = {A: AMBIG_BASE.has('가짜동명'), C: AMBIG_BASE.has('다른동명')};
  out.owner_empty = {A: !AMBIG_OWNER.get('가짜동명'), C: !AMBIG_OWNER.get('다른동명')};
  out.keys = {A: aliasKeysOf(A), B: aliasKeysOf(B), C: aliasKeysOf(C), D: aliasKeysOf(D)};
  out.games = {A:(PLAYERS_ALL.get(A)||[]).length, B:(PLAYERS_ALL.get(B)||[]).length,
               C:(PLAYERS_ALL.get(C)||[]).length, D:(PLAYERS_ALL.get(D)||[]).length};

  // B 둘 다 클랜원 → 아무에게도 안 준다
  __setEq([['가짜동명']]);
  out.both = {A: __cls(A), B: __cls(B)};

  // C 한 명만 클랜원 → 그 사람만
  __setEq([['다른동명']]);
  out.one = {C: __cls(C), fx: __fx(C), ttl: __ttl(C), D: __cls(D)};

  // D 봇이 태그까지 실어 주면 태그 같은 그 사람에게만
  __setEqFull([[A]]);
  out.tagged = {A: __cls(A), B: __cls(B)};
  GACHA_EQ_FULL = new Map(); _GACHA_OWN_KEY = '';

  // E 정상 클랜원 — 베이스닉 키 · 과거 닉(별칭) 키 둘 다
  __setEq([['정상닉']]);
  out.normal = {base: __cls(N), fx: __fx(N), ttl: __ttl(N)};
  __setEq([['옛닉']]);
  out.oldnick = {cls: __cls(N)};
  return out;
})()"""

DOM = r"""((nm)=>{
  go('player', nm);
  return {name:nm, hash:location.hash,
    gbw:document.querySelectorAll('.gbw').length,
    pcgt:document.querySelectorAll('.pc-gt').length,
    gefx:document.querySelectorAll('.ge-fx').length,
    title:((document.querySelector('.pc-gt')||{}).textContent||'').trim()};
})"""

fails = []
def ok(c, m):
    print(('  ok   ' if c else '  FAIL ') + m)
    if not c: fails.append(m)


def add_old_nick(xlsx_path):
    """NORMAL 의 과거 닉(같은 PUUID·더 이른 날짜)을 시트에 넣는다 — 실제 시트의 닉변 기록과 같은 모양."""
    from openpyxl import load_workbook
    wb = load_workbook(xlsx_path)
    ws = wb['CLASSIC_NORMAL']
    hdr = [c.value for c in ws[1]]
    ix = {k: hdr.index(k) for k in ('날짜', '소환사명', 'PUUID', '진영', '포지션', '결과', '패치버전')}
    pu = None
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row[ix['소환사명']] == NORMAL:
            pu = row[ix['PUUID']]
            break
    assert pu, 'NORMAL 의 PUUID 를 못 찾았다'
    for _ in (1, 2):                          # 과거 닉으로 두 판
        r = [None] * len(hdr)
        r[ix['날짜']] = '2026-11-10 21:00'
        r[ix['소환사명']] = OLDNICK
        r[ix['PUUID']] = pu
        r[ix['진영']] = '블루팀'
        r[ix['포지션']] = '미드'
        r[ix['결과']] = '승리'
        r[ix['패치버전']] = 'v16.20'
        ws.append(r)
    wb.save(xlsx_path)


async def run_all():
    with tempfile.TemporaryDirectory() as td:
        x = os.path.join(td, 's.xlsx'); build_xlsx(x, CAST); add_old_nick(x)
        holder = {}
        check_js = (CHECK_T.replace('__BA__', BOTH_A).replace('__BB__', BOTH_B)
                    .replace('__OA__', ONE_A).replace('__OB__', ONE_B).replace('__N__', NORMAL))

        async def after(pg):
            await pg.evaluate("()=>{ try{ localStorage.setItem('sgg_welcome_off','1'); }catch(e){} }")
            await pg.evaluate("()=>go('home')"); await pg.wait_for_timeout(600)
            await pg.evaluate(SETUP)
            holder['o'] = await pg.evaluate(check_js)
            await pg.evaluate("()=>{ GACHA_EQ_AT = Date.now(); _GACHA_OWN_KEY = ''; __setEq([['다른동명']]); }")
            holder['domC'] = await pg.evaluate(DOM, ONE_A)
            holder['domD'] = await pg.evaluate(DOM, ONE_B)
            await pg.evaluate("()=>__setEq([['정상닉']])")
            holder['domN'] = await pg.evaluate(DOM, NORMAL)
            return {k: True for k in holder}

        res = await R.replay(os.path.join(HERE, '..', 'index.html'), xlsx=x, now='2026-11-27T10:00:00',
                             cats=('rift',), shots=False, quiet=True, timeout_s=300, after=after)

    o = holder['o']; log = res['meta']['log']
    print('  닉별 키:', o['keys'])
    print('  판수:', o['games'])
    ok(o['ambig']['A'] and o['ambig']['C'], 'A 같은 베이스닉·다른 태그 두 명이 동명이인(AMBIG_BASE)으로 잡힌다')
    ok(o['owner_empty']['A'] and o['owner_empty']['C'],
       'A 임자가 비어 있다(진짜 동명이인) — 예전 코드가 여기서 꾸미기를 놓쳤다')
    ok(all('가짜동명' not in k and '다른동명' not in k for k in o['keys'].values()),
       'A 두 사람 모두 aliasKeysOf 키에서 베이스닉이 빠져 있다(동명이인 보호 그대로)')
    ok(o['both']['A'] == '' and o['both']['B'] == '',
       'B 둘 다 클랜 내전을 뛰면 아무에게도 안 준다 — 남의 꾸미기를 보여 주지 않는다 ' + str(o['both']))
    ok(o['one']['C'] == 'gb-blood', 'C 한 명만 클랜원이면 그 사람에게 테두리를 준다 ' + str(o['one']))
    ok(o['one']['fx'] == 'ge-thunder' and '한정' in o['one']['ttl'],
       'C 같은 사람에게 이펙트·한정 칭호도 함께 준다 ' + str(o['one']))
    ok(o['one']['D'] == '', 'C 지나가던 상대(2판)에게는 주지 않는다 ' + str(o['one']['D']))
    ok(o['tagged']['A'] == 'gb-blood' and o['tagged']['B'] == '',
       'D 봇이 태그를 실어 주면 태그가 같은 그 사람에게만 준다 ' + str(o['tagged']))
    ok(o['normal']['base'] == 'gb-blood' and o['normal']['fx'] == 'ge-thunder' and '한정' in o['normal']['ttl'],
       'E 정상 클랜원은 베이스닉 키로 예전 그대로 찾는다 ' + str(o['normal']))
    ok(o['oldnick']['cls'] == 'gb-blood', 'E 과거 닉(별칭) 키로도 찾는다(닉변해도 꾸미기 유지) ' + str(o['oldnick']))

    c = holder['domC']; d = holder['domD']; n = holder['domN']
    print('  화면 C:', c)
    print('  화면 D:', d)
    print('  화면 N:', n)
    ok(c['gbw'] >= 1 and c['pcgt'] >= 1 and c['gefx'] >= 1,
       'F 동명이인 임자 프로필에 .gbw·.pc-gt·.ge-fx 가 실제로 그려진다 ' + str(c))
    ok(d['gbw'] == 0 and d['gefx'] == 0 and d['pcgt'] == 0 and urllib.parse.quote(ONE_B, safe='') in d['hash'],
       'F 같은 베이스닉의 지나가던 상대 프로필에는 안 그려진다 ' + str(d))
    ok(n['gbw'] >= 1 and n['gefx'] >= 1, 'F 정상 클랜원 프로필도 그대로 그려진다 ' + str(n))
    ok(not log['pageerror'], 'G 페이지 오류 0 ' + str(log['pageerror'][:1]))

    print()
    if fails:
        print('❌ 실패 %d건: %s' % (len(fails), ', '.join(fails)))
        return 1
    print('✅ 전부 통과')
    return 0


if __name__ == '__main__':
    sys.exit(asyncio.run(run_all()))

#!/usr/bin/env python3
"""포지션 배정 점수표(desktop/position_assign.py)가 쓰는 '클랜 실측 신호표'를 만든다 (T8-S2).

재료: 시트 CLASSIC_NORMAL 에서 **팀 구성이 온전한(5개 라인이 정확히 한 번씩) 팀**만.
  · 아이템 id → 라인별 판수 (판수 60↑ 아이템만)
  · 스펠 키 → 라인별 판수 (강타·점멸은 점수표가 따로 다루므로 빼지 않고 그대로 둔다)
  · 챔피언 → 라인별 판수 (분석기에선 clan_meta.json 이 있으면 그쪽이 우선, 없을 때 폴백)
결과는 파이썬 모듈(desktop/position_signals.py)로 쓴다 — 분석기 번들(spec)에 데이터 파일을 더 넣지 않기 위해서.

  python3 tooling/position_signals_build.py --xlsx squad_sheet.xlsx [--out desktop/position_signals.py]
"""
import collections, json, sys

ROLES = ("탑", "정글", "미드", "원딜", "서폿")
SPELL_ID = {"1": "SummonerBoost", "3": "SummonerExhaust", "4": "SummonerFlash", "6": "SummonerHaste",
            "7": "SummonerHeal", "11": "SummonerSmite", "12": "SummonerTeleport", "14": "SummonerDot",
            "21": "SummonerBarrier"}
ITEM_MIN, CHAMP_MIN = 60, 8


def main():
    a = sys.argv
    xlsx = a[a.index("--xlsx") + 1]
    out = a[a.index("--out") + 1] if "--out" in a else "desktop/position_signals.py"
    import openpyxl
    wb = openpyxl.load_workbook(xlsx, read_only=True, data_only=True)
    rows = [[("" if c is None else c) for c in r] for r in wb["CLASSIC_NORMAL"].values]
    idx = {c: i for i, c in enumerate(rows[0])}
    g = lambda r, c: r[idx[c]] if c in idx and idx[c] < len(r) else ""
    teams = collections.defaultdict(list)
    for r in rows[1:]:
        gid, side = str(g(r, "게임ID")).strip(), str(g(r, "진영")).strip()
        if gid and side: teams[(gid, side)].append(r)
    items, spells, champs = (collections.defaultdict(lambda: [0] * 5) for _ in range(3))
    n_team, last = 0, ""
    for rs in teams.values():
        if len(rs) != 5 or sorted(str(g(r, "포지션")) for r in rs) != sorted(ROLES): continue
        n_team += 1
        for r in rs:
            k = ROLES.index(str(g(r, "포지션")))
            last = max(last, str(g(r, "날짜")))
            for it in set(str(g(r, "아이템")).split("|")):
                if it.strip().isdigit() and it.strip() != "0": items[int(it)][k] += 1
            for s in set(str(g(r, "스펠")).split("|")):
                s = SPELL_ID.get(s.strip(), s.strip())
                if s.startswith("Summoner"): spells[s][k] += 1
            c = str(g(r, "챔피언")).replace(" ", "").strip()
            if c: champs[c][k] += 1
    items = {k: v for k, v in items.items() if sum(v) >= ITEM_MIN}
    champs = {k: v for k, v in champs.items() if sum(v) >= CHAMP_MIN}
    with open(out, "w", encoding="utf-8") as f:
        f.write('"""자동 생성 — tooling/position_signals_build.py. 손으로 고치지 말 것.\n\n'
                f'클랜 내전 CLASSIC_NORMAL 중 구성이 온전한 팀 {n_team}개(~{last[:10]})의 라인별 판수.\n'
                '순서: 탑·정글·미드·원딜·서폿.\n"""\n')
        f.write(f"SOURCE = {json.dumps({'teams': n_team, 'through': last[:16]}, ensure_ascii=False)}\n")
        for name, d in (("ITEM_POS", items), ("SPELL_POS", spells), ("CHAMP_POS", champs)):
            f.write(f"{name} = {{\n")
            for k in sorted(d, key=lambda x: (str(x))):
                f.write(f"    {json.dumps(k, ensure_ascii=False)}: {list(d[k])},\n")
            f.write("}\n")
    print(f"{out}: 팀 {n_team} · 아이템 {len(items)} · 스펠 {len(spells)} · 챔피언 {len(champs)} (~{last[:16]})")


if __name__ == "__main__":
    main()

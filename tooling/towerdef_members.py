"""스쿼드 타워디펜스(godot/towerdef) 클랜원 명단 만들기.

2026-12-14 사장님 지시 「타워의 모티브가 되는 클랜원을 내전 참여도 높은 인원으로 재편」:
  - 사람 단위로 묶는다 — 공용 신원표(people.json)로 본계·부계·옛 닉을 한 사람으로 · 이름은 지금 이름
  - 내전 판수 = 협곡 내전(CLASSIC_NORMAL) + 칼바람 내전(KIWI_KIWI), 최근 90일
  - 최근 90일 MIN_G90 판 이상인 사람만 넣는다
  - 예외 ① 0티어(숨은 5단)는 인원이 적어 판수와 관계없이 넣는다
       ② 전용 그림·대사가 있는 특수 캐릭터(main.gd SPECIAL)는 빼지 않는다
  - 티어는 지금 이름 줄(없으면 그 사람 줄 중 가장 높은 것), 포지션은 CLAN_POSITIONS(지금 이름 줄 우선)
  - 탈퇴자(DEPARTED)는 뺀다

  python3 tooling/towerdef_members.py <squad_sheet.xlsx> <people.json>
스냅샷 받는 법:
  git show origin/ai-eval-data:squad_sheet.xlsx > /tmp/sheet.xlsx
  git show origin/identity-data:people.json > /tmp/people.json
"""
import collections, datetime, json, os, re, sys
import openpyxl

STAGE = {"3上": 1, "3中": 1, "3下": 1, "2上": 2, "2中": 2, "2下": 2, "1中": 3, "1下": 3, "1上": 4, "0": 5}
POS = {"탑": "top", "정글": "jg", "미드": "mid", "원딜": "ad", "서폿": "sup"}
MIN_G90 = 30
DAYS = 90
TABS = ["CLASSIC_NORMAL", "KIWI_KIWI"]
ROOT = os.path.join(os.path.dirname(__file__), "..")


def norm(s):
    return str(s).replace(" ", "").lower()


def special_keys():
    src = open(os.path.join(ROOT, "godot", "towerdef", "main.gd"), encoding="utf-8").read()
    blk = src.split("const SPECIAL := {", 1)[1].split("\n}", 1)[0]
    return {norm(k) for k in re.findall(r'^\t"([^"]+)":', blk, re.M)}


def main(xlsx, people_path):
    wb = openpyxl.load_workbook(xlsx, read_only=True)
    people = json.load(open(people_path, encoding="utf-8"))["people"]
    pu2p, name2p = {}, collections.defaultdict(set)
    for i, p in enumerate(people):
        for u in p.get("pu", []):
            pu2p[u] = i
        for n in p.get("names", []):
            name2p[norm(n.split("#")[0])].add(i)
    # 내전 판수
    games, recent, last_d = collections.defaultdict(set), collections.defaultdict(set), {}
    newest = datetime.date(2000, 1, 1)
    rows_by_tab = {t: list(wb[t].iter_rows(values_only=True))[1:] for t in TABS}
    for t, rows in rows_by_tab.items():
        for r in rows:
            try:
                newest = max(newest, datetime.date.fromisoformat(str(r[1])[:10]))
            except Exception:
                pass
    cut = newest - datetime.timedelta(days=DAYS)
    for t, rows in rows_by_tab.items():
        for r in rows:
            if not r or not r[0]:
                continue
            pi = pu2p.get(r[3])
            if pi is None:
                s = name2p.get(norm(str(r[2]).split("#")[0]))
                if s and len(s) == 1:
                    pi = next(iter(s))
            if pi is None:
                continue
            games[pi].add((t, r[0]))
            try:
                d = datetime.date.fromisoformat(str(r[1])[:10])
            except Exception:
                continue
            if d >= cut:
                recent[pi].add((t, r[0]))
            last_d[pi] = max(last_d.get(pi, d), d)
    dep = {norm(r[0]) for r in list(wb["DEPARTED"].iter_rows(values_only=True))[1:] if r and r[0]}
    pos = {}
    for r in list(wb["CLAN_POSITIONS"].iter_rows(values_only=True))[1:]:
        if r and r[0] and r[2] in POS:
            pos[norm(r[0])] = POS[r[2]]
    byp, nop = collections.defaultdict(list), []
    for r in list(wb["CLAN_TIERS"].iter_rows(values_only=True))[1:]:
        if not r or not r[0]:
            continue
        n, t = str(r[0]).strip(), str(r[1]).strip()
        if t not in STAGE or norm(n) in dep:
            continue
        s = name2p.get(norm(n), set())
        if not s:
            nop.append((n, t))
            continue
        cur = [i for i in s if norm(people[i]["name"].split("#")[0]) == norm(n)]
        byp[cur[0] if cur else max(s, key=lambda i: len(games[i]))].append((n, t))
    sp = special_keys()
    out, dropped = [], []
    for pi, lst in byp.items():
        cur = people[pi]["name"].split("#")[0].strip()
        now = [x[1] for x in lst if norm(x[0]) == norm(cur)]
        t = now[0] if now else max((x[1] for x in lst), key=lambda x: STAGE[x])
        names = [cur] + [x[0] for x in lst]
        p = next((pos[norm(x)] for x in names if norm(x) in pos), "")
        key = next((norm(x) for x in names if norm(x) in sp), "")
        g90 = len(recent[pi])
        m = {"n": cur, "t": t, "s": STAGE[t], "p": p, "g90": g90}
        if key and key != norm(cur):
            m["key"] = key
        if g90 >= MIN_G90 or STAGE[t] == 5 or key:
            out.append(m)
        else:
            dropped.append((g90, cur, t, str(last_d.get(pi, "-"))))
    for n, t in nop:
        if STAGE[t] == 5 or norm(n) in sp:
            out.append({"n": n, "t": t, "s": STAGE[t], "p": pos.get(norm(n), ""), "g90": 0})
        else:
            dropped.append((0, n, t, "-"))
    out.sort(key=lambda m: (m["s"], m["n"]))
    dst = os.path.join(ROOT, "godot", "towerdef", "data", "members.json")
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=0)
    by = collections.Counter(m["s"] for m in out)
    print("기준일", newest, "· 최근", DAYS, "일", MIN_G90, "판 이상")
    print(len(out), "명", dict(sorted(by.items())), "· 빠진 사람", len(dropped))
    for d in sorted(dropped, reverse=True):
        print("  -", d)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "/tmp/sheet.xlsx", sys.argv[2] if len(sys.argv) > 2 else "/tmp/people.json")

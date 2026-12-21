"""스쿼드 타워디펜스(godot/towerdef) 클랜원 명단 만들기.

2026-12-14 사장님 지시 「타워의 모티브가 되는 클랜원을 내전 참여도 높은 인원으로 재편」:
  - 사람 단위로 묶는다 — 공용 신원표(people.json)로 본계·부계·옛 닉을 한 사람으로 · 이름은 지금 이름
  - 내전 판수 = 협곡 내전(CLASSIC_NORMAL) + 칼바람 내전(KIWI_KIWI), 최근 90일
  - 최근 90일 MIN_G90 판 이상인 사람만 넣는다(2026-12-14 「인원 추가」로 30 → 10판)
  - 예외: 전용 그림·대사가 있는 특수 캐릭터(main.gd SPECIAL)는 최근 90일 SPECIAL_MIN 판 이상이면 넣는다
  - 시트의 0티어는 넣지 않는다 — 2026-12-07 사장님 「지금 0티어 사람들은 휴면으로」(웹 내부티어도 휴면 칸)
    · 2026-12-14 사장님 「휴면이라 보이지도 않는 kbj 만 포지션이 3개」 → 0티어(휴면) 셋을 넣었던 예외를 없앴다
  - 2026-12-14 사장님 「내부티어 9단계에 맞춰 타워단계도 9단계로 · 인원 추가」: 게임 단계 = 내부티어 그대로(3下=1 … 1上=9).
    게임의 0티어(10단)는 히든 조합 전용이라 사람을 두지 않는다
  - 티어는 지금 이름 줄(없으면 그 사람 줄 중 가장 높은 것), 포지션은 CLAN_POSITIONS(지금 이름 줄 우선)
  - 탈퇴자(DEPARTED)는 뺀다
  - 2026-12-15 사장님 「1티어 유닛이 너무 부족하니까 휴면에 있는 겨울, kbj06238(=KBJ0628), 승수, 하리도리, daype 추가」:
    DORMANT 의 사람은 판수·휴면 규칙과 상관없이 넣는다. 시트 티어가 휴면(또는 옛 "0")이면 1上으로, 1티어면 그 티어 그대로

  python3 tooling/towerdef_members.py <squad_sheet.xlsx> <people.json>
스냅샷 받는 법:
  git show origin/ai-eval-data:squad_sheet.xlsx > /tmp/sheet.xlsx
  git show origin/identity-data:people.json > /tmp/people.json
"""
import collections, datetime, json, os, re, sys
import openpyxl

STAGE = {"3下": 1, "3中": 2, "3上": 3, "2下": 4, "2中": 5, "2上": 6, "1下": 7, "1中": 8, "1上": 9, "0": 10}
POS = {"탑": "top", "정글": "jg", "미드": "mid", "원딜": "ad", "서폿": "sup"}
MIN_G90 = 10
SPECIAL_MIN = 10
DORMANT = {"겨울", "kbj0628", "승수", "하리도리", "daype"}   # norm 이름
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
        if norm(n) in DORMANT and t in ("0", "휴면"):   # 0티어 폐지 — 시트에 "휴면"(또는 옛 "0")으로 남는다
            t = "1上"
        if t not in STAGE or t in ("0", "휴면") or norm(n) in dep:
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
        if g90 >= MIN_G90 or (key and g90 >= SPECIAL_MIN) or any(norm(x) in DORMANT for x in names):
            out.append(m)
        else:
            dropped.append((g90, cur, t, str(last_d.get(pi, "-"))))
    for n, t in nop:
        if norm(n) in DORMANT:   # 신원표에 없는 휴면 인원(Daype 등)도 시트 이름 그대로 넣는다
            out.append({"n": n, "t": t, "s": STAGE[t], "p": pos.get(norm(n), ""), "g90": 0})
            continue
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

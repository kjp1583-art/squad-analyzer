"""클랜 디펜스(godot/towerdef) 클랜원 명단 만들기.

시트 스냅샷(squad_sheet.xlsx)의 CLAN_TIERS · CLAN_POSITIONS · DEPARTED 를 읽어
godot/towerdef/data/members.json 을 쓴다. 탈퇴자는 뺀다.
  python3 tooling/towerdef_members.py <squad_sheet.xlsx>
스냅샷 받는 법: git show origin/ai-eval-data:squad_sheet.xlsx > /tmp/sheet.xlsx
"""
import json, sys, os, openpyxl

STAGE = {"3上": 1, "3中": 1, "3下": 1, "2上": 2, "2中": 2, "2下": 2, "1中": 3, "1下": 3, "1上": 4, "0": 5}
POS = {"탑": "top", "정글": "jg", "미드": "mid", "원딜": "ad", "서폿": "sup"}


def norm(s):
    return str(s).replace(" ", "").lower()


def main(path):
    wb = openpyxl.load_workbook(path, read_only=True)
    dep = {norm(r[0]) for r in list(wb["DEPARTED"].iter_rows(values_only=True))[1:] if r and r[0]}
    pos = {}
    for r in list(wb["CLAN_POSITIONS"].iter_rows(values_only=True))[1:]:
        if r and r[0] and r[2] in POS:
            pos[norm(r[0])] = POS[r[2]]
    out = []
    for r in list(wb["CLAN_TIERS"].iter_rows(values_only=True))[1:]:
        if not r or not r[0]:
            continue
        name, tier = str(r[0]).strip(), str(r[1]).strip()
        if tier not in STAGE or norm(name) in dep:
            continue
        out.append({"n": name, "t": tier, "s": STAGE[tier], "p": pos.get(norm(name), "")})
    out.sort(key=lambda m: (m["s"], m["n"]))
    dst = os.path.join(os.path.dirname(__file__), "..", "godot", "towerdef", "data", "members.json")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=0)
    by = {}
    for m in out:
        by[m["s"]] = by.get(m["s"], 0) + 1
    print(len(out), "명", by)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "/tmp/sheet.xlsx")

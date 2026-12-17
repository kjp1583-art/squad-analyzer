#!/usr/bin/env python3
"""스쿼드타워디펜스 태그 시너지 데이터 점검·재생성 (T5-S3 · 설계 aichat-data design/towerdef-fun-v2.md §2·§6-2).

godot/towerdef/data/tags.json 의 이름은 members.json 125명 안에 있어야 한다(키 = 공백 제거·소문자, main.gd norm 과 같다).
members.json 은 tooling/towerdef_members.py 가 시트에서 다시 만들므로, 명단이 바뀌면 이 도구로 드리프트를 잡는다.

  python3 tooling/towerdef_tags.py --check   # 없는 이름·중복 쌍·자기 자신 쌍·컷인 대사 원문 불일치·파생 데이터 어긋남 → 종료 1
  python3 tooling/towerdef_tags.py --build   # 파생 데이터(champs = 대사 c 의 'X 장인' 2명↑ · tier = members t)를 다시 써 넣는다
                                             # pairs·staff·combos 는 사람이 고른 값이라 건드리지 않는다
"""
import argparse, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "godot", "towerdef", "data")
TOP_T = ("1上", "1中")
LOW_T = ("3上", "3中", "3下")


def norm(s):
    return str(s or "").replace(" ", "").lower()


def load(name):
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        return json.load(f)


def derive(members, dialogues):
    """대사 c 의 'X 장인'(2명↑) · members t 의 상현(1上·1中)/하현(3上·3中·3下). 표시 이름은 members 원문."""
    disp = {norm(m["n"]): m["n"] for m in members}
    champs = {}
    for k, v in (dialogues.get("people") or {}).items():
        m = re.search(r"(\S+(?: \S+)?) 장인", str(v.get("c") or ""))
        nk = norm(v.get("n") or k)
        if m and nk in disp:
            champs.setdefault(m.group(1).strip(), []).append(disp[nk])
    champs = {c: sorted(v) for c, v in sorted(champs.items()) if len(v) >= 2}
    tier = {"top": sorted(m["n"] for m in members if m.get("t") in TOP_T),
            "low": sorted(m["n"] for m in members if m.get("t") in LOW_T)}
    return champs, tier


def special_lines():
    """main.gd SPECIAL 표의 한 줄 대사(ln) — {norm 키: [문장]}."""
    out = {}
    try:
        src = open(os.path.join(ROOT, "godot", "towerdef", "main.gd"), encoding="utf-8").read()
    except OSError:
        return out
    for k, ln in re.findall(r'^\s*"([^"]+)":\s*\{[^}\n]*"ln":\s*"([^"]*)"', src, re.M):
        out.setdefault(norm(k), []).append(ln)
    return out


def check(tags, members, dialogues):
    errs = []
    special = special_lines()
    keys = {norm(m["n"]) for m in members}
    ppl = {norm(v.get("n") or k): v for k, v in (dialogues.get("people") or {}).items()}

    def need(nm, where):
        if norm(nm) not in keys:
            errs.append(f"{where}: '{nm}' 이(가) members.json 에 없다")

    for kind, pairs in (tags.get("pairs") or {}).items():
        seen = set()
        for i, pr in enumerate(pairs):
            if len(pr) != 2:
                errs.append(f"pairs.{kind}[{i}]: 두 명이 아니다 {pr}")
                continue
            a, b = pr
            need(a, f"pairs.{kind}[{i}]"); need(b, f"pairs.{kind}[{i}]")
            if norm(a) == norm(b):
                errs.append(f"pairs.{kind}[{i}]: 자기 자신과 쌍 '{a}'")
            key = frozenset((norm(a), norm(b)))
            if key in seen:
                errs.append(f"pairs.{kind}[{i}]: 중복 쌍 {pr}")
            seen.add(key)
    for i, nm in enumerate(tags.get("staff") or []):
        need(nm, f"staff[{i}]")
    if len({norm(x) for x in tags.get("staff") or []}) != len(tags.get("staff") or []):
        errs.append("staff: 중복 이름")
    for ch, lst in (tags.get("champs") or {}).items():
        for nm in lst:
            need(nm, f"champs.{ch}")
        if len({norm(x) for x in lst}) != len(lst):
            errs.append(f"champs.{ch}: 중복 이름")
    for side, lst in (tags.get("tier") or {}).items():
        for nm in lst:
            need(nm, f"tier.{side}")
    both = {norm(x) for x in (tags.get("tier") or {}).get("top", [])} & {norm(x) for x in (tags.get("tier") or {}).get("low", [])}
    if both:
        errs.append(f"tier: 상현·하현 양쪽에 있는 이름 {sorted(both)}")
    ids = set()
    for i, c in enumerate(tags.get("combos") or []):
        cid = c.get("id") or f"#{i}"
        if cid in ids:
            errs.append(f"combos: 중복 id {cid}")
        ids.add(cid)
        for k in ("a", "b"):
            if c.get(k):
                need(c[k], f"combos.{cid}.{k}")
        for j, cut in enumerate(c.get("cut") or []):
            nm, line = cut[0], cut[1]
            need(nm, f"combos.{cid}.cut[{j}]")
            p = ppl.get(norm(nm))
            alltxt = [s for v in ((p or {}).get("t") or {}).values() for s in v] + special.get(norm(nm), [])
            if not any(line in t for t in alltxt):            # 원문 대사(또는 main.gd SPECIAL ln)의 발췌여야 한다
                errs.append(f"combos.{cid}.cut[{j}]: '{nm}' 대사 원문에 없는 문장 「{line[:30]}」")
    champs, tier = derive(members, dialogues)
    if {c: sorted(norm(x) for x in v) for c, v in (tags.get("champs") or {}).items()} != \
       {c: sorted(norm(x) for x in v) for c, v in champs.items()}:
        errs.append("champs: 대사 c 에서 다시 뽑은 값과 다르다 — --build 로 다시 만든다")
    for side in ("top", "low"):
        if sorted(norm(x) for x in (tags.get("tier") or {}).get(side, [])) != sorted(norm(x) for x in tier[side]):
            errs.append(f"tier.{side}: members.json t 에서 다시 뽑은 값과 다르다 — --build 로 다시 만든다")
    return errs


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--check", action="store_true")
    g.add_argument("--build", action="store_true")
    a = ap.parse_args(argv)
    tags, members, dialogues = load("tags.json"), load("members.json"), load("dialogues.json")
    if a.build:
        tags["champs"], tags["tier"] = derive(members, dialogues)
        with open(os.path.join(DATA, "tags.json"), "w", encoding="utf-8") as f:
            f.write(json.dumps(tags, ensure_ascii=False, indent=1) + "\n")
        print(f"[tags] 다시 만듦: 챔프 장인 {len(tags['champs'])}그룹 · 상현 {len(tags['tier']['top'])} · 하현 {len(tags['tier']['low'])}")
    errs = check(tags, members, dialogues)
    for e in errs:
        print("✗ " + e)
    n = sum(len(v) for v in (tags.get("pairs") or {}).values())
    print(f"[tags] 쌍 {n} · 운영진 {len(tags.get('staff') or [])} · 장인 {len(tags.get('champs') or {})}그룹 · "
          f"조합 {len(tags.get('combos') or [])} · 문제 {len(errs)}건")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()

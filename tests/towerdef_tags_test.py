# -*- coding: utf-8 -*-
# 🏰 [T5-S3 ①] 타워디펜스 태그 데이터 점검 — `python3 tests/towerdef_tags_test.py`
#   실제 tags.json 은 문제 0건 · 없는 이름/중복 쌍/자기 쌍/지어낸 컷인 대사/파생 어긋남은 각각 잡는다.
import os, sys, copy
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "tooling"))
import towerdef_tags as T
RES = []
def check(name, cond, info=""):
    RES.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name + (("  — " + str(info)) if info else ""), flush=True)

tags, mem, dia = T.load("tags.json"), T.load("members.json"), T.load("dialogues.json")
base = T.check(tags, mem, dia)
check("① 실제 tags.json 문제 0건", not base, base[:3])
check("② 라이벌 6 · 듀오 6 · 운영진 3 · 장인 27그룹 · 조합 10",
      (len(tags["pairs"]["rival"]), len(tags["pairs"]["duo"]), len(tags["staff"]), len(tags["champs"]), len(tags["combos"])) == (6, 6, 3, 27, 10))
def bad(fn, frag, name):
    t = copy.deepcopy(tags); fn(t); e = T.check(t, mem, dia)
    check(name, any(frag in x for x in e), e[:2])
bad(lambda t: t["pairs"]["rival"].append(["겨울", "없는사람"]), "없는사람", "③ 없는 이름")
bad(lambda t: t["pairs"]["duo"].append(["일단즐겨", "승수"]), "중복 쌍", "④ 중복 쌍(순서 바꿔도)")
bad(lambda t: t["pairs"]["duo"].append(["겨 울", "겨울"]), "자기 자신", "⑤ 자기 자신 쌍")
bad(lambda t: t["combos"][0]["cut"][0].__setitem__(1, "지어낸 대사"), "원문에 없는", "⑥ 지어낸 컷인 대사")
bad(lambda t: t["champs"]["제이스"].pop(), "champs", "⑦ 장인 명단 어긋남")
bad(lambda t: t["tier"]["top"].append("CCP OUT"), "양쪽", "⑧ 상현·하현 양쪽 이름 / 어긋남")
fails = [n for n, ok in RES if not ok]
print(f"\n{len(RES) - len(fails)}/{len(RES)} 통과", flush=True)
sys.exit(1 if fails else 0)

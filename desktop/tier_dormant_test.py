# -*- coding: utf-8 -*-
"""😴 마스터 내부티어표 '휴면' 열 반영 + 0티어(폐지) 제거 회귀 시험.

  - `_parse_master_tier_chart`: 합성 마스터 차트 CSV의 '휴면' 열(등급행)을 \"휴면\"으로 읽는다 — \"0\"이 아님.
  - `sync_master_tier_chart`: 휴면 멤버가 CLAN_TIERS에 \"휴면\"으로 갱신되고 TIER_HISTORY에 [닉, 옛티어, 휴면]이 남는다.
  - `load_clan_tiers`: 시트에 남은 옛 \"0\" 값은 \"휴면\"으로 읽고, \"휴면\"은 정상 티어로 수용한다.
  - `_unified_tier_score`: 휴면·옛 0티어는 최상위(11)가 아니라 중립 6 — 1上 9 … 3下 1.
  - index.html / draft.html: 마스터 차트 파서·점수 계산에서도 0티어를 제거했는지 소스 계약 확인.

  python3 desktop/tier_dormant_test.py
"""
import io
import csv
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = open(os.path.join(HERE, "squad_analyzer.py"), encoding="utf-8").read()
INDEX = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
DRAFT = open(os.path.join(ROOT, "draft.html"), encoding="utf-8").read()

FAILS = []


def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (("  " + str(extra)) if extra and not cond else ""))
    if not cond:
        FAILS.append(name)


def grab(name):
    m = re.search(r"^def %s\(.*?(?=^\S)" % name, SRC, re.S | re.M)
    if not m:
        raise RuntimeError("함수를 찾지 못함: " + name)
    return m.group(0)


# ── 합성 마스터 차트 CSV (실제 격자 구조 그대로: 그룹행 → 등급행 → 닉네임행 → 이름들 → 하단 legend) ──
TIER_COLS = [("I티어", "上등급", "1上"), ("I티어", "中등급", "1中"), ("I티어", "下등급", "1下"),
             ("II티어", "上등급", "2上"), ("II티어", "中등급", "2中"), ("II티어", "下등급", "2下"),
             ("III티어", "上등급", "3上"), ("III티어", "中등급", "3中"), ("III티어", "下등급", "3下"),
             ("", "휴면", "휴면")]
ROWS_PER_COL = 9
DORMANT_NAMES = ["휴면%d" % i for i in range(ROWS_PER_COL)]


def build_master_csv(legacy_zero_col=False):
    cols = list(TIER_COLS)
    if legacy_zero_col:   # 옛 0티어 열(폐지)이 시트에 남아 있는 경우 — 9개 티어 열을 유지하려고 휴면 열을 뺀다
        cols = [("0티어", "上등급", "휴면")] + [c for c in cols if c[2] != "휴면"][:8]
    n = len(cols)
    rows = []
    rows.append([""] * (n + 1))
    rows[0][1] = "갱신날짜 : 26.12.06"
    grp = [""] * (n + 1)
    for i, (g, _, _) in enumerate(cols):
        if g:
            grp[i + 1] = g
    rows.append(grp)
    grade = [""] * (n + 1)
    for i, (_, gd, _) in enumerate(cols):
        grade[i + 1] = gd
    rows.append(grade)
    rows.append([""] + ["닉네임"] * n)
    for r in range(ROWS_PER_COL):
        row = [""] * (n + 1)
        for i, (_, _, tier) in enumerate(cols):
            row[i + 1] = DORMANT_NAMES[r] if tier == "휴면" and not legacy_zero_col else (
                "옛제로%d" % r if (legacy_zero_col and i == 0) else ("%s_%d" % (tier, r) if tier != "휴면" else ""))
        rows.append(row)
    rows.append([""] + ["1티어 상", "1티어 중", "1티어 하"])
    rows.append([""] + ["2티어 상", "2티어 중", "2티어 하"])
    rows.append([""] + ["3티어 상", "3티어 중", "3티어 하"])
    buf = io.StringIO()
    csv.writer(buf, lineterminator="\n").writerows(rows)
    return buf.getvalue()


# ── 분석기 함수 추출(+ 실행에 필요한 최소 전역) ──────────────────────────────
TIER_ORDER_LIST = ["1上", "1中", "1下", "2上", "2中", "2下", "3上", "3中", "3下", "휴면"]
NS = {"re": re, "TIER_ORDER_LIST": TIER_ORDER_LIST, "_UT_RK": {"上": 0, "中": 1, "下": 2},
      "TIER_OF": {}, "TIER_NICK": {}, "global_spreadsheet": None}
exec(grab("tnorm") + "\n" + grab("_unified_tier_score") + "\n" + grab("_parse_master_tier_chart")
     + "\n" + grab("load_clan_tiers"), NS)

parse_master = NS["_parse_master_tier_chart"]
tier_score = NS["_unified_tier_score"]
tnorm = NS["tnorm"]

# ① 마스터 차트 파서 — 휴면 열
master_csv = build_master_csv()
out = parse_master(master_csv)
check("① _parse_master_tier_chart 가 합성 차트를 읽는다", bool(out) and len(out) == len(TIER_COLS) * ROWS_PER_COL, out and len(out))
by_tier = {}
for nm, t in out or []:
    by_tier.setdefault(t, []).append(nm)
check("① 휴면 열 9명이 \"휴면\"으로 읽힌다", sorted(by_tier.get("휴면", [])) == sorted(DORMANT_NAMES), by_tier.get("휴면"))
check("① 0 티어는 없다", "0" not in by_tier and all(t != "0" for _, t in out))
check("① 1上~3下 9개 티어가 그대로", all(len(by_tier.get(t, [])) == ROWS_PER_COL for t in TIER_ORDER_LIST[:9]),
      {t: len(by_tier.get(t, [])) for t in TIER_ORDER_LIST[:9]})

# ①-b 시트에 옛 0티어 열이 남아 있으면 \"0\"이 아니라 \"휴면\"으로 (0티어 폐지)
out0 = parse_master(master_csv if False else build_master_csv(legacy_zero_col=True))
check("①-b 옛 0티어 열은 \"휴면\"으로 읽고 \"0\"은 만들지 않는다",
      bool(out0) and "0" not in {t for _, t in out0} and any(t == "휴면" for _, t in out0),
      out0 and {t for _, t in out0})

# ② _unified_tier_score
check("② _unified_tier_score('1上') == 9", tier_score("1上") == 9)
check("② _unified_tier_score('3下') == 1", tier_score("3下") == 1)
check("② _unified_tier_score('휴면') 은 최상위 11이 아니다 (중립 6)", tier_score("휴면") == 6, tier_score("휴면"))
check("② _unified_tier_score('0') (옛 값) 도 최상위가 아니다 (중립 6)", tier_score("0") == 6, tier_score("0"))
check("② 미보유·빈 값도 중립 6", tier_score("") == 6 and tier_score(None) == 6)

# ③ load_clan_tiers — 옛 \"0\" 은 \"휴면\"으로, \"휴면\"은 수용
rows = [["닉네임", "티어"]] + [["선수%d" % i, "2中"] for i in range(55)]
rows.append(["옛제로", "0"])
rows.append(["자던사람", "휴면"])
rows.append(["이상한값", "골드"])
NS["TIER_OF"].clear()
NS["load_clan_tiers"](rows=rows)
check("③ 시트의 옛 \"0\" 은 \"휴면\"으로 읽힌다", NS["TIER_OF"].get(tnorm("옛제로")) == "휴면", NS["TIER_OF"].get(tnorm("옛제로")))
check("③ \"휴면\" 값이 정상 티어로 수용된다", NS["TIER_OF"].get(tnorm("자던사람")) == "휴면", NS["TIER_OF"].get(tnorm("자던사람")))
check("③ 값이 \"0\"인 채로 남지 않는다", all(v != "0" for v in NS["TIER_OF"].values()))
check("③ 이상한 값은 버린다", "이상한값" not in NS["TIER_OF"] and NS["TIER_OF"].get(tnorm("이상한값")) is None)

# ④ sync_master_tier_chart 시뮬레이션 — 휴면 멤버가 CLAN_TIERS에 \"휴면\"으로 갱신
clan_rows = [["닉네임", "티어"]]
for i in range(160):
    clan_rows.append(["기존%d" % i, "2中"])
for i, nm in enumerate(DORMANT_NAMES):
    clan_rows.append([nm, "1上" if i % 2 == 0 else "2中"])   # 휴면인데 옛 티어가 남아 있던 사람
clan_buf = io.StringIO()
csv.writer(clan_buf, lineterminator="\n").writerows(clan_rows)
clan_csv = clan_buf.getvalue()

put_payloads = []
history = []


class _Creds:
    @staticmethod
    def from_json_keyfile_name(*a, **k):
        return _Creds()

    def get_access_token(self):
        class _T:
            access_token = "tok"
        return _T()


class _Resp:
    status_code = 200


class _Requests:
    @staticmethod
    def put(url, headers=None, data=None, timeout=None):
        put_payloads.append(json.loads(data))
        return _Resp()


def fake_fetch(doc_id, gid=None, sheet=None, headers=None, timeout=20):
    if doc_id == "MASTER_ID":
        return master_csv
    if doc_id == "DOC_ID" and gid == 777:
        return clan_csv
    raise AssertionError("예상 밖의 시트 요청: %s %s" % (doc_id, gid))


SYNC_NS = dict(NS)
SYNC_NS.update({"MASTER_TIER_SHEET_ID": "MASTER_ID", "CLAN_TIERS_GID": 777, "DOCUMENT_ID": "DOC_ID",
                "_fetch_public_csv": fake_fetch, "sync_master_tier_chart": None,
                "ServiceAccountCredentials": _Creds, "resource_path": lambda p: p,
                "requests": _Requests, "json": json,
                "_append_tier_history": lambda hist, tok: history.extend(hist),
                "load_clan_tiers": lambda *a, **k: None})
exec(grab("sync_master_tier_chart"), SYNC_NS)
ok_sync = SYNC_NS["sync_master_tier_chart"]()
check("④ sync_master_tier_chart 가 성공(200)을 반환한다", ok_sync is True, ok_sync)
check("④ CLAN_TIERS 전체쓰기 PUT 1회", len(put_payloads) == 1, len(put_payloads))
written = dict((r[0], r[1]) for r in (put_payloads[0]["values"][1:] if put_payloads else []))
check("④ 휴면 멤버 9명이 \"휴면\"으로 갱신된다", all(written.get(nm) == "휴면" for nm in DORMANT_NAMES),
      {nm: written.get(nm) for nm in DORMANT_NAMES})
check("④ CLAN_TIERS에 \"0\"이 하나도 안 남는다", all(v != "0" for v in written.values()))
check("④ TIER_HISTORY에 [닉, 옛티어, 휴면] 이력이 남는다",
      len([h for h in history if h[2] == "휴면" and h[0] in DORMANT_NAMES]) == len(DORMANT_NAMES), history[:3])

# ⑤ 웹(index.html) · 드래프트(draft.html) 소스 계약
seg = INDEX[INDEX.index("function parseMasterTierChart"):]
seg = seg[:seg.index("function parseClanTiers")]
check("⑤ index.html parseMasterTierChart 가 휴면 열을 \"휴면\"으로 매핑", 'colTier[c]="휴면"' in seg and '/^휴면/' in seg)
check("⑤ index.html parseMasterTierChart 에 0티어→\"0\" 매핑이 없다", '"0티어":"0"' not in seg and 'colTier[c]="0"' not in seg)
check("⑤ index.html tierScore 가 0티어·휴면을 null 처리", re.search(r"function tierScore\(t\)\{[^}]*/\^\[1-3\]/", INDEX) is not None)
check("⑤ index.html renderTiers 가 tier==='휴면'을 Z(휴면) 칸으로 보낸다", "a.tier==='휴면'" in INDEX and "?'Z':a.tier" in INDEX)
check("⑤ index.html TIER_ORDER/LEAGUES 에서 0티어 칸을 뺐다",
      "label:'0티어'" not in INDEX and "const TIER_ORDER=['1上'" in INDEX)
dseg = DRAFT[DRAFT.index("async function loadTiers"):]
dseg = dseg[:dseg.index("백엔드 어댑터")]
check("⑤ draft.html loadTiers 가 휴면 열을 \"휴면\"으로 매핑", 'colTier[c]="휴면"' in dseg and '/^휴면/' in dseg)
check("⑤ draft.html TIER_RANK 에 \"0\"이 없다", re.search(r'const TIER_RANK=\{[^}]*\}', DRAFT).group(0).find('"0"') < 0)

print("\nALL PASS" if not FAILS else "\n실패 %d건: %s" % (len(FAILS), FAILS))
sys.exit(0 if not FAILS else 1)

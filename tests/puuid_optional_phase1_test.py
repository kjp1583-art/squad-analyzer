# -*- coding: utf-8 -*-
"""🔒 PUUID 분리 1단계 — PUUID 열이 있어도(기존 100% 동일) 없어도 분석기가 깨지지 않는다. `python3 tests/puuid_optional_phase1_test.py`

  공개 시트에서 PUUID 열을 떼어 낼 1단계(코드 호환) 작업의 회귀 시험. 합성 데이터만 쓴다(실제 시트·네트워크 0).
  A 계약(소스) — 'PUUID' 가 missing_headers 자동 치유 목록에 다시 들어오지 않는다 · 시트 읽기 .index("PUUID") 는 가드와 함께만
  B _clan_index — PUUID 열이 있으면 예전처럼 사람키=puuid · 없으면 "nm:닉" 키로 같은 집계(본계+부계 LINK 합산 포함)
  C _pool_rows / _clan_pu / _clan_line / _my_champ_pool — PUUID 없어도 챔프폭·포지션 라인·맞대결이 나온다
  D last_skin_entries_for_game — PUUID 열 없으면 소환사명으로 스킨을 찾는다(있을 때는 puuid 기준 그대로)
  E _web_member_agg_build — PUUID 없어도 사람 단위 집계(550전) 그대로
  F cross_game_titles · sheet_report_block — PUUID 열 없는 행에서도 예외 없이 돈다
"""
import os
import re
import sys
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from _analyzer_headless import load_analyzer  # noqa: E402

S = load_analyzer()
SRC = open(os.path.join(ROOT, "desktop", "squad_analyzer.py"), encoding="utf-8").read()


class _WS:
    def __init__(self, title, rows):
        self.title = title
        self.rows = rows


class _SS:
    def __init__(self, tabs):
        self.tabs = tabs

    def worksheet(self, name):
        if name not in self.tabs:
            raise KeyError(name)
        return self.tabs[name]


HDR = ["게임ID", "날짜", "소환사명", "PUUID", "진영", "포지션", "챔피언", "밴", "결과",
       "KDA", "매치평가", "패치버전", "점수", "지표"]
HDR_NOPU = [h for h in HDR if h != "PUUID"]


def days_ago(n):
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(time.time() - n * 86400))


def row(game, pu, name, champ, pos, team, res, date, ban="", puuid_col=True):
    r = [game, date, name, pu, team, pos, champ, ban, res, "5/2/7", "MVP", "15.22", "6.5", ""]
    return r if puuid_col else [v for i, v in enumerate(r) if i != 3]


def build_rows(puuid_col=True):
    """본계(main1) ↔ 부계(alt1) 가 LINK_ACCOUNT 로 이어진 한 사람 + 상대 4명 + 맞대결 1판."""
    mk = lambda *a: row(*a, puuid_col=puuid_col)
    rows = [list(HDR if puuid_col else HDR_NOPU)]
    for i in range(12):
        rows.append(mk(f"g-main-a{i}", "main1", "본계#KR1", "브라이어", "정글", "블루팀",
                       "승리" if i % 3 else "패배", days_ago(5), "브라이어"))
    for i in range(8):
        rows.append(mk(f"g-main-b{i}", "main1", "본계#KR1", "녹턴", "정글", "블루팀",
                       "승리" if i % 2 else "패배", days_ago(60)))
    for i in range(12):
        rows.append(mk(f"g-main-c{i}", "main1", "본계#KR1", "카직스", "정글", "블루팀",
                       "승리" if i % 4 else "패배", days_ago(400)))
    for i in range(5):
        rows.append(mk(f"g-alt-a{i}", "alt1", "부계#KR1", "세주아니", "정글", "레드팀",
                       "승리" if i % 2 else "패배", days_ago(3)))
    for i in range(20):
        rows.append(mk(f"g-p2-{i}", "p2", "둘째#KR1", "아리", "미드", "레드팀",
                       "승리" if i % 2 else "패배", days_ago(10)))
    for i in range(6):
        rows.append(mk(f"g-p5-{i}", "p5", "다섯째#KR1", "아트록스", "탑", "레드팀",
                       "승리" if i % 2 else "패배", days_ago(40)))
    for i in range(6):
        rows.append(mk(f"g-p4-{i}", "p4", "넷째#KR1", "쓰레쉬", "서폿", "레드팀",
                       "승리" if i % 2 else "패배", days_ago(30)))
    for i in range(6):
        rows.append(mk(f"g-p3-{i}", "p3", "셋째#KR1", "진", "원딜", "레드팀",
                       "승리" if i % 3 else "패배", days_ago(20)))
    rows.append(mk("g-h2h-1", "main1", "본계#KR1", "브라이어", "정글", "블루팀", "패배", days_ago(7)))
    rows.append(mk("g-h2h-1", "p2", "둘째#KR1", "아리", "미드", "레드팀", "승리", days_ago(7)))
    return rows


LINK_ROWS = [["본계정", "부계정"], ["본계#KR1", "부계#KR1"]]


def _setup(rows):
    tabs = {"CLASSIC_NORMAL": _WS("CLASSIC_NORMAL", rows), "LINK_ACCOUNT": _WS("LINK_ACCOUNT", LINK_ROWS)}
    S.global_spreadsheet = _SS(tabs)
    S.get_sheet_data_cached = lambda tab, force=False, prefer_service=False: tabs[tab.title].rows
    S.get_worksheet_cached = lambda ss, name: tabs.get(name)
    S.global_alt_map = {}
    S._CLAN_IDX = {"ts": 0.0, "by_pu": {}, "h2h": {}, "h2h_pos": {}, "syn": {}, "nm2pu": {},
                   "pu2grp": {}, "grp": {}, "grp_names": {}}
    S._POOLROWS_CACHE = {"ts": {}, "data": {}}
    S._BU_PU_CACHE = {}
    S._DRAFT_POOL_CACHE = {}
    return tabs


class A_Contract(unittest.TestCase):
    """소스 계약 — PUUID 열을 자동으로 다시 만들지 않는다 · 열 인덱스는 가드와 함께만 읽는다."""

    def test_puuid_not_autocreated(self):
        self.assertNotIn('missing_headers.append("PUUID")', SRC)
        self.assertNotIn('if "PUUID" not in headers_row:', SRC)
        self.assertIn("# 🔒 [PUUID 분리 1단계] 'PUUID' 를 자동 치유 목록에서 뺐다", SRC)
        # 자동 치유 목록 자체는 남아 있다(다른 상세 열은 예전처럼 자동 생성)
        for need in ("밴", "결과", "KDA", "매치평가", "패치버전", "점수", "딜량", "아이템", "주룬", "보조룬", "스펠", "지표"):
            self.assertIn('if "%s" not in headers_row: missing_headers.append("%s")' % (need, need), SRC)

    def test_every_puuid_index_is_guarded(self):
        """`.index("PUUID")` 줄마다 같은 줄 또는 바로 윗줄(if)에서 "PUUID" in ... 로 먼저 확인한다."""
        lines = SRC.splitlines()
        hits = [(i, ln) for i, ln in enumerate(lines) if '.index("PUUID")' in ln]
        self.assertGreaterEqual(len(hits), 5)
        for i, ln in hits:
            if 'if "PUUID" in' in ln:            # 한 줄 조건식 (… if "PUUID" in headers else -1)
                continue
            ctx = "\n".join(lines[max(0, i - 6):i + 1])
            self.assertTrue(re.search(r'"PUUID"\s+in\s+(headers|headers_row|headers_ch|hd)', ctx)
                            or "_nmkey" in ctx or "c_pu < 0" in ctx or "c_pu >= 0" in ctx
                            or "if c_pu >= 0" in ctx or 'if "PUUID" in' in ctx,
                            "가드 없는 PUUID 열 인덱스: %d %s" % (i + 1, ln.strip()))

    def test_analyzer_does_not_need_puuid_for_new_rows(self):
        # 시작 기록의 칸 채우기는 set_val 이 헤더 유무를 보고 건너뛴다(있으면 그대로 쓴다)
        self.assertIn('set_val("PUUID", p_puuid)', SRC)
        self.assertIn("if col_name in headers_row: row_data[headers_row.index(col_name)] = val", SRC)
        # 표준 19열 폴백 헤더는 새 시트용이라 그대로 둔다
        self.assertIn('"게임ID", "날짜", "소환사명", "PUUID", "진영"', SRC)


class B_ClanIndex(unittest.TestCase):
    def tearDown(self):
        pass

    def test_with_puuid_unchanged(self):
        _setup(build_rows(True))
        idx = S._clan_index(True)
        k = S._idx_pu(idx, "main1")
        self.assertEqual(k, S._idx_pu(idx, "alt1"))          # LINK 그룹 = 한 사람 키
        self.assertIn(k, idx["by_pu"])
        self.assertEqual(idx["by_pu"][k]["g"], 12 + 8 + 12 + 5 + 1)
        self.assertIn("세주아니", idx["by_pu"][k]["champs"])
        self.assertTrue(any(k in kk for kk in idx["h2h"]))
        self.assertEqual(idx["nm2pu"].get("본계"), k)

    def test_without_puuid_name_keys(self):
        _setup(build_rows(False))
        idx = S._clan_index(True)
        self.assertTrue(idx["by_pu"], "PUUID 열이 없어도 인덱스가 비면 안 된다")
        self.assertTrue(all(str(k).startswith("nm:") for k in idx["by_pu"]), list(idx["by_pu"])[:5])
        k_main = S._clan_pu("", "본계#KR1", idx)
        self.assertTrue(k_main.startswith("nm:"))
        e = S._idx_ent(idx, k_main)
        self.assertTrue(e)
        self.assertEqual(e["g"], 12 + 8 + 12 + 5 + 1)        # 본계+부계 LINK 합산 그대로
        self.assertIn("브라이어", e["champs"])
        self.assertIn("세주아니", e["champs"])
        self.assertEqual(str(e["name"]), "본계#KR1")
        # 부계 이름으로 불러도 같은 사람 키
        self.assertEqual(S._clan_pu("", "부계#KR1", idx), k_main)
        self.assertEqual(idx["nm2pu"].get("본계"), k_main)

    def test_clan_line_and_pairs_without_puuid(self):
        _setup(build_rows(False))
        idx = S._clan_index(True)
        k_main = S._clan_pu("", "본계#KR1", idx)
        k_p2 = S._clan_pu("", "둘째#KR1", idx)
        line = S._clan_line(k_main, idx)
        self.assertIn("본계", line)
        self.assertIn("38판", line)
        self.assertIn("세주아니", line)
        h2h = S._pair_txt(k_main, k_p2, idx, "h2h", 1)
        self.assertIn("1판", h2h)


class C_Pools(unittest.TestCase):
    def test_pool_rows_and_my_pool_without_puuid(self):
        _setup(build_rows(False))
        idx = S._clan_index(True)
        k_main = S._clan_pu("", "본계#KR1", idx)
        pool = S._pool_by_puuid(k_main, limit=5)
        self.assertTrue(pool)
        self.assertEqual(pool[0][0], "브라이어")
        self.assertIn("세주아니", [p[0] for p in pool])
        self.assertEqual(pool[0][4] >= 12, True)             # 최근 90일 판수
        # 내 챔프풀(이름 키) — nm2pu 로 같은 사람을 찾는다
        S._DRAFT_POOL_CACHE = {}
        mp = S._my_champ_pool("본계", limit=5)
        self.assertTrue(mp)
        self.assertEqual(mp[0][0], "브라이어")
        self.assertIn("세주아니", [p[0] for p in mp])

    def test_pool_rows_with_puuid_unchanged(self):
        _setup(build_rows(True))
        S._clan_index(True)
        pool = S._pool_by_puuid("main1", limit=5)
        self.assertEqual(pool[0][0], "브라이어")
        self.assertEqual(pool[0][1], 12 + 1)                 # 브라이어 12판 + 맞대결 1판


class D_LastSkin(unittest.TestCase):
    def test_without_puuid_matches_by_name(self):
        now = 1000000.0
        skins = {"pu-a": {"name": "가#KR1", "skin_id": 4, "at": now - 60},
                 "pu-b": {"name": "나", "skin_id": 0, "at": now - 60}}
        head = [h for h in ["게임ID", "날짜", "소환사명", "PUUID", "진영", "포지션", "챔피언"] if h != "PUUID"]
        rows = [head,
                ["1", "2026-11-20 21:00", "가#KR1", "블루팀", "미드", "아리"],
                ["1", "2026-11-20 21:00", "나", "블루팀", "탑", "누누와 윌럼프"]]
        ents = S.last_skin_entries_for_game(rows, head, "1", skins=skins, now=now)
        self.assertEqual([(e["puuid"], e["champion"], e["skin_id"]) for e in ents],
                         [("pu-a", "아리", 4), ("pu-b", "누누와윌럼프", 0)])

    def test_with_puuid_still_uses_puuid(self):
        now = 1000000.0
        skins = {"pu-a": {"name": "다른이름", "skin_id": 7, "at": now - 60}}
        head = ["게임ID", "소환사명", "PUUID", "챔피언"]
        rows = [head, ["1", "가#KR1", "PU-A", "아리"]]
        ents = S.last_skin_entries_for_game(rows, head, "1", skins=skins, now=now)
        self.assertEqual([(e["puuid"], e["skin_id"]) for e in ents], [("pu-a", 7)])

    def test_header_without_puuid_and_name_returns_empty_not_raise(self):
        head = ["게임ID", "챔피언"]
        self.assertEqual(S.last_skin_entries_for_game([head, ["1", "아리"]], head, "1",
                                                     skins={"pu-a": {"name": "가", "skin_id": 1, "at": 1.0}}), [])


class E_WebMemberAgg(unittest.TestCase):
    def _rows(self, puuid_col=True):
        head = ["게임ID", "소환사명", "PUUID", "챔피언", "결과", "KDA", "딜량", "지표", "포지션"]
        if not puuid_col:
            head = [h for h in head if h != "PUUID"]
        rows = [head]
        mk = lambda *c: c if puuid_col else (c[0], c[1], c[3], c[4], c[5], c[6], c[7], c[8])
        for i in range(549):
            rows.append(mk(f"g{i}", "맛동산장인유미#KR1", "pu-main", "유미",
                           "승리" if i < 262 else "패배", "1/1/10", "10000", "m30|kp50", "서폿"))
        rows.append(mk("g-alt", "부계유미#KR1", "pu-alt", "카르마", "패배", "0/5/2", "3000", "m30|kp20", "서폿"))
        for i in range(3):
            rows.append(mk(f"g-bad{i}", "맛동산장인유미#KR1", "pu-main", "유미", "결과 대기", "", "", "", "서폿"))
        rows.append(mk("g0", "부계유미#KR1", "pu-alt", "카르마", "승리", "", "", "", "서폿"))
        return rows

    LINK = [["본계정", "부계정"], ["맛동산장인유미#KR1", "부계유미#KR1"]]

    def _build(self, rows):
        tabs = {"CLASSIC_NORMAL": _WS("CLASSIC_NORMAL", rows), "LINK_ACCOUNT": _WS("LINK_ACCOUNT", self.LINK)}
        S.global_spreadsheet = _SS(tabs)
        S.get_sheet_data_cached = lambda tab, force=False, prefer_service=False: tabs[tab.title].rows
        S.get_worksheet_cached = lambda ss, name: tabs.get(name)
        S.global_alt_map = {}
        return S._web_member_agg_build()

    def test_with_puuid_unchanged(self):
        agg = self._build(self._rows(True))
        e1, e2 = agg["pu-main"], agg["pu-alt"]
        self.assertIs(e1, e2)
        self.assertEqual((e1["g"], e1["w"]), (550, 262))
        self.assertEqual(e1["pos"]["서폿"], 550)

    def test_without_puuid_name_key(self):
        agg = self._build(self._rows(False))
        uniq = {id(v): v for v in agg.values()}
        self.assertEqual(len(uniq), 1, "본계+부계 LINK 가 한 사람으로 합산돼야 한다")
        e = next(iter(uniq.values()))
        self.assertEqual((e["g"], e["w"]), (550, 262))
        self.assertEqual(e["pos"]["서폿"], 550)
        self.assertIn("nm:맛동산장인유미", agg)
        self.assertTrue(any("부계유미" in (n or "") for n in e["names"]))


class F_OtherReaders(unittest.TestCase):
    def test_cross_game_titles_without_puuid(self):
        rows = build_rows(False)
        out = S.cross_game_titles(rows, "g-main-a0")
        self.assertIsInstance(out, list)

    def test_sheet_report_block_without_puuid(self):
        rows = build_rows(False)
        # 이 판 행 하나를 MVP 로 바꿔 시트 기준 리포트 블록이 만들어지게 한다
        for r in rows[1:]:
            if r[0] == "g-main-a0":
                r[HDR_NOPU.index("매치평가")] = "MVP"
        blk = S.sheet_report_block(rows, "g-main-a0", mine=None)
        self.assertIsInstance(blk, str)
        self.assertIn("MVP", blk)


if __name__ == "__main__":
    unittest.main(verbosity=2)

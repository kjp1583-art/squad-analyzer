# -*- coding: utf-8 -*-
"""🏅 [v83.92] 경기 상세 '1등~10등'이 MVP와 같은 기준(포지션 Z-score)인지 재는 시험.

왜: AI점수 절대 눈금이 라인마다 달라(원딜·정글은 높고 서폿은 낮다) 원점수로 등수를 매기면
   '1등'이 분석기가 고른 MVP와 다른 사람에게 붙는다(2026-11-30 21:30 판: 원점수 1등 원딜 36.0 ↔ MVP 탑 31.9).
   → 분석기가 v83.91(2026-11-30 17:49)부터 Z-score로 MVP·ACE를 고르므로, 그 뒤 판은 웹 등수도 Z로 세운다.

재는 것
  ① v83.91 이후 협곡 판 — 포지션 Z-score 1등에게 MVP 딱지·'10명 중 1등'(기존엔 원점수 1등 원딜이 👑 1등, MVP는 탑)
  ② v83.91 이전 협곡 판 — 옛 기록과 맞도록 원점수 정렬 그대로(탑은 3등, '포지션 보정' 없음)
  ③ 진 팀 선수가 전체 Z 1등인 판 — 왕관은 한 개, MVP에게(ACE가 1등 자리를 차지해도 모순이 안 보이게)
  ④ MVP 기록이 없는 판 — 예전처럼 원점수 1등에게 👑
  ⑤ 포지션을 모르는 참가자가 있는 판 — Z와 원점수를 섞지 않고 원점수 정렬로 폴백
  ⑥ 칼바람 — 대상 아님(포지션이 다 있어도 원점수 정렬)

합성 시트(가짜 닉네임·PUUID)만 쓴다 — 실제 시트·닉네임은 저장소에 올리지 않는다.
  python3 tests/web_detail_rank_zscore_test.py            (playwright·openpyxl 필요)
"""
import asyncio
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "web_replay"))
import replay  # noqa: E402

WEB_SRC = os.environ.get("WEB_SRC") or os.path.join(ROOT, "index.html")
NOW = "2026-11-30T22:30:00"          # 웹 시계 고정 — 90일 창·최근 30일 창이 흔들리지 않게
POST = "2026-11-30 21:30"            # v83.91(2026-11-30 17:49) 이후
PRE = "2026-11-30 06:35"             # 이전

COLS = ["게임ID", "날짜", "소환사명", "PUUID", "진영", "포지션", "챔피언", "밴", "결과", "매치평가",
        "패치버전", "KDA", "점수", "딜량", "아이템", "주룬", "보조룬", "스펠", "지표"]

# 실제 2026-11-30 21:30 판(#8480085936)의 점수 모양 — 원점수 1등은 원딜 36.0, 포지션 Z 1등은 탑 31.9
MID_TOP, MID_JGL, MID_MID, MID_BOT, MID_SUP = 31.9, 33.8, 21.4, 36.0, 29.9
LOSE_TOP, LOSE_JGL, LOSE_MID, LOSE_BOT, LOSE_SUP = 16.2, 18.7, 22.8, 11.1, 23.3


def _rows(gid, when, blue, red, tag):
    """blue/red: [(포지션, 점수, 매치평가)] → 시트 행(양 팀 5명씩)."""
    out = [COLS]
    for side, team, res in (("블루팀", blue, "승리"), ("레드팀", red, "패배")):
        for i, (pos, score, ev) in enumerate(team):
            name = "시험%s%s%d#KR1" % (tag, side[0], i)
            out.append([gid, when, name, "pu-%s-%d-%s" % (gid, i, side[0]), side, pos, "챔프%d" % i, "",
                        res, ev, "v16.23", "1/1/1", str(score), "10000", "", "", "", "", ""])
    return out


def build_tabs():
    """합성 탭 — 협곡 6판 + 칼바람 1판."""
    std_blue = [("탑", MID_TOP, "MVP"), ("정글", MID_JGL, ""), ("미드", MID_MID, ""), ("원딜", MID_BOT, ""), ("서폿", MID_SUP, "")]
    std_red = [("탑", LOSE_TOP, ""), ("정글", LOSE_JGL, ""), ("미드", LOSE_MID, ""), ("원딜", LOSE_BOT, ""), ("서폿", LOSE_SUP, "ACE")]
    # ① v83.91 이후 — 분석기가 Z-score로 MVP(탑 31.9)·ACE(서폿 23.3)를 골랐다
    g1 = _rows("#9900000001", POST, std_blue, std_red, "가")
    # ② v83.91 이전 — 옛 분석기는 원점수 최고(원딜 36.0)를 MVP로 남겼다
    old_blue = [("탑", MID_TOP, ""), ("정글", MID_JGL, ""), ("미드", MID_MID, ""), ("원딜", MID_BOT, "MVP"), ("서폿", MID_SUP, "")]
    g2 = _rows("#9900000002", PRE, old_blue, std_red, "나")
    # ③ 진 팀 선수가 전체 Z 1등 — MVP(이긴 팀 탑 40)보다 진 팀 서폿 40의 Z가 조금 높다
    g3 = _rows("#9900000003", POST,
               [("탑", 40, "MVP"), ("정글", 20, ""), ("미드", 20, ""), ("원딜", 20, ""), ("서폿", 20, "")],
               [("탑", 20, ""), ("정글", 20, ""), ("미드", 20, ""), ("원딜", 20, ""), ("서폿", 40, "ACE")], "다")
    # ④ MVP 기록이 없는 판(마감 전·평가 미기록)
    g4 = _rows("#9900000004", POST,
               [("탑", MID_TOP, ""), ("정글", MID_JGL, ""), ("미드", MID_MID, ""), ("원딜", MID_BOT, ""), ("서폿", MID_SUP, "")],
               [("탑", LOSE_TOP, ""), ("정글", LOSE_JGL, ""), ("미드", LOSE_MID, ""), ("원딜", LOSE_BOT, ""), ("서폿", LOSE_SUP, "")], "라")
    # ⑤ 포지션을 모르는 참가자가 섞인 판 — Z로 줄 세우면 안 된다
    g5 = _rows("#9900000005", POST,
               [("탑", MID_TOP, ""), ("정글", MID_JGL, ""), ("미드", MID_MID, ""), ("원딜", MID_BOT, "MVP"), ("", MID_SUP, "")],
               std_red, "마")
    # ⑥ 칼바람 — 포지션이 다 있어도 대상 아님(원점수 최고 원딜 36.0이 MVP)
    g6 = _rows("#9900000006", POST, old_blue, std_red, "바")
    return {"CLASSIC_NORMAL": g1 + g2[1:] + g3[1:] + g4[1:] + g5[1:], "KIWI_KIWI": g6}


def make_xlsx(path):
    import openpyxl
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for name, rows in build_tabs().items():
        ws = wb.create_sheet(name)
        for r in rows:
            ws.append(r)
    wb.save(path)
    return path


ROW_JS = """(ids)=>{
  const box=document.createElement('div'), out={};
  for(const id of ids){
    const g=GAMES.get(id); if(!g){ out[id]=null; continue; }
    box.innerHTML=gameDetailHtml(g);
    out[id]=[...box.querySelectorAll('.prow')].map(r=>{
      const rk=r.querySelector('.rk'), nm=r.querySelector('.clickname'), po=r.querySelector('.pos');
      return {name:nm?nm.textContent.trim():'', pos:po?po.textContent.trim():'',
              rk:rk?rk.textContent.trim():'', title:rk?(rk.getAttribute('title')||''):''};
    });
  }
  return out;
}"""

RIFT_IDS = ["#9900000001", "#9900000002", "#9900000003", "#9900000004", "#9900000005"]
ARAM_IDS = ["#9900000006"]


def _by(rows, pos=None, rk=None):
    return [r for r in rows if (pos is None or r["pos"] == pos) and (rk is None or r["rk"] == rk)]


class DetailRankTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="rankz_")
        cls.xlsx = make_xlsx(os.path.join(cls.tmp, "synth.xlsx"))

        async def after(pg):
            await pg.evaluate("(c)=>loadCategory(c)", "aram")
            await pg.wait_for_function(
                "()=>{const s=document.querySelector('#status'); return !!s && s.textContent.startsWith('칼바람 —') && /플레이어 \\d+명/.test(s.textContent);}",
                timeout=120000)
            await pg.wait_for_timeout(600)
            return await pg.evaluate(ROW_JS, ARAM_IDS)

        cls.res = asyncio.run(replay.replay(WEB_SRC, xlsx=cls.xlsx, now=NOW, cats=("rift",), shots=False,
                                            quiet=True, evals=("(" + ROW_JS + ")(" + json.dumps(RIFT_IDS) + ")",), after=after))
        cls.rift = cls.res["evals"][0]
        cls.aram = cls.res["after"]

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    # ---------- 하네스 ----------
    def test_harness(self):
        log = self.res["meta"]["log"]
        self.assertEqual(log["pageerror"], [], "웹이 예외를 던졌다")
        for gid in ("#9900000001", "#9900000002", "#9900000003", "#9900000004", "#9900000005"):
            self.assertIsNotNone(self.rift.get(gid), "%s 가 GAMES 에 없다(최근 30일 창 확인)" % gid)

    # ---------- ① 이후 판 = 포지션 Z ----------
    def test_zscore_rank_matches_mvp(self):
        rows = self.rift["#9900000001"]
        top = _by(rows, pos="탑")[0]
        bot = _by(rows, pos="원딜")[0]
        self.assertEqual(top["rk"], "MVP", "포지션 Z 1등(탑 31.9)이 MVP 자리를 가져야 한다")
        self.assertIn("10명 중 1등", top["title"])
        self.assertIn("포지션 보정", top["title"])
        self.assertEqual(bot["rk"], "2등", "원점수 1등(원딜 36.0)은 포지션 보정 뒤 2등")
        self.assertEqual(_by(rows, rk="1등"), [], "MVP가 1등이면 '1등' 딱지가 따로 붙지 않는다")
        self.assertEqual([r for r in rows if "👑" in r["rk"]], [], "MVP가 1등이면 왕관은 따로 안 붙는다")

    # ---------- ② 이전 판 = 원점수 그대로 ----------
    def test_old_games_keep_raw_order(self):
        rows = self.rift["#9900000002"]
        top = _by(rows, pos="탑")[0]
        bot = _by(rows, pos="원딜")[0]
        self.assertEqual(bot["rk"], "MVP")
        self.assertEqual(top["rk"], "3등", "옛 판은 원점수 정렬(36.0 > 33.8 > 31.9)")
        for r in rows:
            self.assertNotIn("포지션 보정", r["title"], "옛 판 툴팁에 포지션 보정이 붙으면 안 된다")

    # ---------- ③ 진 팀이 전체 1등인 판 ----------
    def test_crown_moves_to_mvp(self):
        rows = self.rift["#9900000003"]
        crown = [r for r in rows if "👑" in r["rk"]]
        self.assertEqual(len(crown), 1, "왕관은 판당 한 개")
        self.assertEqual(crown[0]["rk"], "👑 MVP", "전체 1등이 MVP가 아니면 왕관은 MVP에게")
        ace = _by(rows, rk="ACE")
        self.assertEqual(len(ace), 1)
        self.assertIn("10명 중 1등", ace[0]["title"], "진 팀 서폿(ACE)이 전체 1등")

    # ---------- ④ MVP 없는 판 ----------
    def test_no_mvp_crowns_rank1(self):
        rows = self.rift["#9900000004"]
        crown = [r for r in rows if "👑" in r["rk"]]
        self.assertEqual(len(crown), 1)
        self.assertEqual(crown[0]["rk"], "👑 1등")
        self.assertIn("포지션 보정", crown[0]["title"], "MVP가 없어도 등수는 Z 기준")

    # ---------- ⑤ 포지션 모르는 판 ----------
    def test_missing_position_falls_back(self):
        rows = self.rift["#9900000005"]
        for r in rows:
            self.assertNotIn("포지션 보정", r["title"], "포지션을 모르면 Z와 원점수를 섞지 않는다")
        self.assertEqual(_by(rows, pos="원딜")[0]["rk"], "MVP")
        self.assertEqual(_by(rows, pos="탑")[0]["rk"], "3등")

    # ---------- ⑥ 칼바람 ----------
    def test_aram_stays_raw(self):
        rows = self.aram.get("#9900000006")
        self.assertIsNotNone(rows, "칼바람 판이 없다")
        for r in rows:
            self.assertNotIn("포지션 보정", r["title"], "칼바람은 대상 아님")
        self.assertEqual(_by(rows, pos="원딜")[0]["rk"], "MVP")
        self.assertEqual(_by(rows, pos="탑")[0]["rk"], "3등", "칼바람은 원점수 정렬(36.0 > 33.8 > 31.9)")


if __name__ == "__main__":
    unittest.main(verbosity=2)

# -*- coding: utf-8 -*-
"""🏅 [v83.93] 경기 상세 1등~10등이 원점수(AI점수 그대로) 순서인지 재는 회귀 시험.

v83.92 에서 웹 등수를 포지션 Z-score 로 바꿨다가 v83.93 에서 원점수로 되돌렸다(사장님: "롤백하자").
되돌린 뒤에도 등수·👑·MVP/ACE 딱지가 예전 모양 그대로인지 고정한다.

재는 것
  ① 모든 판(마감 시각과 무관하게) 원점수 내림차순 — 36.0 > 33.8 > 31.9 …
  ② 1등에게 👑 — MVP 딱지가 붙은 사람이 1등이면 그 자리에 딱지만(예전 모양 그대로)
  ③ MVP 기록이 1등이 아닌 옛 판 — 1등에게 👑, MVP 에게는 MVP 딱지와 '10명 중 N등'
  ④ MVP 기록이 없는 판 — 1등에게 👑
  ⑤ 칼바람 — 같은 규칙
  ⑥ 어느 판에도 '포지션 보정' 툴팁이 없다(Z-score 장치가 사라졌다)

합성 시트(가짜 닉네임·PUUID)만 쓴다 — 실제 시트·닉네임은 저장소에 올리지 않는다.
  python3 tests/web_detail_rank_raw_test.py            (playwright·openpyxl 필요)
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
NOW = "2026-12-01T22:30:00"          # 웹 시계 고정
POST = "2026-11-30 21:30"            # v83.91 이후 — Z-score 로 MVP 가 기록된 판
PRE = "2026-11-30 06:35"             # v83.91 이전 판

COLS = ["게임ID", "날짜", "소환사명", "PUUID", "진영", "포지션", "챔피언", "밴", "결과", "매치평가",
        "패치버전", "KDA", "점수", "딜량", "아이템", "주룬", "보조룬", "스펠", "지표"]

# 실제 2026-11-30 21:30 판(#8480085936)의 점수 모양 — 원점수 1등은 원딜 36.0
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
    std_blue = [("탑", MID_TOP, ""), ("정글", MID_JGL, ""), ("미드", MID_MID, ""), ("원딜", MID_BOT, ""), ("서폿", MID_SUP, "")]
    std_red = [("탑", LOSE_TOP, ""), ("정글", LOSE_JGL, ""), ("미드", LOSE_MID, ""), ("원딜", LOSE_BOT, ""), ("서폿", LOSE_SUP, "")]
    # ① 새 판(v83.93 이후) — 원점수 1등 원딜이 MVP
    new_blue = [("탑", MID_TOP, ""), ("정글", MID_JGL, ""), ("미드", MID_MID, ""), ("원딜", MID_BOT, "MVP"), ("서폿", MID_SUP, "")]
    new_red = [("탑", LOSE_TOP, ""), ("정글", LOSE_JGL, ""), ("미드", LOSE_MID, ""), ("원딜", LOSE_BOT, ""), ("서폿", LOSE_SUP, "ACE")]
    g1 = _rows("#9910000001", POST, new_blue, new_red, "가")
    # ② 옛 Z-score 판 — 매치평가에 MVP 탑(31.9)이 남아 있다. 등수는 원점수(원딜 1등) 그대로.
    z_blue = [("탑", MID_TOP, "MVP"), ("정글", MID_JGL, ""), ("미드", MID_MID, ""), ("원딜", MID_BOT, ""), ("서폿", MID_SUP, "")]
    z_red = [("탑", LOSE_TOP, ""), ("정글", LOSE_JGL, ""), ("미드", LOSE_MID, ""), ("원딜", LOSE_BOT, ""), ("서폿", LOSE_SUP, "ACE")]
    g2 = _rows("#9910000002", PRE, z_blue, z_red, "나")
    # ③ MVP 기록이 없는 판
    g3 = _rows("#9910000003", POST, std_blue, std_red, "다")
    # ④ 칼바람
    g4 = _rows("#9910000004", POST, new_blue, new_red, "라")
    return {"CLASSIC_NORMAL": g1 + g2[1:] + g3[1:], "KIWI_KIWI": g4}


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

RIFT_IDS = ["#9910000001", "#9910000002", "#9910000003"]
ARAM_IDS = ["#9910000004"]


def _by(rows, pos=None, rk=None):
    return [r for r in rows if (pos is None or r["pos"] == pos) and (rk is None or r["rk"] == rk)]


def _rank_of(rk):
    """딱지 글자('👑 3등'·'MVP'·'ACE') → 등수(모르면 None)."""
    if rk.startswith("👑"):
        rk = rk[1:].strip()
    if rk.endswith("등"):
        return int(rk[:-1])
    return None


class DetailRankRawTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="rankraw_")
        cls.xlsx = make_xlsx(os.path.join(cls.tmp, "synth.xlsx"))

        async def after(pg):
            await pg.evaluate("(c)=>loadCategory(c)", "aram")
            await pg.wait_for_function(
                "()=>{const s=document.querySelector('#status'); return !!s && s.textContent.startsWith('칼바람 —') && s.textContent.includes('플레이어');}",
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
        for gid in RIFT_IDS:
            self.assertIsNotNone(self.rift.get(gid), "%s 가 GAMES 에 없다(최근 30일 창 확인)" % gid)

    def _assert_raw_order(self, rows):
        """10명이 점수 내림차순으로 1등~10등 — MVP/ACE 딱지 자리는 그 사람의 실제 등수."""
        # 36.0 > 33.8 > 31.9 > 29.9 > 23.3 > 22.8 > 21.4 > 18.7 > 16.2 > 11.1
        win = {"원딜": 1, "정글": 2, "탑": 3, "서폿": 4, "미드": 7}
        lose = {"서폿": 5, "미드": 6, "정글": 8, "탑": 9, "원딜": 10}
        for team_map, pick in ((win, lambda c: c[0]), (lose, lambda c: c[-1])):
            for pos, rank in team_map.items():
                cells = _by(rows, pos=pos)
                self.assertEqual(len(cells), 2, "%s 자리가 두 팀에 하나씩 있어야 한다" % pos)
                cell = pick(cells)
                rk = cell["rk"]
                if rk in ("MVP", "ACE"):
                    self.assertIn("%d등" % rank, cell["title"], f"{pos} {rk} 툴팁에 실제 등수가 있어야 한다")
                else:
                    self.assertEqual(_rank_of(rk), rank, f"{pos} 는 원점수 {rank}등이어야 한다(딱지: {rk!r})")

    # ---------- ① 새 판 ----------
    def test_new_game_ranks_by_raw_score(self):
        rows = self.rift["#9910000001"]
        self._assert_raw_order(rows)
        self.assertEqual(_by(rows, pos="원딜")[0]["rk"], "MVP", "원점수 1등(원딜 36.0)이 MVP")
        self.assertIn("10명 중 1등", _by(rows, pos="원딜")[0]["title"])

    # ---------- ② 옛 Z-score 판 ----------
    def test_old_zscore_game_ranks_by_raw_score(self):
        rows = self.rift["#9910000002"]
        self._assert_raw_order(rows)
        bot = _by(rows, pos="원딜")[0]
        top = _by(rows, pos="탑")[0]
        self.assertEqual(bot["rk"], "1등", "원점수 1등(원딜 36.0) — 2026-12-30 왕관 이모지 제거")
        self.assertEqual(top["rk"], "MVP", "기록된 MVP 딱지는 그대로")
        self.assertIn("10명 중 3등", top["title"])
        self.assertEqual(len([r for r in rows if "👑" in r["rk"]]), 0, "왕관 이모지 없음")

    # ---------- ③ MVP 없는 판 ----------
    def test_no_mvp_crowns_rank1(self):
        rows = self.rift["#9910000003"]
        self.assertEqual([r for r in rows if "👑" in r["rk"]], [])
        first = _by(rows, rk="1등")
        self.assertEqual(len(first), 1)
        self.assertEqual(first[0]["pos"], "원딜")

    # ---------- ④ 칼바람 ----------
    def test_aram_ranks_by_raw_score(self):
        rows = self.aram.get("#9910000004")
        self.assertIsNotNone(rows, "칼바람 판이 없다")
        self._assert_raw_order(rows)
        self.assertEqual(_by(rows, pos="원딜")[0]["rk"], "MVP")

    # ---------- ⑥ Z-score 흔적 없음 ----------
    def test_no_position_correction_anywhere(self):
        for gid, rows in list(self.rift.items()) + list(self.aram.items()):
            for r in rows or []:
                self.assertNotIn("포지션 보정", r["title"], "%s 에 Z-score 툴팁이 남아 있다" % gid)


if __name__ == "__main__":
    unittest.main(verbosity=2)

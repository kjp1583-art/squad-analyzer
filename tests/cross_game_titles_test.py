# -*- coding: utf-8 -*-
"""🕵 [2026-12-17] 게임 간 타이틀(④ 스토커 · ③ 모두가 내 발아래) '본인 참가판' 기준 회귀 테스트.

사장님 제보(2026-12-17): 동시에 두 방 내전이 돌던 날
`옴팡이#옴팡지게` vs `Widersehen#KR1` 이 #8508245345 · #8508323449 · #8508407950 세 판 연속
같은 맞라이너로 붙어 다 이겼는데 [스토커] 타이틀이 안 떴다.
원인: 판정이 시트 전체 게임ID 목록(gids)을 잘라 최근 3판을 고르고, 그 사이에 다른 방 내전
(#8508251702 · #8508353426)이 끼어 본인 행이 없는 판이 섞이면서 all(opps) 가 False 가 됐다.

재는 것
 ① 본인 3판 사이에 다른 방 내전 2판이 끼어도 [스토커] 정상 판정(시트 전체 기준으론 나올 수 없다)
 ② 4판 연속이면 3판째에서 1회만, 4판째는 중복 미발급
 ③ 3판 중 하나가 패배면 미발급
 ④ ③(10연승)도 본인 참가판 기준 — 다른 방 판이 끼어도 10번째 승리에서 1회, 11연승·패배 뒤엔 미발급
 ⑤ 기존 예외 유지 — 칼바람/'선택안함' 행은 맞라이너 판정에서 빠진다

    python3 tests/cross_game_titles_test.py        (창·네트워크 없이 실행)
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from _analyzer_headless import load_analyzer  # noqa: E402

S = load_analyzer()

HEAD = ["게임ID", "날짜", "소환사명", "PUUID", "진영", "포지션", "챔피언", "결과"]
DATE = "2026-12-17 21:05"
LANES = ["탑", "정글", "미드", "원딜", "서폿"]

ME = "옴팡이#옴팡지게"
OPP = "Widersehen#KR1"
MY_DISP = "옴팡이"
STALKER = "스토커"
STREAK = "모두가 내 발아래"


def _row(gid, name, pos, side, res):
    return [gid, DATE, name, "pu-" + name.split("#")[0].lower(), side, pos, "아리", res]


def _game(gid, me_res="승리", opp_name=OPP, me_pos="미드", me_name=ME):
    """내전 한 판 10행 — 본인은 블루팀 me_pos, 맞라이너는 레드팀 같은 라인."""
    out = []
    for i, lane in enumerate(LANES):
        if lane == me_pos:
            out.append(_row(gid, me_name, lane, "블루팀", me_res))
            out.append(_row(gid, opp_name, lane, "레드팀", "패배" if me_res == "승리" else "승리"))
        else:
            out.append(_row(gid, f"동료{i + 1}-{lane}#KR1", lane, "블루팀", "승리"))
            out.append(_row(gid, f"적{i + 1}-{lane}#KR1", lane, "레드팀", "패배"))
    if me_pos not in LANES:   # 칼바람·'선택안함' — 맞라이너 개념이 없는 행
        out.append(_row(gid, me_name, me_pos, "블루팀", me_res))
        out.append(_row(gid, opp_name, me_pos, "레드팀", "패배" if me_res == "승리" else "승리"))
    return out


def _other_room(gid):
    """다른 방에서 동시에 돌던 내전 — 본인(옴팡이) 행이 없는 10행."""
    out = []
    for i, lane in enumerate(LANES):
        out.append(_row(gid, f"다른방{i + 1}-{lane}#KR1", lane, "블루팀", "승리"))
        out.append(_row(gid, f"다른방상대{i + 1}-{lane}#KR1", lane, "레드팀", "패배"))
    return out


def _sheet(*games):
    rows = [HEAD]
    for g in games:
        rows.extend(g)
    return rows


def _titles(games, this_gid, word=None):
    out = S.cross_game_titles(_sheet(*games), this_gid)
    lines = [t for t in out if MY_DISP in t]
    if word:
        lines = [t for t in lines if word in t]
    return out, lines


class StalkerOwnGamesOnly(unittest.TestCase):
    """④ 스토커 — 본인이 실제로 뛴 판만으로 최근 3판을 센다."""

    GIDS = ("KR_8508245345", "KR_8508323449", "KR_8508407950")   # 실제 12-17 세 판
    ROOM = ("KR_8508251702", "KR_8508353426")                    # 사이에 끼어든 다른 방 두 판

    def _interleaved(self):
        g1, g2, g3 = self.GIDS
        x1, x2 = self.ROOM
        return [_game(g1), _other_room(x1), _game(g2), _other_room(x2), _game(g3)]

    def test_other_room_games_between_own_three_still_awards(self):
        out, mine = _titles(self._interleaved(), self.GIDS[2], STALKER)
        self.assertEqual(len(mine), 1, out)
        self.assertIn("Widersehen", mine[0])

    def test_other_room_games_between_first_two_no_award(self):
        # 2판째까지는 아직 3연속이 아니다
        out, mine = _titles(self._interleaved(), self.GIDS[1], STALKER)
        self.assertEqual(mine, [], out)

    def test_fourth_in_a_row_not_awarded_again(self):
        games = [_game("G1"), _other_room("X1"), _game("G2"), _other_room("X2"),
                 _game("G3"), _other_room("X3"), _game("G4")]
        out3, mine3 = _titles(games, "G3", STALKER)
        self.assertEqual(len(mine3), 1, out3)          # 딱 3판째 1회
        out4, mine4 = _titles(games, "G4", STALKER)
        self.assertEqual(mine4, [], out4)              # 4판째 중복 미발급

    def test_loss_in_the_middle_no_award(self):
        games = [_game("G1"), _other_room("X1"), _game("G2", me_res="패배"),
                 _other_room("X2"), _game("G3")]
        out, mine = _titles(games, "G3", STALKER)
        self.assertEqual(mine, [], out)

    def test_different_opponent_no_award(self):
        games = [_game("G1"), _other_room("X1"), _game("G2", opp_name="다른상대#KR1"), _game("G3")]
        out, mine = _titles(games, "G3", STALKER)
        self.assertEqual(mine, [], out)

    def test_aram_selected_none_rows_excluded(self):
        # [2026-09-25] 칼바람/'선택안함' 행은 아무 상대나 잡혀 이긴 팀 5명이 다 받던 문제 — 그대로 제외
        games = [_game("G1", me_pos="선택안함"), _other_room("X1"),
                 _game("G2", me_pos="선택안함"), _game("G3", me_pos="선택안함")]
        out, mine = _titles(games, "G3", STALKER)
        self.assertEqual(mine, [], out)


class WinStreakOwnGamesOnly(unittest.TestCase):
    """③ 모두가 내 발아래 — 10연승도 본인 참가판 기준(다른 방 판이 끼어도 끊기지 않는다)."""

    def _games(self, n, loss_at=None):
        games = []
        for i in range(1, n + 1):
            games.append(_game(f"W{i}", me_res="패배" if i == loss_at else "승리"))
            games.append(_other_room(f"X{i}"))   # 매 판 사이에 다른 방 내전
        return games

    def test_ten_wins_across_other_room_games(self):
        out, mine = _titles(self._games(10), "W10", STREAK)
        self.assertEqual(len(mine), 1, out)

    def test_eleventh_win_not_awarded_again(self):
        out, mine = _titles(self._games(11), "W11", STREAK)
        self.assertEqual(mine, [], out)

    def test_ninth_win_no_award(self):
        out, mine = _titles(self._games(9), "W9", STREAK)
        self.assertEqual(mine, [], out)

    def test_loss_breaks_streak(self):
        # 9연승 → 패배 → 승리 : 연승이 1로 끊겨 10연승 아님
        games = self._games(10, loss_at=9)
        games.append(_other_room("X10"))
        games.append(_game("W11"))
        out, mine = _titles(games, "W11", STREAK)
        self.assertEqual(mine, [], out)

    def test_ten_wins_only_counts_up_to_this_game(self):
        # 시트에 뒤이은 판이 더 있어도 이번 판(10번째) 기준으로 판정
        out, mine = _titles(self._games(10), "W10", STREAK)
        self.assertEqual(len(mine), 1, out)


class TitlesDoNotDuplicate(unittest.TestCase):
    """중복행이 있어도 사람당 한 줄."""

    def test_no_duplicate_stalker_line(self):
        games = [_game("G1"), _other_room("X1"), _game("G2"), _other_room("X2"), _game("G3")]
        games[-1] = games[-1] + games[-1]   # 같은 판 10행이 두 번 append 된 경우
        out, mine = _titles(games, "G3", STALKER)
        self.assertEqual(len(mine), 1, out)


if __name__ == "__main__":
    unittest.main(verbosity=2)

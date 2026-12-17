"""🔚 막판조사 버튼 — lobby_draft.run_makpan_survey / makpan_tally (네트워크 없이 가짜 LCU 채팅방).
실행: python3 desktop/makpan_survey_test.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lobby_draft as ld

FAIL = []
def check(n, c, info=""):
    print(("PASS " if c else "FAIL ") + n + (f"  — {info}" if (info and not c) else ""))
    if not c: FAIL.append(n)


class FakeLobby:
    """send 가 채팅방에 쌓이고, '1' 이 나간 뒤 클랜원 채팅이 들어오는 흉내."""
    def __init__(self, replies, connect_ok=True, cid="c1"):
        self.base = ""; self.cid = ""; self._cid = cid; self._ok = connect_ok
        self.msgs = [{"body": ".", "fromId": "p9"}]          # 조사 전에 친 '.' — 세면 안 된다
        self.sent = []; self.replies = replies
    def connect(self):
        if self._ok: self.base = "https://x"
        return self._ok
    def chat_id(self):
        self.cid = self._cid; return self.cid
    def send(self, t):
        self.sent.append(t); self.msgs.append({"body": t, "fromId": "host"})
        if t == "1": self.msgs.extend(self.replies)
        return True
    def messages(self): return list(self.msgs)
    def participants(self): return {"host": "방장", "p1": "아 라", "p2": "택 스", "p3": "용 신", "p9": "옛날"}


sleeps = []
lob = FakeLobby([{"body": ".", "fromId": "p1"}, {"body": " , ", "fromId": "p2"}, {"body": ".", "fromId": "p1"},
                 {"body": "ㅋㅋ", "fromId": "p3"}, {"body": ".", "fromId": "p3@kr1.pvp.net"}, {"body": "한 판 더", "fromId": "p3"}])
ok, names, err = ld.run_makpan_survey(lob, sleep=sleeps.append)
check("성공", ok and not err, err)
check("로비 채팅 순서 = 머리줄 · 3 · 2 · 1 · 집계", lob.sent[:4] == [ld.MAKPAN_HEAD, "3", "2", "1"] and lob.sent[4].startswith("🔚 막판 "), lob.sent)
check("머리줄에 '막판조사' — 분석기 채팅 스캔도 조사 시작으로 본다", "막판조사" in ld.MAKPAN_HEAD.replace(" ", ""))
check("카운트 간격 1초 · '1' 뒤 4초 대기", sleeps == [1.0, 1.0, 1.0, 4.0], sleeps)
check("'.'·',' 선언 · 중복 1회 · 번복 반영 · 머리줄 앞 '.' 무시", names == ["아 라", "택 스"], names)
check("집계 줄 = 🔚 막판 2명: 아라, 택스", lob.sent[4] == "🔚 막판 2명: 아라, 택스", lob.sent[4])
check("집계 줄은 'N명' 종료 표기·개시 표기와 안 겹친다(스캔 오동작 없음)",
      "막판조사" not in lob.sent[4].replace(" ", "") and not __import__("re").fullmatch(r"\d+명", lob.sent[4].replace(" ", "")))

lob0 = FakeLobby([])
ok, names, err = ld.run_makpan_survey(lob0, sleep=lambda _x: None)
check("아무도 안 치면 0명", ok and names == [] and lob0.sent[-1] == "🔚 막판 0명", lob0.sent)

bad = FakeLobby([], connect_ok=False)
ok, names, err = ld.run_makpan_survey(bad, sleep=lambda _x: None)
check("롤이 안 켜져 있으면 실패 문구 · 채팅 안 보냄", not ok and "롤" in err and bad.sent == [], err)
nocid = FakeLobby([], cid="")
ok, names, err = ld.run_makpan_survey(nocid, sleep=lambda _x: None)
check("로비 채팅방이 없으면 실패 문구", not ok and "채팅방" in err and nocid.sent == [], err)

# 두 번째 조사는 마지막 머리줄 뒤만 센다
lob2 = FakeLobby([{"body": ".", "fromId": "p1"}])
ld.run_makpan_survey(lob2, sleep=lambda _x: None)
lob2.replies = [{"body": ".", "fromId": "p2"}]
ok, names, err = ld.run_makpan_survey(lob2, sleep=lambda _x: None)
check("다시 누르면 새 조사만 센다", names == ["택 스"], names)

# 러너의 발신자 해석은 그대로(공용 함수로 옮김)
check("DraftRunner._sender = msg_sender", ld.DraftRunner._sender(None, {"fromPid": "p1@x"}, {"p1": "아 라"}) == "아 라")

print(f"\n{'전부 통과' if not FAIL else '실패 %d건' % len(FAIL)}")
sys.exit(1 if FAIL else 0)

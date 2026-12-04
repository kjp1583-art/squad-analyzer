# -*- coding: utf-8 -*-
# 🔗 디스코드ID↔PUUID 조합 누적(ACCOUNT_LINKS) 단위 테스트 — `python desktop/account_link_test.py`
#   실제 함수 소스를 그대로 잘라 exec 한다(GUI·LCU·시트 없이 돈다).
import os, sys, time
SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "squad_analyzer.py"), encoding="utf-8").read()
i = SRC.index('ACCT_LINK_TAB = "ACCOUNT_LINKS"')
j = SRC.index('def _acct_link_record(')
g = {"time": time}
exec(SRC[i:j], g)
plan, HEAD = g["_acct_link_plan"], g["ACCT_LINK_HEAD"]
RES = []
def check(n, c, info=""):
    RES.append(bool(c)); print(("PASS " if c else "FAIL ") + n + (("  — " + str(info)) if info else ""), flush=True)

D1, D2 = "1207546237289496687", "391130390481600512"
P1, P2 = "cac75d28-aaaa", "1d7539aa-bbbb"
rec = [HEAD]
p = plan(rec, D1, P1, "본계#KR1", "2026-12-04 17:00:00")
check("새 조합은 덧붙인다", p == ("append", [D1, P1, "본계#KR1", "2026-12-04 17:00:00", "2026-12-04 17:00:00", "1"]), p)
rec.append(p[1])
p = plan(rec, D1, P2, "부계#KR1", "2026-12-04 18:00:00")
check("같은 디스코드·다른 계정은 새 줄(덮어쓰지 않는다)", p[0] == "append" and p[1][1] == P2, p)
rec.append(p[1])
p = plan(rec, D1, P1.upper(), "본계새닉#KR1", "2026-12-05 09:00:00")
check("같은 조합은 그 줄만 갱신(PUUID 대소문자 무시)", p[0] == "update" and p[1] == 2, p)
check("처음확인은 유지·마지막확인·횟수 갱신·닉 최신화",
      p[2] == [D1, P1.lower(), "본계새닉#KR1", "2026-12-04 17:00:00", "2026-12-05 09:00:00", "2"], p[2])
check("두 번째 줄도 행번호 정확", plan(rec, D1, P2, "", "x")[1] == 3)
check("닉이 비면 기존 닉 유지", plan(rec, D1, P2, "", "x")[2][2] == "부계#KR1")
check("다른 디스코드·같은 계정도 별도 조합", plan(rec, D2, P1, "n", "x")[0] == "append")
check("디스코드ID 없음 → 안 씀", plan(rec, "", P1, "n", "x") is None)
check("디스코드ID 숫자 아님 → 안 씀", plan(rec, "None", P1, "n", "x") is None)
check("PUUID 없음 → 안 씀", plan(rec, D1, "", "n", "x") is None)
check("빈 시트도 덧붙이기", plan([], D1, P1, "n", "x")[0] == "append")
bad = [HEAD, [D1, P1, "n", "", "", "abc"]]
check("깨진 횟수·처음확인 칸은 복구", plan(bad, D1, P1, "n", "T")[2][3:] == ["T", "T", "1"], plan(bad, D1, P1, "n", "T"))
check("record 함수가 ONLINE_USERS 갱신 뒤 불린다", "_acct_link_record(global_discord_id, global_my_puuid, c_name)" in SRC)

print(f"\n{sum(RES)}/{len(RES)} 통과")
sys.exit(0 if all(RES) else 1)

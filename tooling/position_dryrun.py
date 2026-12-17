#!/usr/bin/env python3
"""과거 전적 포지션 재배정 드라이런 리포트 (T8-S2) — 시트를 **읽기만** 한다. 쓰는 코드가 없다.

  python3 tooling/position_dryrun.py --xlsx squad_sheet.xlsx [--out report.md]

desktop/position_assign.py(5×5 점수표 · 120순열)를 시트 CLASSIC_NORMAL 전 팀에 돌려
① 바뀌는 팀·사람 수 ② 수정 전/후 라벨 중복 팀 수 ③ 바뀜 유형(어느 라인 → 어느 라인) ④ 월별 분포
⑤ 확신도 분포 ⑥ 전후 비교 표본(시트 행 번호 포함)을 마크다운으로 쓴다. 실제 반영(백필)은 사장님 승인 뒤 별도 작업.
"""
import collections, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "desktop"))
import position_assign as PA  # noqa: E402

KO = PA.ROLE_KO


def main():
    a = sys.argv
    xlsx = a[a.index("--xlsx") + 1]
    out = a[a.index("--out") + 1] if "--out" in a else None
    import openpyxl
    wb = openpyxl.load_workbook(xlsx, read_only=True, data_only=True)
    rows = [[("" if c is None else c) for c in r] for r in wb["CLASSIC_NORMAL"].values]
    idx = {c: i for i, c in enumerate(rows[0])}
    teams = collections.defaultdict(list)
    for n, r in enumerate(rows[1:], start=2):
        g = (lambda c, r=r: r[idx[c]] if c in idx and idx[c] < len(r) else "")
        if str(g("게임ID")).strip() and str(g("진영")).strip():
            teams[(str(g("게임ID")).strip(), str(g("진영")).strip())].append((n, g))
    sig = PA.Signals.default()
    st = collections.Counter(); kinds = collections.Counter(); month = collections.Counter()
    conf = collections.Counter(); ex = []; last = ""
    for (gid, side), rs in teams.items():
        if len(rs) != 5: st["5명 아님(건너뜀)"] += 1; continue
        ps = [PA.from_sheet_row(g) for _, g in rs]
        for p in ps: p["recorded"] = PA.norm_role(p["recorded"])
        rec = [p["recorded"] for p in ps]
        dup_before = sorted(x for x in rec if x) != sorted(PA.ROLES)
        st["팀"] += 1; st["수정 전 구성 깨진 팀(중복·빈칸)"] += dup_before
        date = str(rs[0][1]("날짜"))[:16]; last = max(last, date)
        res = PA.assign_team(ps, sig)
        if not res["ok"]:
            st["판정 안 함(근거 없음)"] += 1
            st["수정 후 구성 깨진 팀(중복·빈칸)"] += dup_before
            continue
        fin = res["final"]
        st["수정 후 구성 깨진 팀(중복·빈칸)"] += sorted(x for x in fin if x) != sorted(PA.ROLES)
        st["모호해서 기록 유지(hold)"] += res["hold"]
        for c in res["conf"]: conf[c] += 1
        diff = [i for i in range(5) if fin[i] and fin[i] != rec[i]]
        if not diff: continue
        path = ("빈칸 포함 — EOG·밴픽 추측 둘 다 없음" if any(not x for x in rec) else
                "라벨 중복 — 한 사람씩 따로 정해 겹침" if dup_before else
                "구성 온전·사람만 돌아감 — 회전 오기록(인덱스 추측/EOG 오판)")
        st["경로:" + path] += 1
        st["바뀌는 팀"] += 1; st["바뀌는 사람"] += len(diff); month[date[:7]] += 1
        kinds[" · ".join(sorted(f"{KO.get(rec[i], '빈칸')}→{KO[fin[i]]}" for i in diff))] += 1
        ex.append((date, gid, side, [(rs[i][0], str(rs[i][1]("챔피언")), KO.get(rec[i], "빈칸"), KO.get(fin[i], "?"),
                                       res["conf"][i], res["why"][i]) for i in diff]))
    L = ["# 전적 포지션 재배정 드라이런 (T8-S2)", "",
         f"- 대상: 시트 `CLASSIC_NORMAL` 스냅샷(~{last}) · **읽기만 했고 아무것도 쓰지 않았다**",
         "- 방법: `desktop/position_assign.py` 5×5 점수표 · 120순열 전역 최적화 (`tooling/position_dryrun.py`)", "",
         "## 합계", "", "| 항목 | 값 |", "|---|---|"]
    for k in ("팀", "바뀌는 팀", "바뀌는 사람", "수정 전 구성 깨진 팀(중복·빈칸)", "수정 후 구성 깨진 팀(중복·빈칸)",
              "판정 안 함(근거 없음)", "모호해서 기록 유지(hold)", "5명 아님(건너뜀)"):
        L.append(f"| {k} | {st.get(k, 0):,} |")
    L += ["", "## 오기록 경로 추정 (바뀌는 팀 기준)", "",
          "EOG 원본 필드는 지금까지 저장되지 않아 시트 모양으로만 가른다. 이번 PR 부터 분석기가 마감 때 원본을 남긴다"
          "(`%APPDATA%/SquadAnalyzer/position_raw_log.jsonl` · 로그 `[포지션원본]`).", "", "| 경로 | 팀 |", "|---|---|"]
    for k, v in sorted(st.items()):
        if k.startswith("경로:"): L.append(f"| {k[3:]} | {v} |")
    L += ["", "## 확신도 (판정한 선수 전체)", "", "| high | medium | low |", "|---|---|---|",
          f"| {conf['high']:,} | {conf['medium']:,} | {conf['low']:,} |", "",
          "## 바뀜 유형 (상위 20)", "", "| 팀 수 | 바뀜 |", "|---|---|"]
    for k, v in kinds.most_common(20): L.append(f"| {v} | {k} |")
    L += ["", "## 월별 바뀌는 팀", "", "| 월 | 팀 |", "|---|---|"]
    for k, v in sorted(month.items()): L.append(f"| {k} | {v} |")
    L += ["", "## 전후 비교 표본 (최근 40팀)", "", "| 날짜 | 게임 | 진영 | 행 | 챔피언 | 기록 → 배정 | 확신 | 근거 |", "|---|---|---|---|---|---|---|---|"]
    for date, gid, side, ch in sorted(ex, reverse=True)[:40]:
        for rn, c, a_, b_, cf, why in ch:
            L.append(f"| {date} | {gid} | {side[:2]} | {rn} | {c} | {a_} → **{b_}** | {cf} | {why} |")
    txt = "\n".join(L) + "\n"
    if out:
        with open(out, "w", encoding="utf-8") as f: f.write(txt)
        print(f"{out} 작성 — 바뀌는 팀 {st['바뀌는 팀']} · 사람 {st['바뀌는 사람']}")
    else:
        print(txt)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

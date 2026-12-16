# -*- coding: utf-8 -*-
# 📣 호출자초대 선택 창 · ⚡ 팀초대 선안내 흐름 시험 — 진짜 Tk 없이 가짜 위젯으로 돈다.
#   `python desktop/called_picker_test.py`
#   · 창은 누르자마자 뜨고 명단은 뒤에서 채운다 · 본인은 체크 해제·잠금 · [초대] = 창 닫기 → 안내 먼저 → 고른 사람만 초대
#   · 명단을 못 불러와도 창 안 안내로 끝나고 예외가 밖으로 안 샌다 · 팀초대는 안내가 초대 함수보다 먼저 뜬다
import os, sys, re
SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "squad_analyzer.py"), encoding="utf-8").read()
i = SRC.index("def _quick_toast(root")
j = SRC.index("# 🗒️ [2026-07-29] 콘솔 없는 창 모드로 빌드돼")
RES = []
def check(n, c, info=""):
    RES.append(bool(c)); print(("PASS " if c else "FAIL ") + n + (("  — " + str(info)) if info else ""), flush=True)

LOG = []
class W:
    """가짜 Tk 위젯 — 만든 것·설정·파괴를 기록한다."""
    ALL = []
    def __init__(s, parent=None, *a, **kw):
        s.parent, s.kw, s.kids, s.alive, s.binds = parent, dict(kw), [], True, {}
        if isinstance(parent, W): parent.kids.append(s)
        W.ALL.append(s)
    def pack(s, *a, **k): return s
    def config(s, **kw): s.kw.update(kw)
    configure = config
    def winfo_children(s): return [k for k in s.kids if k.alive]
    def destroy(s):
        s.alive = False
        for k in s.kids: k.destroy()
        if isinstance(s, Toplevel): LOG.append(("destroy", s.kw.get("_title")))
    def winfo_exists(s): return s.alive
    def title(s, t): s.kw["_title"] = t
    def attributes(s, *a): pass
    def resizable(s, *a): pass
    def overrideredirect(s, *a): pass
    def bind(s, ev, f): s.binds[ev] = f
    def update_idletasks(s): pass
    def winfo_reqwidth(s): return 300
    def winfo_reqheight(s): return 60
    def winfo_screenwidth(s): return 1920
    def winfo_rootx(s): return 0
    def winfo_rooty(s): return 0
    def winfo_width(s): return 1400
    def geometry(s, g): pass
    def after(s, ms, f=None):
        if f and int(ms) == 0: f()
class Toplevel(W):
    def __init__(s, *a, **k): super().__init__(*a, **k); LOG.append(("toplevel",))
class Checkbutton(W):
    def __init__(s, *a, **k): super().__init__(*a, **k); s.cmd = k.get("command")
class Button(W):
    def __init__(s, parent, text="", **k): super().__init__(parent, **k); s.kw["text"] = text; s.cmd = k.get("command")
class BooleanVar:
    def __init__(s, value=False): s.v = bool(value)
    def get(s): return s.v
    def set(s, v): s.v = bool(v)
class _TK: pass
tk = _TK(); tk.Toplevel = Toplevel; tk.Frame = W; tk.Label = W; tk.Checkbutton = Checkbutton; tk.BooleanVar = BooleanVar
class _Theme:
    BG = BG_BAR = BG_CARD = BG_RAISED = GOLD = WARN = TEXT = TEXT_SUB = TEXT_MUT = LINE_STRONG = "#000"
    @staticmethod
    def make_button(parent, text, kind="neutral", **kw): return Button(parent, text=text, **kw)
class _Thr:
    def __init__(s, target=None, daemon=None): s.t = target
    def start(s): s.t()
class _Threading: Thread = _Thr
class _MB:
    @staticmethod
    def showwarning(t, m): LOG.append(("warn", t, m))
    @staticmethod
    def showinfo(t, m): LOG.append(("info", t, m))

def env(roster=(True, [], ""), me="나#KR1", invite=(True, "ok")):
    LOG.clear(); W.ALL.clear()
    calls = []
    g = {"tk": tk, "theme": _Theme, "UF": lambda *a, **k: None, "threading": _Threading, "messagebox": _MB,
         "print": lambda *a, **k: None,
         "_fetch_called_roster": lambda: roster,
         "_inv_lcu_creds": lambda: ("b", {}),
         "_inv_current_riot_id": lambda b, h: me,
         "_inv_norm": lambda x: (x or "").replace(" ", "").strip().lower()}
    def _inv(selected=None):
        calls.append(list(selected or [])); LOG.append(("invite", list(selected or [])))
        if isinstance(invite, Exception): raise invite
        return invite
    g["_invite_called_members"] = _inv
    exec(SRC[i:j], g)
    orig_toast = g["_quick_toast"]
    def _toast(root, text, ok=True, ms=2600):
        LOG.append(("toast", text, ok)); return orig_toast(root, text, ok, ms)
    g["_quick_toast"] = _toast
    return g, calls

root = W()
R = [{"name": "가렌장인", "riot": "가렌장인#KR1", "note": "1팀"},
     {"name": "나", "riot": "나#KR1", "note": ""},
     {"name": "리신장인", "riot": "리신장인#Teana", "note": ""}]
g, calls = env(roster=(True, R, ""))
g["_open_called_picker"](root)
cbs = [w for w in W.ALL if isinstance(w, Checkbutton) and w.alive]
check("명단 3명이 체크칸으로 뜬다", len(cbs) == 3, [c.kw.get("text") for c in cbs])
mine = [c for c in cbs if c.kw.get("state") == "disabled"]
check("본인 줄은 잠김(초대 안 함)", len(mine) == 1 and "나" in mine[0].kw.get("text", ""), [c.kw for c in mine])
go = next(w for w in W.ALL if isinstance(w, Button) and str(w.kw.get("text", "")).startswith("선택한"))
check("초대 버튼 = '선택한 2명 초대'", go.kw["text"] == "선택한 2명 초대", go.kw.get("text"))
# 한 명 체크 해제 → 1명
vars_ = [c.kw["variable"] for c in cbs if c.kw.get("state") != "disabled"]
vars_[1].set(False); cbs[0].cmd()
check("체크 해제하면 버튼 숫자가 준다", go.kw["text"] == "선택한 1명 초대", go.kw["text"])
go.cmd()
order = [e[0] for e in LOG]
check("초대 누르면 창이 닫힌다", ("destroy", "호출자초대 · 초대할 사람 고르기") in LOG, LOG)
ti = next((k for k, e in enumerate(LOG) if e[0] == "toast"), 99); ii = next((k for k, e in enumerate(LOG) if e[0] == "invite"), -1)
check("안내가 초대보다 먼저 뜬다(선안내 후조치)", 0 <= ti < ii, order)
check("고른 사람만 초대 함수로 간다", calls == [["가렌장인#KR1"]], calls)
check("성공이면 경고 없음", not any(e[0] == "warn" for e in LOG), LOG)

# 실패하면 따로 경고
g, calls = env(roster=(True, R, ""), invite=(False, "롤이 초대를 거부했어요"))
g["_open_called_picker"](root)
go = next(w for w in W.ALL if isinstance(w, Button) and str(w.kw.get("text", "")).startswith("선택한"))
go.cmd()
check("초대 실패는 경고로 따로 알린다", any(e[0] == "warn" and "거부" in e[2] for e in LOG), LOG)

# 초대 중 예외도 밖으로 안 샌다
g, calls = env(roster=(True, R, ""), invite=RuntimeError("lcu down"))
g["_open_called_picker"](root)
go = next(w for w in W.ALL if isinstance(w, Button) and str(w.kw.get("text", "")).startswith("선택한"))
try:
    go.cmd(); leaked = False
except Exception:
    leaked = True
check("초대 중 예외 → 경고, 분석기는 안 멈춤", not leaked and any(e[0] == "warn" for e in LOG), LOG)

# 명단 불러오기 실패 / 빈 명단 → 창 안 안내, 초대 버튼 꺼짐
for tag, ro in (("실패", (False, [], "봇 조회에 실패했어요: timeout")), ("비어 있음", (True, [], ""))):
    g, calls = env(roster=ro)
    g["_open_called_picker"](root)
    labs = " ".join(str(w.kw.get("text", "")) for w in W.ALL if w.alive)
    go = next(w for w in W.ALL if isinstance(w, Button) and w.kw.get("text") == "초대")
    check(f"명단 {tag} → 창 안 안내 + 초대 버튼 꺼짐", go.kw.get("state") == "disabled"
          and ("실패" in labs if tag == "실패" else "비어 있어요" in labs), labs[:120])
    check(f"명단 {tag} → 초대 안 보냄", calls == [], calls)

# 명단 불러오기 자체가 예외여도 창은 산다
g, calls = env()
g["_fetch_called_roster"] = lambda: (_ for _ in ()).throw(RuntimeError("boom"))
try:
    g["_open_called_picker"](root); leaked = False
except Exception:
    leaked = True
labs = " ".join(str(w.kw.get("text", "")) for w in W.ALL if w.alive)
check("명단 조회 예외 → 창 안 안내", not leaked and "불러오지 못했" in labs, labs[:120])

# 팀초대 핸들러 — 안내가 초대 함수보다 먼저(소스 순서 확인)
k = SRC.index("def _do_voice_invite():")
body = SRC[k:SRC.index("_TextNavBtn(\"팀초대\"", k)]
t_pos = body.find("_quick_toast(root, \"🎮 음성방 인원에게 로비 초대를 보냈어요!\")")
w_pos = body.find("_invite_voice_members()")
th_pos = body.find("threading.Thread(target=_work")
check("팀초대: 안내 먼저 → 초대는 스레드에서", 0 <= t_pos < w_pos < th_pos and "def _work" in body, (t_pos, w_pos, th_pos))
check("팀초대: 성공 팝업(showinfo)은 없다", "showinfo" not in body, "")
check("팀초대: 실패만 경고", "showwarning(\"팀초대\"" in body, "")
k2 = SRC.index("def _do_called_invite():")
check("호출자초대 버튼 = 선택 창", "_open_called_picker(root)" in SRC[k2:k2 + 200], "")

print()
print(f"{sum(RES)}/{len(RES)} 통과")
sys.exit(0 if all(RES) and len(RES) >= 18 else 1)

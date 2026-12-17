# -*- coding: utf-8 -*-
"""
squad.gg 디자인 토큰 (데스크탑) — 웹 index.html의 :root 팔레트와 동일한 값.
DESIGN.md(프로젝트 루트) §2~4의 단일 토큰 표를 Tkinter에서 소비하는 모듈.

규칙:
- 새 hex 리터럴을 위젯에 직접 쓰지 말 것. 반드시 이 모듈의 토큰을 참조(theme.BG 등).
- 색 변경은 여기(그리고 웹 :root) 한 곳만 고치면 양쪽에 반영됨(규약 기반 동기화).
- Tkinter 제약: box-shadow/gradient/둥근모서리/alpha 불가 → 깊이는 surface 사다리 + 1px 헤어라인(highlightthickness)으로만.
"""

# ── 2.1 Surface ladder (배경 표면 사다리) ─────────────────────────────
BG          = "#11131a"   # canvas: 앱/창 배경 (웹 --bg)
BG_BAR      = "#171a23"   # 헤더/상단 바 = surface-1 (웹 --bg2)
BG_INPUT    = "#171a23"   # 입력 필드/리스트박스/우물 = surface-1
BG_CARD     = "#1b1f2b"   # 카드/패널/모달 바디 = surface-2 (웹 --card)
BG_RAISED   = "#212636"   # 올라온/활성 표면·중립 버튼 = surface-3 (웹 --card2)
SCRIM       = "#000000"   # 모달 백드롭·그림자 전용(순수 검정은 여기서만)

# ── 2.2 Ink hierarchy (텍스트 4단계) ──────────────────────────────────
TEXT        = "#e7eaf3"   # 기본 텍스트 (웹 --txt)
TEXT_SUB    = "#9aa3b8"   # 보조 텍스트/라벨 (웹 --sub)
TEXT_MUT    = "#7d869c"   # 흐린 텍스트/메타 (웹 --mut). 2026-11-27 웹과 동기화 — BG_CARD 위 4.51:1(AA)
TEXT_ON     = "#0e1017"   # 골드/밝은 채움 위의 텍스트

# ── 2.3 Borders (헤어라인 — 깊이 담당) ────────────────────────────────
LINE        = "#2a3042"   # 모든 카드/행/입력 보더 (웹 --line)
LINE_STRONG = "#3a4056"   # 강조/포커스 카드 엣지 (웹 --line-2)

# ── 2.4 Brand + semantic status (브랜드 + 시맨틱) ─────────────────────
ACCENT      = "#5b8cff"   # 브랜드 액센트: 로고, 주요 CTA, 포커스 링, 링크
ACCENT_H    = "#7ba0ff"   # 브랜드 컨트롤 hover

WIN         = "#3a73e8"   # 승리/블루팀 (웹 --win == --blue)
TEAM_BLUE   = "#3a73e8"
TEAM_BLUE_BG = "#16243f"  # 블루팀 헤더/카드 배경 워시 (웹 --blue-bg)
TEAM_BLUE_FG = "#9cc0ff"  # 블루팀 라인업/제목 텍스트

TEAM_BLUE_SOFT = "#182233" # 블루팀 슬롯 행(은은한 팀 틴트 — 큰 면적용, BG_CARD와 -bg 워시의 중간)

LOSE        = "#e84057"   # 패배/레드팀 (웹 --lose == --red)
TEAM_RED    = "#e84057"
TEAM_RED_BG = "#3a1c25"   # 레드팀 헤더/카드 배경 워시 (웹 --red-bg)
TEAM_RED_FG = "#ff9aa8"   # 레드팀 라인업/제목 텍스트
TEAM_RED_SOFT  = "#281a20" # 레드팀 슬롯 행(은은한 팀 틴트)

GOLD        = "#e0a437"   # 명예/골드(웹 --gold). 데스크탑 기존 밝은골드(#F5D47A)를 원하면 이 값만 교체.
SUCCESS     = "#2bb177"   # 성공/긍정 시너지/다운로드 OK (웹 --green)
WARN        = "#e8930c"   # 경고/대기/주의 (웹 --warn)
INFO        = "#39c7d6"   # 정보/ACE/보조 하이라이트 (웹 --cyan)
PURPLE      = "#8a5cd6"   # 서폿 롤/신화 티어 (웹 --purple)

SUCCESS_SOFT = "#7ee1a8"  # 밝은 성공 텍스트(어두운 배경 위 'UP!'·초대 계열) — SUCCESS 의 밝은 잉크

# 롤 색 (탑/정글/미드/원딜/서폿) — 웹 POS_COLOR와 동일
POS_TOP     = "#c9482f"
POS_JG      = "#2f9d57"
POS_MID     = "#3a73e8"   # == WIN
POS_ADC     = "#d9a13a"
POS_SUP     = "#8a5cd6"   # == PURPLE

# ── 포지션·티어 뱃지 링 (v83.75 Pillow 뱃지) ──────────────────────────
# 슬롯의 포지션·티어 아이콘을 원형 뱃지로 감을 때의 테두리 색. 포지션은 위 POS_* 와 동일,
# 티어는 아이콘 색(은/금/초록/청록/보라/파랑…)을 링 색으로 승격했다 — 한 화면에서 티어가 눈에 들어오게.
POS_RING = {"TOP": POS_TOP, "JUNGLE": POS_JG, "MIDDLE": POS_MID,
            "BOTTOM": POS_ADC, "UTILITY": POS_SUP, "NONE": LINE_STRONG}
TIER_RING = {
    "IRON": "#7d869c", "BRONZE": "#a9713f", "SILVER": "#aeb6c4", "GOLD": "#e0a437",
    "PLATINUM": "#39c7d6", "EMERALD": "#2bb177", "DIAMOND": "#5b8cff",
    "MASTER": "#8a5cd6", "GRANDMASTER": "#e84057", "CHALLENGER": "#f0c860",
    "UNRANKED": "#4a5266",
}

# ── 2.5 헤더 타일 액센트 (상단 13칸 아이콘 색 — 하드코딩 승격) ────────
TILE_GUIDE    = TEAM_BLUE_FG  # 📖 사용안내
TILE_INVITE   = SUCCESS_SOFT  # 🎮 팀초대
TILE_SETTINGS = TEXT          # ⚙ 설정
TILE_LOG      = TEXT_SUB      # 🗒 로그
TILE_DONATE   = "#ff8fb1"     # 💝 후원하기(하트 핑크 — 타일 아이콘 전용)
TILE_OFF      = "#6b7789"     # 토글 꺼짐(모스트: 전체라인) — 켜짐은 SUCCESS

# Pillow 게이지 트랙(빈 알약) — 테마마다 바뀐다(밝은 테마에서 검은 트랙이 튀지 않게)
GAUGE_TRACK_WR = "#0f1626"   # 예상 승률 게이지 트랙
GAUGE_TRACK_PW = "#232a3c"   # 전투력 게이지 트랙

# 기술용 색(시각 팔레트 아님)
CHROMA_KEY  = "#010203"   # 초상화/카드 오버레이의 '투명' 키 컬러 — 화면에 그려지지 않는다

# 연승 불꽃 애니메이션 팔레트(5연승 이상 닉네임) — 시각 토큰이 아니라 효과 시퀀스
BURN_COLORS = ("#FFE08A", "#FFC44A", "#FF9E33", "#FF7A29", "#FF5A1F",
               "#FF7A29", "#FF9E33", "#FFC44A")

# ── 딕셔너리 접근용(선택) ─────────────────────────────────────────────
COLORS = {
    "BG": BG, "BG_BAR": BG_BAR, "BG_INPUT": BG_INPUT, "BG_CARD": BG_CARD,
    "BG_RAISED": BG_RAISED, "SCRIM": SCRIM,
    "TEXT": TEXT, "TEXT_SUB": TEXT_SUB, "TEXT_MUT": TEXT_MUT, "TEXT_ON": TEXT_ON,
    "LINE": LINE, "LINE_STRONG": LINE_STRONG,
    "ACCENT": ACCENT, "ACCENT_H": ACCENT_H,
    "WIN": WIN, "TEAM_BLUE": TEAM_BLUE, "TEAM_BLUE_BG": TEAM_BLUE_BG, "TEAM_BLUE_FG": TEAM_BLUE_FG, "TEAM_BLUE_SOFT": TEAM_BLUE_SOFT,
    "LOSE": LOSE, "TEAM_RED": TEAM_RED, "TEAM_RED_BG": TEAM_RED_BG, "TEAM_RED_FG": TEAM_RED_FG, "TEAM_RED_SOFT": TEAM_RED_SOFT,
    "GOLD": GOLD, "SUCCESS": SUCCESS, "SUCCESS_SOFT": SUCCESS_SOFT, "WARN": WARN, "INFO": INFO, "PURPLE": PURPLE,
    "TILE_GUIDE": TILE_GUIDE, "TILE_INVITE": TILE_INVITE, "TILE_SETTINGS": TILE_SETTINGS,
    "TILE_LOG": TILE_LOG, "TILE_DONATE": TILE_DONATE, "TILE_OFF": TILE_OFF,
    "CHROMA_KEY": CHROMA_KEY,
    "GAUGE_TRACK_WR": GAUGE_TRACK_WR, "GAUGE_TRACK_PW": GAUGE_TRACK_PW,
}

# ── 3. Typography (Malgun Gothic 스케일) ──────────────────────────────
_FF = "Malgun Gothic"
FONTS = {
    "TITLE": (_FF, 20, "bold"),   # 메인 타이틀
    "H1":    (_FF, 16, "bold"),   # 모달 헤더(14/15/16 드리프트 통일)
    "H2":    (_FF, 13, "bold"),   # 카드/슬롯 제목
    "BODY":  (_FF, 11),           # 본문/버튼
    "SMALL": (_FF, 10),           # 캡션/설명
    "MICRO": (_FF, 9),            # 최소 라벨
    "NUM":   ("Consolas", 11),    # 숫자/초대코드(자리 정렬)
}

# ── 4. Spacing (4px 베이스 — padx/pady/ipad*) ─────────────────────────
SPACING = {"XS": 4, "S": 8, "M": 12, "L": 16, "XL": 24, "XXL": 32}
SP_1, SP_2, SP_3, SP_4, SP_6, SP_8 = 4, 8, 12, 16, 24, 32


# ── 5. 공통 위젯 옵션 (헤어라인 카드/입력) ─────────────────────────────
def hairline(bg=None, focus=None, thickness=1, **kw):
    """E1 카드·입력 공통 옵션 — 1px 헤어라인 + bd 0.  tk.Frame(p, **theme.hairline(theme.BG_CARD))
       focus 색은 Entry/Text 가 포커스를 받을 때의 보더색(highlightcolor)."""
    opts = {"bd": 0, "relief": "flat", "highlightthickness": thickness,
            "highlightbackground": LINE, "highlightcolor": focus or ACCENT}
    if bg is not None:
        opts["bg"] = bg
    opts.update(kw)
    return opts


# ── 6. ttk 다크 테마 (Windows 기본 밝은 회색 위젯 혼입 방지) ──────────
def apply_ttk_theme(root=None, font=None):
    """ttk 위젯(TCombobox/Vertical·Horizontal.TScrollbar/TCheckbutton/TNotebook/Treeview)을
       다크 토큰으로 통일한다. clam 기반 — 색 지정이 전 플랫폼에서 먹는 테마를 우선 쓰고,
       없으면 현재 테마에 그대로 색만 입힌다. 어떤 이유로든 실패해도 앱 실행을 막지 않는다(조용히 폴백).
       font: 앱의 이름 있는 폰트(UF(...))를 넘기면 체크박스 글자도 창 크기 배율을 따라간다."""
    try:
        from tkinter import ttk
    except Exception:
        return None
    try:
        st = ttk.Style(root)
    except Exception:
        return None
    try:
        if "clam" in st.theme_names():
            st.theme_use("clam")
    except Exception:
        pass

    def _c(style, **kw):
        try: st.configure(style, **kw)
        except Exception: pass

    def _m(style, **kw):
        try: st.map(style, **kw)
        except Exception: pass

    # 기본 컨테이너 — ttk 프레임/라벨이 밝은 회색으로 남지 않게
    _c("TFrame", background=BG)
    _c("TLabel", background=BG, foreground=TEXT)
    _c("TLabelframe", background=BG, bordercolor=LINE, lightcolor=BG, darkcolor=BG)
    _c("TLabelframe.Label", background=BG, foreground=TEXT_SUB)

    # 체크박스(설정 창)
    _c("TCheckbutton", background=BG, foreground=TEXT, focuscolor=BG,
       bordercolor=LINE, lightcolor=BG, darkcolor=BG,
       indicatorbackground=BG_INPUT, indicatorforeground=TEXT_ON, indicatorrelief="flat",
       **(({"font": font}) if font is not None else {}))
    _m("TCheckbutton",
       background=[("active", BG)],
       foreground=[("disabled", TEXT_MUT)],
       indicatorbackground=[("selected", ACCENT), ("active", BG_RAISED)])

    # 콤보박스(티어·패치 필터·창 크기 프리셋)
    _c("TCombobox", fieldbackground=BG_INPUT, background=BG_RAISED, foreground=TEXT,
       arrowcolor=TEXT_SUB, bordercolor=LINE, lightcolor=LINE, darkcolor=LINE,
       selectbackground=BG_INPUT, selectforeground=TEXT, padding=SP_1)
    _m("TCombobox",
       fieldbackground=[("readonly", BG_INPUT), ("disabled", BG_BAR)],
       foreground=[("readonly", TEXT), ("disabled", TEXT_MUT)],
       background=[("active", BG_RAISED), ("readonly", BG_RAISED)],
       arrowcolor=[("active", TEXT), ("disabled", TEXT_MUT)])

    # 스크롤바(세로/가로 공통)
    for _sb in ("Vertical.TScrollbar", "Horizontal.TScrollbar"):
        _c(_sb, background=BG_RAISED, troughcolor=BG_INPUT, bordercolor=LINE,
           arrowcolor=TEXT_SUB, lightcolor=BG_RAISED, darkcolor=BG_RAISED,
           relief="flat", gripcount=0, arrowsize=SP_3)
        _m(_sb, background=[("active", LINE_STRONG), ("pressed", LINE_STRONG)],
           arrowcolor=[("active", TEXT)])

    # 노트북 탭
    _c("TNotebook", background=BG, bordercolor=LINE, lightcolor=BG, darkcolor=BG,
       tabmargins=(0, SP_1, 0, 0))
    _c("TNotebook.Tab", background=BG_CARD, foreground=TEXT_SUB, bordercolor=LINE,
       lightcolor=BG_CARD, darkcolor=BG_CARD, padding=(SP_3, SP_1))
    _m("TNotebook.Tab", background=[("selected", BG_RAISED)],
       foreground=[("selected", TEXT)], expand=[("selected", (0, 0, 0, 0))])

    # 트리뷰(표)
    _c("Treeview", background=BG_CARD, fieldbackground=BG_CARD, foreground=TEXT,
       bordercolor=LINE, lightcolor=BG_CARD, darkcolor=BG_CARD, borderwidth=0, rowheight=22)
    _c("Treeview.Heading", background=BG_RAISED, foreground=TEXT_SUB,
       bordercolor=LINE, relief="flat")
    _m("Treeview", background=[("selected", BG_RAISED)], foreground=[("selected", TEXT)])
    _m("Treeview.Heading", background=[("active", BG_RAISED)], foreground=[("active", TEXT)])

    # 콤보 드롭다운 목록은 ttk 가 아니라 tk.Listbox 로 뜬다 → 옵션DB로 색을 준다
    if root is not None:
        try:
            for pat, val in (("*TCombobox*Listbox.background", BG_INPUT),
                             ("*TCombobox*Listbox.foreground", TEXT),
                             ("*TCombobox*Listbox.selectBackground", ACCENT),
                             ("*TCombobox*Listbox.selectForeground", TEXT_ON),
                             ("*TCombobox*Listbox.borderWidth", 0)):
                root.option_add(pat, val)
        except Exception:
            pass
    return st


# ── 7. Windows DWM 다크 타이틀바 ───────────────────────────────────────
# 창 상단의 흰 제목 표시줄(비클라이언트 영역)을 앱 배경과 같은 다크 톤으로 맞춘다.
# 네이티브 캡션을 그대로 쓰므로 에어로 스냅·리사이즈 프레임·작업표시줄 아이콘은 손대지 않는다.
# 비-Windows(테스트·Linux 빌드)에서는 조용히 통과한다 — 어떤 경우에도 앱 실행을 막지 않는다.
DWMWA_USE_IMMERSIVE_DARK_MODE = 20        # Windows 10 20H1+ / 11
DWMWA_USE_IMMERSIVE_DARK_MODE_OLD = 19    # Windows 10 1809~1909 폴백
DWMWA_CAPTION_COLOR = 35                  # Windows 11 22000+ — 캡션 배경
DWMWA_TEXT_COLOR = 36                     # Windows 11 22000+ — 캡션 글자


def hex_to_colorref(hex_color):
    """'#RRGGBB' → Win32 COLORREF 0x00BBGGRR. DWM 색 인자는 이 바이트 순서(RGB 역순)다.
       #0f1117 → 0x0017110f, #eef1f7 → 0x00f7f1ee."""
    h = str(hex_color).strip().lstrip("#")
    if len(h) != 6:
        raise ValueError("hex_color must be #RRGGBB: " + str(hex_color))
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return (b << 16) | (g << 8) | r


def apply_dark_titlebar(win, bg_hex=None, text_hex=None, dark=None):
    """창 상단 제목 표시줄을 다크로 (Windows 10 1809+ / Windows 11).
       bg_hex = 캡션 배경(= 앱 배경), text_hex = 캡션 글자색. 둘 다 생략하면 BG/TEXT 토큰.
       Windows 11 에서는 캡션/글자 색까지 앱 팔레트에 맞춘다(구형 빌드는 다크 모드만).
       성공 여부를 bool 로 돌려주되, 실패해도 예외를 올리지 않는다(앱은 그대로 뜬다)."""
    bg_hex = bg_hex or BG
    text_hex = text_hex or TEXT
    if dark is None:
        dark = not IS_LIGHT[0]   # 🎨 [2026-12-16] 밝은 테마면 밝은 캡션
    try:
        import ctypes
        dwm = ctypes.windll.dwmapi
        user32 = ctypes.windll.user32
    except Exception:
        return False   # 비-Windows: 조용히 통과

    try:
        win.update_idletasks()
    except Exception:
        pass
    try:
        # Tk 의 winfo_id() 는 자식 HWND — DWM 은 최상위(프레임) HWND 를 요구한다.
        hwnd = int(user32.GetParent(win.winfo_id()) or win.winfo_id())
    except Exception:
        return False
    if not hwnd:
        return False

    try:
        caption = hex_to_colorref(bg_hex)
    except Exception:
        caption = hex_to_colorref(BG)
    try:
        text = hex_to_colorref(text_hex)
    except Exception:
        text = hex_to_colorref(TEXT)

    def _set(attr, value):
        try:
            val = ctypes.c_int(int(value))
            hr = dwm.DwmSetWindowAttribute(ctypes.c_void_p(hwnd), ctypes.c_uint(int(attr)),
                                           ctypes.byref(val), ctypes.sizeof(val))
            # S_OK(0) 만 성공 — 구형 Windows 는 '모르는 속성'에 예외 대신 에러 코드를 돌려준다
            # (그래서 20 이 실패하면 19 로 내려가 다크 모드를 걸어야 한다).
            return hr in (0, None)
        except Exception:
            return False

    def _apply():
        _dm = 1 if dark else 0
        if not _set(DWMWA_USE_IMMERSIVE_DARK_MODE, _dm):
            _set(DWMWA_USE_IMMERSIVE_DARK_MODE_OLD, _dm)   # 1809~1909
        _set(DWMWA_CAPTION_COLOR, caption)               # Win11 22000+ (실패해도 다크 모드만으로 OK)
        _set(DWMWA_TEXT_COLOR, text)

    _apply()
    try:   # 창이 처음 그려질 때 한 번 더 — 매핑 전 호출은 일부 빌드에서 무시된다.
        win.bind("<Map>", lambda _e: _apply(), add="+")
    except Exception:
        pass
    return True


# ── 버튼 팩토리 ───────────────────────────────────────────────────────
# 모든 버튼에 일관된 색/hover/geometry 부여. kind: neutral/primary/danger/gold/success/warn/info/purple/win
_BTN_KIND = {
    "neutral": (BG_RAISED, TEXT_SUB, BG_CARD),
    "primary": (ACCENT,   TEXT,     ACCENT_H),
    "danger":  (LOSE,     TEXT,     "#c22f43"),
    "gold":    (GOLD,     TEXT_ON,  "#c88f2c"),
    "success": (SUCCESS,  TEXT,     "#249c67"),
    "warn":    (WARN,     TEXT,     "#c9800a"),
    "info":    (INFO,     TEXT_ON,  "#2fb0bd"),
    "purple":  (PURPLE,   TEXT,     "#764fbb"),
    "win":     (WIN,      TEXT,     "#3163c9"),
}

def make_button(parent, text, kind="neutral", **kw):
    """일관 스타일 tk.Button. tkinter는 함수 상단에서 import된 곳에서 넘겨줄 필요 없이 지역 import."""
    import tkinter as tk
    bg, fg, active = _BTN_KIND.get(kind, _BTN_KIND["neutral"])
    opts = dict(bg=bg, fg=fg, activebackground=active, activeforeground=fg,
                font=FONTS["BODY"], bd=0, relief="flat", padx=SP_3, pady=SP_1, cursor="hand2")
    opts.update(kw)
    return tk.Button(parent, text=text, **opts)


# ══════════════════════════════════════════════════════════════════════
# 8. 🎨 테마 고르기 (2026-12-16 사장님 지시 '메인색이 칙칙한 어두운색 — 설정에서 테마 색을 바꿀 수 있게'
#                    + '이미지 파일을 넣어서 쓸 수 있는 옵션도')
# ══════════════════════════════════════════════════════════════════════
# 위 토큰 값이 '기본' 테마다. apply_theme(키) 가 이 모듈의 토큰(BG·TEXT …)을 통째로 바꿔 끼운다.
# 분석기 코드는 늘 theme.BG 처럼 '그 순간의 값'을 읽으므로, 창을 만들기 전에 부르면 전부 새 색으로 뜬다.
# 이미 떠 있는 창은 recolor_tree(옛 색 → 새 색 지도)로 위젯을 한 번 훑어 바꾼다.
#
# 규칙(테스트가 지킨다 — desktop/theme_switch_test.py):
#  - 기본 테마에서 값이 **같은** 토큰은 모든 테마에서 같고, **다른** 토큰은 모든 테마에서 다르다.
#    (옛 색 → 새 색 지도가 한 가지로만 정해지게. 예: BG_INPUT == BG_BAR, TILE_SETTINGS == TEXT)
#  - 팀·포지션·티어 색(WIN·LOSE·POS_*·TIER_RING)은 테마와 무관 — 블루/레드 의미가 바뀌면 안 된다.
#  - 글자 대비: 본문 7:1↑, 보조·흐린 글자 4.5:1↑(BG·BG_CARD 위), 팀 글자 4.5:1↑(팀 워시 위).

THEME_TOKENS = ("BG", "BG_BAR", "BG_INPUT", "BG_CARD", "BG_RAISED",
                "TEXT", "TEXT_SUB", "TEXT_MUT", "TEXT_ON", "LINE", "LINE_STRONG",
                "ACCENT", "ACCENT_H", "GOLD", "SUCCESS", "SUCCESS_SOFT", "WARN", "INFO",
                "TEAM_BLUE_BG", "TEAM_BLUE_FG", "TEAM_BLUE_SOFT",
                "TEAM_RED_BG", "TEAM_RED_FG", "TEAM_RED_SOFT",
                "TILE_DONATE", "TILE_OFF", "GAUGE_TRACK_WR", "GAUGE_TRACK_PW")
# 파생 토큰(다른 토큰과 같은 값이어야 하는 것) — apply_theme 이 다시 계산한다
_DERIVED = {"BG_INPUT": "BG_BAR", "TILE_GUIDE": "TEAM_BLUE_FG", "TILE_INVITE": "SUCCESS_SOFT",
            "TILE_SETTINGS": "TEXT", "TILE_LOG": "TEXT_SUB"}
# 고정 토큰(테마와 무관) — 지도에서 충돌 검사에만 쓴다
FIXED_TOKENS = ("SCRIM", "WIN", "TEAM_BLUE", "LOSE", "TEAM_RED", "PURPLE",
                "POS_TOP", "POS_JG", "POS_MID", "POS_ADC", "POS_SUP", "CHROMA_KEY")

_BASE = {k: globals()[k] for k in THEME_TOKENS + tuple(_DERIVED) + FIXED_TOKENS}
_BTN_BASE = {k: tuple(v) for k, v in _BTN_KIND.items()}   # 기본 테마의 버튼 색(그대로 되돌릴 때)

# 순서 = 설정 창에 보이는 순서. label 은 사용자에게 보이는 이름.
THEMES = {
    "default": {"label": "기본", "light": False},
    "ocean": {"label": "오션 블루", "light": False,
        "BG": "#0e1a2e", "BG_BAR": "#13223b", "BG_CARD": "#172a46", "BG_RAISED": "#1f3556",
        "TEXT": "#eaf2ff", "TEXT_SUB": "#a6badb", "TEXT_MUT": "#8ea3c6", "TEXT_ON": "#0a1424",
        "LINE": "#27405f", "LINE_STRONG": "#36557e", "ACCENT": "#4da3ff", "ACCENT_H": "#7bbcff",
        "GOLD": "#f2b84b", "SUCCESS": "#2fbf85", "SUCCESS_SOFT": "#83e8b4", "WARN": "#f09a1a", "INFO": "#46d3e2",
        "TEAM_BLUE_BG": "#173462", "TEAM_BLUE_FG": "#a6c8ff", "TEAM_BLUE_SOFT": "#182e50",
        "TEAM_RED_BG": "#40203a", "TEAM_RED_FG": "#ffa3b1", "TEAM_RED_SOFT": "#2b2341",
        "TILE_DONATE": "#ff94b6", "TILE_OFF": "#6f84a3", "GAUGE_TRACK_WR": "#0b1427", "GAUGE_TRACK_PW": "#203553"},
    "purple": {"label": "퍼플 나이트", "light": False,
        "BG": "#141022", "BG_BAR": "#1b1530", "BG_CARD": "#211a3a", "BG_RAISED": "#2b2249",
        "TEXT": "#eee9fc", "TEXT_SUB": "#ada3cf", "TEXT_MUT": "#958bb6", "TEXT_ON": "#120d1f",
        "LINE": "#352a52", "LINE_STRONG": "#4a3d6e", "ACCENT": "#b483ff", "ACCENT_H": "#c9a3ff",
        "GOLD": "#f0bc55", "SUCCESS": "#33bd82", "SUCCESS_SOFT": "#8ce6b5", "WARN": "#f0a03a", "INFO": "#5fd0e0",
        "TEAM_BLUE_BG": "#1d2350", "TEAM_BLUE_FG": "#aac4ff", "TEAM_BLUE_SOFT": "#1f1f45",
        "TEAM_RED_BG": "#421c3d", "TEAM_RED_FG": "#ffa6c0", "TEAM_RED_SOFT": "#2e1b38",
        "TILE_DONATE": "#ff8fc8", "TILE_OFF": "#7d7399", "GAUGE_TRACK_WR": "#100c1d", "GAUGE_TRACK_PW": "#2a2247"},
    "emerald": {"label": "에메랄드", "light": False,
        "BG": "#0c1513", "BG_BAR": "#111e1b", "BG_CARD": "#152621", "BG_RAISED": "#1c322b",
        "TEXT": "#e6f4ee", "TEXT_SUB": "#9bbdb0", "TEXT_MUT": "#82a497", "TEXT_ON": "#08110e",
        "LINE": "#233a32", "LINE_STRONG": "#315246", "ACCENT": "#34d399", "ACCENT_H": "#62e3b2",
        "GOLD": "#e8b445", "SUCCESS": "#25b57a", "SUCCESS_SOFT": "#86e6b8", "WARN": "#eb9b25", "INFO": "#4dcfdc",
        "TEAM_BLUE_BG": "#132c40", "TEAM_BLUE_FG": "#a2c6ff", "TEAM_BLUE_SOFT": "#14262f",
        "TEAM_RED_BG": "#38201f", "TEAM_RED_FG": "#ffa0ac", "TEAM_RED_SOFT": "#261d1d",
        "TILE_DONATE": "#ff93b3", "TILE_OFF": "#6c8a80", "GAUGE_TRACK_WR": "#0a1512", "GAUGE_TRACK_PW": "#1e342d"},
    "sunset": {"label": "선셋 코랄", "light": False,
        "BG": "#191213", "BG_BAR": "#21181a", "BG_CARD": "#2a1e1f", "BG_RAISED": "#362728",
        "TEXT": "#f8ede8", "TEXT_SUB": "#c9b0a8", "TEXT_MUT": "#ad958e", "TEXT_ON": "#1a1011",
        "LINE": "#3f2d2d", "LINE_STRONG": "#584240", "ACCENT": "#ff7d5c", "ACCENT_H": "#ff9d83",
        "GOLD": "#f5bd4f", "SUCCESS": "#36b87f", "SUCCESS_SOFT": "#8fe3b6", "WARN": "#f59b2c", "INFO": "#56cbd8",
        "TEAM_BLUE_BG": "#1c2541", "TEAM_BLUE_FG": "#a4c2ff", "TEAM_BLUE_SOFT": "#1f2131",
        "TEAM_RED_BG": "#441f22", "TEAM_RED_FG": "#ffa4ae", "TEAM_RED_SOFT": "#321c1e",
        "TILE_DONATE": "#ff97b4", "TILE_OFF": "#8a7470", "GAUGE_TRACK_WR": "#140d0e", "GAUGE_TRACK_PW": "#33272a"},
    "light": {"label": "라이트", "light": True,
        "BG": "#eef1f6", "BG_BAR": "#f8f9fc", "BG_CARD": "#ffffff", "BG_RAISED": "#e2e7f0",
        "TEXT": "#1b2232", "TEXT_SUB": "#4a5468", "TEXT_MUT": "#586276", "TEXT_ON": "#fdfdff",
        "LINE": "#d3d9e4", "LINE_STRONG": "#b4bccc", "ACCENT": "#2f63dc", "ACCENT_H": "#2550b8",
        "GOLD": "#a0650f", "SUCCESS": "#137f51", "SUCCESS_SOFT": "#127046", "WARN": "#a85d00", "INFO": "#0a7381",
        "TEAM_BLUE_BG": "#e2ebff", "TEAM_BLUE_FG": "#1b4cbf", "TEAM_BLUE_SOFT": "#f1f5ff",
        "TEAM_RED_BG": "#ffe4e9", "TEAM_RED_FG": "#b12238", "TEAM_RED_SOFT": "#fff2f4",
        "TILE_DONATE": "#cc2f68", "TILE_OFF": "#7c869a", "GAUGE_TRACK_WR": "#cfd8e8", "GAUGE_TRACK_PW": "#dde3ee"},
}
THEME_IMAGE = "image"            # 설정 값 — '내 이미지'
THEME_IMAGE_LABEL = "내 이미지"
IMAGE_DIM_DEFAULT = 40           # 이미지 어둡게 덮기 기본값(%)

CURRENT = ["default"]            # 지금 적용된 테마 키("image" 포함)
IS_LIGHT = [False]               # 밝은 테마 여부(제목 표시줄·버튼 글자)
IMAGE = {"path": None, "dim": IMAGE_DIM_DEFAULT}   # 이미지 테마일 때 배경 그림
_LISTENERS = []                  # 테마가 바뀐 뒤 부를 함수(앱이 카드 그림 다시 그리기 등을 건다)


def _hx(c):
    h = str(c).strip().lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _to_hex(rgb):
    r, g, b = (max(0, min(255, int(round(v)))) for v in rgb)
    return "#%02x%02x%02x" % (r, g, b)


def mix_hex(c1, c2, t):
    """c1 → c2 로 t(0~1)만큼 섞은 '#rrggbb'."""
    a, b = _hx(c1), _hx(c2)
    return _to_hex([a[i] + (b[i] - a[i]) * float(t) for i in range(3)])


def _lin(v):
    v = v / 255.0
    return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4


def luminance(c):
    r, g, b = _hx(c)
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def contrast(c1, c2):
    a, b = luminance(c1), luminance(c2)
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def theme_palette(key):
    """테마 키 → {토큰: 색} 전체(파생 토큰 포함). 모르는 키면 기본."""
    spec = THEMES.get(key) or THEMES["default"]
    pal = dict(_BASE)
    for k in THEME_TOKENS:
        if k in spec:
            pal[k] = spec[k]
    for k, src in _DERIVED.items():
        pal[k] = pal[src]
    return pal


def palette_from_image(path):
    """🖼 그림의 색으로 어두운 테마 팔레트를 만든다 — 그림의 평균 색조로 표면을, 가장 선명한 색으로 액센트를.
       읽지 못하면 None(→ 부르는 쪽이 기본 테마로 돌아간다)."""
    try:
        import colorsys
        from PIL import Image
        with Image.open(path) as im:
            im = im.convert("RGB")
            im.thumbnail((96, 96))
            px = list(im.getdata())
    except Exception:
        return None
    if not px:
        return None
    n = float(len(px))
    avg = [sum(p[i] for p in px) / n for i in range(3)]
    h, _l, s = colorsys.rgb_to_hls(*(v / 255.0 for v in avg))
    # 가장 선명한 색 — 채도×적당한 밝기 점수가 높은 픽셀들의 평균 색조
    scored = []
    for p in px:
        hh, ll, ss = colorsys.rgb_to_hls(*(v / 255.0 for v in p))
        scored.append((ss * (1 - abs(ll - 0.55) * 1.6), hh, ss))
    scored.sort(reverse=True)
    top = scored[:max(1, len(scored) // 12)]
    if top[0][0] > 0.18:
        import math
        x = sum(math.cos(t[1] * 2 * math.pi) for t in top); y = sum(math.sin(t[1] * 2 * math.pi) for t in top)
        ah = (math.atan2(y, x) / (2 * math.pi)) % 1.0
    else:
        ah = h          # 거의 무채색 그림 — 평균 색조
    sat = max(0.10, min(0.32, s * 0.6))

    def _hls(hh, ll, ss):
        return _to_hex([v * 255 for v in colorsys.hls_to_rgb(hh, ll, ss)])

    pal = theme_palette("default")
    pal.update({
        "BG": _hls(h, 0.075, sat), "BG_BAR": _hls(h, 0.10, sat), "BG_CARD": _hls(h, 0.125, sat),
        "BG_RAISED": _hls(h, 0.165, sat), "LINE": _hls(h, 0.215, sat * 0.9), "LINE_STRONG": _hls(h, 0.29, sat * 0.9),
        "TEXT": _hls(h, 0.935, 0.30), "TEXT_SUB": _hls(h, 0.73, 0.18), "TEXT_MUT": _hls(h, 0.64, 0.14),
        "TEXT_ON": _hls(h, 0.06, sat),
        "ACCENT": _hls(ah, 0.64, 0.85), "ACCENT_H": _hls(ah, 0.72, 0.85),
        "TEAM_BLUE_BG": mix_hex("#16243f", _hls(h, 0.10, sat), 0.25),
        "TEAM_BLUE_SOFT": mix_hex("#182233", _hls(h, 0.12, sat), 0.35),
        "TEAM_RED_BG": mix_hex("#3a1c25", _hls(h, 0.10, sat), 0.25),
        "TEAM_RED_SOFT": mix_hex("#281a20", _hls(h, 0.12, sat), 0.35),
        "TILE_OFF": _hls(h, 0.50, 0.12),
        "GAUGE_TRACK_WR": _hls(h, 0.06, sat), "GAUGE_TRACK_PW": _hls(h, 0.17, sat),
    })
    for k, src in _DERIVED.items():
        pal[k] = pal[src]
    return _dedupe(pal)


def _dedupe(pal):
    """지도 규칙 맞추기 — 기본 테마에서 다른 토큰이 우연히 같은 색이 되면 한 칸씩 비켜 놓는다."""
    groups = {}
    for k in THEME_TOKENS + FIXED_TOKENS:
        groups.setdefault(_BASE[k].lower(), []).append(k)
    taken = {}
    for base_val, ks in groups.items():
        v = pal[ks[0]].lower()
        while v in taken and taken[v] != base_val:
            r, g, b = _hx(v)
            v = _to_hex((r + 1 if r < 255 else r - 1, g, b))
        taken[v] = base_val
        for k in ks:
            pal[k] = v
    for k, src in _DERIVED.items():
        pal[k] = pal[src]
    return pal


def _set_tokens(pal):
    g = globals()
    for k, v in pal.items():
        g[k] = v
    POS_RING["NONE"] = g["LINE_STRONG"]
    for k in list(COLORS):
        if k in g:
            COLORS[k] = g[k]
    if CURRENT[0] == "default":
        _BTN_KIND.update(_BTN_BASE)
        return
    on = "#ffffff" if IS_LIGHT[0] else g["TEXT"]
    _BTN_KIND.update({
        "neutral": (g["BG_RAISED"], g["TEXT_SUB"], g["BG_CARD"]),
        "primary": (g["ACCENT"], on, g["ACCENT_H"]),
        "danger":  (g["LOSE"], on, "#c22f43"),
        "gold":    (g["GOLD"], g["TEXT_ON"], mix_hex(g["GOLD"], "#000000", 0.12)),
        "success": (g["SUCCESS"], on, mix_hex(g["SUCCESS"], "#000000", 0.12)),
        "warn":    (g["WARN"], on, mix_hex(g["WARN"], "#000000", 0.12)),
        "info":    (g["INFO"], g["TEXT_ON"], mix_hex(g["INFO"], "#000000", 0.12)),
        "purple":  (g["PURPLE"], on, "#764fbb"),
        "win":     (g["WIN"], on, "#3163c9"),
    })


def current_palette():
    g = globals()
    return {k: g[k] for k in THEME_TOKENS + tuple(_DERIVED) + FIXED_TOKENS}


def apply_theme(key, image_path=None, image_dim=None):
    """테마를 바꿔 끼운다. 돌려주는 값 = (실제로 적용된 키, {옛 색: 새 색}) — 떠 있는 창을 recolor_tree 로 고칠 때 쓴다.
       이미지 테마인데 그림을 못 읽으면 기본 테마로 돌아간다(실제 키 = 'default')."""
    old = current_palette()
    applied = key if (key in THEMES or key == THEME_IMAGE) else "default"
    pal = None
    if applied == THEME_IMAGE:
        pal = palette_from_image(image_path) if image_path else None
        if pal is None:
            applied = "default"
    if pal is None:
        pal = theme_palette(applied)
    IS_LIGHT[0] = bool((THEMES.get(applied) or {}).get("light"))
    CURRENT[0] = applied
    IMAGE["path"] = image_path if applied == THEME_IMAGE else None
    try:
        IMAGE["dim"] = max(0, min(90, int(image_dim if image_dim is not None else IMAGE_DIM_DEFAULT)))
    except Exception:
        IMAGE["dim"] = IMAGE_DIM_DEFAULT
    _set_tokens(pal)
    mapping = {}
    for k, v in old.items():
        ov, nv = str(v).lower(), str(pal[k]).lower()
        if ov != nv:
            mapping.setdefault(ov, nv)
    return applied, mapping


def on_theme_change(fn):
    """테마가 바뀐 뒤 fn(mapping) 을 부른다(앱의 카드 그림·배경 그림 다시 그리기)."""
    if fn not in _LISTENERS:
        _LISTENERS.append(fn)
    return fn


# 색을 담는 위젯 옵션 — tk 위젯이 모르는 옵션은 조용히 건너뛴다
_COLOR_OPTS = ("background", "foreground", "activebackground", "activeforeground",
               "highlightbackground", "highlightcolor", "selectcolor", "insertbackground",
               "troughcolor", "disabledforeground", "selectbackground", "selectforeground",
               "readonlybackground", "disabledbackground", "buttonbackground")
_CANVAS_ITEM_OPTS = ("fill", "outline", "activefill", "activeoutline", "disabledfill")


def recolor_tree(widget, mapping, _depth=0):
    """떠 있는 창을 새 테마로 — 위젯마다 색 옵션을 읽어 옛 토큰 색이면 새 토큰 색으로 바꾼다.
       캔버스 그림(사각형·글자 …)과 Text 태그도 같은 지도로. 실패해도 조용히 지나간다. 바꾼 개수를 돌려준다."""
    if not mapping or _depth > 60:
        return 0
    n = 0
    try:
        keys = widget.keys()
    except Exception:
        keys = ()
    for opt in _COLOR_OPTS:
        if opt not in keys:
            continue
        try:
            cur = str(widget.cget(opt)).lower()
        except Exception:
            continue
        nv = mapping.get(cur)
        if nv:
            try:
                widget.configure(**{opt: nv}); n += 1
            except Exception:
                pass
    try:
        cls = widget.winfo_class()
    except Exception:
        cls = ""
    if cls == "Canvas":
        try:
            for it in widget.find_all():
                for opt in _CANVAS_ITEM_OPTS:
                    try:
                        cur = str(widget.itemcget(it, opt)).lower()
                    except Exception:
                        continue
                    nv = mapping.get(cur)
                    if nv:
                        try:
                            widget.itemconfigure(it, **{opt: nv}); n += 1
                        except Exception:
                            pass
        except Exception:
            pass
    elif cls == "Text":
        try:
            for tg in widget.tag_names():
                for opt in ("foreground", "background"):
                    try:
                        cur = str(widget.tag_cget(tg, opt)).lower()
                    except Exception:
                        continue
                    nv = mapping.get(cur)
                    if nv:
                        try:
                            widget.tag_configure(tg, **{opt: nv}); n += 1
                        except Exception:
                            pass
        except Exception:
            pass
    # 밝은 테마: 진한 색 버튼 위 글자는 흰색(본문 글자색이 진해져도 버튼 글자는 읽히게)
    if IS_LIGHT[0] and cls in ("Button", "Label"):
        try:
            bg = str(widget.cget("background")).lower()
            fg = str(widget.cget("foreground")).lower()
            if bg in _vivid() and fg == str(TEXT).lower():
                widget.configure(foreground="#ffffff")
        except Exception:
            pass
    try:
        kids = widget.winfo_children()
    except Exception:
        kids = []
    for ch in kids:
        n += recolor_tree(ch, mapping, _depth + 1)
    return n


def _vivid():
    g = globals()
    return {str(g[k]).lower() for k in ("ACCENT", "ACCENT_H", "LOSE", "SUCCESS", "WARN", "WIN", "PURPLE")}


def apply_live(root, mapping):
    """저장 직후: 떠 있는 모든 창(root 와 그 아래 Toplevel)을 새 테마로 바꾸고, 앱이 건 후속 작업을 부른다."""
    n = 0
    try:
        n = recolor_tree(root, mapping)
    except Exception:
        pass
    try:
        apply_ttk_theme(root)
    except Exception:
        pass
    try:
        wins = [root] + [w for w in _all_toplevels(root)]
        for w in wins:
            try:
                apply_dark_titlebar(w)
            except Exception:
                pass
    except Exception:
        pass
    for fn in list(_LISTENERS):
        try:
            fn(mapping)
        except Exception:
            pass
    return n


def _all_toplevels(w, _out=None):
    out = [] if _out is None else _out
    try:
        for ch in w.winfo_children():
            try:
                if ch.winfo_class() == "Toplevel":
                    out.append(ch)
            except Exception:
                pass
            _all_toplevels(ch, out)
    except Exception:
        pass
    return out


def backdrop_image(path, size, dim, base=None):
    """🖼 배경 그림 — 창 크기(size)를 꽉 채우게(가운데 기준 잘라 맞춤) 늘리고, dim%만큼 테마 배경색으로 덮는다.
       PIL Image(RGB) 또는 None."""
    try:
        from PIL import Image
        w, h = int(size[0]), int(size[1])
        if w < 8 or h < 8:
            return None
        with Image.open(path) as im:
            im = im.convert("RGB")
            sc = max(w / float(im.width), h / float(im.height))
            nw, nh = max(w, int(im.width * sc + 0.999)), max(h, int(im.height * sc + 0.999))
            im = im.resize((nw, nh), Image.Resampling.LANCZOS)
            x0, y0 = (nw - w) // 2, (nh - h) // 2
            im = im.crop((x0, y0, x0 + w, y0 + h))
        d = max(0, min(90, int(dim))) / 100.0
        if d > 0:
            im = Image.blend(im, Image.new("RGB", im.size, _hx(base or BG)), d)
        return im
    except Exception:
        return None

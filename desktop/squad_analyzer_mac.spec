# -*- mode: python ; coding: utf-8 -*-
# 🍎 스쿼드 해체 분석기 — macOS(.app) 전용 PyInstaller spec
#   빌드:  pyinstaller --clean --noconfirm squad_analyzer_mac.spec   (desktop/ 에서, macOS 러너)
#   산출물: dist/SquadAnalyzer.app  (ad-hoc 서명 · 미공증)
#
# - Windows 릴리스용 squad_analyzer.spec 은 건드리지 않는다(web_ui_test.py 가 그 파일의 문자열을 검사).
#   datas(web_ui·보이스 팩 42종·프리셋·음원·PNG·icon.ico)는 Windows spec 과 동일하게 맞춘다.
# - Windows 전용 hiddenimports(webview.platforms.edgechromium·winforms)는 넣지 않고,
#   pywebview 의 macOS 백엔드(webview.platforms.cocoa)와 pyobjc 6종(설치 시 자동)을 collect_all 로 강제 포함한다.
#   빠지면 pywebview import 가 실패해 조용히 저사양(tkinter) 모드로 떨어진다.
# - 아키텍처: 환경변수 MAC_TARGET_ARCH = arm64 | x86_64. 비우면 러너의 파이썬 아키텍처 그대로.
#   (universal2 파이썬은 setup-python 이 주지 않으므로 러너별 네이티브 빌드만 지원)
import os as _os
import glob as _g

from PyInstaller.utils.hooks import collect_all, collect_data_files

# spec 폴더(desktop/) — PyInstaller 가 SPECPATH 를 주입한다. 문법 검증 스크립트에서 exec 할 때는 __file__/cwd 로 대체.
try:
    _HERE = SPECPATH
except NameError:  # pragma: no cover
    _HERE = _os.path.dirname(_os.path.abspath(__file__)) if "__file__" in globals() else _os.getcwd()
# 아래 glob('voice_*/...')·testbuild.txt 존재 검사가 어느 쪽에서 빌드하든 desktop/ 기준이 되도록
_os.chdir(_HERE)


def _read_version():
    for p in (_os.path.join(_HERE, "version.txt"), _os.path.join(_HERE, "..", "version.txt")):
        try:
            with open(p, "r", encoding="utf-8") as f:
                v = f.read().strip()
            if v:
                return v
        except Exception:
            pass
    return "0.0"


_APP_VERSION = _read_version()
_TARGET_ARCH = (_os.environ.get("MAC_TARGET_ARCH") or "").strip().lower() or None
if _TARGET_ARCH not in (None, "arm64", "x86_64"):
    raise SystemExit("MAC_TARGET_ARCH 는 arm64 또는 x86_64 여야 합니다 (받은 값: %r)" % _TARGET_ARCH)

datas = [('credentials.json.json', '.'), ('*.png', '.'), ('icon.ico', '.')]
# 🖥 [2026-12-16 하이브리드 2트랙] 일반 모드(웹 UI) — index.html·styles.css·app.js·assets(아리 영상/엠블럼).
#    디렉터리를 통째로 넣는다(글롭 'web_ui/*' 로 하면 assets 하위가 빠져 화면이 빈 채로 뜼다).
#    빠지면 웹 모드가 '자산 없음'으로 저사양 모드에 떨어진다(크래시는 없지만 신화면이 안 나온다).
datas += [('web_ui', 'web_ui')]
# 🦊 [v84.40.11b FixCode-0023~0026] 아리 데이터 프리셋 번들 스냅샷(152명) — 빠지면 아리전용 배지가 통째로 안 뜬다
datas += [('ahri_preset.json', '.')]
# [v84.41.24b FixCode-0055] 예상 승률 음원 50% 초기 시딩 4종
datas += [('winrate_audio/*.mp3', 'winrate_audio')]
# 🧪 [24차] 테스트 빌드 표식 — 파일이 있을 때만 번들에 넣어 자동 업데이트를 막는다.
#    정식 릴리스 빌드에는 파일이 없어 표식 없이 나간다.
if _os.path.exists('testbuild.txt'):
    datas += [('testbuild.txt', '.')]
# 🎙 [v83.98] 아리 보이스 — 인게임 브리핑 42종(mp3). 없으면 그 기능만 조용히 기본 음성으로 떨어진다.
if _g.glob('voice_ari/brief/*.mp3'):
    datas += [('voice_ari/brief/*.mp3', 'voice_ari/brief')]
# 🗺 [2026-12-17 아리 요청] 아리 프리셋 전용 보이스 클립(오브젝트 5종·바위게·대포라인·미니맵)
if _g.glob('voice_ari/preset/*.mp3'):
    datas += [('voice_ari/preset/*.mp3', 'voice_ari/preset')]
# 🎙 [v84.00] Heeッ 보이스 — 브리핑 42종(mp3). 설정에서 'Heeッ'를 고른 사람만 재생된다.
if _g.glob('voice_hee/brief/*.mp3'):
    datas += [('voice_hee/brief/*.mp3', 'voice_hee/brief')]
if _g.glob('voice_hee/preset/*.mp3'):
    datas += [('voice_hee/preset/*.mp3', 'voice_hee/preset')]
# 🎙 [v84.20] 겨울 보이스 — 브리핑 42종(mp3). 설정에서 '겨울'을 고른 사람만 재생된다.
if _g.glob('voice_winter/brief/*.mp3'):
    datas += [('voice_winter/brief/*.mp3', 'voice_winter/brief')]
if _g.glob('voice_winter/preset/*.mp3'):
    datas += [('voice_winter/preset/*.mp3', 'voice_winter/preset')]
# 🎙 [v84.03] 기본 보이스 팩(하윤 Hayoon) — 브리핑 42종(mp3). 설정 기본값이 이 팩이다.
#    빠지면 .app 에서 브리핑이 조용히 아리 음성(또는 무음)으로 떨어진다. 빌드 후 번들 안 42개를 확인할 것.
if _g.glob('voice_default/brief/*.mp3'):
    datas += [('voice_default/brief/*.mp3', 'voice_default/brief')]
if _g.glob('voice_default/preset/*.mp3'):
    datas += [('voice_default/preset/*.mp3', 'voice_default/preset')]
# 🚦 [v84.03] 기본 팩은 반드시 42개가 번들돼야 한다 — 모자라면 '성공'으로 빌드되면서
#    .app 에서 기본 브리핑이 무음/아리 대체로 조용해지므로, 빌드 단계에서 강제로 세운다.
_n_def = len(_g.glob('voice_default/brief/*.mp3'))
if _n_def != 42:
    raise SystemExit(f"voice_default 번들 실패: {_n_def}/42 (desktop/voice_default/brief 42 필요)")

binaries = []
hiddenimports = []

# 정적분석이 놓치는 구글 시트/인증 클러스터를 통째로 수집
# anthropic: AI 밴픽 코치(v81.74) — 빠지면 'No module named anthropic' 팝업
for pkg in ('gspread', 'google.auth', 'google.oauth2', 'certifi', 'pystray', 'anthropic'):
    d, b, h = collect_all(pkg)
    datas += d
    binaries += b
    hiddenimports += h

# 🎙 [2026-11-27] 인게임 뉴럴 TTS(edge-tts) — 함수 안에서 지연 import 라도 번들에서 빠지면
#    음성만 조용히 생략된다(크래시는 없음). aiohttp 등 의존 패키지까지 통째로 넣어 둔다.
try:
    for pkg in ('edge_tts', 'aiohttp', 'tabulate'):
        d, b, h = collect_all(pkg)
        datas += d
        binaries += b
        hiddenimports += h
except Exception:
    hiddenimports += ['edge_tts']


def _drop_ext(entries, exts):
    """collect_all 이 딸려 오는 다른 OS 용 바이너리(.dll·.jar)를 뺀다."""
    out = []
    for e in entries:
        src = e[0] if isinstance(e, (tuple, list)) else e
        if str(src).lower().endswith(exts):
            continue
        out.append(e)
    return out


# 🍎 pywebview macOS 백엔드(Cocoa + WKWebView via PyObjC).
#    pip 가 darwin 에서 자동 설치하는 pyobjc 6종(pyobjc-core·framework-Cocoa·Quartz·WebKit·security·
#    UniformTypeIdentifiers)은 PyInstaller 가 자동으로 챙기지 않는다 → collect_all 로 강제 포함.
#    빠지면 webview.platforms.cocoa import 실패 → 조용히 저사양(tkinter) 모드로 떨어진다.
#    collect_all('webview') 은 내장 Bottle HTTP 서버(webview.http)와 js 자산까지 딸려 오고,
#    Windows WebView2 DLL 은 뺀다.
_WEBVIEW_DROP = ('.platforms.edgechromium', '.platforms.winforms', '.platforms.mshtml',
                 '.platforms.win32', '.platforms.gtk', '.platforms.qt', '.platforms.cef',
                 '.platforms.android')
try:
    d, b, h = collect_all('webview')
    datas += _drop_ext(d, ('.dll', '.jar'))
    binaries += _drop_ext(b, ('.dll', '.jar'))
    hiddenimports += [m for m in h if not any(x in m for x in _WEBVIEW_DROP)]
except Exception:
    hiddenimports += ['webview']

_MAC_PYOBJC = ('objc', 'PyObjCTools', 'Foundation', 'AppKit', 'Cocoa', 'WebKit',
               'Quartz', 'Security', 'UniformTypeIdentifiers')
for pkg in _MAC_PYOBJC:
    try:
        d, b, h = collect_all(pkg)
        datas += d
        binaries += b
        hiddenimports += h
    except Exception:
        hiddenimports.append(pkg)

# httplib2 는 cacerts 데이터파일을 포함(없으면 TLS 깨짐)
datas += collect_data_files('httplib2')

# 지연/문자열 임포트되는 잎 모듈(환경에 설치 확인됨)
hiddenimports += [
    'app_secrets',   # 빌드시 생성되는 비밀값 모듈(로컬/CI). 없으면 소스가 빈값으로 폴백.
    'httplib2',
    'google.auth.transport.requests',
    'google.oauth2.service_account',
    'oauth2client.service_account',
    'oauth2client.crypt',
    'oauth2client.client',
    'oauth2client._helpers',
    'pyasn1', 'pyasn1_modules', 'rsa',
    'PIL.Image', 'PIL.ImageTk', 'PIL.ImageDraw',   # 🌱 뉴비 새싹 아이콘(함수 안 import — 명시)
    'theme', 'lolps_build',   # 🛡️ 같은 폴더 모듈 — PyInstaller 가 놓치면 빌드는 되지만 그 기능만 죽는다
    'lobby_draft',    # 🎲 [v83.79] 내전진행(팀뽑 자동화) — 함수 안 지연 import 라 명시하지 않으면 빠질 수 있다
    'PIL.ImageFont',   # 🎨 v83.75 카드 렌더러의 글자(게이지 숫자) — 없으면 숫자가 기본 폰트로 떨어진다
    'card_render',     # 🎨 v83.75 Pillow 카드·게이지·뱃지 렌더러(별도 모듈 — 같은 폴더)
    'gear_icon',       # ⚙️ v84.08 헤더 옵션 톱니바퀴 아이콘 렌더러(별도 모듈 — 같은 폴더)
    'PIL.ImageChops',  # ⚙️ v84.08 톱니바퀴 이빨 8개를 회전해 합치는 합집합 연산
    'ui_state',        # 🖥 2026-12-16 하이브리드 2트랙 — 웹 화면이 먹는 상태 스냅샷(같은 폴더 모듈)
    'ui_mode',         # 🖥 2026-12-16 화면 모드 판단·pywebview 실행(같은 폴더 모듈)
    'update_guard',    # 🧪 2026-12-16 테스트 빌드 자동 업데이트 차단 가드(같은 폴더 모듈 — 실패하면 폴백이 있다)
    'ahri_rank',       # 🦊 v84.38.05b 아리 프리셋 전용 랭크 100판 수집(같은 폴더 모듈)
    'tier_eval',       # 🧮 2026-12-18 내부티어 평가 — 웹과 같은 한 벌(같은 폴더 모듈 · 함수 안 지연 import)
    'solo_history',    # 🗓 2026-12-18 SOLO_RANK_HISTORY 주간 스냅샷(같은 폴더 모듈 · 함수 안 지연 import)
    'platform_compat',  # 🍎 [PR1] OS 어댑터(최상단 import — 명시해 둔다)
    'webview.platforms.cocoa',   # 🍎 macOS WKWebView 백엔드
    'webview.http',              # 로컬 index.html 서빙용 내장 Bottle HTTP 서버
    'bottle', 'proxy_tools', 'typing_extensions',   # pywebview 의 런타임 의존성
]

hiddenimports = sorted(set(hiddenimports))

a = Analysis(
    ['squad_analyzer.py'],
    pathex=[_HERE],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['django'],  # oauth2client.contrib.django_util 경고 억제
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

# ONEDIR + BUNDLE(.app). Windows 를 뺀 유일한 차이는 icon(icns)·target_arch·codesign_identity·BUNDLE 뿐이다.
# codesign_identity=None → PyInstaller 가 ad-hoc(-) 서명. Apple Silicon 은 서명 없는 바이너리를 실행하지
# 않으므로 이 최소 서명은 필수. 공증(notarization)은 하지 않는다 → 첫 실행 허용 절차는 README 참고.
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,      # 바이너리를 exe에 embed하지 않고 Frameworks 폴더로 분리(onedir)
    name='squad_analyzer',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=_TARGET_ARCH,
    codesign_identity=None,
    entitlements_file=None,
    icon=['icon.icns'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='squad_analyzer',      # -> dist/squad_analyzer/ (COLLECT 중간 산출물; BUNDLE 이 내용을 .app 으로 묶는다)
)

# 🍎 .app 번들 — Finder 파일명은 ASCII 'SquadAnalyzer.app'(게이트키퍼 안내·경로 호환), 메뉴바 표시 이름은 한글.
#    NSHighResolutionCapable: Retina 지원. NSAllowsLocalNetworking: WKWebView 가 pywebview 내장 HTTP 서버
#    (http://127.0.0.1:<랜덤포트>) 로 index.html·자산을 불러올 수 있게 한다.
#    LSMinimumSystemVersion 12.0: Apple Silicon 지원 최소 버전.
app = BUNDLE(
    coll,
    name='SquadAnalyzer.app',
    icon='icon.icns',
    bundle_identifier='com.squadanalyzer.app',
    version=_APP_VERSION,
    info_plist={
        'CFBundleShortVersionString': _APP_VERSION,
        'CFBundleVersion': _APP_VERSION,
        'CFBundleDisplayName': '스쿼드해체분석기',
        'NSHighResolutionCapable': True,
        'NSPrincipalClass': 'NSApplication',
        'LSMinimumSystemVersion': '12.0',
        'NSAppTransportSecurity': {'NSAllowsLocalNetworking': True},
        'LSApplicationCategoryType': 'public.app-category.utilities',
    },
)

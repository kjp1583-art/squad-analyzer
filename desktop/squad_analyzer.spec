# -*- mode: python ; coding: utf-8 -*-
# 검증 완료(py 3.14.5, PyInstaller 6.21.0): gspread/google.auth/google.oauth2/
# oauth2client/httplib2/certifi/pyasn1/rsa/PIL 전부 번들에 강제 포함 → 자동패치 후
# 'No module named ...' 팝업(윈도우드 부트로더 traceback 다이얼로그) 원인 제거.
# google_auth_httplib2 는 설치돼 있지 않고 gspread도 안 쓰므로 넣지 않음.
# disable_windowed_traceback 은 False 유지: True로 해도 팝업이 사라지지 않고
# (텍스트만 'Traceback is disabled...'로 바뀜) 디버깅 시 모듈명만 가려짐.
# 반드시 --clean 으로 빌드:  pyinstaller --clean squad_analyzer.spec
from PyInstaller.utils.hooks import collect_all, collect_data_files

datas = [('credentials.json.json', '.'), ('*.png', '.'), ('icon.ico', '.')]
datas += [('voice/*.wav', 'voice')]   # 🔊 스펠 타이머 음성(포지션×노플/플온)
# 🖥 [2026-12-16 하이브리드 2트랙] 일반 모드(웹 UI) — index.html·styles.css·app.js·assets(아리 영상/엠블럼).
#    디렉터리를 통째로 넣는다(글롭 'web_ui/*' 로 하면 assets 하위가 빠져 화면이 빈 채로 뜼다).
#    빠지면 웹 모드가 '자산 없음'으로 저사양 모드에 떨어진다(크래시는 없지만 신화면이 안 나온다).
datas += [('web_ui', 'web_ui')]
# 🦊 [v84.40.11b FixCode-0023~0026] 아리 데이터 프리셋 번들 스냅샷(152명) — 빠지면 아리전용 배지가 통째로 안 뜬다
datas += [('ahri_preset.json', '.')]
# [v84.41.24b FixCode-0055] 예상 승률 음원 50% 초기 시딩 4종
datas += [('winrate_audio/*.mp3', 'winrate_audio')]
# 🧪 [24차] 테스트 빌드 표식 — 파일이 있을 때만 번들(_internal)에 넣어 자동 업데이트를 막는다.
#    정식 릴리스 빌드에는 파일이 없어 표식 없이 나간다.
import os as _os
if _os.path.exists('testbuild.txt'):
    datas += [('testbuild.txt', '.')]
import glob as _g
if _g.glob('voice_dub/*.wav'):                    # 🔊 성우 더빙판 — 파일이 들어오면 자동 동봉
    datas += [('voice_dub/*.wav', 'voice_dub')]   # icon.ico: 트레이/창 아이콘이 런타임에 resource_path로 읽음
if _g.glob('voice_pickle/*.wav'):                 # 🎙 피클 보이스팩 — 파일이 들어오면 자동 동봉
    datas += [('voice_pickle/*.wav', 'voice_pickle')]
# 🎙 [v83.98] 아리 보이스 — 인게임 브리핑 42종 + 스펠체크 10종(mp3). 없으면 그 기능만 조용히 기본 음성으로 떨어진다.
if _g.glob('voice_ari/brief/*.mp3'):
    datas += [('voice_ari/brief/*.mp3', 'voice_ari/brief')]
# 🗺 [2026-12-17 아리 요청] 아리 프리셋 전용 보이스 클립(오브젝트 5종·바위게·대포라인·미니맵)
if _g.glob('voice_ari/preset/*.mp3'):
    datas += [('voice_ari/preset/*.mp3', 'voice_ari/preset')]
if _g.glob('voice_ari/spell/*.mp3'):
    datas += [('voice_ari/spell/*.mp3', 'voice_ari/spell')]
# 🎙 [v84.00] Heeッ 보이스 — 브리핑 42종 + 스펠 10종(mp3). 설정에서 'Heeッ'를 고른 사람만 재생된다.
if _g.glob('voice_hee/brief/*.mp3'):
    datas += [('voice_hee/brief/*.mp3', 'voice_hee/brief')]
if _g.glob('voice_hee/preset/*.mp3'):
    datas += [('voice_hee/preset/*.mp3', 'voice_hee/preset')]
if _g.glob('voice_hee/spell/*.mp3'):
    datas += [('voice_hee/spell/*.mp3', 'voice_hee/spell')]
# 🎙 [v84.20] 겨울 보이스 — 브리핑 42종 + 스펠 10종(mp3). 설정에서 '겨울'을 고른 사람만 재생된다.
if _g.glob('voice_winter/brief/*.mp3'):
    datas += [('voice_winter/brief/*.mp3', 'voice_winter/brief')]
if _g.glob('voice_winter/preset/*.mp3'):
    datas += [('voice_winter/preset/*.mp3', 'voice_winter/preset')]
if _g.glob('voice_winter/spell/*.mp3'):
    datas += [('voice_winter/spell/*.mp3', 'voice_winter/spell')]
# 🎙 [v84.03] 기본 보이스 팩(하윤 Hayoon) — 브리핑 42종 + 스펠 10종(mp3). 설정 기본값이 이 팩이다.
#    빠지면 exe 에서 브리핑이 조용히 아리 음성(또는 무음)으로 떨어진다. 빌드 후 zip 안 52개를 확인할 것.
if _g.glob('voice_default/brief/*.mp3'):
    datas += [('voice_default/brief/*.mp3', 'voice_default/brief')]
if _g.glob('voice_default/preset/*.mp3'):
    datas += [('voice_default/preset/*.mp3', 'voice_default/preset')]
if _g.glob('voice_default/spell/*.mp3'):
    datas += [('voice_default/spell/*.mp3', 'voice_default/spell')]
# 🚦 [v84.03] 기본 팩은 반드시 52개(42+10)가 번들돼야 한다 — 모자라면 '성공'으로 릴리스되면서
#    exe 에서 기본 브리핑이 무음/아리 대체로 조용해지므로, 빌드 단계에서 강제로 세운다.
_n_def = len(_g.glob('voice_default/brief/*.mp3')) + len(_g.glob('voice_default/spell/*.mp3'))
if _n_def != 52:
    raise SystemExit(f"voice_default 번들 실패: {_n_def}/52 (desktop/voice_default/brief 42 + spell 10 필요)")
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

# 🖥 [2026-12-16 하이브리드 2트랙] pywebview(Windows 는 Edge WebView2) —
#    함수 안에서 지연 import 하므로 정적 분석이 놓친다. 통째로 넣어 두고,
#    설치돼 있지 않은 환경(리눅스 CI·저사양 빌드)에서는 조용히 건너뛰다(그 환경은 tkinter 로 돈다).
try:
    for pkg in ('webview',):
        d, b, h = collect_all(pkg)
        datas += d
        binaries += b
        hiddenimports += h
except Exception:
    hiddenimports += ['webview']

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
    'webview.platforms.edgechromium',   # Windows WebView2 백엔드
    'webview.platforms.winforms',
]

hiddenimports = sorted(set(hiddenimports))

a = Analysis(
    ['squad_analyzer.py'],
    pathex=[],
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

# [V81.28] ONEDIR — 실행 시 임시폴더(_MEI) 추출이 없어 '업데이트 첫 실행 python DLL 로드실패' 원천 제거.
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,      # 바이너리를 exe에 embed하지 않고 _internal 폴더로 분리(onedir)
    name='squad_analyzer',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['icon.ico'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='squad_analyzer',      # -> dist/squad_analyzer/ (squad_analyzer.exe + _internal/)
)

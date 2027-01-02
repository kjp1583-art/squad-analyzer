# -*- mode: python ; coding: utf-8 -*-
# 🕒 스펠체크 단독 프로그램(spellcheck.py) — 분석기와 별개 exe.
# 빌드:  cd desktop && pyinstaller --clean spellcheck.spec   → dist/spellcheck/spellcheck.exe (+ _internal/)
# 분석기 spec(squad_analyzer.spec)과 달리 구글 시트·비밀값·anthropic 이 필요 없다.
import glob as _g

datas = [('icon.ico', '.')]
# 🔊 스펠 음성 — 포지션 5 × 노플/플온 = 폴더마다 10개. 빠지면 그 팩만 다음 팩(아리 → 내장 wav → 비프)으로 떨어진다.
for _d, _ext in (('voice_ari/spell', 'mp3'), ('voice_default/spell', 'mp3'), ('voice_hee/spell', 'mp3'),
                 ('voice_winter/spell', 'mp3'), ('voice_pickle', 'wav'), ('voice', 'wav')):
    _n = len(_g.glob(f'{_d}/*.{_ext}'))
    if _n != 10:
        raise SystemExit(f"{_d} 번들 실패: {_n}/10")
datas += [('voice_ari/spell/*.mp3', 'voice_ari/spell'),
          ('voice_default/spell/*.mp3', 'voice_default/spell'),
          ('voice_hee/spell/*.mp3', 'voice_hee/spell'),
          ('voice_winter/spell/*.mp3', 'voice_winter/spell'),
          ('voice_pickle/*.wav', 'voice_pickle'),
          ('voice/*.wav', 'voice')]

a = Analysis(
    ['spellcheck.py'],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=['theme', 'PIL.Image', 'PIL.ImageTk'],   # theme: 같은 폴더 디자인 토큰 · PIL: 초상화(App 안 지연 import)
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['django', 'gspread', 'anthropic', 'numpy'],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,      # onedir — 분석기와 같은 방식(_MEI 임시폴더 추출 없음)
    name='spellcheck',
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
    name='spellcheck',
)

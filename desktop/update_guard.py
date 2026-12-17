# -*- coding: utf-8 -*-
"""🧪 테스트 빌드 자동 업데이트 차단 가드 (2026-12-16).

왜 필요한가
-----------
테스트 빌드(웹 UI 시험판)를 클랜원이 실행하자마자 자동 업데이트가 돌면
① 시험판이 정식 릴리스로 덮어써져 시험할 화면이 사라지고,
② 빌드의 CURRENT_VERSION 과 main/version.txt 가 어긋나 있으면 받고 → 재시작 → 또 받고 하는
   무한 재시작 루프에 빠진다(아리님 PC 에서 실제로 났던 일).
그래서 '테스트 빌드 산출물'에만 표식 파일(testbuild.txt / .testbuild / TEST_BUILD)을 넣고,
이 모듈이 그 표식을 찾으면 자동 업데이트를 통째로 끈다.

정식 릴리스 zip 에는 이 표식이 없으므로 자동 업데이트는 예전 그대로 동작한다.
(코드에 TEST_BUILD = True 같은 상수를 두지 않는 이유가 이것 — 머지 후 깜빡하면 전원 업데이트 정지.)

표식을 두는 자리 — 아래 중 하나만 있으면 테스트 빌드로 본다
  · exe 옆                 dist/squad_analyzer/testbuild.txt
  · 번들 안                 dist/squad_analyzer/_internal/testbuild.txt
  · 소스 폴더               desktop/testbuild.txt      (개발 실행)
  · 환경변수                SQUAD_NO_UPDATE=1
  · 실행 인자               --no-update

이 모듈은 표준 라이브러리만 쓴다(tkinter·requests 없음) — 창 없이 테스트할 수 있고,
빌드(PyInstaller)에서도 그대로 번들된다.
"""
import os
import sys

MARKER_NAMES = ("testbuild.txt", ".testbuild", "TEST_BUILD")
NO_UPDATE_ARGS = ("--no-update", "--noupdate", "--test-build")
ENV_NO_UPDATE = "SQUAD_NO_UPDATE"
_ENV_ON = ("1", "true", "yes", "on")


def candidate_dirs(exe=None, script=None, bundle=None, frozen=None):
    """표식을 찾아볼 폴더들 — 실행 파일 폴더와 그 안 `_internal`(onedir 번들)을 함께 본다.
       exe/script/bundle/frozen 을 인자로 주면 sys 대신 그 값을 쓴다(테스트용)."""
    if frozen is None:
        frozen = bool(getattr(sys, "frozen", False))
    roots = []
    if frozen:
        _exe = sys.executable if exe is None else exe
        if _exe:
            roots.append(os.path.dirname(os.path.abspath(_exe)))
        _bundle = getattr(sys, "_MEIPASS", "") if bundle is None else bundle
        if _bundle:
            roots.append(os.path.abspath(_bundle))
    else:
        _script = os.path.abspath(__file__) if script is None else script
        if _script:
            roots.append(os.path.dirname(os.path.abspath(_script)))
    dirs = []
    for root in roots:
        for d in (root, os.path.join(root, "_internal")):
            if d and d not in dirs:
                dirs.append(d)
    return dirs


def marker_path(dirs=None, names=MARKER_NAMES):
    """테스트 빌드 표식 파일의 경로(없으면 None). 폴더가 아니라 '파일'만 인정한다."""
    for d in (candidate_dirs() if dirs is None else dirs):
        for n in names:
            p = os.path.join(d, n)
            try:
                if os.path.isfile(p):
                    return p
            except OSError:
                continue
    return None


def reason(argv=None, env=None, dirs=None):
    """자동 업데이트를 꺼야 하는 이유(사람이 읽는 문자열). 켜 둬도 되면 None."""
    _argv = sys.argv[1:] if argv is None else argv
    for a in _argv:
        try:
            if str(a).strip().lower() in NO_UPDATE_ARGS:
                return "실행 인자 %s" % a
        except Exception:
            continue
    _env = os.environ if env is None else env
    try:
        v = str(_env.get(ENV_NO_UPDATE, "") or "").strip().lower()
    except Exception:
        v = ""
    if v in _ENV_ON:
        return "환경변수 %s=%s" % (ENV_NO_UPDATE, v)
    p = marker_path(dirs)
    if p:
        return "테스트 빌드 표식 %s" % p
    return None


def disabled(argv=None, env=None, dirs=None):
    """True 면 자동 업데이트를 실행하지 않는다(테스트 빌드·--no-update·환경변수)."""
    return reason(argv=argv, env=env, dirs=dirs) is not None

# -*- coding: utf-8 -*-
"""🍎 OS 어댑터 — Windows·macOS 차이를 한 곳에 모으는 순수 표준 라이브러리 모듈.

원칙
- 이 파일은 표준 라이브러리만 쓴다(`tkinter`·`webview`·`ctypes.windll` 를 import 시점에 만지지 않는다).
  → Windows·macOS·리눅스 CI 어디서나 그대로 import 해서 단위 시험할 수 있다.
- Windows 동작은 기존 코드를 **그대로** 옮겼다(1비트도 바꾸지 않는다).
- 경로 계산은 `platform`/`env`/`home` 인자를 주입받고, Windows 는 `ntpath`, macOS 는 `posixpath` 로
  문자열을 만들어 **실행 중인 OS 와 무관하게** 양쪽 결과를 시험할 수 있다.
- macOS 는 Apple Silicon(arm64)·Intel(x86_64) 모두 같은 파이썬 경로를 쓴다(아키텍처 분기는 없다).
"""

import json
import ntpath
import os
import posixpath
import socket
import subprocess
import sys
import tempfile
import threading
import time

APP_NAME = "SquadAnalyzer"
MAC_APP_SUPPORT = ("Library", "Application Support", APP_NAME)
MAC_LOGS = ("Library", "Logs", APP_NAME)
MAC_CACHES = ("Library", "Caches", APP_NAME)
MAC_LOG_NAME = "squad_analyzer.log"
MAC_LEAGUE_APP = "/Applications/League of Legends.app"
MAC_LEAGUE_LOL_DIR = "/Applications/League of Legends.app/Contents/LoL"
MAC_RIOT_INSTALLS = "/Users/Shared/Riot Games/RiotClientInstalls.json"
WIN_RIOT_INSTALLS_REL = ("Riot Games", "RiotClientInstalls.json")


# ────────────────────────────── OS 판정 ──────────────────────────────
def _norm_platform(platform=None):
    """'win32' | 'darwin' | 그 밖의 소문자 문자열. (sys.platform 또는 주입값)"""
    p = str(sys.platform if platform is None else platform).strip().lower()
    if p.startswith("win"):
        return "win32"
    if p.startswith("darwin"):
        return "darwin"
    return p or "linux"


def is_windows(platform=None):
    return _norm_platform(platform) == "win32"


def is_macos(platform=None):
    return _norm_platform(platform) == "darwin"


IS_WIN = is_windows()
IS_MAC = is_macos()
IS_OTHER = not (IS_WIN or IS_MAC)


def _env(env):
    return os.environ if env is None else env


def _home(env=None, home=None):
    if home is not None:
        return str(home).rstrip("/\\")
    e = _env(env)
    h = e.get("HOME") or e.get("USERPROFILE")
    if h:
        return str(h).rstrip("/\\")
    try:
        return os.path.expanduser("~").rstrip("/\\")
    except Exception:
        return ""


def _pjoin(platform, *parts):
    return ntpath.join(*parts) if _norm_platform(platform) == "win32" else posixpath.join(*parts)


# ────────────────────────────── 경로 ──────────────────────────────
def app_support_dir(platform=None, env=None, home=None):
    """설정 파일 폴더.
    Windows·기타: 기존 그대로 `%APPDATA%\\SquadAnalyzer` (APPDATA 가 비면 상대경로 'SquadAnalyzer').
    macOS: `~/Library/Application Support/SquadAnalyzer`."""
    p = _norm_platform(platform)
    e = _env(env)
    if p == "darwin":
        return posixpath.join(_home(e, home), *MAC_APP_SUPPORT)
    return ntpath.join(e.get("APPDATA", ""), APP_NAME) if p == "win32" else os.path.join(e.get("APPDATA", ""), APP_NAME)


def log_file_path(frozen=None, exe=None, script=None, platform=None, env=None, home=None):
    """로그 파일 경로.
    Windows·기타: 기존 그대로 — exe(동결) 또는 스크립트 절대경로 옆 `analyzer_log.txt`.
    macOS: `~/Library/Logs/SquadAnalyzer/squad_analyzer.log` (번들·App Translocation 안에 쓰지 않는다)."""
    p = _norm_platform(platform)
    if p == "darwin":
        return posixpath.join(_home(env, home), *(MAC_LOGS + (MAC_LOG_NAME,)))
    if frozen is None:
        frozen = bool(getattr(sys, "frozen", False))
    if exe is None:
        exe = sys.executable
    if script is None:
        script = sys.argv[0] if sys.argv and sys.argv[0] else __file__
    if p == "win32":
        base = ntpath.dirname(str(exe)) if frozen else ntpath.dirname(ntpath.abspath(str(script)))
        return ntpath.join(base, "analyzer_log.txt")
    base = os.path.dirname(os.path.abspath(str(exe))) if frozen else os.path.dirname(os.path.abspath(str(script)))
    return os.path.join(base, "analyzer_log.txt")


def cache_dir(platform=None, env=None, home=None):
    """캐시 폴더. Windows: `%LOCALAPPDATA%\\SquadAnalyzer` (없으면 `~\\SquadAnalyzer`).
    macOS: `~/Library/Caches/SquadAnalyzer`."""
    p = _norm_platform(platform)
    e = _env(env)
    if p == "darwin":
        return posixpath.join(_home(e, home), *MAC_CACHES)
    base = e.get("LOCALAPPDATA") or _home(e, home)
    return ntpath.join(base, APP_NAME) if p == "win32" else os.path.join(base, APP_NAME)


def app_bundle_path(platform=None, executable=None, frozen=None):
    """macOS `.app` 번들 경로. 번들 안이 아니거나 다른 OS 면 None."""
    if _norm_platform(platform) != "darwin":
        return None
    exe = str(sys.executable if executable is None else (executable or "")).strip()
    if not exe:
        return None
    norm = posixpath.normpath(exe.replace("\\", "/"))
    if norm.endswith(".app"):
        return norm
    idx = norm.find(".app/")
    if idx < 0:
        return None
    return norm[:idx + len(".app")]


# ────────────────────────────── LCU · Discord IPC ──────────────────────────────
def _read_associated_clients(meta_path, read_text=None):
    try:
        if read_text is not None:
            raw = read_text(meta_path)
        else:
            if not os.path.exists(meta_path):
                return []
            with open(meta_path, "r", encoding="utf-8") as f:
                raw = f.read()
        if not raw:
            return []
        meta = json.loads(raw)
        return [str(k) for k in (meta.get("associated_client") or {}).keys() if str(k).strip()]
    except Exception:
        return []


def lol_lockfile_candidates(platform=None, env=None, home=None, read_text=None):
    """롤 `lockfile` 이 있을 수 있는 설치 폴더 후보(순서 보존·중복 제거)."""
    p = _norm_platform(platform)
    e = _env(env)
    out = []
    if p == "win32":
        pd = e.get("ProgramData") or r"C:\ProgramData"
        meta = ntpath.join(pd, *WIN_RIOT_INSTALLS_REL)
        for k in _read_associated_clients(meta, read_text):
            try:
                out.append(ntpath.normpath(k))
            except Exception:
                out.append(k)
        out.append(r"C:\Riot Games\League of Legends")
        for drive in "CDEFG":
            out.append("%s:\\Riot Games\\League of Legends" % drive)
    elif p == "darwin":
        for k in _read_associated_clients(MAC_RIOT_INSTALLS, read_text):
            k = k.rstrip("/") or k
            out.append(k)
            if k.endswith("League of Legends.app"):
                out.append(posixpath.join(k, "Contents", "LoL"))
        out.append(MAC_LEAGUE_LOL_DIR)
        h = _home(e, home)
        if h:
            out.append(posixpath.join(h, "Applications", "League of Legends.app", "Contents", "LoL"))
    else:
        out.append(MAC_LEAGUE_LOL_DIR)
        h = _home(e, home)
        if h:
            out.append(posixpath.join(h, "Applications", "League of Legends.app", "Contents", "LoL"))
    seen, res = set(), []
    for c in out:
        if c and c not in seen:
            seen.add(c)
            res.append(c)
    return res


def find_lol_lockfile(platform=None, env=None, home=None, exists=None, read_text=None):
    """롤 클라이언트 lockfile 경로. 없으면 None. `exists`·`read_text` 는 시험용 주입구."""
    p = _norm_platform(platform)
    ex = exists if exists is not None else os.path.exists
    for base in lol_lockfile_candidates(platform=p, env=env, home=home, read_text=read_text):
        lf = ntpath.join(base, "lockfile") if p == "win32" else posixpath.join(base, "lockfile")
        try:
            if ex(lf):
                return lf
        except Exception:
            continue
    return None


def discord_ipc_paths(platform=None, env=None):
    """Discord 로컬 IPC 경로 목록(0..9).
    Windows: `\\\\.\\pipe\\discord-ipc-N`(명명 파이프 — 파일 open).
    macOS: `$TMPDIR/discord-ipc-N` + `/tmp/discord-ipc-N`(AF_UNIX 소켓)."""
    p = _norm_platform(platform)
    if p == "win32":
        return [r"\\.\pipe\discord-ipc-" + str(i) for i in range(10)]
    e = _env(env)
    bases = []
    tmp = str(e.get("TMPDIR") or "").strip()
    if tmp:
        bases.append(tmp)
    if "/tmp" not in bases:
        bases.append("/tmp")
    out = []
    for base in bases:
        for i in range(10):
            path = posixpath.join(base, "discord-ipc-" + str(i))
            if path not in out:
                out.append(path)
    return out


# ────────────────────────────── 프로세스 감지 ──────────────────────────────
_MAC_PROCESS_NAMES = {
    "leagueclient.exe": "LeagueClient",
    "leagueclientux.exe": "LeagueClientUx",
    "riotclientservices.exe": "RiotClientServices",
    "squad_analyzer.exe": "squad_analyzer",
}


def _mac_process_name(exe_name):
    n = str(exe_name or "").strip()
    low = n.lower()
    if low in _MAC_PROCESS_NAMES:
        return _MAC_PROCESS_NAMES[low]
    if low.endswith(".exe"):
        n = n[:-4]
    return n


def _process_running_windows(exe_name):
    """기존 그대로 — ctypes Toolhelp 스냅샷(수 밀리초, 프로세스 생성 없음). 실패 시 None."""
    try:
        import ctypes
        from ctypes import wintypes
        k = ctypes.windll.kernel32

        class _PROCESSENTRY32W(ctypes.Structure):
            _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD),
                        ("th32ProcessID", wintypes.DWORD), ("th32DefaultHeapID", ctypes.c_void_p),
                        ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
                        ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", ctypes.c_long),
                        ("dwFlags", wintypes.DWORD), ("szExeFile", ctypes.c_wchar * 260)]
        k.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
        k.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
        k.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_PROCESSENTRY32W)]
        k.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_PROCESSENTRY32W)]
        k.CloseHandle.argtypes = [wintypes.HANDLE]
        snap = k.CreateToolhelp32Snapshot(0x00000002, 0)
        if not snap or int(snap) == -1:
            return None
        try:
            ent = _PROCESSENTRY32W()
            ent.dwSize = ctypes.sizeof(ent)
            target = str(exe_name or "").lower()
            ok = k.Process32FirstW(snap, ctypes.byref(ent))
            while ok:
                if str(ent.szExeFile or "").lower() == target:
                    return True
                ok = k.Process32NextW(snap, ctypes.byref(ent))
            return False
        finally:
            try:
                k.CloseHandle(snap)
            except Exception:
                pass
    except Exception:
        return None


def process_running(exe_name, platform=None, runner=None):
    """그 프로세스가 돌고 있나. True/False/None(확인 불가).
    Windows: 기존 Toolhelp 그대로. macOS: `pgrep -x`(LeagueClient.exe → LeagueClient)."""
    p = _norm_platform(platform)
    if p == "win32":
        return _process_running_windows(exe_name)
    if p == "darwin":
        name = _mac_process_name(exe_name)
        if not name:
            return None
        run = runner or subprocess.run
        try:
            cp = run(["/usr/bin/pgrep", "-x", name], stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, timeout=3)
            rc = getattr(cp, "returncode", None)
            if rc == 0:
                return True
            if rc == 1:
                return False
            return None
        except Exception:
            return None
    return None


# ────────────────────────────── 단일 인스턴스(macOS) ──────────────────────────────
# Windows 는 squad_analyzer.py 의 기존 Mutex/Event 경로를 그대로 쓴다.
_SI = {"fd": None, "sock": None, "show": None, "dir": None, "thread": None, "sock_path": None}


def _instance_sock_path(lock_dir):
    p = posixpath.join(str(lock_dir), "instance.sock")
    if len(p.encode("utf-8")) > 100:     # macOS AF_UNIX 경로 104바이트 제한
        uid = os.getuid() if hasattr(os, "getuid") else 0
        p = posixpath.join(tempfile.gettempdir(), "squad_analyzer_%s.sock" % uid)
    return p


def _notify_existing_instance(sock_path, timeout=1.5):
    try:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.settimeout(timeout)
        s.connect(sock_path)
        s.sendall(b"show\n")
        try:
            s.recv(16)
        except Exception:
            pass
        try:
            s.close()
        except Exception:
            pass
        return True
    except Exception:
        return False


def _start_show_listener(sock_path, event):
    try:
        if os.path.exists(sock_path):
            try:
                os.unlink(sock_path)
            except Exception:
                pass
        srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        srv.bind(sock_path)
        try:
            os.chmod(sock_path, 0o600)
        except Exception:
            pass
        srv.listen(4)
        srv.settimeout(0.5)
    except Exception:
        return None
    _SI["sock"] = srv
    _SI["sock_path"] = sock_path

    def _loop():
        while _SI.get("sock") is srv:
            try:
                conn, _ = srv.accept()
            except socket.timeout:
                continue
            except Exception:
                break
            try:
                data = conn.recv(64)
                if b"show" in (data or b""):
                    event.set()
                try:
                    conn.sendall(b"ok\n")
                except Exception:
                    pass
            except Exception:
                pass
            finally:
                try:
                    conn.close()
                except Exception:
                    pass

    t = threading.Thread(target=_loop, name="si-show-listener", daemon=True)
    t.start()
    _SI["thread"] = t
    return srv


def single_instance_acquire(lock_dir=None, stealth=False, exit_fn=None, platform=None):
    """macOS 단일 인스턴스 잠금(fcntl.flock + AF_UNIX 소켓).
    이번 프로세스가 이어서 켜져야 하면 True. 이미 떠 있으면 기존 인스턴스에 '창 띄워'를 보내고
    (exit_fn 이 없으면 os._exit(0) 로 끝낸다) False. Windows 는 기존 경로가 담당하므로 True."""
    p = _norm_platform(platform)
    if p == "win32":
        return True
    try:
        import fcntl
    except Exception:
        return True
    d = str(lock_dir or app_support_dir())
    try:
        os.makedirs(d, exist_ok=True)
    except Exception:
        pass
    lock_path = posixpath.join(d, "instance.lock")
    try:
        fd = os.open(lock_path, os.O_RDWR | os.O_CREAT, 0o644)
    except Exception:
        return True
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except Exception:
        try:
            os.close(fd)
        except Exception:
            pass
        if not stealth:
            _notify_existing_instance(_instance_sock_path(d))
        if exit_fn is not None:
            try:
                exit_fn(0)
            except Exception:
                pass
        else:
            os._exit(0)
        return False
    _SI["fd"] = fd
    _SI["dir"] = d
    _SI["show"] = threading.Event()
    _start_show_listener(_instance_sock_path(d), _SI["show"])
    return True


def take_show_request():
    """'창 띄워' 신호가 왔으면 True(한 번 소비하면 꺼진다)."""
    ev = _SI.get("show")
    if ev is None:
        return False
    if ev.is_set():
        ev.clear()
        return True
    return False


def release_single_instance():
    """잠금·소켓 정리(시험·종료용). 운영 코드에서는 프로세스가 끝나면 OS 가 함께 푼다."""
    srv, _SI["sock"] = _SI.get("sock"), None
    if srv is not None:
        try:
            srv.close()
        except Exception:
            pass
    sp = _SI.get("sock_path")
    if sp:
        try:
            os.unlink(sp)
        except Exception:
            pass
    fd, _SI["fd"] = _SI.get("fd"), None
    if fd is not None:
        try:
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_UN)
        except Exception:
            pass
        try:
            os.close(fd)
        except Exception:
            pass
    _SI["show"] = None
    _SI["dir"] = None
    _SI["sock_path"] = None
    _SI["thread"] = None


# ────────────────────────────── 오디오 · 클립보드 · 열기 ──────────────────────────────
HAS_AUDIO = IS_WIN or (IS_MAC and os.path.exists("/usr/bin/afplay"))


def _play_audio_windows(path, pct, winmm=None):
    """기존 MCI 재생 그대로 — `_brief_mci_play` 본문을 옮겨 적었다."""
    try:
        import ctypes
        if winmm is None:
            winmm = ctypes.windll.winmm
        winmm.mciSendStringW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_void_p]
        winmm.mciSendStringW.restype = ctypes.c_uint
        alias = "pc%d_%d" % (os.getpid() % 10000, int(time.time() * 1000) % 100000)

        def cmd(text):
            return winmm.mciSendStringW(text, None, 0, None)

        err = cmd('open "%s" type mpegvideo alias %s' % (path, alias))
        if err:
            err = cmd('open "%s" alias %s' % (path, alias))
        if err:
            return False
        try:
            if int(pct) < 100:
                cmd("setaudio %s volume to %d" % (alias, int(pct) * 10))
            cmd("play %s wait" % alias)
        finally:
            cmd("close %s" % alias)
        return True
    except Exception:
        return False


def _play_audio_mac(path, gain, stop_event=None, run=None, popen=None):
    """macOS `afplay -v <gain> <path>` — 끝날 때까지 기다린 뒤 rc==0 이면 True."""
    cmd = ["/usr/bin/afplay", "-v", "%.2f" % gain, path]
    try:
        if stop_event is not None:
            po = (popen or subprocess.Popen)(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            deadline = time.time() + 120.0
            while True:
                rc = po.poll()
                if rc is not None:
                    return rc == 0
                if stop_event.is_set() or time.time() > deadline:
                    try:
                        po.terminate()
                    except Exception:
                        pass
                    try:
                        po.wait(timeout=2)
                    except Exception:
                        pass
                    return False
                time.sleep(0.1)
        cp = (run or subprocess.run)(cmd, timeout=120, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return getattr(cp, "returncode", None) == 0
    except Exception:
        return False


def play_audio_wait(path, volume=1.0, stop_event=None, platform=None, winmm=None, run=None, popen=None):
    """mp3 를 끝까지 재생하고 기다린다. volume 은 0.0~1.0 배율(0 이면 재생한 셈 True).
    Windows: 기존 winmm MCI 그대로. macOS: `afplay -v`. 그 밖의 OS: False."""
    p = _norm_platform(platform)
    try:
        vol = max(0.0, min(1.0, float(volume)))
    except Exception:
        vol = 1.0
    pct = int(round(vol * 100.0))
    if pct <= 0:
        return True
    try:
        path = os.fspath(path)
    except Exception:
        path = str(path)
    if p == "win32":
        return _play_audio_windows(path, pct, winmm=winmm)
    if p == "darwin":
        return _play_audio_mac(path, vol, stop_event=stop_event, run=run, popen=popen)
    return False


def clipboard_copy(text, platform=None, run=None, popen=None):
    """텍스트를 클립보드로. Windows: clip.exe(기존 그대로). macOS: pbcopy."""
    p = _norm_platform(platform)
    data = "" if text is None else str(text)
    if p == "win32":
        try:
            po = (popen or subprocess.Popen)(["clip"], stdin=subprocess.PIPE, shell=False,
                                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            po.communicate(data.encode("utf-16-le", "ignore"))
            return po.returncode == 0
        except Exception:
            return False
    if p == "darwin":
        try:
            cp = (run or subprocess.run)(["/usr/bin/pbcopy"], input=data.encode("utf-8"), timeout=5)
            return getattr(cp, "returncode", None) == 0
        except Exception:
            return False
    return False


def open_path(path, platform=None, popen=None, startfile=None):
    """파일·폴더를 기본 앱으로 연다. Windows: os.startfile 그대로. macOS: `open`."""
    p = _norm_platform(platform)
    if p == "win32":
        try:
            fn = startfile or getattr(os, "startfile", None)
            if fn is None:
                return False
            fn(path)
            return True
        except Exception:
            return False
    if p == "darwin":
        try:
            (popen or subprocess.Popen)(["/usr/bin/open", str(path)])
            return True
        except Exception:
            return False
    try:
        (popen or subprocess.Popen)(["xdg-open", str(path)])
        return True
    except Exception:
        return False


# ────────────────────────────── 화면 · 폰트 ──────────────────────────────
def screen_size(platform=None, appkit=None):
    """창 크기 계산용 주 모니터 논리 크기(pt). Windows: GetSystemMetrics. macOS: NSScreen."""
    p = _norm_platform(platform)
    if p == "win32":
        try:
            import ctypes
            u = ctypes.windll.user32
            return int(u.GetSystemMetrics(0) or 0) or 1920, int(u.GetSystemMetrics(1) or 0) or 1080
        except Exception:
            return 1920, 1080
    if p == "darwin":
        try:
            ak = appkit
            if ak is None:
                import AppKit as ak
            scr = ak.NSScreen.mainScreen()
            if scr is not None:
                f = scr.frame()
                w, h = int(float(f.size.width)), int(float(f.size.height))
                if w > 0 and h > 0:
                    return w, h
        except Exception:
            pass
        return 1440, 900
    return 1920, 1080


def virtual_screen_rect(w=None, platform=None, appkit=None):
    """모든 모니터를 합친 가상 데스크톱 (x, y, 폭, 높이) — 보조 모니터의 음수 좌표 포함.
    Windows: GetSystemMetrics(76..79). macOS: NSScreen.screens() 합집합(위→아래 좌표로 변환)."""
    p = _norm_platform(platform)
    if p == "win32":
        try:
            import ctypes
            g = ctypes.windll.user32.GetSystemMetrics
            vx, vy, vw, vh = g(76), g(77), g(78), g(79)
            if vw > 0 and vh > 0:
                return int(vx), int(vy), int(vw), int(vh)
        except Exception:
            pass
    elif p == "darwin":
        try:
            ak = appkit
            if ak is None:
                import AppKit as ak
            screens = list(ak.NSScreen.screens() or [])
            rects = []
            main_h = 0.0
            if screens:
                mf = screens[0].frame()
                main_h = float(mf.size.height)
            for s in screens:
                f = s.frame()
                x, y = float(f.origin.x), float(f.origin.y)
                ww, hh = float(f.size.width), float(f.size.height)
                if ww <= 0 or hh <= 0:
                    continue
                rects.append((x, main_h - (y + hh), ww, hh))
            if rects:
                x0 = min(r[0] for r in rects)
                y0 = min(r[1] for r in rects)
                x1 = max(r[0] + r[2] for r in rects)
                y1 = max(r[1] + r[3] for r in rects)
                if x1 > x0 and y1 > y0:
                    return int(x0), int(y0), int(x1 - x0), int(y1 - y0)
        except Exception:
            pass
    try:
        if w is not None:
            return 0, 0, int(w.winfo_screenwidth()), int(w.winfo_screenheight())
    except Exception:
        pass
    return (0, 0, 1440, 900) if p == "darwin" else (0, 0, 1920, 1080)


_FONT_MAP_MAC = {
    "Malgun Gothic": "Apple SD Gothic Neo",
    "맑은 고딕": "Apple SD Gothic Neo",
    "Consolas": "Menlo",
}


def resolve_font_family(family, platform=None):
    """macOS 에 없는 Windows 글꼴을 맥 기본 글꼴로 바꾼다. Windows 는 그대로."""
    if _norm_platform(platform) != "darwin":
        return family
    if not family:
        return "Apple SD Gothic Neo"
    return _FONT_MAP_MAC.get(str(family), family)


# ────────────────────────────── --self-check ──────────────────────────────
_NOT_FLAG = object()


def _read_version():
    here = os.path.dirname(os.path.abspath(__file__))
    cands = [
        os.path.join(here, "version.txt"),
        os.path.join(here, "..", "version.txt"),
        os.path.join(os.path.dirname(os.path.abspath(sys.executable or "")), "version.txt"),
        os.path.join(os.path.dirname(os.path.abspath(sys.executable or "")), "..", "Resources", "version.txt"),
    ]
    mei = getattr(sys, "_MEIPASS", "")
    if mei:
        cands.insert(0, os.path.join(mei, "version.txt"))
    for p in cands:
        try:
            with open(p, "r", encoding="utf-8") as f:
                v = f.read().strip()
            if v:
                return v
        except Exception:
            continue
    return "-"


def parse_self_check_argv(argv):
    """`--self-check [OUT]` / `--self-check=OUT` → OUT 경로 또는 None. 플래그가 없으면 _NOT_FLAG."""
    args = list(argv or [])
    for i, a in enumerate(args):
        s = str(a)
        if s == "--self-check":
            out = None
            if i + 1 < len(args) and not str(args[i + 1]).startswith("-"):
                out = str(args[i + 1])
            return out
        if s.startswith("--self-check="):
            return s.split("=", 1)[1] or None
    return _NOT_FLAG


def _module_status(name, try_import=False):
    try:
        import importlib.util
        spec = importlib.util.find_spec(name)
    except Exception as e:
        return "err:" + type(e).__name__
    if spec is None:
        return "missing"
    if try_import:
        try:
            __import__(name)
            return "ok"
        except Exception as e:
            return "err:%s:%s" % (type(e).__name__, str(e)[:100].replace("\n", " "))
    return "ok"


def self_check(version=None, out_path=None, platform=None, env=None, home=None):
    """GUI 없이 번들·경로·런타임 진단을 key=value 줄로 만들고 out_path 에 쓴다."""
    p = _norm_platform(platform)
    status = {}
    lines = []

    def add(k, v):
        status[k] = v
        lines.append((k, str(v)))

    add("self_check", "1")
    add("platform", sys.platform if platform is None else str(platform))
    add("arch", os.uname().machine if hasattr(os, "uname") else "-")
    add("python", "%s.%s.%s" % sys.version_info[:3])
    add("version", version or _read_version())
    add("frozen", "1" if getattr(sys, "frozen", False) else "0")
    add("executable", sys.executable or "-")
    add("bundle", app_bundle_path(platform=platform) or "-")
    sup = app_support_dir(platform=platform, env=env, home=home)
    add("app_support_dir", sup or "-")
    add("log_path", log_file_path(platform=platform, env=env, home=home) or "-")
    add("cache_dir", cache_dir(platform=platform, env=env, home=home) or "-")
    for m in ("requests", "gspread", "oauth2client", "PIL", "webview", "objc", "Cocoa",
              "WebKit", "AppKit", "edge_tts", "pystray"):
        add("mod_" + m, _module_status(m))
    add("mod_tkinter", _module_status("tkinter", try_import=True))
    afplay = os.path.exists("/usr/bin/afplay")
    if p == "win32":
        add("audio", "winmm:1")
    elif p == "darwin":
        add("audio", "afplay:%d" % (1 if afplay else 0))
    else:
        add("audio", "none")
    add("lockfile", find_lol_lockfile(platform=platform, env=env, home=home) or "-")
    add("lockfile_candidates", len(lol_lockfile_candidates(platform=platform, env=env, home=home)))
    add("discord_ipc_count", len(discord_ipc_paths(platform=platform, env=env)))

    reasons = []
    if not sup:
        reasons.append("no-config-dir")
    if status.get("mod_tkinter") != "ok":
        reasons.append("tkinter")
    if p == "darwin":
        for key, label in (("mod_webview", "pywebview"), ("mod_objc", "pyobjc"),
                           ("mod_Cocoa", "Cocoa"), ("mod_WebKit", "WebKit")):
            if status.get(key) != "ok":
                reasons.append(label)
        if not afplay:
            reasons.append("afplay")
    ok = not reasons
    add("ok", "1" if ok else "0")
    if reasons:
        add("reason", ",".join(reasons))

    text = "\n".join("%s=%s" % (k, v) for k, v in lines) + "\n"
    if out_path:
        try:
            d = os.path.dirname(os.path.abspath(out_path))
            if d:
                os.makedirs(d, exist_ok=True)
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(text)
        except Exception as e:
            text += "write_error=%s: %s\n" % (type(e).__name__, e)
    return {"lines": lines, "text": text, "ok": ok, "reasons": reasons, "out_path": out_path}


def run_self_check_from_argv(argv, version=None, platform=None, env=None, home=None, exit_fn=None):
    """`--self-check` 플래그가 있으면 진단 후 종료(기본 SystemExit). 플래그가 없으면 None."""
    out = parse_self_check_argv(argv)
    if out is _NOT_FLAG:
        return None
    res = self_check(version=version, out_path=out, platform=platform, env=env, home=home)
    try:
        if sys.stdout is not None:
            sys.stdout.write(res["text"])
            sys.stdout.flush()
    except Exception:
        pass
    code = 0 if res["ok"] else 1
    if exit_fn is not None:
        exit_fn(code)
        return code
    raise SystemExit(code)

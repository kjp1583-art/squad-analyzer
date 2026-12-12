# -*- coding: utf-8 -*-
"""윈도 CI 전용: Shift+숫자패드 훅이 실제로 깔리고 숫자패드/방향키를 가르는지 확인.
   SendInput 으로 '숫자패드 1 이 End 로 바뀐 것'(확장키 아님)과 '방향키 블록 End'(확장키)를 하나씩 넣는다.
   실행: python spellcheck_hook_check.py  (윈도에서만)"""
import ctypes, sys, threading, time
from ctypes import wintypes
import spellcheck as sc

u = ctypes.windll.user32
KEYEVENTF_EXTENDEDKEY, KEYEVENTF_KEYUP = 0x1, 0x2


class KI(ctypes.Structure):
    _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]


class MI(ctypes.Structure):
    _fields_ = [("dx", ctypes.c_long), ("dy", ctypes.c_long), ("mouseData", wintypes.DWORD),
                ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]


class INP(ctypes.Structure):
    class _U(ctypes.Union):
        _fields_ = [("ki", KI), ("mi", MI)]
    _anonymous_ = ("u",)
    _fields_ = [("type", wintypes.DWORD), ("u", _U)]


def tap(vk, scan, ext):
    for up in (0, KEYEVENTF_KEYUP):
        i = INP(type=1); i.ki = KI(vk, scan, (KEYEVENTF_EXTENDEDKEY if ext else 0) | up, 0, 0)
        u.SendInput(1, ctypes.byref(i), ctypes.sizeof(INP))
        time.sleep(0.05)


events, stop = [], threading.Event()
threading.Thread(target=sc.numpad_hook_loop, args=(events, stop), daemon=True).start()
time.sleep(1.0)
tap(0x23, 0x4F, False)     # 숫자패드 1 자리의 End
tap(0x23, 0x4F, True)      # 방향키 블록 End → 무시돼야 함
tap(0x2D, 0x52, False)     # 숫자패드 0 자리의 Insert → 다시 복사
time.sleep(0.5)
print("events:", events)
ok = len(events) == 2 and events[0][0] == "TOP" and events[1] == (None, False, True)
print("OK" if ok else "FAIL")
sys.exit(0 if ok else 1)

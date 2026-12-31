# -*- coding: utf-8 -*-
"""서브페이지 카피 스캔 시험 — 영문 kicker·감성 문구 재발 방지.

  python3 tests/copy_scan_test.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tooling"))
from copy_scan import scan

hits = scan()
for h in hits:
    print("  FAIL", h)
print("ALL PASS" if not hits else f"{len(hits)} FAIL")
sys.exit(1 if hits else 0)

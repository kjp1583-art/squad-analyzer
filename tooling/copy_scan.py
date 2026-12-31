#!/usr/bin/env python3
"""카피 스캔: 서브페이지 AI식 문구 재발 방지.

기준(2026-12-31 회의): 제목이 이미 말하면 부제·설명문 삭제.
남기는 것은 동작 방법·데이터 기준·빈 상태 안내 한 줄뿐.
영문 kicker와 감성 문장은 금지. 허용 목록에 있는 줄은 통과.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = ["coach.html", "analyzer.html", "auction-stats.html", "tier_note.html", "devnotes.html"]

# 금지 패턴: (이름, 정규식)
FORBIDDEN = [
    ("영문 kicker", r'class="(?:sec-kicker|kick|eyebrow)"[^>]*>\s*[A-Z][A-Z0-9 /-]*\s*<'),
    ("감성 문구", r"켜 두기만 하면|그게 전부예요|다 들어 있어요|함께해요|끝나요"),
    ("스크롤 유도", r'class="scroll-cue"'),
]
# 허용: 데이터 기준·동작 안내라 남기는 줄 (부분 문자열)
ALLOW = ["데모 데이터를 넣은", "입금 → 승인 → 토큰 등록", "arm64", "데이터 기준"]


def scan(root=ROOT):
    hits = []
    for name in PAGES:
        text = (root / name).read_text(encoding="utf-8")
        for label, pat in FORBIDDEN:
            for m in re.finditer(pat, text):
                line = text[: m.start()].count("\n") + 1
                snippet = text.splitlines()[line - 1].strip()
                if any(a in snippet for a in ALLOW):
                    continue
                hits.append(f"{name}:{line} [{label}] {snippet[:100]}")
    return hits


if __name__ == "__main__":
    found = scan()
    if found:
        print("\n".join(found))
        sys.exit(1)
    print("copy scan OK:", ", ".join(PAGES))

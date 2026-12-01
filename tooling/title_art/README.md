# 칭호 명판 그림 (assets/titles)

개인전적 머리 카드의 칭호 칩을 **던전앤파이터풍 금장 명판 PNG** 로 그리는 도구·원본.

## 구조
- `base_*.png` — AI 로 만든 금장 배너 원본(마젠타 배경 → 투명 처리, 60% 축소). 5종:
  `classic`(금장 기본) · `medal`(은빛 메달) · `mythic`(보랏빛 신화) · `dragon`(황금 용) · `flame`(불꽃)
- `slicer.py` — 원본을 9-slice 로 늘리고(가운데 문장은 고정), 테마 색으로 염색한 뒤 Black Han Sans 로 칭호 이름을 금속 글자로 얹는다.
- `render.py` — 테마(금·은·청동·보라·파랑·초록·붉은·불꽃) 정의와 그라데이션 유틸.
- `BlackHanSans-subset.ttf` — 글꼴(SIL OFL 1.1, `OFL.txt`). 글자는 그림에 구워 넣으므로 웹에서는 이 파일을 쓰지 않는다.
- `../gen_title_art.py` — 칭호 목록(상점 10·뽑기 8·유니크 12·시즌 27 = 57장)을 읽어 `assets/titles/{키}.png` 를 만든다.

## 다시 만들기
    python3 tooling/gen_title_art.py                 # 전부
    python3 tooling/gen_title_art.py --only coin7    # 하나만

칭호 이름 → 파일 키 표는 `index.html` 의 `TITLE_ART` 에 있다. **새 칭호를 추가하면**
`gen_title_art.py` 의 목록에 넣고 그림을 만든 뒤 `TITLE_ART` 에 한 줄 추가하면 된다
(그림이 없으면 웹은 예전 뱃지로 그린다).

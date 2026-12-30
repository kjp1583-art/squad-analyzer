# -*- coding: utf-8 -*-
"""경매 분석(auction-stats.html · data/auctions.json) 시험 — 외부 라이브러리 없이 도는 정적 검사.

  python3 tests/web_auction_stats_test.py

  · data/auctions.json 구조·회차 수·선수 수·낙찰가 합계
  · 이모지 0건 (화면 HTML · 데이터 JSON)
  · 외부 API 의존 0 (auc-gg.up.railway.app 문자열 없음) · data/auctions.json 만 fetch
  · 필수 섹션·복귀 링크(홈 · 멸망전 #myeol) 존재
  · index.html 에 #myeol 딥링크 배선이 있는지
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
HTML = os.path.join(ROOT, 'auction-stats.html')
DATA = os.path.join(ROOT, 'data', 'auctions.json')
INDEX = os.path.join(ROOT, 'index.html')

fails = 0


def ok(name, cond):
    global fails
    print(('  ok   ' if cond else '  FAIL ') + name)
    if not cond:
        fails += 1


EMOJI_RE = re.compile(
    '['
    '\U0001F000-\U0001FAFF'
    '\u2600-\u27BF'
    '\uFE0F\u200D'
    ']'
)


def has_emoji(s):
    return bool(EMOJI_RE.search(s))


def main():
    html = open(HTML, encoding='utf-8').read()
    raw = open(DATA, encoding='utf-8').read()
    data = json.loads(raw)

    # ── 데이터 구조 ─────────────────────────────────────────
    ok('data/auctions.json schemaVersion 1 · auctions 배열', data.get('schemaVersion') == 1 and isinstance(data.get('auctions'), list))
    ok('schema 문서 필드 있음', isinstance(data.get('schema'), dict) and 'auction' in data['schema'])
    ok('sources·budgetBasis 있음', 'sources' in data and bool(data.get('budgetBasis')))
    auctions = data['auctions']
    ok('회차 8개 스냅샷', len(auctions) == 8)
    ids = [str(a.get('id')) for a in auctions]
    ok('AUC.GG 경매 4회차(28·22·21·15) 포함', all(i in ids for i in ('28', '22', '21', '15')))
    ok('드래프트 3회차(23·17·13) 포함', all(i in ids for i in ('23', '17', '13')))
    ok('내장 분포 myeol-6-8 포함 · prices 148건', 'myeol-6-8' in ids and len(next(a for a in auctions if a['id'] == 'myeol-6-8').get('prices', [])) == 148)

    required_a = {'id', 'name', 'mode', 'finishedAt', 'budget', 'teams'}
    bad_a = [a.get('id') for a in auctions if not required_a.issubset(a.keys())]
    ok('모든 회차에 필수 필드', not bad_a)

    total_players = 0
    priced = 0
    total_spent = 0
    for a in auctions:
        for t in a.get('teams', []):
            if not isinstance(t.get('players'), list):
                ok('팀 players 배열 (%s)' % a['id'], False)
            for p in t.get('players', []):
                total_players += 1
                for k in ('name', 'pos', 'tier', 'price', 'pick'):
                    if k not in p:
                        ok('선수 필드 %s 누락 (%s %s)' % (k, a['id'], p.get('name')), False)
                if p.get('price') is not None:
                    priced += 1
                    total_spent += p['price']
                    if not isinstance(p['price'], int):
                        ok('price 는 정수 (%s %s)' % (a['id'], p.get('name')), False)
                if p.get('pos') not in ('탑', '정글', '미드', '원딜', '서폿', ''):
                    ok('pos 한글 5포지션 (%s %s)' % (a['id'], p.get('pos')), False)

    ok('선수 260명(경매 164 + 드래프트 96)', total_players == 260)
    ok('낙찰가 있는 선수 164명 · 총 42,960P', priced == 164 and total_spent == 42960)
    ok('제10회 48명 · 제9회 48명', sum(len(t['players']) for t in next(a for a in auctions if a['id'] == '28')['teams']) == 48
       and sum(len(t['players']) for t in next(a for a in auctions if a['id'] == '22')['teams']) == 48)
    ok('제9회는 내장 MYEOL_TEAMS9 낙찰가 합 12,690P', sum(p['price'] for t in next(a for a in auctions if a['id'] == '22')['teams'] for p in t['players']) == 12690)
    ok('경매 4회차 budget 모두 있음', all(a.get('budget') for a in auctions if a['id'] in ('28', '22', '21', '15')))
    ok('드래프트는 price null · pick 있음', all(p['price'] is None and p['pick'] is not None for a in auctions if a['mode'] == 'DRAFT' for t in a['teams'] for p in t['players']))

    # ── 이모지 0 · 외부 API 0 ────────────────────────────────
    ok('auction-stats.html 이모지 0건', not has_emoji(html))
    ok('data/auctions.json 이모지 0건', not has_emoji(raw))
    ok('외부 API 주소 없음 (auc-gg.up.railway.app)', 'auc-gg.up.railway.app' not in html and 'AUCGG_BASE' not in html)
    ok('외부 스크립트·CDN 없음', '<script src=' not in html and '<link rel="stylesheet"' not in html)
    ok('자체 JSON 만 fetch', 'fetch("data/auctions.json"' in html and html.count('fetch(') == 1)

    # ── 필수 기능 섹션 ──────────────────────────────────────
    for label in ('전체 합산', '팀별 예산 대비 지출', '포지션별 낙찰가', '꿀매물 TOP 5', '흑우 TOP 5',
                  '팀장별 입찰 성향', '픽 순위별 평균 낙찰가', 'JSON 내보내기', '인플레이션', '잔여', '적정가'):
        ok('화면 문구: ' + label, label in html)
    ok('회차 드롭다운 select#scopeSel', 'id="scopeSel"' in html and '<select' in html)
    ok('홈 링크 · 멸망전 링크(index.html#myeol)', 'href="index.html"' in html and 'href="index.html#myeol"' in html)
    ok('JSON 내보내기 버튼 2곳 · download', html.count('JSON 내보내기') >= 2 and 'a.download' in html and 'Blob(' in html)
    ok('aucVerdict 경계와 같은 판정 함수', "r <= 0.6" in html and 'r < 0.85' in html and 'r <= 1.7' in html)
    ok('XSS: 데이터 문자열 esc() 로 출력', 'function esc(' in html and 'esc(p.name)' in html)

    # ── index.html #myeol 딥링크 ─────────────────────────────
    idx = open(INDEX, encoding='utf-8').read()
    ok('index.html: MYEOL_BOOT_HASH 있음', 'MYEOL_BOOT_HASH=(location.hash==="#myeol")' in idx)
    ok('index.html: 부팅 랜딩·해시체인지 배선', 'if(MYEOL_BOOT_HASH){ go(\'myeol\'); return true; }' in idx
       and 'history.state.route===\'myeol\'' in idx and 'pair|myeol)' in idx)

    print('ALL PASS' if fails == 0 else 'FAILED (%d)' % fails)
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""🪪 공용 신원표(people.json) 생성기 — "이 이름은 누구고, 지금 이름은 무엇인가"의 단일 출처 (2026-12-10 사장님 결정 A안)

    "모든 시스템 전반에 닉네임 변경한 유저가 닉네임변경 전 닉네임으로 표기되는 문제가 계속 반복"

같은 일을 웹(buildIdentity·resolveAlt·linkComponents)·봇(미토·레이드·새내기·주간스쿼드 …)·분석기·툴링이 각자
다시 구현해 왔고, 새 화면이 그중 하나를 빠뜨릴 때마다 옛 닉이 다시 보였다. 이 파일이 그 계산을 **한 번** 하고
결과를 people.json 으로 낸다. 소비처는 이 파일만 읽고 이름을 찍을 때 `현재 닉(아무 이름)` 한 함수만 쓴다.

사람을 정하는 규칙 (웹 규칙을 그대로 옮기고, 웹에 있던 구멍 두 개를 막았다)
    ① 같은 PUUID = 같은 계정. 계정의 지금 이름 = 가장 최근에 관측된 이름(날짜 → 같은 날이면 나중 행).
       관측 = 전적 탭(CLASSIC_NORMAL·KIWI_KIWI·LOL_CLASSIC·SCRIM_EXT)의 판 + 분석기 실행 기록(ONLINE_USERS·ACCOUNT_LINKS).
       분석기 실행 기록 덕에 '닉변 후 아직 판을 안 뛴 사람'도 분석기를 한 번 켜면 새 닉이 잡힌다.
       Riot API(riot_refresh)가 알려 준 지금 이름도 '조회한 시각의 관측'으로 더한다 — 판도 분석기도 없이 새 닉이 잡힌다.
       증거로 안 쓰는 행: 태그(#) 없는 이름 · 소환사명 칸에 챔피언이 들어간 버그 행 ·
       UUID 꼴이 아닌 PUUID(BOT_FALLBACK_아트록스 처럼 남남이 공유하는 자리표시자 — 웹은 이걸 걸러내지 않았다).
    ② LINK_ACCOUNT(본계 ← 부계) 는 계정끼리 잇는 선. 연결 요소 전체(사슬 포함)가 한 사람이다.
       표시 이름은 '본계 쪽 끝'(부계로 한 번도 안 적힌 계정) 의 지금 이름. 끝이 여럿이면 가장 최근에 뛴 계정.
    ③ 이름 → 계정 찾기: 태그까지 같으면 그 계정. 태그 없이 적힌 이름(CLAN_TIERS 등 사람이 쓴 표)은
       그 베이스닉을 쓴 사람이 한 명일 때만. 둘 이상이면(동명이인) **지금 이름의 베이스가 그것인 사람 한 명**에게만
       준다(웹 AMBIG_OWNER 규칙). 그래도 애매하면 아무에게도 안 준다 — 남의 기록을 가져가는 것보다 낫다.
    ④ 웹은 탭(협곡/칼바람)마다 따로 계산해서 같은 사람의 대표닉이 탭마다 달랐다 — 여기선 모든 탭을 한 번에 본다.

출력 (people.json · v1)
    {"v":1, "built":"…Z", "stats":{…},
     "people":[{"name":"지금닉#태그", "names":["지금닉#태그","옛닉#태그",…], "pu":["puuid",…], "last":"YYYY-MM-DD HH:MM"}],
     "full":{norm(닉#태그): 사람 번호}, "base":{tnorm(닉): 사람 번호}}
    norm = 소문자·공백 제거 / tnorm = norm(# 앞). 웹 norm·tnorm, 봇 _nk 와 같은 키.

쓰는 법
    python3 tooling/people_build.py --xlsx sheet.xlsx --out people.json     # 시트 스냅샷으로
    python3 tooling/people_build.py --gviz --out people.json                # 공개 gviz CSV 로(Actions)
"""
import argparse, csv, datetime as dt, io, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from collections import defaultdict

SHEET_ID = "10j2QBdXiyL0_UGKLMDcndieXD7jeMGxVHqH3nj6gJnU"
GAME_TABS = ("CLASSIC_NORMAL", "KIWI_KIWI", "LOL_CLASSIC", "SCRIM_EXT")
SEEN_TABS = {"ONLINE_USERS": ("닉네임", "PUUID", "마지막접속시간"), "ACCOUNT_LINKS": ("닉네임", "PUUID", "마지막확인")}
LINK_TAB = "LINK_ACCOUNT"
PUUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I)


def norm(s): return re.sub(r"\s+", "", str(s or "").lower())
def tnorm(s): return norm(str(s or "").split("#")[0])


def _when(v):
    """날짜 칸 → 'YYYY-MM-DD HH:MM[:SS]' 문자열(문자열 비교로 순서가 맞게). 유닉스 초(ONLINE_USERS 옛 행)도 받는다."""
    if v is None or v == "": return ""
    if isinstance(v, (int, float)) or re.fullmatch(r"\d{9,11}(\.\d+)?", str(v).strip()):
        try: return (dt.datetime.fromtimestamp(float(v), dt.timezone.utc).replace(tzinfo=None) + dt.timedelta(hours=9)).strftime("%Y-%m-%d %H:%M:%S")
        except Exception: return ""
    if isinstance(v, dt.datetime): return v.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(v, dt.date): return v.strftime("%Y-%m-%d")
    return str(v).strip()


# ───────────────────────── 입력 ─────────────────────────
def _cell(v):
    """xlsx 칸 → gviz CSV 와 같은 글자. 숫자만으로 된 닉('1562')이 1562.0 으로 읽혀 LINK 짝을 못 찾던 것을 막는다."""
    if isinstance(v, float) and v == int(v) and abs(v) < 1e9: return str(int(v))
    return v


def load_xlsx(path):
    import openpyxl
    wb = openpyxl.load_workbook(path, read_only=True)
    out = {}
    for t in GAME_TABS + tuple(SEEN_TABS) + (LINK_TAB,):
        if t not in wb.sheetnames: continue
        it = wb[t].iter_rows(values_only=True)
        h = next(it, None)
        if not h: continue
        out[t] = ([str(c or "").strip() for c in h], [[_cell(c) for c in r] for r in it])
    return out


def _gviz_csv(tab, tries=4):
    url = (f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/gviz/tq?tqx=out:csv&headers=1&sheet="
           + urllib.parse.quote(tab))
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read().decode("utf-8")
        except Exception as e:
            if i == tries - 1: raise
            print(f"  ! {tab} 읽기 실패({type(e).__name__}) — {10 * 2 ** i}s 후 재시도", flush=True)
            time.sleep(10 * 2 ** i)


def load_gviz():
    out = {}
    for t in GAME_TABS + tuple(SEEN_TABS) + (LINK_TAB,):
        try:
            rows = list(csv.reader(io.StringIO(_gviz_csv(t))))
        except Exception as e:
            print(f"  ! {t}: 못 읽음({type(e).__name__}) — 건너뜀", flush=True); continue
        if rows: out[t] = ([c.strip() for c in rows[0]], rows[1:])
    return out


# ───────────────────────── 계산 ─────────────────────────
def build(tabs, now=None, riot=None):
    """tabs: {탭: (머리줄, 행들)} → people.json 사전. 순수 함수(시험은 이것만 부른다).
    riot: riot.json 사전(riot_refresh 결과) — 계정마다 Riot 이 알려 준 지금 이름을 '그 시각의 관측'으로 더한다."""
    acc = {}            # puuid -> {"names": {norm: [표시, 마지막시각, 순번, 판수]}, "last": 시각}
    seq = 0
    stats = defaultdict(int)

    def see(pu, nm, when, game):
        nonlocal seq
        seq += 1
        a = acc.setdefault(pu, {"names": {}, "last": ""})
        k = norm(nm)
        e = a["names"].get(k)
        if e is None: e = a["names"][k] = [nm, "", 0, 0]
        if (when, seq) >= (e[1], e[2]): e[0], e[1], e[2] = nm, when, seq
        if game:
            e[3] += 1
            if when > a["last"]: a["last"] = when

    for t in GAME_TABS:
        if t not in tabs: continue
        h, rows = tabs[t]
        ix = {c: i for i, c in enumerate(h)}
        if not all(c in ix for c in ("소환사명", "PUUID", "날짜")): continue
        ni, pi, di, ci = ix["소환사명"], ix["PUUID"], ix["날짜"], ix.get("챔피언", -1)
        for r in rows:
            if len(r) <= max(ni, pi, di): continue
            nm, pu = str(r[ni] or "").strip(), str(r[pi] or "").strip().lower()
            if not PUUID_RE.match(pu): stats["skip_puuid"] += 1; continue
            if "#" not in nm: stats["skip_notag"] += 1; continue
            if ci >= 0 and len(r) > ci and r[ci] and norm(nm) == norm(r[ci]): stats["skip_champ"] += 1; continue
            see(pu, nm, _when(r[di]), True); stats["rows"] += 1

    for t, (cn, cp, cw) in SEEN_TABS.items():
        if t not in tabs: continue
        h, rows = tabs[t]
        ix = {c: i for i, c in enumerate(h)}
        if not all(c in ix for c in (cn, cp, cw)): continue
        for r in rows:
            if len(r) <= max(ix[cn], ix[cp], ix[cw]): continue
            nm, pu = str(r[ix[cn]] or "").strip(), str(r[ix[cp]] or "").strip().lower()
            if PUUID_RE.match(pu) and "#" in nm:
                see(pu, nm, _when(r[ix[cw]]), False); stats["seen"] += 1

    for pu, e in ((riot or {}).get("a") or {}).items():
        if pu in acc and e.get("api") and e.get("n") and "#" in e["n"] and e.get("t"):
            see(pu, e["n"], e["t"], False); stats["riot"] += 1

    # 계정(노드) = PUUID. 각 계정의 지금 이름.
    nodes = []                      # [{"pu":…, "cur":표시, "names":[표시…], "last":…}]
    for pu, a in acc.items():
        order = sorted(a["names"].values(), key=lambda e: (e[1], e[2]))
        nodes.append({"pu": pu, "cur": order[-1][0], "names": [e[0] for e in reversed(order)],
                      "last": a["last"] or order[-1][1]})
    full_owner = defaultdict(set)   # norm(닉#태그) -> {노드}
    base_owner = defaultdict(set)   # tnorm(닉) -> {노드}
    for i, n in enumerate(nodes):
        for nm in n["names"]:
            full_owner[norm(nm)].add(i); base_owner[tnorm(nm)].add(i)
    cur_base = defaultdict(set)     # tnorm(지금 이름) -> {노드}
    for i, n in enumerate(nodes): cur_base[tnorm(n["cur"])].add(i)

    def node_of(name, make=True):
        """이름 → 계정 번호. 규칙 ③. 전적이 없는 이름(LINK 에만 있는 부계 등)은 이름만 있는 계정을 만든다."""
        k, b = norm(name), tnorm(name)
        if not b: return None
        if "#" in name and full_owner.get(k):
            s = full_owner[k]
            if len(s) == 1: return next(iter(s))
            return None                                                     # 태그까지 같은데 PUUID 가 둘(리셋 계정 등) — 모름
        s = base_owner.get(b) or set()
        if len(s) == 1: return next(iter(s))
        if len(s) > 1:
            c = cur_base.get(b) or set()
            return next(iter(c)) if len(c) == 1 else None                  # 동명이인 — 지금 이름 임자에게만
        if not make: return None
        nodes.append({"pu": "", "cur": name.strip(), "names": [name.strip()], "last": ""})
        i = len(nodes) - 1
        full_owner[k].add(i); base_owner[b].add(i); cur_base[b].add(i)
        return i

    # 규칙 ② LINK_ACCOUNT — 계정끼리 잇기
    par = {}
    def find(x):
        par.setdefault(x, x)
        while par[x] != x:
            par[x] = par.setdefault(par[x], par[x]); x = par[x]
        return x
    is_alt, link_names = set(), defaultdict(set)
    if LINK_TAB in tabs:
        for r in tabs[LINK_TAB][1]:
            if len(r) < 2: continue
            main, alt = str(r[0] or "").strip(), str(r[1] or "").strip()
            if not main or not alt: continue
            a, b = node_of(main), node_of(alt)
            if a is None or b is None: stats["link_ambiguous"] += 1; continue
            stats["links"] += 1
            link_names[a].add(main); link_names[b].add(alt)
            if a == b: continue                                             # 같은 계정의 옛 닉↔지금 닉(자동 감지 행)
            is_alt.add(b)
            ra, rb = find(a), find(b)
            if ra != rb: par[rb] = ra

    groups = defaultdict(list)
    for i in range(len(nodes)): groups[find(i)].append(i)

    people, full, base = [], {}, {}
    for members in groups.values():
        #   본계 쪽 끝 중 전적(PUUID)이 있는 계정. LINK 에만 적히고 판이 한 번도 없는 본계(예: '/*-+')는 지금 이름을 알 길이 없으니
        #   표시 이름으로 쓰지 않는다 — 실제로 뛰는 계정의 지금 이름이 맞다.
        heads = ([i for i in members if i not in is_alt and nodes[i]["pu"]]
                 or [i for i in members if nodes[i]["pu"]] or members)
        head = max(heads, key=lambda i: (nodes[i]["last"], len(nodes[i]["names"])))
        names, seen_k = [], set()
        for i in [head] + [m for m in members if m != head]:
            for nm in nodes[i]["names"] + sorted(link_names.get(i, ())):
                if norm(nm) not in seen_k: seen_k.add(norm(nm)); names.append(nm)
        people.append({"name": nodes[head]["cur"], "names": names,
                       "pu": list(dict.fromkeys(nodes[i]["pu"] for i in [head] + members if nodes[i]["pu"])),
                       "last": max(nodes[i]["last"] for i in members)})
    people.sort(key=lambda p: norm(p["name"]))

    # 색인 — 태그 포함은 주인이 하나일 때만, 베이스닉은 규칙 ③(동명이인이면 지금 이름 임자 한 명만)
    f_own, b_own, cb = defaultdict(set), defaultdict(set), defaultdict(set)
    for pi, p in enumerate(people):
        for nm in p["names"]:
            if "#" in nm: f_own[norm(nm)].add(pi)
            b_own[tnorm(nm)].add(pi)
        cb[tnorm(p["name"])].add(pi)
    for k, s in f_own.items():
        if len(s) == 1: full[k] = next(iter(s))
    for b, s in b_own.items():
        if not b: continue
        if len(s) == 1: base[b] = next(iter(s))
        else:
            c = cb.get(b) or set()
            if len(c) == 1: base[b] = next(iter(c))
            stats["ambiguous_base"] += 1
    stats["people"] = len(people)
    stats["renamed"] = sum(1 for p in people if len({tnorm(n) for n in p["names"]}) > 1)
    acct = {n["pu"]: [n["cur"], max((acc[n["pu"]]["names"][k][1] for k in acc[n["pu"]]["names"]), default="")]
            for n in nodes if n["pu"]}
    return {"_acct": acct, "v": 1, "built": (now or dt.datetime.now(dt.timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "stats": dict(stats), "people": people, "full": full, "base": base}


def current_name(doc, name):
    """아무 이름(옛 닉·부계·태그 없는 표기) → 지금 이름. 모르면 받은 그대로. 소비처 구현의 기준(웹 who()·봇 _who())."""
    if not name: return name
    i = doc["full"].get(norm(name))
    if i is None: i = doc["base"].get(tnorm(name))
    return doc["people"][i]["name"] if i is not None else name


# ───────────────────────── Riot 현재 닉 ─────────────────────────
#   시트 PUUID 는 클라이언트(LCU) 형식이라 Riot API 에 그대로 못 쓴다(분석기 fetch_solo_rank_by_riotid 주석과 같은 이유).
#   그래서 ① 이름이 아직 유효할 때 by-riot-id 로 API PUUID 를 한 번 받아 묶어 두고 ② 그 뒤로는 by-puuid 로 지금 이름을 묻는다.
#   닉을 바꾸기 '전에' 한 번 묶여 있으면, 그 뒤 판을 안 뛰고 분석기도 안 켜도 새 닉이 잡힌다.
#   키는 GitHub 시크릿 RIOT_API_KEY(원본은 호스트 PC 분석기 폴더의 riot_key.txt). 한 번에 RIOT_BUDGET 번만 부른다(개인 키 100회/2분).
RIOT_BUDGET = 90
RIOT_GAP = 1.25          # 초 — 100회/2분 아래로
BIND_FRESH_DAYS = 60     # 이 안에 관측된 이름으로만 묶는다(오래된 이름은 남이 가져갔을 수 있다)
BIND_RETRY_DAYS = 7      # 묶기 실패(404)한 계정은 이만큼 쉬었다가 다시


def _riot_http(url, key, timeout=10):
    req = urllib.request.Request(url, headers={"X-Riot-Token": key})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode("utf-8")), {}
    except urllib.error.HTTPError as e:
        return e.code, None, dict(e.headers or {})
    except Exception:
        return 0, None, {}


def riot_refresh(acct, cache, key, now, http=_riot_http, budget=RIOT_BUDGET, gap=RIOT_GAP, sleep=time.sleep):
    """acct: {LCU puuid: [시트가 아는 지금 이름, 마지막 관측 시각]} · cache: 이전 riot.json → 새 riot.json(사전).
    부르는 순서: 한 번도 안 본 계정 → 가장 오래전에 본 계정. 401/403(키 문제)이면 바로 멈추고 cache 그대로."""
    a = dict((cache or {}).get("a") or {})
    nows = now.strftime("%Y-%m-%d %H:%M:%S")
    fresh_cut = (now - dt.timedelta(days=BIND_FRESH_DAYS)).strftime("%Y-%m-%d")
    retry_cut = (now - dt.timedelta(days=BIND_RETRY_DAYS)).strftime("%Y-%m-%d %H:%M:%S")
    base = "https://asia.api.riotgames.com/riot/account/v1/accounts"
    todo = []
    for pu, (nm, last) in acct.items():
        e = a.get(pu) or {}
        if e.get("api"): todo.append((e.get("t") or "", pu))
        elif "#" in nm and last >= fresh_cut and (e.get("t") or "") < retry_cut: todo.append((e.get("t") or "", pu))
    todo.sort()
    calls, st = 0, defaultdict(int)
    for _, pu in todo:
        if calls >= budget: break
        e = dict(a.get(pu) or {})
        if e.get("api"):
            url = f"{base}/by-puuid/{urllib.parse.quote(e['api'])}"
        else:
            gn, tl = acct[pu][0].rsplit("#", 1)
            url = f"{base}/by-riot-id/{urllib.parse.quote(gn.strip())}/{urllib.parse.quote(tl.strip())}"
        if calls: sleep(gap)
        code, body, hdr = http(url, key); calls += 1
        if code == 429:
            try: ra = float(hdr.get("Retry-After", 10))
            except Exception: ra = 10
            sleep(min(max(ra, 2), 30)); st["429"] += 1; continue
        if code in (401, 403):
            st["key_error"] += 1; print(f"  ! Riot 키 거절({code}) — 이번 회차 Riot 조회를 멈춥니다", flush=True); break
        if code == 200 and body and body.get("puuid") and body.get("gameName"):
            if not e.get("api"): st["bound"] += 1
            e.update(api=body["puuid"], n=f"{body['gameName']}#{body.get('tagLine') or ''}", t=nows); st["ok"] += 1
        elif code == 404:
            if e.get("api"): e.update(api=None, n=None)      # 계정이 사라졌다 — 다음엔 이름으로 다시 묶기
            e["t"] = nows; st["404"] += 1
        else:
            st["err"] += 1; continue                          # 일시 오류 — 시각을 안 바꿔서 다음 회차에 먼저 다시
        a[pu] = e
    # 🛡 API PUUID 하나에 시트 계정 둘이 묶이면(이름을 남이 가져간 뒤 묶인 경우) 둘 다 풀어 준다
    owners = defaultdict(list)
    for pu, e in a.items():
        if e.get("api"): owners[e["api"]].append(pu)
    for api, pus in owners.items():
        if len(pus) > 1:
            for pu in pus: a[pu] = {"api": None, "n": None, "t": nows}
            st["unbound_dup"] += len(pus)
    st["calls"] = calls
    print(f"  · Riot: {dict(st)} · 묶인 계정 {sum(1 for e in a.values() if e.get('api'))}/{len(acct)}", flush=True)
    return {"v": 1, "a": a}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--xlsx"); ap.add_argument("--gviz", action="store_true"); ap.add_argument("--out", required=True)
    ap.add_argument("--riot-cache", help="이전 riot.json(읽고 같은 경로에 새로 씀). RIOT_API_KEY 가 있을 때만 조회")
    a = ap.parse_args()
    if not a.xlsx and not a.gviz: ap.error("--xlsx 또는 --gviz")
    tabs = load_xlsx(a.xlsx) if a.xlsx else load_gviz()
    if "CLASSIC_NORMAL" not in tabs or len(tabs["CLASSIC_NORMAL"][1]) < 1000:
        print("! CLASSIC_NORMAL 을 제대로 못 읽었습니다 — 이전 파일을 덮어쓰지 않고 끝냅니다", file=sys.stderr); return 1
    riot = None
    if a.riot_cache:
        try: riot = json.load(open(a.riot_cache, encoding="utf-8"))
        except Exception: riot = {"v": 1, "a": {}}
        key = os.environ.get("RIOT_API_KEY", "").strip()
        if key:
            now = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) + dt.timedelta(hours=9)   # 시트 시각은 KST
            riot = riot_refresh(build(tabs)["_acct"], riot, key, now)
            with open(a.riot_cache, "w", encoding="utf-8") as f:
                json.dump(riot, f, ensure_ascii=False, separators=(",", ":"))
        else:
            print("  · RIOT_API_KEY 없음 — 저장된 Riot 이름만 씁니다", flush=True)
    doc = build(tabs, riot=riot)
    doc.pop("_acct", None)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
    print(json.dumps(doc["stats"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())

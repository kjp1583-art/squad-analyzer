// 🔒 PUUID 분리 1단계 웹 회귀 시험 — `node tests/web_puuid_optional_test.js`
//   PUUID 열이 있을 때(기존 100% 동일)와 없을 때(크래시 없이 이름·신원표 폴백)를 둘 다 본다.
//   합성 데이터만 쓴다(외부 접속 없음).
const fs=require("fs"), path=require("path");
const SRC=fs.readFileSync(path.join(__dirname,"..","index.html"),"utf8");
function fn(name){ const i=SRC.indexOf("function "+name+"("); if(i<0) throw new Error("fn "+name);
  let d=0,j=SRC.indexOf("{",i); for(let k=j;k<SRC.length;k++){ if(SRC[k]==="{")d++; else if(SRC[k]==="}"){ if(--d===0) return SRC.slice(i,k+1);} } }
const norm=s=>(s||"").toLowerCase().replace(/\s+/g,"");
const tnorm=s=>(s||"").split("#")[0].toLowerCase().replace(/\s+/g,"");
const _skN=s=>String(s==null?"":s).replace(/\s/g,"").toLowerCase();
const skinKey=(a,b)=>_skN(a)+"|"+_skN(b);
let ok=0, bad=0; const check=(n,c,i)=>{ (c?ok++:bad++); console.log((c?"PASS ":"FAIL ")+n+(i!==undefined&&!c?"  — "+i:"")); };

// ── 닉변·신원표 병합 헬퍼 (canonOfRow) ─────────────────────────────────────
let CANON_BY_PUUID=new Map(), NAME_TO_CANON=new Map(), ALT_TO_MAIN=new Map(), TAGLESS_TO_CANON=new Map(), PEOPLE=null;
eval(fn("peopleName")+fn("resolveAlt")+fn("canonFromRowMap")+fn("canonOfRow")+fn("canonOfName"));

// WITH PUUID — 예전 그대로 PUUID → 최신 닉
CANON_BY_PUUID.set("pu-1","새닉#KR1");
NAME_TO_CANON.set("옛닉#kr1","새닉#KR1");
check("PUUID 있음 → PUUID 로 최신 닉", canonOfRow({"PUUID":"pu-1","소환사명":"옛닉#KR1"})==="새닉#KR1", canonOfRow({"PUUID":"pu-1","소환사명":"옛닉#KR1"}));
check("PUUID 있음 — PUUID 없는 레거시 행은 닉 그대로(기존 동작 유지)", canonOfRow({"소환사명":"옛닉#KR1"})==="옛닉#KR1", canonOfRow({"소환사명":"옛닉#KR1"}));

// WITHOUT PUUID — 맵이 비면 신원표·닉변표(NAME_TO_CANON)로 옛 닉을 지금 닉으로
CANON_BY_PUUID=new Map();
check("PUUID 열 없음 → 닉변표로 옛 닉이 지금 닉", canonOfRow({"소환사명":"옛닉#KR1"})==="새닉#KR1", canonOfRow({"소환사명":"옛닉#KR1"}));
check("PUUID 열 없음 — 모르는 닉은 그대로", canonOfRow({"소환사명":"모르는#KR1"})==="모르는#KR1");
check("PUUID 열 없음 — 빈 행", canonOfRow({})==="", canonOfRow(null)!=="");
// 신원표(people)만 있고 닉변표에 없어도 peopleName 으로 잇는다
PEOPLE={byFull:new Map([["신원닉#kr1","신원대로#KR1"]]),byBase:new Map(),names:new Map(),disp:new Set()};
check("PUUID 열 없음 → 신원표 byFull 폴백", canonOfRow({"소환사명":"신원닉#KR1"})==="신원대로#KR1", canonOfRow({"소환사명":"신원닉#KR1"}));
PEOPLE=null;

// ── ACCOUNT_LINKS 부계 검색 (acctAltSearchMap) ───────────────────────────
let ACCT_LINKS, _ACCT_SRCH=null, _ACCT_SRCH_KEY=null;
eval(fn("acctLinksFromRows")+fn("acctAltSearchMap"));
const LINKS=acctLinksFromRows([
  {did:"123456789012345678",pu:"pu-main",nick:"본계#KR1",last:"2026-12-04 10:00:00"},
  {did:"123456789012345678",pu:"pu-alt",nick:"부계#KR1",last:"2026-12-05 11:00:00"}]);
const SRC_MAP=new Map([["본계#KR1",[1,2,3]]]);
// WITH PUUID
CANON_BY_PUUID=new Map([["pu-main","본계#KR1"],["pu-alt","부계#KR1"]]);
ACCT_LINKS=LINKS; _ACCT_SRCH=null;
let m=acctAltSearchMap(SRC_MAP);
check("PUUID 있음 — 부계 닉으로 본계 사람을 찾는다", m.get(norm("부계#KR1"))==="본계#KR1", m.get(norm("부계#KR1")));
// WITHOUT PUUID — PUUID 로 못 찾으면 닉(닉변표/LINK) 으로
CANON_BY_PUUID=new Map(); _ACCT_SRCH=null; _ACCT_SRCH_KEY=null;
NAME_TO_CANON=new Map([["본계#kr1","본계#KR1"],["부계#kr1","본계#KR1"]]);
m=acctAltSearchMap(SRC_MAP);
check("PUUID 열 없음 — 닉으로 본계 사람을 찾는다", m.get(norm("부계#KR1"))==="본계#KR1", m.get(norm("부계#KR1")));
_ACCT_SRCH=null; _ACCT_SRCH_KEY=null;
check("PUUID 열 없음 — 내전 기록 없는 닉은 안 넣는다", acctAltSearchMap(new Map()).size===0);

// ── 합성 게임ID 중복 제거 (_DUP_DROP, build() 안) ─────────────────────────
let RAW=[], _DUP_DROP=null;
const _di=SRC.indexOf("const _DUP_DROP=");
const _dj=SRC.indexOf("})();", _di)+5;
eval(SRC.slice(_di,_dj).replace("const _DUP_DROP=","_DUP_DROP="));
function mkGame(gid, date, ids, withPu){
  const out=[];
  for(let i=0;i<10;i++){ const o={"게임ID":gid,"날짜":date,"챔피언":"챔프"+i,"진영":i<5?"블루팀":"레드팀","결과":"승리"};
    o["소환사명"]="플레이어"+ids[i]+"#KR1"; if(withPu) o["PUUID"]=ids[i]; out.push(o); }
  return out;
}
const IDS=["pu1","pu2","pu3","pu4","pu5","pu6","pu7","pu8","pu9","pu10"];
RAW=[...mkGame("#900001","2026-12-20 21:00",IDS,true), ...mkGame("CUSTOM_abc","2026-12-20 21:05",IDS,true)];
let drop=eval("(()=>{ "+SRC.slice(_di,_dj)+" return _DUP_DROP; })()");
check("PUUID 있음 — 같은 PUUID 10명 합성ID 숨김", drop.has("CUSTOM_abc"), [...drop]);
RAW=[...mkGame("#900002","2026-12-20 22:00",IDS,true), ...mkGame("CUSTOM_def","2026-12-20 22:05",IDS.slice(0,7).concat(["x","y","z"]),true)];
drop=eval("(()=>{ "+SRC.slice(_di,_dj)+" return _DUP_DROP; })()");
check("PUUID 있음 — 7명만 같은 합성ID 는 안 숨김(기존 동작)", !drop.has("CUSTOM_def"), [...drop]);
// PUUID 열이 아예 없는 데이터 — 소환사명으로 같은 로스터를 본다
RAW=[...mkGame("#900003","2026-12-20 23:00",IDS,false), ...mkGame("CUSTOM_ghi","2026-12-20 23:05",IDS,false)];
drop=eval("(()=>{ "+SRC.slice(_di,_dj)+" return _DUP_DROP; })()");
check("PUUID 열 없음 — 소환사명 10명으로 합성ID 숨김", drop.has("CUSTOM_ghi"), [...drop]);
// PUUID 열은 있으나 빈칸(레거시) — 예전처럼 건드리지 않는다
RAW=[...mkGame("#900004","2026-12-21 00:00",IDS,true), ...mkGame("CUSTOM_jkl","2026-12-21 00:05",IDS,true)];
RAW.slice(10).forEach(r=>r["PUUID"]="");
drop=eval("(()=>{ "+SRC.slice(_di,_dj)+" return _DUP_DROP; })()");
check("PUUID 열 있음·빈칸 레거시 — 기존 동작 그대로(안 숨김)", !drop.has("CUSTOM_jkl"), [...drop]);
// PUUID 열 없음 — 30분 밖은 다른 판
RAW=[...mkGame("#900005","2026-12-21 01:00",IDS,false), ...mkGame("CUSTOM_mno","2026-12-21 02:00",IDS,false)];
drop=eval("(()=>{ "+SRC.slice(_di,_dj)+" return _DUP_DROP; })()");
check("PUUID 열 없음 — 30분 넘으면 다른 판", !drop.has("CUSTOM_mno"), [...drop]);

// ── LAST_SKIN 스킨 조회 (lastSkinOf) ─────────────────────────────────────
let LAST_SKINS=new Map();
eval(fn("lastSkinOf"));
LAST_SKINS=new Map([[skinKey("pu-a","아리"),7],[skinKey("가#KR1","아리"),3]]);
check("PUUID 있음 — PUUID 키 스킨", lastSkinOf([{"챔피언":"아리","PUUID":"PU-A","소환사명":"가#KR1"}],"아리")===7);
check("PUUID 열 없음 — 소환사명 키 스킨", lastSkinOf([{"챔피언":"아리","소환사명":"가#KR1"}],"아리")===3);
check("스킨 없으면 0(기본)", lastSkinOf([{"챔피언":"리 신","소환사명":"가#KR1"}],"리 신")===0);

// ── 소스 계약 ─────────────────────────────────────────────────────────────
check("로더는 PUUID 열 없는 LAST_SKIN 헤더를 안 받는 기존 규칙 그대로", /if\(hc\.indexOf\("puuid"\)<0/.test(SRC));
check("사람 이름 키는 이름 폴백 코드가 있다", SRC.indexOf("🔒 [PUUID 분리 1단계]")>=0);

console.log(`\n${ok}/${ok+bad} 통과`); process.exit(bad?1:0);

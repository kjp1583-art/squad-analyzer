// 🔗 프로필 닉네임 기록 — ACCOUNT_LINKS(같은 디스코드) 부계정 표기 시험 · `node tests/web_acct_links_test.js`
const fs=require("fs"), path=require("path");
const SRC=fs.readFileSync(path.join(__dirname,"..","index.html"),"utf8");
function fn(name){ const i=SRC.indexOf("function "+name+"("); if(i<0) throw new Error(name);
  let d=0,j=SRC.indexOf("{",i); for(let k=j;k<SRC.length;k++){ if(SRC[k]==="{")d++; else if(SRC[k]==="}"){ if(--d===0) return SRC.slice(i,k+1);} } }
const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const tnorm=s=>String(s||"").replace(/\s+/g,"").toLowerCase();
let ACCT_LINKS, PLAYERS=new Map(), PLAYERS_ALL=new Map(), CANON_BY_PUUID=new Map();
eval(fn("acctLinksFromRows")+fn("acctAltsOf")+fn("nickHistHtml"));
let ok=0, bad=0; const check=(n,c,i)=>{ (c?ok++:bad++); console.log((c?"PASS ":"FAIL ")+n+(i!==undefined&&!c?"  — "+i:"")); };

ACCT_LINKS=acctLinksFromRows([
  {did:"123456789012345678",pu:"PU-MAIN",nick:"본계#KR1",last:"2026-12-04 10:00:00"},
  {did:"123456789012345678",pu:"pu-alt",nick:"부계#KR1",last:"2026-12-05 11:00:00"},
  {did:"223456789012345678",pu:"pu-solo",nick:"혼자#KR1",last:"2026-12-01 00:00:00"},
  {did:"abc",pu:"pu-x",nick:"이상#1",last:""},   // 디스코드ID 숫자 아님 → 버림
]);
check("PUUID 소문자 정규화", ACCT_LINKS.byPu.has("pu-main"));
check("숫자 아닌 디스코드ID 버림", !ACCT_LINKS.byPu.has("pu-x"));
const alts=acctAltsOf(new Set(["pu-main"]));
check("같은 디스코드의 다른 계정 = 부계정", alts.length===1&&alts[0].nick==="부계#KR1"&&alts[0].last==="2026-12-05", JSON.stringify(alts));
check("혼자 쓰는 디스코드는 부계정 없음", acctAltsOf(new Set(["pu-solo"])).length===0);
check("부계정 쪽에서 봐도 본계가 보인다", acctAltsOf(new Set(["pu-alt"]))[0].nick==="본계#KR1");

// 이름 하나(닉변 없음) + 부계정 → 카드가 뜨고 부계정 줄이 있다
PLAYERS.set("본계#KR1",[{"소환사명":"본계#KR1","날짜":"2026-11-30","PUUID":"pu-main"}]);
let h=nickHistHtml("본계#KR1");
check("닉변 없어도 부계정이 있으면 카드가 뜬다", h.includes("📛 닉네임 기록")&&h.includes("부계#KR1")&&h.includes("🎭"), h);
check("디스코드ID 는 화면에 안 나온다", !h.includes("123456789012345678"));
check("현재 이름 줄도 같이 보인다", h.includes("현재"));
check("개수에 부계정 포함", h.includes(">2개<"), h.match(/\d+개/));
// 내전 기록에 있는 부계정은 최신 닉으로
CANON_BY_PUUID.set("pu-alt","부계새닉#KR1");
h=nickHistHtml("본계#KR1");
check("부계정 이름은 내전 기록의 최신 닉", h.includes("부계새닉#KR1")&&!h.includes(">부계#KR1<"), h);
// 이미 닉변/LINK 로 합쳐진 이름은 중복 표기 안 함
PLAYERS.set("본계#KR1",[{"소환사명":"본계#KR1","날짜":"2026-11-30","PUUID":"pu-main"},{"소환사명":"부계새닉#KR1","날짜":"2026-11-01","PUUID":"pu-alt"}]);
h=nickHistHtml("본계#KR1");
check("이미 목록에 있는 이름은 부계정 칸에 또 안 나온다", !h.includes("🎭 <b>"), h);
// 부계정도 닉변도 없으면 카드 없음
PLAYERS.set("혼자#KR1",[{"소환사명":"혼자#KR1","날짜":"2026-11-30","PUUID":"pu-solo"}]);
check("부계정·닉변 없으면 카드 없음", nickHistHtml("혼자#KR1")==="");
// 탭이 아직 안 왔을 때(빈 맵)도 안전
ACCT_LINKS=acctLinksFromRows([]);
PLAYERS.set("본계#KR1",[{"소환사명":"본계#KR1","날짜":"2026-11-30","PUUID":"pu-main"}]);
check("탭 미도착 시 기존 동작(카드 없음)", nickHistHtml("본계#KR1")==="");
check("acctlinks 가 프로필 대기 탭에 들어 있다", /const ID_TABS=\[[^\]]*"acctlinks"/.test(SRC));
console.log(`\n${ok}/${ok+bad} 통과`); process.exit(bad?1:0);

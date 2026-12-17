// 🍘 웹 맛동산 상점 시험 — `node tests/web_md_shop_test.js`
//  index.html 의 상점 코드(MD_API ~ mdShopHtml)를 떼어 내 가짜 fetch·로그인으로 돌린다.
//  A 로그인 전엔 로그인 버튼만 · B 로그인하면 /md/shop 으로 잔액·상품을 그린다(이스케이프 포함)
//  C 구매는 확인창 뒤 /md/buy · 결과 메시지와 새 잔액 · 부족·구매 완료 상품은 버튼 잠김
//  D 401·403·429·응답 없음 문구 · 구매 중 응답 없음은 '새로고침으로 잔액부터 확인' 안내
const fs=require("fs"), path=require("path"), vm=require("vm");
const html=fs.readFileSync(path.join(__dirname,"..","index.html"),"utf8");
const a=html.indexOf('const MD_API='), b=html.indexOf('function mgFilter(f)');
let fails=0; const ok=(c,m)=>{ console.log((c?"  ok   ":"  FAIL ")+m); if(!c) fails++; };
ok(a>0&&b>a,"상점 코드 블록을 찾았다");
ok(/<h2 class="mg-h2" id="mdShopH">(?:🍘 )?맛동산 상점<\/h2>/.test(html)&&html.includes('${mdShopHtml()}'),"미니게임 탭에 상점 칸이 있다");
const el={innerHTML:""};
const ctx={DISCORD_USER:null,calls:[],resp:{},confirmAns:true,
  document:{getElementById:id=>id==="mdShop"?el:null},
  setTimeout:(f)=>{ ctx._pending=f; return 1; }, clearTimeout:()=>{}, AbortController:class{constructor(){this.signal={};} abort(){}},
  confirm:()=>ctx.confirmAns, console};
ctx.esc=s=>String(s??"").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
ctx.escAttr=s=>ctx.esc(s).replace(/'/g,"&#39;");
ctx.fmtP=n=>Number(n||0).toLocaleString();
ctx.dcValid=()=>!!(ctx.DISCORD_USER&&ctx.DISCORD_USER.exp>Date.now());
ctx.dcLogout=()=>{ ctx.DISCORD_USER=null; ctx.loggedOut=true; };
ctx.fetch=async(url,o)=>{ const p=url.replace(/^https:\/\/[^/]+/,""); ctx.calls.push({p,body:JSON.parse(o.body)}); const r=ctx.resp[p]; if(!r||r.s===0) throw new Error("net"); return {status:r.s,json:async()=>r.j}; };
vm.createContext(ctx);
vm.runInContext(html.slice(a,b).replace(/^const (MD_API|MD)=/gm,"var $1=")+"\nthis.MDx=MD;",ctx);
const view=(bal,extra)=>Object.assign({ok:true,name:"귤 <갓>",bal,coins:2,rate:"1천원당 🍘 맛동산 1개",items:[
  {k:"cheap",pr:3,em:"🍗",nm:"사료 <b>",d:"설명 <script>",once:false,own:false},
  {k:"big",pr:50,em:"⚡",nm:"배속 해금",d:"2·3배속",once:true,own:false},
  {k:"done",pr:5,em:"🤖",nm:"자동 AI",d:"x",once:true,own:true}]},extra||{});
(async()=>{
  // A
  let h=ctx.mdShopHtml();
  ok(h.includes("dcLogin('@games')")&&!h.includes("md-buy"),"A 로그인 전 — 로그인 버튼만, 구매 버튼 없음");
  // B
  ctx.DISCORD_USER={token:"tk",exp:Date.now()+1e6};
  ctx.resp["/md/shop"]={s:200,j:view(10)};
  h=ctx.mdShopHtml(); ok(h.includes("불러오는 중")&&typeof ctx._pending==="function","B 로그인하면 불러오기를 건다");
  await ctx.mdShopLoad();
  ok(ctx.calls.at(-1).p==="/md/shop"&&ctx.calls.at(-1).body.token==="tk","B /md/shop 에 토큰을 보낸다");
  h=el.innerHTML;
  ok(h.includes("🍘 10개")&&h.includes("부활 코인 2개")&&h.includes("1천원당"),"B 잔액·코인·환율을 보여 준다");
  ok(!h.includes("<script>")&&h.includes("&lt;script&gt;")&&h.includes("귤 &lt;갓&gt;"),"B 문자열은 모두 이스케이프");
  ok((h.match(/class="md-it"/g)||[]).length===3,"B 상품 3개");
  ok(/onclick="mdBuy\('cheap'\)">구매</.test(h),"B 살 수 있는 상품은 구매 버튼");
  ok(/disabled onclick="mdBuy\('big'\)">맛동산 부족</.test(h),"B 잔액 부족 상품은 잠김");
  ok(/disabled onclick="mdBuy\('done'\)">구매 완료</.test(h)&&h.includes("1인 1회"),"B 이미 산 1회 상품은 '구매 완료'");
  // C
  ctx.confirmAns=false; let n=ctx.calls.length; await ctx.mdBuy("cheap"); ok(ctx.calls.length===n,"C 확인창에서 취소하면 요청 없음");
  ctx.confirmAns=true; ctx.resp["/md/buy"]={s:200,j:view(7,{bought:true,msg:"사료 받았어요 — 남은 맛동산 7"})};
  await ctx.mdBuy("cheap");
  ok(ctx.calls.at(-1).p==="/md/buy"&&ctx.calls.at(-1).body.k==="cheap","C /md/buy 에 상품 키를 보낸다");
  ok(el.innerHTML.includes("🍘 7개")&&el.innerHTML.includes("사료 받았어요")&&!el.innerHTML.includes("md-msg bad"),"C 구매 뒤 새 잔액·성공 메시지");
  ctx.resp["/md/buy"]={s:200,j:view(7,{ok:false,code:"no",msg:"🍘 맛동산이 부족해요"})};
  await ctx.mdBuy("cheap"); ok(el.innerHTML.includes('md-msg bad">🍘 맛동산이 부족해요'),"C 거절은 빨간 메시지");
  // D
  ctx.resp["/md/buy"]={s:0}; await ctx.mdBuy("cheap");
  ok(el.innerHTML.includes("새로고침")&&el.innerHTML.includes("잔액부터 확인"),"D 구매 응답 없음 → 잔액부터 확인 안내");
  ctx.resp["/md/buy"]={s:429,j:{ok:false,code:"rate"}}; await ctx.mdBuy("cheap"); ok(el.innerHTML.includes("너무 빨리"),"D 429 안내");
  ctx.resp["/md/shop"]={s:403,j:{ok:false}}; ctx.MDx.d=null; await ctx.mdShopLoad(); ok(el.innerHTML.includes("클랜 디스코드 서버 멤버만"),"D 403 안내");
  ctx.resp["/md/shop"]={s:401,j:{ok:false}}; await ctx.mdShopLoad(); ok(ctx.loggedOut&&ctx.mdShopHtml().includes("dcLogin"),"D 401 → 로그아웃·다시 로그인 버튼");
  console.log(fails?`FAIL ${fails}`:"ALL PASS"); process.exit(fails?1:0);
})();

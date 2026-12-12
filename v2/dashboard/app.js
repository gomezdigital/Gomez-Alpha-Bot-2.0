const fallback={
  version:"2.0.0-m32-preview",instrument:"EUR/USD",entry_timeframe:"M15",context_timeframes:["H4","H1","M15"],market_data_state:"STORED_HISTORY_ONLY",
  engines:[
    ["Historical CSV Import & Validation","IMPLEMENTED","UTC parsing, OHLC validation, duplicate rejection and gap diagnostics.","DATA"],
    ["Twelve Data Provider Adapter","IMPLEMENTED","Provider adapter and bounded ingestion path exist; quota and freshness are external.","DATA"],
    ["Supabase Candle Storage","IMPLEMENTED","Existing Twelve Data candle storage and ingestion path.","DATA"],
    ["Dukascopy Isolated History","IMPLEMENTED","Provider-isolated schema and Supabase history functions are deployed; latest audit found zero Dukascopy candle rows.","DATA"],
    ["H4 / H1 / M15 History Reader","IMPLEMENTED","Provider-aware paginated history retrieval and closed-candle cutoff checks.","DATA"],
    ["Multi-Timeframe Readiness Audit","IMPLEMENTED","Checks history counts, provider consistency, coverage and freshness separately.","DATA"],
    ["Technical Analysis Engine","IMPLEMENTED","EMA20/EMA50, RSI14, ATR14 and confirmed swing structure.","ANALYSIS"],
    ["Market Structure Engine","IMPLEMENTED","Confirmed swing highs/lows and structural observations.","ANALYSIS"],
    ["H4 / H1 / M15 Context Engine","IMPLEMENTED","Weighted trend, structure, momentum and volatility context; heuristic only.","ANALYSIS"],
    ["Market Regime Detection Engine","IMPLEMENTED","Causal, explainable trending/ranging/volatility/transitional classifier is implemented and tested; dashboard analysis action is not yet connected.","ANALYSIS"],
    ["Cost-Aware Baseline Backtester","IMPLEMENTED","Fixed EMA crossover baseline with spread and slippage assumptions; weak results observed.","RESEARCH"],
    ["Chronological Validation","IMPLEMENTED","Chronological train/validation/test split with minimum-trade evidence labels.","RESEARCH"],
    ["Rolling Walk-Forward Engine","IMPLEMENTED","Expanding training windows and contiguous out-of-sample folds.","RESEARCH"],
    ["Integrated Research Pipeline","IMPLEMENTED","Connects data quality, technical analysis, baseline backtest and validation reports.","RESEARCH"],
    ["Dukascopy Collector & Dataset Audit","IMPLEMENTED","Collector and ingestion functions are deployed; database verification currently finds zero Dukascopy candle rows.","DATA"],
    ["Private Market Context API","IMPLEMENTED","Protected endpoint reads stored history; data availability depends on deployment and stored candles.","API"],
    ["Mobile Collection & Intelligence Consoles","IMPLEMENTED","Private token-based consoles; token is sent in Authorization header and cleared after use.","DASHBOARD"],
    ["News & Economic Calendar","NOT_CONNECTED","No permitted timestamped news/calendar source is connected.","INTELLIGENCE"],
    ["AI Decision & Strategy Engine","NOT_IMPLEMENTED","No validated AI trade-decision model or production strategy is implemented.","INTELLIGENCE"],
    ["Risk Sizing & Execution","NOT_CONNECTED","Risk sizing, broker integration, demo and live execution are disabled.","SAFETY"],
    ["Cognitive Learning & Trader Research","NOT_IMPLEMENTED","No autonomous learning loop or evidence-verified trader research engine.","INTELLIGENCE"]
  ],
  milestones:[
    ["09–15","Research & validation foundation","MERGED","Backtesting, chronological validation, walk-forward research, historical import and integrated reports."],
    ["16–18","Synchronized history & mobile readiness","MERGED","H4/H1/M15 history reader, readiness audit and private mobile console."],
    ["19–24","Context intelligence & bounded backfill","MERGED","Market-context engine/API, dashboard console and bounded Twelve Data backfill."],
    ["25–27","Dukascopy provider isolation & collector","MERGED","Provider-isolated storage, ingestion functions, history reader, collector and dataset-audit code are present. Stored Dukascopy candle count is currently zero."],
    ["28–31","Dashboard data verification & market-regime foundation","MERGED","Private dashboard verification, deployed history-function checks and tested causal market-regime classifier. Dukascopy history population remains outstanding."],
    ["32","Dashboard and engine synchronization","IN_PROGRESS","Synchronizing dashboard inventory with verified repository and deployed-service evidence; final deployment verification is pending."]
  ]
};
let dashboardData=fallback;
function stateClass(state){return String(state||"UNKNOWN").toLowerCase().replaceAll("_","-")}
function renderEngines(filter="ALL"){
 const list=document.getElementById("engine-list");list.replaceChildren();
 const rows=(dashboardData.engines||[]).filter(e=>filter==="ALL"||e.category===filter||(filter==="INTELLIGENCE"&&["NOT_IMPLEMENTED","NOT_CONNECTED"].includes(e.state)));
 rows.forEach(engine=>{
  const card=document.createElement("article");card.className="engine-card";
  const top=document.createElement("div");top.className="engine-top";
  const title=document.createElement("strong");title.textContent=engine.name;
  const state=document.createElement("span");state.className="state "+stateClass(engine.state);state.textContent=engine.state.replaceAll("_"," ");
  top.append(title,state);
  const detail=document.createElement("p");detail.textContent=engine.detail;
  const category=document.createElement("small");category.textContent=engine.category||"ENGINE";
  card.append(top,detail,category);list.append(card);
 });
 document.getElementById("engine-count").textContent=rows.length+" SHOWN · "+dashboardData.engines.length+" TOTAL";
 document.getElementById("engine-total").textContent=dashboardData.engines.length;
 const implemented=dashboardData.engines.filter(e=>e.state==="IMPLEMENTED"||e.state==="CONNECTED").length;
 const pending=dashboardData.engines.filter(e=>e.state==="PENDING_DEPLOYMENT").length;
 document.getElementById("engine-summary").textContent=implemented+" implemented · "+pending+" pending deployment";
}
function renderMilestones(){
 const list=document.getElementById("milestone-list");list.replaceChildren();
 (dashboardData.milestones||[]).forEach(m=>{
  const card=document.createElement("article");card.className="milestone-card";
  const head=document.createElement("div");head.className="milestone-head";
  const id=document.createElement("span");id.className="milestone-id";id.textContent="M"+m.id;
  const state=document.createElement("span");state.className="state "+stateClass(m.state);state.textContent=m.state.replaceAll("_"," ");
  head.append(id,state);
  const title=document.createElement("h3");title.textContent=m.name;
  const detail=document.createElement("p");detail.textContent=m.detail;
  card.append(head,title,detail);list.append(card);
 });
}
function render(data){
 dashboardData=data;
 document.getElementById("instrument").textContent=data.instrument||"EUR/USD";
 document.getElementById("entry-timeframe").textContent=data.entry_timeframe||"M15";
 document.getElementById("context-timeframes").textContent=["H4","H1","M15"].join(" / ");
 document.getElementById("footer-version").textContent="Research foundation · v"+(data.version||"2.0");
 const state=data.market_data_state||"STORED_HISTORY_ONLY";
 document.getElementById("market-state").textContent=state.replaceAll("_"," ");
 document.getElementById("market-headline").textContent=state==="NOT_CONNECTED"?"Market feed not connected":"Stored history · freshness check required";
 document.getElementById("market-detail").textContent="The public overview does not expose private candle counts or a live quote. Use the protected readiness and market-context consoles to verify provider, coverage and freshness.";
 renderEngines("ALL");renderMilestones();
 document.getElementById("milestone-count").textContent=(data.milestones||[]).length+" TRACKS";
}
async function loadOverview(){
 const status=document.getElementById("api-status");
 try{
  const response=await fetch("/api/v1/overview",{cache:"no-store"});
  if(!response.ok)throw new Error("API "+response.status);
  render(await response.json());status.textContent="Backend status API online";
 }catch(error){
  render(fallback);status.textContent="Static preview · backend not connected";
 }
}
document.getElementById("engine-filters").addEventListener("click",event=>{
 const button=event.target.closest("button[data-filter]");if(!button)return;
 document.querySelectorAll(".filter").forEach(item=>item.classList.toggle("active",item===button));
 renderEngines(button.dataset.filter);
});
render(fallback);loadOverview();setInterval(loadOverview,30000);

async function runPrivateCheck(kind){
 const tokenField=document.getElementById("admin-token");
 const token=tokenField.value.trim();
 const status=document.getElementById("private-status");
 const output=document.getElementById("private-output");
 const readinessButton=document.getElementById("readiness-button");
 const contextButton=document.getElementById("context-button");
 if(!token){status.textContent="Enter the private admin token first.";return;}
 const provider=document.getElementById("data-provider").value;
 const limit=document.getElementById("history-window").value;
 const route=kind==="readiness"?"/api/v1/private/multi-timeframe/readiness":"/api/v1/private/market-context";
 readinessButton.disabled=true;contextButton.disabled=true;output.hidden=true;output.textContent="";
 status.textContent=kind==="readiness"?"Checking stored H4/H1/M15 history…":"Calculating synchronized market context…";
 try{
  const response=await fetch(route+"?limit="+encodeURIComponent(limit)+"&provider="+encodeURIComponent(provider),{
   method:"GET",cache:"no-store",headers:{"Authorization":"Bearer "+token,"Accept":"application/json"}
  });
  let payload={};try{payload=await response.json();}catch{}
  output.textContent=JSON.stringify(payload,null,2);output.hidden=false;
  if(!response.ok){status.textContent="Request returned HTTP "+response.status+" · "+(payload.status||payload.error||"review the report");return;}
  if(kind==="readiness"){
   status.textContent=payload.status+" · "+provider+" · freshness "+payload.freshness_status;
  }else{
   status.textContent=payload.status+" · "+provider+" · "+(payload.analysis?.overall_context||"context not available")+" · research only";
  }
 }catch(error){
  status.textContent="Network error. Confirm the Render service is available and retry.";
 }finally{
  tokenField.value="";readinessButton.disabled=false;contextButton.disabled=false;
 }
}
document.getElementById("readiness-button").addEventListener("click",()=>runPrivateCheck("readiness"));
document.getElementById("context-button").addEventListener("click",()=>runPrivateCheck("context"));

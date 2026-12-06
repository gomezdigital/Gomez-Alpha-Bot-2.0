async function loadOverview(){
  const apiStatus=document.getElementById("api-status");
  try{
    const response=await fetch("/api/v1/overview",{cache:"no-store"});
    if(!response.ok) throw new Error("API returned "+response.status);
    const data=await response.json();
    document.getElementById("instrument").textContent=data.instrument;
    document.getElementById("entry-timeframe").textContent=data.entry_timeframe;
    document.getElementById("context-timeframes").textContent=data.context_timeframes.join(" / ");
    document.getElementById("market-price").textContent=data.market_price===null?"—":Number(data.market_price).toFixed(5);
    document.getElementById("market-state").textContent=data.market_data_state;
    document.getElementById("news-state").textContent=data.news_state;
    document.getElementById("market-update").textContent=data.last_market_update_utc||"Feed not connected";
    document.getElementById("footer-version").textContent="Foundation · v"+data.version;
    const list=document.getElementById("engine-list");
    list.replaceChildren();
    data.engines.forEach(engine=>{
      const card=document.createElement("article");card.className="engine-card";
      const title=document.createElement("strong");title.textContent=engine.name;
      const state=document.createElement("span");state.textContent=engine.state;
      const detail=document.createElement("p");detail.textContent=engine.detail;
      card.append(title,state,detail);list.append(card);
    });
    document.getElementById("engine-count").textContent=data.engines.length+" ENGINES";
    apiStatus.textContent="Status API online";
  }catch(error){
    apiStatus.textContent="API unavailable";
    document.getElementById("engine-list").textContent="Could not load engine status. Start the local dashboard service and refresh.";
  }
}
loadOverview();
setInterval(loadOverview,15000);

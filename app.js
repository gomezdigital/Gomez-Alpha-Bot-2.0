// GitHub Pages is static hosting; the Python status API is not running here.
const engines=["Market Data","Historical Memory","Market Regime","Market Structure","ICT / SMC","Technical Analysis","Session Intelligence","Fundamental Analysis","News Intelligence","Strategy Intelligence","AI Decision","Risk Management","Cognitive Learning","Trader Research"];
document.getElementById("api-status").textContent="Static preview · backend not deployed";
document.getElementById("market-state").textContent="NOT CONNECTED";
document.getElementById("news-state").textContent="NOT CONNECTED";
document.getElementById("engine-count").textContent=engines.length+" ENGINES";
const list=document.getElementById("engine-list");list.replaceChildren();
engines.forEach(name=>{const card=document.createElement("article");card.className="engine-card";const title=document.createElement("strong");title.textContent=name;const state=document.createElement("span");state.textContent="NOT CONNECTED";const detail=document.createElement("p");detail.textContent="Not implemented or connected in this foundation milestone.";card.append(title,state,detail);list.append(card);});
document.getElementById("footer-version").textContent="Static preview · v2.0.0-foundation";

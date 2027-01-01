"use strict";
// Evidence settings and operation delivery in agent trials.
const nativeModes={auto:"Automatic field note",audit:"Observe + verify gap",balance:"Automatic note + verify gap",
  observe:"Observe field discovery",fieldnote:"Field note in question",
  operation:"Field note in tool",reference:"API operation summary"};
const nativeMode=mode=>nativeModes[mode?.split("-").at(-1)];
const proofTitle=mode=>nativeMode(mode)?proofTitle(mode.slice(0,mode.lastIndexOf("-")))+" · "+nativeMode(mode):
  mode?.endsWith("-portal")?proofTitle(mode.slice(0,-7))+" · Portal guide in tool description":
  mode?.endsWith("-lookup")?proofTitle(mode.slice(0,-7))+" · Duplicate lookup first":
  mode?.includes("-skeleton")?proofTitle(mode.replace("-skeleton",""))+" · JSON skeleton":
  mode?.includes("-align")?proofTitle(mode.replace("-align",""))+" · Separate objects + consistency review":
  mode?.includes("-split")?proofTitle(mode.replace("-split",""))+" · Separate objects":
  mode?.includes("-json")?proofTitle(mode.replace("-json",""))+" · Evidence fields":({
  "fix-field":"Wrong field · result withheld","fix-field-result":"Wrong field · share result",
  "fix-total":"Wrong prediction · result withheld","fix-total-result":"Wrong prediction · share result",
  structured:"Structured · result withheld",execute:"Structured · share result when eligible",reconcile:"Reconcile conclusion"}[mode]||mode||"fetch only");

function saveSetup(r){
  show(html`<h2 id="dialog-title">Save test configuration</h2>
    <p class="sub">Reuse the selected questions, model, tools and limits. The original test and question set must remain available. Consent and private traces reset.</p>
    <form id="setup-name" class="space"><label>Name<input maxlength="72" required value="${r.configuration||display(r)}"></label>
    <div class="row space"><button class="primary">Save configuration</button>${r.configuration?html`<button type="button" id="clear-setup">Remove shortcut</button>`:""}</div></form>`);
  const save=async name=>{await api("configuration",{id:r.id,name});await route()};
  form($("#setup-name"),()=>save($("#setup-name input").value.trim()));
  if($("#clear-setup"))on($("#clear-setup"),()=>save(""));
}

function operationPath(j){
  if(!j)return "";
  const calls=j.calls.filter(c=>c.state!=="stopped");
  const verified=calls.find(c=>c.verified&&c.shown);
  return html`<div class="operation-path">
    <b>First choice · ${calls[0]?.tool||"No call"}</b>
    <p class="note">${verified?"Verified "+verified.tool+" delivered on call "+verified.call:
      calls.some(c=>c.verified)?"Verified result returned without confirmed delivery":"No verified operation delivered"}
    ${verified&&calls.slice(0,calls.indexOf(verified)).some(c=>["refused","error"].includes(c.state))?" · Recovered after a failed call":""}</p></div>`;
}

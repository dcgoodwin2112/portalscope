"use strict";
// Only fixed classifications and counts enter this view. Answer diagnostics
// are read on demand. A lookup after delivery is an observation, not a cause.
function metadataLabel(r){
  const method=nativeMode(r.settings.evidence)+(/-(audit|balance)$/.test(r.settings.evidence)&&r.manualPrompt?
    (r.manualPrompt.endsWith("/1")?" · Original prompt":" · Short prompt") + " v"+r.manualPrompt.split("/").at(-1):"");
  return (r.nativeNote==null?(active(r)?"Checking field":"Field status unavailable"):r.nativeNote?"Enhanced field":"Original field")+" · "+method;
}
function guidanceCaption(r){
  return [r.label||short(r.id),r.platform?.toUpperCase(),r.settings.model.split("/").at(-1),metadataLabel(r),
    r.settings.evidence.includes("-skeleton")?"Skeleton":""].filter(Boolean).join(" · ");
}
function guidanceChoice(r){
  return html`<option value="${r.id}">${guidanceCaption(r)}</option>`;
}
function comparableGuidance(a,b){
  const signature=s=>JSON.stringify([s.url,s.source,s.model,s.selected,s.conditions,s.attempts,s.guidance,s.aggregates,
    s.evidence.split("-").slice(0,-1),s.budget,s.seconds,s.tokens,s.interval]);
  return a.id!==b.id&&b.state==="finished"&&signature(a.settings)===signature(b.settings);
}
async function guidancePage(id,base,my){
  const runs=sorted().filter(r=>r.kind==="agent"&&nativeMode(r.settings.evidence));
  const initial=id?runs.find(r=>r.id===id):runs[0];
  if(!initial){
    put(page,html`${heading("Guidance")}<h1>Guidance visibility</h1>
      <section class="panel pad"><h2>${id?"This run has no native guidance tracking":"Start a native metadata test"}</h2>
      <p class="sub">Use a manual grant question on the registered DKAN or CKAN fixture. Select separate evidence and calculation objects, then choose a native guidance option. Start with “Observe native field discovery”.</p>
      <div class="row space"><a class="btn primary" href="#agent">Prepare an agent test →</a>${runs.length?html`<a href="#guidance">View tracked runs</a>`:""}</div></section>`);
    return;
  }
  const peers=runs.filter(r=>comparableGuidance(initial,r)), prior=peers.find(r=>r.id===base);
  let data,checks=null,method="",selected="verified";
  put(page,html`<div class="row">${heading("Guidance / Synthetic grants")}<a href="#run/${initial.id}" class="right">Open run →</a></div>
    <h1>Guidance visibility</h1>
    <div class="gv-pickers"><label>Current run<select id="gv-current">${runs.map(guidanceChoice)}</select></label>
    <label>Matched baseline<select id="gv-before"><option value="">${peers.length?"Choose a baseline":"No matching run"}</option>${peers.map(guidanceChoice)}</select></label></div>
    <p class="note">Same portal, model, questions, access methods, base layout and budgets. Full gap verification adds fields and a stricter pass rule. Manual answers have no automatic score.</p>
    <div class="row space"><div class="row tools" id="gv-methods">${["",...initial.settings.conditions].map(c=>html`<button data-condition="${c}" aria-pressed="${!c}">${c?methodName(c):"All methods"}</button>`)}</div>
    <span id="gv-state" class="right cap" role="status"></span><button id="gv-private" disabled>Check answers privately</button></div>
    <section id="gv-content" aria-label="Guidance by stage"></section>`);
  $("#gv-current").value=initial.id;
  $("#gv-before").value=prior?.id||"";
  $("#gv-current").onchange=ev=>go("guidance/"+ev.target.value);
  $("#gv-before").onchange=ev=>go("guidance/"+initial.id+"/"+ev.target.value);
  const filter=r=>(r.visibility?.attempts||[]).filter(a=>!method||a.condition===method);
  const stages=[["enhanced","Enhanced note available","PortalScope verified the full enhanced note at setup for these attempts."],
    ["requested","Metadata route","Model sent a request to a route that can return the field."],
    ["discovered","Found by agent","A model fetch exposed the complete enhanced note on a later turn."],
    ["automatic","Automatic note","PortalScope sent the selected field’s original or enhanced note with the question."],
    ["supplied","Enhanced note supplied","PortalScope delivered the approved note with the question or tool."],
    ["delivered","Enhanced note received","The enhanced note reached the model through a fetch or assisted delivery, counted once."],
    ["reference","API summary","PortalScope supplied the portal’s operation summary."],
    ["called","Lookup executed","The duplicate tool made a portal request. Refused and stopped calls are excluded."],
    ["after","After enhanced note","The first executed duplicate lookup followed enhanced note delivery. Without a delivered note this count stays at zero."],
    ["verified","Evidence received","Complete verified result shown on a subsequent turn."]];
  const answers=[["complete","Evidence cited","Both counts and the matching pair were supported."],
    ["correct","Calculation","The submitted key and prediction matched execution."],
    ["consistent","Explanation check","The wording checker can miss arithmetic errors. One repeated pair reduces the count by one. Two different pairs explain the gap of two."],
    ["passed","All checks","Evidence, calculation and wording passed the automated checks. Review the reasoning before accepting a conclusion."]];
  const gapRun=r=>/-(audit|balance)$/.test(r.settings.evidence);
  if([initial,prior].some(r=>r&&gapRun(r)))answers.splice(3,0,
    ["losses","Loss figures","Every repeated amount, individual contribution and total matched the verified table. Wording is checked separately."],
    ["gap","Full gap","The loss figures match the table and the wording check found an explanation of how the groups contribute."]);
  const available=(r,a,k)=>checks?.[r.id]?.[a.trial]?.[k]??a[k];
  function paint(){
    if(!data)return;
    const {run:r,before:b}=data,rows=filter(r);
    $("#gv-current").selectedOptions[0].textContent=guidanceCaption(r);
    const controls=checks?[...stages,...answers]:stages;
    const title=controls.find(([k])=>k===selected);
    const count=(record,k)=>filter(record).filter(a=>available(record,a,k)===true).length;
    function gaps(rec,caption){
      const t=rec.view?.tasks;
      const reasons=new Set([t?.ended,...rec.settings.conditions.filter(c=>!method||method===c).map(c=>t?.conditions?.[c]?.reason),
        ...(t?.skipped||[]).filter(x=>!method||method===x.condition).map(x=>x.reason)].filter(Boolean));
      if(!reasons.size&&filter(rec).length)return "";
      return html`<p class="callout">${caption} · ${filter(rec).length?"Some attempts unavailable":active(rec)?"Waiting for attempts":"No attempts started"}${reasons.size?" · "+[...reasons].map(label).join(", "):""}</p>`;
    }
    const bar=(rec,k,caption)=>{
      const n=count(rec,k), all=filter(rec).length;
      if(!all||["gap","losses"].includes(k)&&!gapRun(rec))return html`<span class="gv-bar">Unavailable</span>`;
      return html`<span class="gv-bar"><progress aria-label="${caption}" value="${n}" max="${all||1}"></progress><b>${n} / ${all}</b></span>`;
    };
    const group=(number,name,items)=>html`<section class="gv-stage panel"><div class="row"><span class="k">${number}</span><h2>${name}</h2></div>
      ${items.map(([k,caption])=>html`<button class="gv-signal" data-stage="${k}" aria-pressed="${k===selected}"><span>${caption}</span>
        ${bar(r,k,caption+" current")}${b?bar(b,k,caption+" baseline"):""}</button>`)}</section>`;
    $("#gv-state").textContent=label(r.state)+" · "+rows.length+" started";
    $("#gv-private").disabled=r.state!=="finished"||!r.manualCount;
    $("#gv-private").textContent=checks?"Hide answer checks":"Check answers privately";
    const target=$("#gv-content"),focused=document.activeElement?.dataset?.stage;
    put(target,html`<div class="gv-banner panel"><div><div class="k">${r.platform?.toUpperCase()} · amount_usd</div><h2>${metadataLabel(r)}</h2>
      <p class="note">${r.settings.model} · ${r.platform==="ckan"?"DataStore field notes":"DKAN data dictionary"} · ${rows.filter(x=>x.clipped).length} attempts with clipped notes</p></div>
      <div class="gv-key"><strong>● Current · ${short(r.id)}</strong>${b?html`<span>● Baseline · ${metadataLabel(b)}</span>`:""}</div></div>
      ${r.error?html`<p class="callout warn">${r.error}</p>`:""}
      ${gaps(r,"Current")}${b?gaps(b,"Baseline"):""}
      ${checks&&b&&gapRun(r)!==gapRun(b)?html`<p class="callout">Only one run required a full gap explanation. Compare evidence and calculation separately. The combined checks use different criteria.</p>`:""}
      ${b&&gapRun(r)&&gapRun(b)&&r.manualPrompt&&b.manualPrompt&&r.manualPrompt.split("/").at(-1)!==b.manualPrompt.split("/").at(-1)?
        html`<p class="callout">These runs used different checker versions. A change in wording checks can affect the verdict even when the answer stays the same.</p>`:""}
      <div class="gv-grid">${group("01","Discovery",stages.slice(0,3))}${group("02","Delivery",stages.slice(3,7))}${group("03","Action",stages.slice(7))}</div>
      ${checks?html`<section class="panel gv-stage space"><div class="row"><span class="k">04</span><h2>Answer checks</h2></div>
        <div class="gv-answers">${answers.map(([k,caption])=>html`<button class="gv-signal" data-stage="${k}" aria-pressed="${k===selected}">${caption}${bar(r,k,caption+" current")}${b?bar(b,k,caption+" baseline"):""}</button>`)}</div>
        <p class="note">Checked ${rows.filter(a=>checks[r.id]?.[a.trial]).length} of ${rows.length} started attempts${b?" · Baseline "+filter(b).filter(a=>checks[b.id]?.[a.trial]).length+" of "+filter(b).length:""}. Missing or masked replies receive no credit. Check the explanation manually even when the calculation passes.</p></section>`:
        html`<p class="note">Select a measure to inspect attempts. Delivery cannot establish why a model acted. ${active(r)?"Check answers privately after the run finishes.":r.manualCount?"Answer checks stay private.":"No reviewable answers."}</p>`}
      <div class="panel pad space"><h2>${title[1]}</h2><p class="sub">${title[2]}</p>
      ${[r,b].filter(Boolean).map(rec=>html`<div class="gv-attempts"><b>${rec===r?"Current":"Baseline"}</b>
        ${filter(rec).map(a=>{
          const value=available(rec,a,selected),review=rec.state==="finished"&&rec.view.tasks?.trials[a.trial-1]?.reason==="manual-review";
          return html`<a class="tag ${value?"good":""}" href="${review?"#evidence/"+rec.id+"/"+a.trial:"#run/"+rec.id}">${value?"✓":value===false?"−":"?"} Q${a.question} · ${methodName(a.condition)} ${a.attempt} →</a>`;
        })}</div>`)}
      <p class="note">✓ Observed &nbsp; − Not observed &nbsp; ? Unavailable · Open an attempt to review its evidence.</p></div>`);
    target.querySelectorAll("[data-stage]").forEach(el=>on(el,()=>{selected=el.dataset.stage;paint()}));
    if(focused)target.querySelector('[data-stage="'+focused+'"]')?.focus({preventScroll:true});
  }
  $("#gv-methods").querySelectorAll("button").forEach(el=>on(el,()=>{
    method=el.dataset.condition;
    $("#gv-methods").querySelectorAll("button").forEach(b=>b.setAttribute("aria-pressed",b===el));
    paint();
  }));
  on($("#gv-private"),async()=>{
    if(checks){checks=null;selected="verified";paint();return}
    const btn=$("#gv-private");btn.disabled=true;
    try{
      const pairs=await Promise.all([initial,prior].filter(Boolean).map(async r=>[r.id,(await api("guidanceReview",{id:r.id})).checks]));
      if(my!==epoch)return;
      checks=Object.fromEntries(pairs);selected="passed";paint();
    }finally{btn.disabled=false}
  });
  async function refresh(){
    const result=await api("read",{id:initial.id,baseline:prior?.id||"",cursor:data?.run.seq??-1});
    if(my!==epoch)return;
    if(result.run){data=result;paint()}
    if(active(data.run))timer=setTimeout(()=>refresh().catch(error),1400);
  }
  await refresh();
}

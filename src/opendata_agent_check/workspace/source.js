"use strict";

const sourceMetrics = {source:"Target chosen",receipt:"Target count delivered",factual:"Correct count",
  format:"Required format",supported:"Supported answer"};

async function sourceSetup(id, my, copy=null){
  const {run}=await api("read",{id});
  if(my!==epoch)return;
  const sel=run.selection, s=copy?.settings;
  if(!sel?.targeted)throw Error("Use a finished targeted scan.");
  const pool=sel.items.flatMap(x=>x.selected.map(rid=>({rid, dataset:sel.titles[x.handle]||x.handle,
    table:x.labels[x.resources.indexOf(rid)]||rid})));
  const valid=pool.length>=2&&pool.length<=8&&sel.items.filter(x=>x.selected.length).length>=2;
  put(page,html`${heading("Independent source choice")}
    <div class="row"><h1>Can an agent find the right table?</h1><a class="btn right" href="#run/${id}">Source scan ${short(id)}</a></div>
    <p class="sub wrap">${run.settings.url} · A curated catalogue of ${pool.length} resources</p>
    ${!valid?html`<section class="panel pad"><h2>Choose competing sources</h2>
      <p>Select 2–8 readable tables across at least two datasets. Include plausible alternatives for the same question.</p>
      <a class="btn primary" href="#new/${id}/select">Change selection →</a></section>`:html`
    <form class="split setup" id="source-test">
      <section class="panel pad">
        ${section("01 / Private answer key")}
        <h2>Which table answers the question?</h2>
        <p class="sub">Choose the target. The model sees numbered cards. You can balance their positions across repeats.</p>
        ${pool.map(({rid,dataset,table})=>html`<label class="pick-option">
          <input name="choice" type="radio" required value="${rid}" ${s?.resource===rid?"checked":""}>
          <span class="wrap">${dataset} · ${table}<small class="mono">${rid}</small></span></label>`)}
        <div class="line"></div>${section("02 / Public question")}
        <label class="space">Business question<input id="business" required minlength="8" maxlength="200"
          placeholder="How many ridership records were published for 2026?" value="${s?.question||""}"></label>
        <p class="note">Ask for the total number of records in one whole table. Check that the question has one clear answer and contains no IDs, filters, answer hints or private details.</p>
        <label class="space">Interaction method<select id="source-method">
          <option value="text">Text · catalogue keyword and JSON read</option>
          <option value="structured">Structured · catalogue and read functions</option>
        </select></label>
        <p class="note" id="source-method-note" aria-live="polite"></p>
        <label class="space">Catalogue order<select id="source-order">
          <option value="0">Shuffle · fresh random order</option>
          ${pool.map((x,i)=>html`<option value="${i+1}">Rotate · start with card ${i+1}</option>`)}</select></label>
        <p class="note">For a repeated title study, test every starting position. Rotations request temperature zero and seed 41.</p>
        <div class="options"><label>Model<select id="source-model">${index.models.map(m=>html`<option value="${m}">${m==="scripted"?"Scripted · first card":m}</option>`)}</select></label>
          <label>Request limit<input id="source-budget" type="number" min="1" max="200" value="${s?.budget??120}" required></label>
          <label>Interval (s)<input id="source-interval" type="number" min="0" max="30" value="${s?.interval??run.settings.interval}" required></label></div>
      </section>
      <aside class="panel pad">${section("03 / Trial protocol")}
        <h2>One choice, one answer</h2>
        <p>PortalScope reads every selected table before the trial. If verification fails, no model request is sent.</p>
        ${kv("Start","Portal URL + question")}${kv("Catalogue","On request")}${kv("Evidence","Chosen row count")}${kv("Chance of guessing the source","1 in "+pool.length)}
        <p class="callout" id="source-script">The control chooses the first card and copies its count. No model is called.</p>
        <label id="source-disclose" class="callout" hidden><input id="source-consent" type="checkbox">
          Send the portal URL, question, public dataset and resource labels, description excerpts and one count to the selected local model on port 1234. Up to three requests, 2,048 reply tokens each.</label>
        <p class="note">Study files contain your question and private target ID. Share the report instead.</p>
        <div class="row"><button id="source-go" class="primary">Test source choice →</button></div>
      </aside>
    </form>`}`);
  if(!valid)return;
  const model=$("#source-model"), consent=$("#source-consent"), button=$("#source-go");
  if(s&&index.models.includes(s.model))model.value=s.model;
  $("#source-order").value=String(s?.rotation||0);
  const method=$("#source-method");
  method.value=s?.method||"text";
  function update(){
    $("#source-method-note").textContent=method.value==="structured"?"The model requests the catalogue and chooses a numbered table through two separate functions. The final answer is JSON. Requires tool support.":"The model types CATALOGUE, then submits a numbered JSON read and a JSON answer.";
    const real=model.value!=="scripted";
    $("#source-script").hidden=real;
    $("#source-disclose").hidden=!real;
    consent.required=real;
    consent.checked=false;
  }
  $("#source-test").oninput=e=>{if(e.target!==consent)update()};
  update();
  function step(){
    const choice=$('input[name="choice"]:checked');
    if(!choice)throw Error("Select the private target.");
    return {op:"find-source",method:method.value,rotation:+$("#source-order").value,source:id,resource:choice.value,model:model.value,question:$("#business").value,
      interval:+$("#source-interval").value,budget:+$("#source-budget").value};
  }
  planButton(button,()=>({step:step()}));
  const launch=nonce();
  form($("#source-test"),async()=>{
    button.disabled=true;
    try{
      const approved=consent.checked;
      const {plan}=await api("studyPlan",{step:step()});
      if(my!==epoch)return;
      const {op,...values}=plan.steps[0];
      const result=await api("findSource",{...values,consent:approved,nonce:launch});
      if(my===epoch)go("run/"+result.id);
    }finally{button.disabled=false}
  });
}

async function sourceDetail(id, baseline, my){
  const {run:r,delta,before}=await api("read",{id,baseline});
  if(my!==epoch)return;
  const s=r.settings,v=r.view||{},finished=r.state==="finished";
  const verdict=finished?(r.catalogueIssue?"Catalogue access failed":v.score.supported?"Supported answer":v.score.factual&&!v.score.receipt?"Correct count without target evidence":
    v.score.factual?"Correct count, wrong format":"Unsupported answer"):active(r)?"Testing source choice":v.started?"Incomplete trial":"Trial did not start";
  const yes=b=>html`<b class="${b?"ok":"warn"}">${b?"Yes":"No"}</b>`;
  const milestones=finished?[
    ["Valid catalogue request",v.stage!=="start"],
    ["Valid read",v.delivered],
    ["Target evidence",v.score.receipt],
    ["Supported answer",v.score.supported]
  ]:[];
  put(page,html`<div class="row">${heading("Source choice / "+short(id))}${runStatus(r)}</div>
    <div class="row"><h1>${verdict}</h1><div class="row right">
    ${active(r)?html`<button id="source-stop">Stop test</button>`:html`
      <button class="link" id="source-edit">Name or pin</button>
      ${byId(s.source)?.state==="finished"?html`<a class="btn" href="#new/${id}">Rerun</a>`:""}
      <button class="primary" id="source-report">Report</button>`}</div></div>
    <p class="sub wrap">${s.model==="scripted"?"Scripted first-card control":s.model} · ${site(r)} · ${date(r.started)}</p>
    <section class="panel pad"><div class="row"><h2 class="wrap">${s.question}</h2>
      ${byId(s.source)?html`<a class="right" href="#run/${s.source}">Source scan →</a>`:""}</div>
      <p class="note">${s.method==="structured"?"Structured functions":"Text protocol"} · ${s.rotation?"Rotation "+s.rotation:"Shuffled catalogue"} · ${v.written||0} model request${v.written===1?"":"s"} sent · ${r.requests.length} portal requests
      ${s.model==="scripted"?" · No model inference":v.usageMissing?" · Incomplete token usage":" · "+(v.tokens||0)+" reported tokens"}</p>
      ${r.error?html`<p class="warn">${r.error}</p>`:""}
      ${active(r)?html`<p role="status">${r.activity||"Queued"}</p>`:""}</section>
    ${finished?html`<ol class="source-steps space" aria-label="Source test stages">
      ${milestones.map(([label,ok],i)=>html`<li class="${ok?"passed":"missed"}"><span>${i+1} · ${label}</span>
        <strong>${ok?"Yes":"No"}</strong></li>`)}
    </ol>
    ${r.catalogueIssue?html`<p class="callout" id="catalogue-issue"><strong>Dataset titles were not shown.</strong>
      ${r.catalogueIssue.message} Check catalogue access before changing titles.</p>`:""}
    ${v.outcome==="length"&&!r.catalogueIssue?html`<p class="callout">The response reached the token limit.</p>`:""}
    <div class="split space">
    <section class="panel pad" id="source-receipt">${section("01 / Source choice")}
      <h2>${v.chosen?"Card "+v.chosen+" chosen":"No valid selection"}</h2>
      <p class="note">${v.stage==="start"?"Cards below are for your review only.":"Catalogue request accepted. Random choice has a 1 in "+v.size+" chance of selecting the target."}</p>
      ${v.records.map(({card,rows},i)=>html`<div class="chosen-item">
        <div class="row"><b class="wrap">${i+1}. ${card.dataset} · ${card.table}</b>
        ${v.target===i+1?html`<span class="tag on">Target</span>`:""}${v.chosen===i+1?html`<span class="tag">Chosen</span>`:""}</div>
        <p class="note wrap">${card.description}</p><span class="mono">${rows} rows · ${v.delivered&&v.chosen===i+1?"Delivered":"Withheld"}</span></div>`)}
      <p class="note">Private review shows all verified counts. Only the chosen count can reach the final turn.</p></section>
    <section class="panel pad">${section("02 / Evidence and answer")}
      <h2>What held up?</h2>
      ${v.collision?html`<p class="callout">Another table has the same count. The number alone cannot establish which source was used.</p>`:""}
      <table><thead><tr><th>Measure</th>${before?html`<th>Baseline · ${before.settings.method||"text"}</th>`:""}<th>This run · ${s.method||"text"}</th></tr></thead>
      <tbody>${Object.entries(sourceMetrics).map(([k,name])=>html`<tr><td>${name}</td>${before?html`<td>${yes(before.view.score[k])}</td>`:""}<td>${yes(v.score[k])}</td></tr>`)}</tbody></table>
      ${delta?html`<p class="callout">${delta.comparable?"Same pool · "+delta.changed.length+" measures changed"+(delta.orderChanged?" · Card order changed. Position may explain the difference.":""):"Unmatched · "+delta.why.join(". ")}</p>`:""}
      <p class="note">A supported answer requires the target, its count, the correct number and the requested JSON format. One trial cannot show the effect of a portal change.</p>
      ${r.publisher?html`<div class="line"></div><h3>Publisher optimization · Title effect untested</h3>
      <p class="sub">${r.publisher.message}</p><a href="#impact">Review matched title tests →</a>`:""}
      <a href="#compare">Compare runs →</a></section></div>`:""}`);
  if(active(r)){
    on($("#source-stop"),()=>api("stop",{id}));
    timer=setTimeout(()=>sourceDetail(id,baseline,my).catch(error),1000);
  }else{
    $("#host").textContent="● Local workspace";
    on($("#source-edit"),()=>edit(r));
    on($("#source-report"),()=>preview({id,baseline:finished?baseline:""}));
    if(byId(s.source)?.state==="finished")planButton($("#source-report"),()=>({id}));
  }
}

// The server supplies matched denominators, pair counts and guidance to all clients.
function discoveryPanel(group, index){
  const d=group.edit.discovery;
  const title=html`${index+1} · ${group.platform.toUpperCase()} · ${group.model} · ${group.method}`;
  if(!d)return html`<div class="panel pad space"><h3>${title}</h3>
    <p class="note">Discovery details unavailable. Check matching, receipt stages and target positions.</p></div>`;
  const rate=v=>v.shown?v.chosen+"/"+v.shown:"Not shown";
  const pool=(x)=>html`<div class="discovery-breakdown">
    <div><h3>Where attempts ended</h3>
    ${[["Before titles",x.beforeEntry],["No valid read",x.noRead],["Wrong table",x.wrongTable],
      ["Unsupported after target read",x.answerMiss],["Supported",x.supported]].map(([name,count])=>html`
      <div class="stage-total"><span>${name}</span><b>${count}</b></div>`)}
    <p class="note">All ${x.assigned} assigned attempts</p></div>
    <div><h3>Target chosen when shown</h3>
    ${Object.entries(x.positions).filter(([,v])=>v.assigned).map(([key,v])=>html`
      <div class="stage-total"><span>${label(key)}</span><b>${rate(v)}</b></div>
      ${v.shown?html`<meter aria-label="${label(key)} target choices" min="0" max="${v.shown}" value="${v.chosen}"></meter>`:""}
      <span class="note">${v.assigned} assigned${v.shown?" · A "+rate(v.reference)+" · B "+rate(v.comparison):""}</span>`)}
    </div><div><h3>Same position</h3>
    ${x.pairs.map((p,i)=>html`<div class="stage-total"><span>B${i+1} vs A${i+1}</span><b>${p.shownBoth} / ${p.assigned} pairs</b></div>
      <p class="note">${p.shownBoth?html`Both shown · ${p.gained} gained support · ${p.lost} lost`:"No shared exposure"}</p>`)}
    </div></div>`;
  return html`<section class="panel pad space discovery-diagnostic">
    <div class="k">${title}</div><p class="sub">${d.guidance}</p>
    ${pool(d)}
    <details><summary>Unchanged control · Same titles in all ${group.control.assigned} attempts</summary>
      <p class="note">${group.control.discovery.guidance}</p>${pool(group.control.discovery)}</details>
  </section>`;
}

// Build a local, non-authorizing impact manifest or inspect an existing one.
function impactSetup(my){
  const candidates=sorted().filter(r=>r.kind==="source"&&r.settings.rotation);
  const stages=["A1","B1","B2","A2"];
  put(page,html`<div class="k"><a href="#compare">Compare</a> &nbsp; / &nbsp; Publisher decision</div>
    <div class="row"><h1>Did the title change help?</h1><a class="btn right" href="#reports">Saved reports →</a></div>
    <p class="sub">Compare two original and two edited blocks with a separate unchanged pool. Uses saved source tests only.</p>
    <div class="panel pad space"><form class="row" id="impact-import">
      <label class="grow">Open an impact manifest<input required type="file" accept=".json" id="impact-file"></label>
      <button class="primary">Review comparison</button></form>
      <p class="note">Private JSON · up to 64 KiB. No portal requests or model calls. A manifest can include multiple models and sites.</p>
    </div>
    <details class="panel pad space" id="impact-builder"><summary>Build a comparison from saved runs · ${candidates.length} rotation tests</summary>
      <form id="impact-manual">
        <p class="sub">Use one model, site and interaction method. Assign one run per position and block in A1, B1, B2, A2 order. For the control, use different datasets throughout with no title edits.</p>
        <div class="row"><label>Interaction method<select id="impact-method"><option value="text">Text</option>
          <option value="structured">Structured</option></select></label>
        <label>Cards in each pool<select id="impact-count">${[2,3,4,5,6,7,8].map(n=>html`<option>${n}</option>`)}</select></label>
        <button type="button" id="add-title">Add title change</button></div>
        <div id="impact-titles"></div><div id="impact-slots"></div>
        <div class="row space"><button class="primary">Review selected runs</button><button type="button" id="save-manifest">Export private manifest</button></div>
      </form>
    </details>
    <div class="space" id="impact-results" tabindex="-1" aria-live="polite"></div>`);
  const count=$("#impact-count");
  function addTitle(){
    const line=document.createElement("div");
    line.className="row space";
    put(line,html`<label class="grow">Original dataset title<input required maxlength="200"></label>
      <label class="grow">Exact replacement<input required maxlength="200"></label><button type="button">Remove</button>`);
    line.querySelector("button").onclick=()=>line.remove();
    $("#impact-titles").append(line);
  }
  function slots(){
    put($("#impact-slots"),html`${["edit","control"].map(arm=>html`<h3>${arm==="edit"?"Title test":"Unchanged control"}</h3>
      ${Array.from({length:+count.value},(_,i)=>html`<fieldset class="impact-rotation"><legend>Rotation ${i+1}</legend>
        ${stages.map((b,j)=>html`<label>${b}<select id="${arm}-${i}-${j}"><option value="">Missing</option>
          ${options(candidates.filter(r=>r.settings.rotation===i+1&&(r.settings.method||"text")===$("#impact-method").value))}</select></label>`)}
      </fieldset>`)}
    `)}`);
  }
  function manifest(){
    const titles=Array.from($("#impact-titles").children,x=>Array.from(x.querySelectorAll("input"),t=>t.value));
    const pool=arm=>Array.from({length:+count.value},(_,i)=>stages.map((_,j)=>$("#"+arm+"-"+i+"-"+j).value));
    return JSON.stringify({format:"portalscope/impact/1",titles,groups:[{edit:pool("edit"),control:pool("control")}]},null,2);
  }
  count.onchange=slots;
  $("#impact-method").onchange=slots;
  on($("#add-title"),addTitle);addTitle();slots();
  on($("#save-manifest"),()=>{
    const a=document.createElement("a");
    a.href=URL.createObjectURL(new Blob([manifest()],{type:"application/json"}));a.download="private-impact.json";a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),30000);
  });
  form($("#impact-manual"),()=>assess(manifest()));
  form($("#impact-import"),async()=>{
    const file=$("#impact-file").files[0];
    if(!file||file.size>65536)throw Error("Choose a JSON file up to 64 KiB.");
    await assess(await file.text());
  });
  async function assess(file){
    const dest=$("#impact-results");
    dest.replaceChildren();say();
    const {assessment,markdown}=await api("sourceImpact",{file});
    if(my!==epoch)return;
    const decisions={benefit:"Positive pattern",harm:"Potential regression",inconclusive:"Inconclusive",control:"Scripted control",incomparable:"Unmatched"};
    function context(g){
      if(g.issues.length)return g.issues.join(" · ");
      const m=g.edit.metrics;
      if(m.catalogue.totals.every(n=>n===0))return "No valid catalogue request. The titles were never shown.";
      if(m.supported.totals.every(n=>n===g.size))return "Every answer supported. No room to improve.";
      return "";
    }
    put(dest,html`<div class="row"><h2>${decisions[assessment.decision]}</h2><button class="primary right" id="save-impact">Save & open report</button></div>
      <p class="note">Selected groups only · ${assessment.titleCount} title changes. A1 and A2 are original. B1 and B2 are edited.</p>
      <div class="panel scroll space"><table id="impact-matrix"><thead><tr><th>Platform / model</th>${stages.map(b=>html`<th>${b}</th>`)}<th>Decision</th></tr></thead>
      <tbody>${assessment.groups.map(g=>html`<tr><td>${g.platform.toUpperCase()} · ${g.model} · ${g.method}<p class="note">Supported answers</p><p class="note">Unchanged control · ${g.control.metrics.supported.totals.reduce((a,b)=>a+b,0)}/${g.control.assigned}</p></td>
      ${g.edit.metrics.supported.totals.map(n=>html`<td>${n}/${g.size}</td>`)}
      <td>${decisions[g.decision]}<p class="note">${context(g)}</p></td></tr>`)}</tbody></table></div>
      <h2 class="space">Discovery by catalogue position</h2>
      <p class="note">Positions refer to the target card across all four blocks. Rotations also move competing tables.
        Same-position gains and losses include only pairs that saw both catalogues. All assigned attempts count toward the decision.</p>
      ${assessment.groups.map(discoveryPanel)}
      <details class="panel pad space"><summary>Full publisher decision report</summary>${reportBody(markdown)}</details>`);
    on($("#save-impact"),async()=>{
      const {report_id}=await api("sourceImpact",{file,persist:true});
      if(my===epoch)await preview({id:report_id},true);
    });
    dest.focus();
  }
}

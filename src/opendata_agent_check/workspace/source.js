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
  const verdict=finished?(r.sourceResult||(v.score.supported?"Supported answer":"Review source evidence")):active(r)?"Testing source choice":v.started?"Incomplete trial":"Trial did not start";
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

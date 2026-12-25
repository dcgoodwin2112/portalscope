"use strict";

function gradingName(q){
  const g=q.grading;
  if(!g)return label(q.template);
  if(g.mode==="manual")return "Manual review";
  return {number:"Exact number",text:"Text match","grouped-counts":"Grouped counts · "+(g.format==="json"?"JSON":"Answer line")}[g.rule];
}
function provenance(q){
  const g=q.grading;
  if(!g)return html`<span class="tag on">Portal verified</span>`;
  if(g.mode==="manual")return html`<span class="tag">Manual review</span> <span class="note">Excluded from accuracy</span>`;
  return html`<span class="tag supplied">User-supplied</span> <span class="note">${g.author} · ${g.source} · Reviewed ${g.reviewed}</span>`;
}

async function gradingEditor(source,bulk,my){
  const {run}=await api("read",{id:source});
  if(my!==epoch)return;
  const tables=new Map();
  for(const q of run.view.questions){
    const f=q.fields;
    tables.set(JSON.stringify([f.dataset_id,f.table_id]),f);
  }
  const fields=[...tables.values()],first=fields[0];
  const now=new Date(),day=new Date(now.getTime()-now.getTimezoneOffset()*60000).toISOString().slice(0,10);
  const binding={dataset:first.dataset_id,table:first.table_id};
  const format="portalscope/grading/1";
  const template=JSON.stringify({format,questions:[
    {...binding,question:"Which office publishes this dataset?",kind:"text",answer:"Replace this example",
      author:"Review team",source:"Publication register",reviewed:day},
    {...binding,question:"What are the limitations of this table?",kind:"manual"}]},null,2);
  put(page,html`${heading("Agent tests / "+short(source))}
    <div class="row"><h1>${bulk?"Import private answers":"Set the grading rule"}</h1>
    <a class="right" href="#run/${source}">← Review questions</a></div>
    <p>${run.platform.toUpperCase()} · ${run.settings.url} · ${run.questionCount} questions</p>
    <div class="row space"><a class="btn" href="#${bulk?"import":"build"}/${source}">Portal verification</a>
      <a class="btn ${bulk?"":"on"}" href="#grading/${source}">One question</a>
      <a class="btn ${bulk?"on":""}" href="#grading/${source}/bulk">Private batch</a></div>
    <div class="split builder" id="grade-input">
     <section class="panel pad">
      ${bulk?html`${section("Private JSON · This workspace only")}<h2 class="sub">Choose a grading file</h2>
        <p class="sub">Up to 15 questions, 32 KiB, UTF-8 JSON. Review public labels before saving. Keep the original file private.</p>
        <label class="space">JSON file<input id="key-file" type="file" accept=".json,application/json"></label>
        <button class="sub link" id="key-template">Download template ↓</button>
        <details><summary>Available dataset and table IDs</summary>${fields.map(f=>html`<p class="sub">${f.table}</p><p class="mono">${f.dataset_id} / ${f.table_id}</p>`)}</details>`:
        html`<form id="key-form" autocomplete="off">
        <fieldset id="key-controls"><h2>1 &nbsp; Describe the question</h2>
        <label class="space">Dataset / table<select id="key-table">${fields.map((f,i)=>html`<option value="${i}">${f.dataset||f.dataset_id} / ${f.table||f.table_id}</option>`)}</select></label>
        <p class="note mono" id="key-binding"></p>
        <div class="measure space">
          <label>Grading rule<select id="grading-rule"><option value="number">Exact number</option><option value="text">Text match</option>
            <option value="grouped-counts">Grouped counts</option><option value="manual">Manual review</option></select></label>
          <label>Field <span id="optional" class="note">(optional)</span><input id="key-column" maxlength="80"></label>
        </div>
        <label class="space">Question wording<input id="key-question" required maxlength="300" placeholder="Ask one question about this table"></label>
        <div id="key-group" hidden>
          <label class="sub">Category labels in answer order, one per line<textarea rows="4" id="key-categories" maxlength="972"></textarea></label>
          <label class="sub">Answer format<select id="key-format"><option value="line">Ordered counts</option><option value="json">JSON object</option></select></label>
        </div>
        <div id="key-required">
          <div class="line"></div><h2>2 &nbsp; Supply a private reference</h2>
          <label class="sub">Answer<input id="key-answer" type="password" autocomplete="new-password" maxlength="300" spellcheck="false"></label>
          <label class="note"><input type="checkbox" id="unmask">Show while editing</label>
          <p class="note" id="key-hint"></p>
          <div class="line"></div><h2>3 &nbsp; Record the source</h2>
          <p class="note">These labels appear in results and reports. Keep answers and confidential details out of them.</p>
          <div class="measure sub">
            <label>Supplied by<input id="key-author" maxlength="80" placeholder="Team or name"></label>
            <label>Reviewed on<input id="key-date" type="date" value="${day}"></label>
          </div>
          <label class="sub">Source label<input id="key-source" maxlength="80" placeholder="Approved ledger, FY 2025"></label>
        </div>
        <button id="key-preview" class="primary space">Review question →</button></fieldset>
        </form>`}
     </section>
     <aside class="panel pad preview">${section("Grading source")}
      <div id="key-info"></div>
      <div class="line"></div><p>Preview stays on this computer. It does not call the portal or a model.</p>
      <p class="sub">Each saved copy owns its keys. Delete every copy to remove all keys. Raw traces are disabled for these tests.</p>
      ${bulk?html`<pre class="mono space">${template}</pre>
        <p class="note">Use number, text, grouped-counts or manual. For grouped counts include column, categories, format (line or json) and space-separated counts in label order.</p>`:""}
     </aside>
    </div>
    <section id="key-review" hidden></section>
    <p id="key-error" class="warn space" role="alert"></p>`);
  const input=$("#grade-input"),review=$("#key-review"),problem=$("#key-error"),info=$("#key-info");
  let expiry,staged;
  function clear(){
    clearTimeout(expiry);
    staged=null;
    review.replaceChildren();
    review.hidden=true;
    input.hidden=false;
    if(!bulk){
      $("#key-answer",input).value="";
      $("#key-answer",input).type="password";
      $("#unmask",input).checked=false;
    }
  }
  window.addEventListener("hashchange",clear,{once:true});
  function show(data){
    clear();
    staged=data.id;
    const saveId=nonce();
    const valid=data.rows.filter(r=>r.question);
    if(!valid.length&&!bulk){problem.textContent=data.rows[0].error;return}
    input.hidden=true;
    review.hidden=false;
    put(review,html`<div class="panel pad space">
      <div class="row"><h2>${valid.length} of ${data.rows.length} ready</h2>
        <button id="key-back" class="link right">${bulk?"Choose another file":"Edit question"}</button>
        <button class="primary" id="key-save">Save as new set →</button></div>
      <p class="sub" id="key-summary" role="status"></p>
      <p class="note">Check wording, public labels and scoring. Supplied answers are private and have not been verified against the portal. Preview expires in ten minutes.</p></div>
      ${data.rows.map(r=>html`<section class="panel pad batch-row">
        ${r.error?html`<p class="warn">Row ${r.number} · ${r.error}</p>`:
        html`<div class="row"><label><input type="checkbox" value="${r.question.id}">Row ${r.number} · ${gradingName(r.question)}</label>
          ${provenance(r.question)}</div>${questionText(r.question)}
          <details><summary>Exact question before guidance</summary><pre class="mono">${r.prompt}</pre></details>`}
      </section>`)}`);
    const save=$("#key-save"),boxes=[...review.querySelectorAll("input")];
    const selected=()=>boxes.filter(b=>b.checked).map(b=>b.value);
    function update(){
      save.disabled=!selected().length||selected().length>data.capacity;
      $("#key-summary").textContent=selected().length+" selected · "+data.capacity+" spaces available";
    }
    boxes.forEach((box,i)=>{box.checked=i<data.capacity;box.onchange=update});
    update();
    on($("#key-back"),()=>{clear();problem.textContent=bulk?"":"Enter the private answer again if needed."});
    on(save,async()=>{
      save.disabled=true;
      try{
        const result=await api("saveQuestion",{nonce:saveId,id:data.id,selected:selected()});
        if(my===epoch&&staged===data.id)go("run/"+result.id);
      }finally{save.disabled=false}
    });
    if(valid.length)expiry=setTimeout(()=>{if(my===epoch){clear();problem.textContent="Preview expired. Enter the answer or choose the file again."}},data.remainingMs);
    (save.disabled?$("#key-back"):save).focus();
  }
  async function stage(raw){
    problem.textContent="";
    const control=bulk?$("#key-file"):$("#key-controls");
    control.disabled=true;
    try{
      const result=await api("stageGrading",{source,nonce:nonce(),file:raw});
      if(my===epoch)show(result);
    }catch(e){problem.textContent=e.message}
    finally{control.disabled=false}
  }
  if(bulk){
    put(info,html`<h2 class="sub">User-supplied or manual</h2><p class="sub">Each row has its own rule. A privately supplied key is never sent as part of the prompt. Manual items stay outside automated accuracy.</p>`);
    on($("#key-template"),()=>{
      const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([template],{type:"application/json"}));
      a.download="portalscope-grading.json";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
    });
    const picker=$("#key-file");
    picker.onchange=async()=>{
      const f=picker.files[0];picker.value="";
      if(!f)return;
      if(f.size>32768){problem.textContent="Choose a file up to 32 KiB.";return}
      try{
        const raw=new TextDecoder("utf-8",{fatal:true}).decode(await f.arrayBuffer());
        if(my===epoch)await stage(raw);
      }catch{problem.textContent="Use a readable UTF-8 JSON file."}
    };
    return;
  }
  const rule=$("#grading-rule"),answer=$("#key-answer"),table=$("#key-table"),column=$("#key-column");
  function update(){
    const grouped=rule.value==="grouped-counts",manual=rule.value==="manual",f=fields[+table.value];
    $("#key-binding").textContent=f.dataset_id+" / "+f.table_id;
    $("#key-group").hidden=!grouped;
    $("#key-required").hidden=manual;
    $("#key-required").querySelectorAll("input").forEach(el=>el.required=!manual&&el.type!=="checkbox");
    $("#key-categories").required=column.required=grouped;
    $("#optional").hidden=grouped;
    answer.value="";answer.type="password";$("#unmask").checked=false;
    $("#key-hint").textContent=grouped?"One nonnegative count per category, separated by spaces, in label order.":
      rule.value==="number"?"Use a decimal number without commas or currency. No tolerance is applied.":"Case, spacing and one pair of surrounding quotes are normalized.";
    put(info,manual?html`<h2 class="sub">Review the agent’s reply</h2><p class="sub">No answer key is needed. The agent is asked to explain what it verified and what remains uncertain. A redacted reply is saved privately with the run. Open the attempt in Journey to review it. Decisions stay outside accuracy totals.</p>`:
      html`<h2 class="sub">User-supplied answer</h2><p class="sub">The grader trusts this reference until you create a new version. Your wording and table fields go to the agent. The answer stays in a private file with the question set.</p>`);
  }
  rule.onchange=update;
  table.onchange=()=>{column.value=$("#key-question").value=$("#key-categories").value="";update()};
  $("#unmask").onchange=e=>{answer.type=e.target.checked?"text":"password"};
  update();
  form($("#key-form"),async()=>{
    const f=fields[+table.value];
    const entry={table:f.table_id,dataset:f.dataset_id,question:$("#key-question").value.trim(),kind:rule.value,column:column.value.trim()};
    if(rule.value!=="manual")Object.assign(entry,{answer:answer.value,author:$("#key-author").value.trim(),
      source:$("#key-source").value.trim(),reviewed:$("#key-date").value});
    if(rule.value==="grouped-counts")Object.assign(entry,{categories:$("#key-categories").value.split(/\r?\n/).map(v=>v.trim()),format:$("#key-format").value});
    await stage(JSON.stringify({format,questions:[entry]}));
  });
}

function reviewControls(r,trial){
  if(r.state!=="finished"||trial?.reason!=="manual-review")return "";
  const number=r.view.tasks.trials.indexOf(trial)+1;
  const state=r.view.reviews?.[number]||"pending";
  const evidence=r.reviewEvidence?.[number]||"unknown";
  const status={provided:"Verified summary supplied",delivered:"Portal data delivered","no-call":"No tool call",
    "no-data":"No data returned","not-delivered":"Data did not reach the agent",unknown:"Delivery unknown"};
  return html`<div class="callout manual" data-run="${r.id}" data-trial="${number}">
    <div class="row"><b>Manual review · ${label(state)}</b><button class="link reveal-review">Review reply</button></div>
    ${r.view.cliReviews?.[number]?html`<p class="note">CLI assessment · ${label(r.view.cliReviews[number].decision)} · Excluded from human reviews and grades</p>`:""}
    <p class="note">${r.settings.evidence?"Grant evidence · "+proofTitle(r.settings.evidence):r.view.tasks.manual_prompt?"Explanation requested":"Original short-answer prompt"}</p>
    <p class="evidence ${["provided","delivered"].includes(evidence)?"received":""}">${status[evidence]}</p>
    <p class="note">${evidence==="provided"?"Both counts and both pairs accompanied the draft. No model tools were available.":evidence==="delivered"?"A later model request included portal data. Check whether it supports the reply.":
      evidence==="unknown"?"This record cannot confirm delivery.":"No portal data reached a later turn. Check for unsupported claims."}</p>
    ${location.hash.startsWith("#evidence")?"":html`<a href="#evidence/${r.id}/${number}">Inspect claims →</a>`}
    <div class="reply" hidden></div></div>`;
}

function bindReview(data){
  for(const block of document.querySelectorAll(".manual[data-trial]")){
    const params={id:block.dataset.run,trial:+block.dataset.trial},toggle=$(".reveal-review",block),reply=$(".reply",block);
    const target=block.closest(".e-layout")?.querySelector("#claim-detail");
    function hide(){
      target?.replaceChildren();reply.replaceChildren();reply.hidden=true;toggle.textContent="Review reply";
    }
    on(toggle,async()=>{
      if(!reply.hidden){hide();return}
      const result=await api("review",params);
      if(!block.isConnected)return;
      put(reply,html`<p class="note">Private model reply · Redacted, up to ${byId(params.id)?.settings.evidence?"4,000":"1,000"} characters. Excluded from accuracy.</p>
        <pre class="mono sub">${result.reply||"No reply text"}</pre>
        <div class="claim-check"></div>
        <div class="row sub">${["accepted","needs-work","pending"].map(d=>html`<button data-decision="${d}">${label(d)}</button>`)}</div>`);
      reply.hidden=false;toggle.textContent="Hide reply";
      const proof=$(".claim-check",reply);
      if(target)target.replaceChildren(proof);
      bindVerification(proof,params).catch(error);
      for(const b of reply.querySelectorAll("button"))on(b,async()=>{
        await api("review",{...params,decision:b.dataset.decision});
        const row=data.run.id===params.id?data.run:data.before;
        (row.view.reviews??={})[params.trial]=b.dataset.decision;
        $("b",block).textContent="Manual review · "+label(b.dataset.decision);
        hide();
      });
    });
  }
}

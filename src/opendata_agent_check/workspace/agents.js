"use strict";
// Uses the workspace's escaped templates, authenticated API and route epoch.
const methodName = c => c==="fetch"?"Direct":"Guided";
const sameSite = (a,b) => {try{return new URL(a).href===new URL(b).href}catch{return false}};
let draftSite="";

function agentSetup(origin,finding){
  const copy=origin?.kind==="questions"?origin:null;
  const initial=origin?.settings.url||draftSite||(index.sites.length===1?index.sites[0]:"");
  draftSite="";
  const check=origin?.kind==="check"?origin:byId(copy?.settings.originRun);
  const focus=finding||copy?.settings.finding||"";
  let launch=nonce();
  const saved=sorted().filter(r=>r.configuration&&r.kind==="agent"&&r.state==="finished"&&byId(r.settings.source)?.state==="finished");
  put(page,html`${heading("New run / Agent tests")}<div class="row"><h1>Prepare questions</h1><a class="btn right" href="#discovery/new">Multi-model discovery</a><a href="#new">Portal checks →</a></div>
    <p>Start with a fresh sample or reuse a set from this portal. You’ll review the questions before any trials begin.</p>
    ${saved.length?html`<section class="panel pad space"><h2>Saved configurations</h2>
      ${saved.map(r=>html`<p class="sub"><a href="#new/${r.id}">${r.configuration} →</a> · ${r.settings.model} · ${r.questionCount} questions</p>`)}</section>`:""}
    <form class="split setup" id="generate"><section class="panel pad"><h2>1 &nbsp; Choose a portal</h2>
    <label class="space">Portal URL<input required id="target" type="url" list="sites" value="${initial}" maxlength="600" placeholder="https://…"></label>
    <datalist id="sites">${[...new Set([...index.sites,...index.runs.map(r=>r.settings.url)])].map(u=>html`<option value="${u}"></option>`)}</datalist>
    <div class="row sub">${index.sites.map(u=>html`<button type="button" class="tag" data-site="${u}">${u}</button>`)}</div>
    <p class="note">Public HTTPS or registered local origins only. Robots rules apply.</p><div id="finding"></div>
    ${check?.targeted?html`<label class="callout"><input type="checkbox" id="use-selection" ${!copy||copy.settings.use_selection?"checked":""}>Use the exact datasets and resources from ${short(check.id)}</label>`:""}
    <div id="reuse-sets"></div><div class="line"></div><h2>Generate a new set</h2>
    <p class="sub">Generate row counts, distinct values and lookups, plus sums, averages, minimums, maximums and grouped counts where the data supports them.</p>
    <div class="options">
      <label>Datasets<input required type="number" min="1" max="20" id="sample" value="${origin?.settings.sample||5}"></label>
      <label>Request limit<input required type="number" min="1" max="200" id="budget" value="${copy?.settings.budget||120}"></label>
      <label>Interval (seconds)<input required type="number" min="0" max="30" id="interval" value="${origin?.settings.interval??1}"></label>
    </div><details class="space"><summary>Sampling options</summary>
      <label>Sample seed<input type="number" required min="0" max="999999" id="sample-seed" value="${copy?.settings.sample_seed??0}"></label>
      <p class="note">Use 0 for the default. A different seed changes dataset and question selection. Reuse it on an unchanged catalogue to repeat the sample.</p>
      <label>Questions per template<input type="number" required min="1" max="20" id="template-limit" value="${copy?.settings.per_template??5}"></label>
    </details></section>
    <section class="panel pad preview"><h2>Question generation</h2><div id="cost"></div>
      <p class="callout">This step reads whole tables within the request limit. Prompts and answer fingerprints stay in your private workspace. No model receives them during generation.</p>
      <button id="make-set" class="primary space">Generate questions →</button></section></form>`);
  const target=$("#target");
  function update(){
    const matching=check&&sameSite(target.value,check.settings.url);
    const pinned=$("#use-selection")?.checked;
    target.readOnly=!!pinned;
    for(const b of page.querySelectorAll("[data-site]"))b.disabled=!!pinned;
    $("#sample").disabled=$("#sample-seed").disabled=!!pinned;
    if($("#use-selection"))$("#use-selection").disabled=!matching;
    put($("#finding"),matching&&focus?html`<p class="callout">From ${title(focus)}. Questions test table answers. Agents can reach the API directly and bypass discovery.</p>`:"");
    const sets=sorted().filter(r=>r.kind==="questions"&&r.state==="finished"&&r.questionCount&&sameSite(target.value,r.settings.url));
    put($("#reuse-sets"),sets.length?html`<div class="line"></div><h2>Reuse saved questions</h2>${sets.map(r=>html`<p class="sub"><a href="#run/${r.id}">${short(r.id)} · ${r.questionCount} questions · ${date(r.started)} →</a></p>`)}`:"");
    put($("#cost"),html`${kv("Sample",pinned?"Selected resources · "+check.sample.size+" datasets":"Up to "+$("#sample").value+" datasets")}${kv("Portal requests","Up to "+$("#budget").value)}${kv("Minimum interval",$("#interval").value+" s")}${kv("Model requests","None")}`);
  }
  $("#generate").oninput=update;
  document.querySelectorAll("[data-site]").forEach(b=>on(b,()=>{target.value=b.dataset.site;update()}));
  update();
  const sampling=()=>({...( $("#use-selection")?.checked?{use_selection:true}:{sample_seed:+$("#sample-seed").value}),per_template:+$("#template-limit").value});
  planButton($("#make-set"),()=>{
    const linked=check&&sameSite(target.value,check.settings.url);
    return {target:target.value.trim(),step:{op:"questions",...sampling(),sample:+$("#sample").value,budget:+$("#budget").value,
      interval:+$("#interval").value,originRun:linked?check.id:"",finding:linked?focus:""}};
  });
  form($("#generate"),async()=>{
    const linked=check&&sameSite(target.value,check.settings.url);
    const b=$("#make-set"); b.disabled=true;
    try{
      const result=await api("generate",{nonce:launch,...sampling(),url:target.value.trim(),sample:+$("#sample").value,
        budget:+$("#budget").value,interval:+$("#interval").value,originRun:linked?check.id:"",finding:linked?focus:""});
      go("run/"+result.id);
    }finally{b.disabled=false}
  });
}

function questionText(q){
  return html`<p class="sub">${q.sentence}</p><div class="fields">${Object.entries(q.fields).map(([k,v])=>html`<div><span>${k.replaceAll("_"," ")}</span> ${v||"—"}</div>`)}</div>`;
}
function topic(q){
  return q.fields.table||q.fields.dataset||q.fields.table_id;
}
function setupTrials(row,copy){
  const questions=row.view.questions, s=copy?.settings||{}, launch=nonce();
  const bases=sorted().filter(r=>r.kind==="agent"&&r.state==="finished"&&r.settings.url===row.settings.url);
  const pinned=copy?.state==="finished"?copy:bases.find(r=>r.pinned);
  const indexModels=index.models;
  const procurementIds=row.procurementIds||[];
  const metrics=questions.filter(q=>!q.custom&&row.aggregateIds?.includes(q.id)&&
    ["sum","average","minimum","maximum","grouped-counts"].includes(q.template)).map(q=>q.id);
  put($("#schedule"),html`<form class="split setup" id="trial-form">
    <section class="panel pad"><div class="row"><h2>2 &nbsp; Review questions</h2><a class="btn right" id="add-question" href="#build/${row.id}">+ Add question</a><a class="btn" id="import-questions" href="#import/${row.id}">Import questions</a><button class="link" type="button" id="all">Select all</button></div>
      <p class="sub">Choose up to 15 questions. PortalScope rechecks portal answers. User-supplied keys stay fixed. Manual questions are excluded from accuracy.</p>
      <div class="row space"><span class="note" id="picked" aria-live="polite"></span>
        <button type="button" class="link" id="selection">Show selected</button>
        ${procurementIds.length&&procurementIds.length<=15?html`<button type="button" class="link" id="procurement-metrics">Select procurement calculations (${procurementIds.length})</button>`:""}
        ${metrics.length?html`<button type="button" class="link right" id="grant-metrics">Select grant calculations (${metrics.length})</button>`:""}</div>
      ${row.settings.finding?html`<p class="callout">From ${title(row.settings.finding)}. A correct answer alone cannot establish how the agent discovered the API.</p>`:""}
      <details><summary>Sampled datasets and exclusions</summary><p>${row.view.datasets.join(" · ")}</p>
        <p>Skipped candidates · ${row.view.skipped.join(", ")||"None"}</p></details>
      ${questions.map((q,i)=>html`<div class="pick"><label><input name="question" type="checkbox" value="${q.id}">
        <span class="k">Q${i+1}</span> &nbsp; ${gradingName(q)} · ${topic(q)}${q.fields.column?" · "+q.fields.column:""}</label>
        <span class="tag menu" hidden></span>
        ${q.custom?html`<p class="sub">${provenance(q)} ${q.sentence}</p>`:""}
        <details><summary>Review prompt and fields</summary>${questionText(q)}</details></div>`)}
    </section>
    <section class="panel pad preview"><h2>3 &nbsp; Configure trials</h2>
      ${copy?html`<p class="callout">Rerunning ${short(copy.id)}. Review the model and settings. Private trace capture and model consent reset for every run.</p>`:""}
      <label class="sub">Model<select id="agent-model">${indexModels.map(m=>html`<option value="${m}">${m==="scripted"?"Scripted · first page":m}</option>`)}</select></label>
      <div id="model-note" class="note"></div>
      <div class="row space"><label><input id="direct" type="checkbox">Direct</label><label><input id="guided" type="checkbox">Guided</label></div>
      <p class="note">Both can fetch from this portal. Guided also receives API instructions when available.</p>
      <label class="space"><input type="checkbox" id="aggregates" aria-describedby="aggregate-note">Dedicated aggregate operations</label>
      <p class="note" id="aggregate-note" aria-live="polite"></p>
      <div id="scope-options" hidden>
        <label><input type="checkbox" id="scope-guide" aria-describedby="scope-note">Explain procurement scopes</label>
        <label id="guide-length" hidden>Guidance length<select id="guide-style">
          <option value="full">Full glossary</option><option value="brief">Brief glossary · Fetch only</option>
        </select></label>
        <p class="note" id="scope-note" aria-live="polite"></p>
      </div>
      <div id="proof-options" hidden>
        <label class="space">Manual grant explanations<select id="proof-mode" aria-describedby="proof-help">
          <option value="off">Fetch only</option><option value="optional">Evidence tools · Optional</option>
          <option value="required">Evidence tools · Required</option>
          <option value="reconcile">Required + reconcile conclusion</option>
          <option value="structured">Structured · withhold result</option>
          <option value="execute">Structured · share execution result</option>
          <optgroup label="Correct a fixed draft">
            <option value="fix-field">Wrong field · withhold result</option>
            <option value="fix-field-result">Wrong field · share result</option>
            <option value="fix-total">Wrong prediction · withhold result</option>
            <option value="fix-total-result">Wrong prediction · share result</option>
          </optgroup></select></label>
        <div id="fields-choice" hidden>
          <label class="space">Evidence format<select id="evidence-fields" aria-describedby="proof-help">
            <option value="">Citations in prose</option>
            <option value="json">One set of JSON fields</option>
            <option value="split">Separate evidence and calculation objects</option>
          </select></label>
          <label class="space" id="consistency-choice" hidden><input type="checkbox" id="consistency" aria-describedby="proof-help"> Give consistency feedback</label>
          <label class="space" id="skeleton-choice" hidden><input type="checkbox" id="skeleton" aria-describedby="proof-help"> Include an empty JSON skeleton</label>
          <label class="space" id="lookup-choice" hidden>Duplicate lookup guidance
            <select id="lookup-first" aria-describedby="proof-help">
              <option value="">Standard instructions</option>
              <option value="-observe">Observe native field discovery</option>
              <option value="-auto">Automatically include the field note</option>
              <option value="-audit">Observe discovery and verify the full gap</option>
              <option value="-balance">Automatic note and full gap verification</option>
              <option value="-fieldnote">Show native field note with question</option>
              <option value="-operation">Show native field note in tool description</option>
              <option value="-reference">Show portal API operation summary</option>
              <option value="-portal">Portal guide from /llms.txt</option>
              <option value="-lookup">First call in the system prompt</option>
            </select>
          </label>
        </div>
        <p id="proof-help" class="note" aria-live="polite"></p>
      </div>
      <label class="sub">Guidance<select id="guidance"><option value="adapter">PortalScope API guide</option><option value="portal">Portal’s API description</option></select></label>
      <label class="sub">Compare with<select id="agent-base"><option value="">No baseline</option>${options(bases)}</select></label>
      <div class="options agent-options">
      ${[["attempts","Attempts",1,3,1],["budget","Portal requests",1,200,120],["interval","Interval (s)",0,30,row.settings.interval],
         ["seconds","Time limit (s)",1,3600,600],["tokens","Token allowance",10000,2000000,100000]].map(([k,name,min,max,v])=>html`<label>${name}<input id="${k}" type="number" required min="${min}" max="${max}" value="${s[k]??v}"></label>`)}
      </div>
      <label class="space"><input id="trace" type="checkbox">Save private trace</label>
      <p id="trace-note" class="note">Optional trace files can contain portal data, prompts and answers. Call metadata is always saved.</p>
      <div class="callout" id="estimate"></div>
      <label class="space" id="authorize" hidden><input type="checkbox" id="consent">Send the target, prompts, guidance and returned portal data to this local model.</label>
      <p class="note">Local models require fully visible question fields. Masked questions are available to the script only.</p>
      <button id="test-agent" class="primary space">Start agent test →</button>
    </section></form>`);
  const picks=[...document.querySelectorAll("[name=question]")];
  const initial=s.selected||row.settings.addedIds||(row.settings.added?[row.settings.added]:[questions[0].id]);
  picks.forEach(b=>b.checked=initial.includes(b.value));
  $("#direct").checked=!s.conditions||s.conditions.includes("fetch");
  $("#guided").checked=!s.conditions||s.conditions.includes("fetch-guided");
  $("#aggregates").checked=!!s.aggregates;
  $("#scope-guide").checked=!!s.scope_guide;
  $("#guide-style").value=s.scope_guide==="brief"?"brief":"full";
  const guideMode=()=>$("#scope-guide").checked&&($("#guide-style").value==="brief"?"brief":true);
  const proof=$("#proof-mode");
  const fields=$("#evidence-fields");
  const consistency=$("#consistency");
  const skeleton=$("#skeleton");
  const lookup=$("#lookup-first");
  const base=s.evidence?.replace(/-(lookup|portal|observe|fieldnote|operation|reference|auto|audit|balance)$/,"").replace("-skeleton","");
  const layout=base?.match(/-(json|split|align)(?:-result)?$/)?.[1]||"";
  proof.value=base?.replace(/-(json|split|align)\b/,"")||"off";
  fields.value=layout==="align"?"split":layout;
  consistency.checked=layout==="align";
  skeleton.checked=!!s.evidence?.includes("-skeleton");
  lookup.value=s.evidence?.match(/-(lookup|portal|observe|fieldnote|operation|reference|auto|audit|balance)$/)?.[0]||"";
  const mode=()=>{
    if(!fields.value)return proof.value;
    const shape=consistency.checked?"align":fields.value;
    return proof.value.replace(/(-result)?$/, "-"+shape+(skeleton.checked?"-skeleton":"")+lookup.value+"$1");
  };
  $("#guidance").value=s.guidance||"adapter";
  $("#agent-base").value=pinned?.id||"";
  if(s.model&&indexModels.includes(s.model))$("#agent-model").value=s.model;
  else if(s.model)say("The original model is unavailable. This setup uses the scripted probe.");
  let selectedOnly=!!copy||!!row.settings.added;
  const selected=()=>picks.filter(b=>b.checked).map(b=>b.value);
  const methods=()=>[$("#direct").checked&&"fetch",$("#guided").checked&&"fetch-guided"].filter(Boolean);
  function update(){
    const count=selected().length*methods().length*+$("#attempts").value, real=$("#agent-model").value!=="scripted";
    const privateItems=questions.filter(q=>q.grading&&selected().includes(q.id));
    $("#trace").disabled=privateItems.length>0;
    if(privateItems.length)$("#trace").checked=false;
    $("#trace-note").textContent=privateItems.length?"Raw traces are off for supplied keys and manual review. Manual replies are saved privately for review.":"Optional traces can contain portal data, prompts and answers. Call metadata is always saved.";
    const manual=privateItems.filter(q=>q.grading.mode==="manual");
    const supports=manual.length&&manual.every(q=>row.evidenceIds?.includes(q.id));
    $("#proof-options").hidden=!supports;
    proof.disabled=!real||!supports;
    if(proof.disabled)proof.value="off";
    const useProof=proof.value!=="off";
    $("#proof-help").textContent=!real?"Choose a local model to enable evidence tools.":
      !useProof?"For questions about repeated grant amounts, add whole-table counts and a duplicate lookup.":
      "Adds row count, distinct amounts and matching award IDs for all selected manual questions. Checks the synthetic table at launch and reads three pages per duplicate lookup. Redacted replies are kept privately up to 4,000 characters. "+
      (proof.value==="optional"?"The model may answer without citing a pair.":
        "Requires both totals, the counting field and a matching pair. One reminder is allowed within the trial limits. "+
        (proof.value==="reconcile"?"The model must explain whether its recommended field keeps the two awards separate.":""));
    if(["structured","execute"].includes(proof.value)){
      $("#proof-help").textContent="The model cites both counts and a pair of awards. PortalScope tests its calculation on verified rows and offers one review if checks fail. "+
        (proof.value==="execute"?"The model receives its first result only after a verified duplicate lookup.":"The model reviews its proposal without seeing the result.")+
        " A duplicate lookup reads three pages. Replies stay private.";
    }
    const fixed=proof.value.startsWith("fix-");
    fields.disabled=!fixed&&!["structured","execute"].includes(proof.value);
    $("#fields-choice").hidden=fields.disabled;
    if(fields.disabled)fields.value="";
    consistency.disabled=fields.value!=="split";
    $("#consistency-choice").hidden=consistency.disabled;
    skeleton.disabled=consistency.disabled;
    $("#skeleton-choice").hidden=skeleton.disabled;
    if(consistency.disabled)consistency.checked=skeleton.checked=false;
    lookup.disabled=fixed||consistency.disabled;
    $("#lookup-choice").hidden=lookup.disabled;
    if(lookup.disabled)lookup.value="";
    if(fixed){
      $("#proof-help").textContent=(selected().length!==1?"Select just one manual grant question about repeated amounts. ":"")+
        (proof.value.startsWith("fix-field")?"The draft predicts 202 distinct amounts. ":"The draft predicts 50 distinct award IDs. ")+
        "PortalScope verifies three pages and supplies both totals and both repeated-amount pairs. "+
        (proof.value.endsWith("-result")?"The model also sees the executed draft count. ":"The executed draft count is withheld. ")+
        (consistency.checked?"One reply and at most one correction. ":"One reply. ")+
        "No tools. Guided adds portal instructions. Redacted replies stay private.";
    }
    if(!fields.disabled)$("#proof-help").textContent+=fields.value==="split"?
      " One JSON object holds two parts. Evidence gives both counts and one matching pair. Calculation gives the operation, field and prediction."+
      (skeleton.checked?" The skeleton shows the keys with null placeholders. The model supplies every value.":"")+
      (["-auto","-balance"].includes(lookup.value)?" Reads the selected grant table’s amount field at launch. Automatically quotes its verified original or enhanced note with each manual question.":
      lookup.value==="-audit"?" Checks native metadata. Only a model fetch can bring the note into the conversation.":
      lookup.value==="-observe"?" PortalScope checks the native field note. Only a model fetch can bring it into the conversation.":
      lookup.value==="-fieldnote"?" Requires the approved enhanced field note. Sends it as quoted data with the question.":
      lookup.value==="-operation"?" Requires the approved enhanced field note. Adds its approved wording to the duplicate tool description.":
      lookup.value==="-reference"?" Checks the field and quotes the native API operation summary. No field note is added.":
      lookup.value==="-portal"?" PortalScope reads /llms.txt once and adds the verified grant guide to the duplicate tool description. A missing or changed guide stops the run.":
      lookup.value==="-lookup"?" The prompt supplies duplicate_amounts arguments and explains how to read the result. Tool choice stays with the model.":"")+
      (["-audit","-balance"].includes(lookup.value)?" Requires the loss for every repeated amount and their sum. Checks both the arithmetic and the explanation.":"")+
      " Private review distinguishes the requested one-line format from recovered answers."+
      (consistency.checked?" If the explanation and calculation name different fields, the review identifies both choices.":""):
      fields.value==="json"?
      " The model puts both counts, one repeated amount and its two award IDs in the calculation JSON. The explanation must still justify the field.":
      " The model cites both counts and a matching pair in prose.";
    const ids=row.aggregateIds||[], eligible=selected().filter(id=>ids.includes(id));
    const procurement=eligible.filter(id=>procurementIds.includes(id));
    const mixed=procurement.length>0&&procurement.length!==selected().length;
    const allowed=real&&eligible.length>0&&!mixed;
    const aggregate=$("#aggregates");
    const guide=$("#scope-guide");
    $("#scope-options").hidden=!procurementIds.length;
    guide.disabled=!allowed||!procurement.length;
    if(guide.disabled)guide.checked=false;
    $("#guide-length").hidden=!guide.checked;
    const brief=guideMode()==="brief";
    if(brief)aggregate.checked=false;
    $("#scope-note").textContent=brief?"Brief rules appear with fetch. Choose the full glossary to enable calculations.":guide.disabled?"Select a local model and only registered procurement questions.":
      !guide.checked?"Explain the scopes available on each table, such as new awards and active contracts. Works with or without calculations.":
      aggregate.checked?"Scope guide v2 appears in the calculation description. The model still chooses what to run.":
      "Guidance only. Fetch includes the same scope rules. PortalScope verifies the table at setup and provides no calculation tool.";
    aggregate.disabled=!allowed||brief;
    if(!allowed)aggregate.checked=false;
    const numbers=picks.flatMap((p,i)=>eligible.includes(p.value)?["Q"+(i+1)]:[]);
    $("#aggregate-note").textContent=brief?"Brief guidance verifies the assigned table at setup. Execution is disabled.":!ids.length?"Available on registered local grant and procurement tables only.":
      !real?"Select a local model to offer dedicated tools.":
      mixed?"Select procurement questions separately to enable verified calculations.":
      procurement.length?"When enabled, PortalScope verifies the full table at setup and reads it again for each count or signed sum. The model chooses a scope. Synthetic IDs and results appear in the journey.":
      !allowed?"Select a supported calculation to enable these tools.":
      eligible.length+" of "+selected().length+" selected questions "+(aggregate.checked?"receive":"can receive")+
      " seven grant operations ("+numbers.join(", ")+"). "+
      (eligible.length<selected().length&&!useProof?"Other questions keep fetch only. ":"")+"Verification uses three portal requests.";
    const native=!!nativeMode(mode());
    if(native){
      $("#guidance").value="adapter";
      $("#proof-help").textContent+=" Guided trials use the PortalScope API guide to isolate metadata delivery.";
    }
    $("#guidance").disabled=native||!$("#guided").checked;
    $("#authorize").hidden=!real;
    const picked=selected().length;
    $("#picked").textContent=picked+" of 15 selected";
    if(!picked)selectedOnly=false;
    $("#selection").textContent=selectedOnly?"Show all "+picks.length:"Show selected";
    $("#selection").disabled=!picked;
    picks.forEach(b=>{
      b.disabled=!b.checked&&picked>=15;
      const pick=b.closest(".pick"), badge=$(".menu",pick);
      pick.hidden=selectedOnly&&!b.checked;
      const manualTools=useProof&&row.evidenceIds.includes(b.value);
      badge.hidden=(!aggregate.checked&&!guide.checked&&!useProof)||!b.checked;
      badge.textContent=brief?"Brief guide + fetch":guide.checked?(aggregate.checked?"Guide + aggregates":"Guide + fetch"):manualTools?proofTitle(mode()):aggregate.checked&&ids.includes(b.value)?"Fetch + aggregates":"Fetch only";
    });
    $("#all").textContent=picks.length>15?"Clear selection":picked===picks.length?"Clear all":"Select all";
    $("#model-note").textContent=real?"Local OpenAI-compatible model. Only operator-enabled models are available.":
      (privateItems.length?"The script fetches one page and always declines user-supplied and manual questions. Choose a local model to test answers.":"A fixed script reads one API page using table IDs. This exercises the route and grader. No AI model is involved.")+
      (indexModels.length===1?" Enable a local model at startup with --agent-model NAME.":"");
    put($("#estimate"),html`<b>${selected().length} questions × ${methods().length} methods × ${$("#attempts").value} attempts</b>
      <h2 class="sub">${count} planned trials</h2>
      <p>Up to ${fixed?0:count*8} tool calls · ${count*(fixed?(consistency.checked?2:1):12)*(real?3:1)} ${real?"model requests including retries":"scripted turns"} · 4,096 tokens per reply. One request may exceed the token allowance.</p>`);
    $("#test-agent").disabled=!count||fixed&&picked!==1||real&&!$("#consent").checked;
  }
  $("#trial-form").oninput=e=>{
    if(e.target.name==="question"||["guided","direct","guidance","aggregates","scope-guide","guide-style","proof-mode","evidence-fields","consistency","skeleton","lookup-first"].includes(e.target.id))$("#consent").checked=false;
    update();
  };
  on($("#selection"),()=>{selectedOnly=!selectedOnly;update()});
  $("#agent-model").onchange=()=>{$("#consent").checked=false;update()};
  on($("#all"),()=>{const clear=picks.length>15||picks.every(b=>b.checked);picks.forEach(b=>b.checked=!clear);$("#consent").checked=false;update()});
  function chooseCalculations(ids){
    picks.forEach(b=>b.checked=ids.includes(b.value));
    selectedOnly=true;$("#consent").checked=false;update();
  }
  if(metrics.length)on($("#grant-metrics"),()=>chooseCalculations(metrics));
  if($("#procurement-metrics"))on($("#procurement-metrics"),()=>chooseCalculations(procurementIds));
  update();
  planButton($("#test-agent"),()=>({step:{op:"trials",source:row.id,selected:selected(),conditions:methods(),
    scope_guide:guideMode(),baseline:$("#agent-base").value,model:$("#agent-model").value,evidence:mode(),aggregates:$("#aggregates").checked,
    guidance:$("#guidance").value,attempts:+$("#attempts").value,interval:+$("#interval").value,
    budget:+$("#budget").value,seconds:+$("#seconds").value,tokens:+$("#tokens").value,trace:$("#trace").checked}}));
  form($("#trial-form"),async()=>{
    const b=$("#test-agent"); b.disabled=true;
    const baseline=$("#agent-base").value;
    try{
      const result=await api("trials",{nonce:launch,source:row.id,selected:selected(),conditions:methods(),baseline,
        scope_guide:guideMode(),model:$("#agent-model").value,evidence:mode(),aggregates:$("#aggregates").checked,guidance:$("#guidance").value,attempts:+$("#attempts").value,interval:+$("#interval").value,
        budget:+$("#budget").value,seconds:+$("#seconds").value,tokens:+$("#tokens").value,trace:$("#trace").checked,consent:$("#consent").checked});
      go("run/"+result.id+"/"+baseline);
    }finally{b.disabled=false}
  });
}

function grade(r,q,c,n){
  const tasks=r?.view?.tasks, match=t=>t.question===q&&t.condition===c&&t.attempt===n;
  if(!r||!r.settings.selected.includes(q)||!r.settings.conditions.includes(c)||n>r.settings.attempts)return "Absent";
  const admission=tasks?.admission.find(x=>x.id===q);
  if(admission&&admission.status!=="asked")return label(admission.status);
  const trial=tasks?.trials.find(match);
  if(trial)return trial.reason==="manual-review"?"Manual review":label(trial.outcome);
  if(tasks?.skipped.some(match))return "Skipped";
  if(tasks?.conditions[c]?.available===false)return "Unavailable";
  return active(r)?"Pending":"Unfinished";
}
function totals(r){
  const t=r.view?.tasks;
  return html`${r.settings.conditions.map(c=>{
    const x=t?.counts[c], condition=t?.conditions[c];
    return html`<section><span class="k">${methodName(c)}</span><h2>${x?(!x.completed&&x.ungraded?"No graded trials":x.correct+" / "+x.completed+" correct"):
      condition?.available===false?"Unavailable":active(r)?"Pending":"Not reached"}</h2>
      <p class="note">${x?x.wrong+" wrong · "+x.no_answer+" no answer · "+(x.ungraded?x.ungraded+" ungraded · ":"")+x.skipped+" skipped · "+Object.values(x.cut).reduce((a,b)=>a+b,0)+" cut short":label(condition?.reason||t?.ended||"awaiting admission")}</p></section>`;
  })}`;
}
function journeyFor(r,q,c,n){
  const idx=r.view?.questions.findIndex(x=>x.id===q.id);
  return r.view?.journeys.find(x=>x.number===idx+1&&x.attempt===n&&x.condition===c);
}
function routes(r,q,n){
  if(r.settings.conditions.length!==2)return "";
  const sides=r.settings.conditions.map(c=>journeyFor(r,q,c,n)?.calls||[]);
  const count=Math.max(...sides.map(calls=>calls.length));
  if(!count)return "";
  function received(call){
    if(!call)return "—";
    const state=call.shown?(call.state==="error"?"Error delivered":"Delivered"):label(call.state);
    return (call.tool?call.tool+" · ":"")+state;
  }
  return html`<div class="scroll space"><table class="routes" aria-label="Calls by access method">
    <thead><tr><th>Call</th><th>Direct</th><th>Guided</th></tr></thead>
    <tbody>${Array.from({length:count},(_,i)=>html`<tr><td>${i+1}</td>${sides.map(calls=>html`<td>${received(calls[i])}</td>`)}</tr>`)}</tbody>
    </table></div>`;
}
function menuName(r,q){
  if(q.grading?.mode==="manual"&&r.settings.evidence)return "Grant evidence · "+proofTitle(r.settings.evidence);
  if(r.settings.scope_guide==="brief")return "Brief guide + fetch";
  if(r.settings.scope_guide)return hasAggregates(r,q)?"Guide + aggregates":"Guide + fetch";
  return hasAggregates(r,q)?"Fetch + aggregates":"Fetch only";
}
function hasAggregates(r,q){
  const ids=r.view?.tasks?.aggregate_questions;
  return r.settings.aggregates&&(ids?ids.includes(q.id):!!r.view?.tasks?.aggregate_tools);
}
function duplicateResult(c){
  return c.tool==="duplicate_amounts"&&c.state==="returned"&&c.verified&&c.shown&&c.data&&
    c.clipped===false&&c.chars>0&&c.requests?.length>0;
}
function lookupSummary(v){
  const paths=v.journeys.filter(j=>v.questions[j.number-1]?.grading?.mode==="manual");
  const first=paths.filter(j=>j.calls[0]?.turn===1&&j.calls[0].tool==="duplicate_amounts").length;
  const called=paths.filter(j=>j.calls.some(c=>c.tool==="duplicate_amounts")).length;
  const shown=paths.filter(j=>j.calls.some(duplicateResult)).length;
  return html`<br>Duplicate lookup · ${paths.length} attempts · ${first} started with it · ${called} called it · ${shown} received verified results · ${paths.filter(j=>j.evidenceRetry).length} reminders prepared`;
}
function attemptPanel(r,q,c,n){
  const t=r.view?.tasks;
  const match=x=>x.attempt===n&&x.condition===c;
  const j=journeyFor(r,q,c,n);
  const trial=t?.trials.find(x=>x.question===q.id&&match(x));
  const quality=trial?.answer_quality, verdict=value=>value==null?"Unknown":value?"Pass":"Fail";
  const why=trial?.reason||t?.skipped.find(x=>x.question===q.id&&match(x))?.reason||
    t?.admission.find(x=>x.id===q.id)?.reason||t?.conditions[c]?.reason;
  return html`<section class="attempt"><div class="row"><b>${methodName(c)} · Attempt ${n}</b>
    <span class="tag right">${grade(r,q.id,c,n)}</span></div>
    ${t?html`<span class="tag menu">${menuName(r,q)}</span>`:""}
    ${!r.settings.evidence?.startsWith("fix-")&&(hasAggregates(r,q)||q.grading?.mode==="manual"&&r.settings.evidence)?operationPath(j):""}
    ${reviewControls(r,trial)}
    ${why&&why!=="manual-review"?html`<p>${label(why)}</p>`:""}
    ${quality?html`<p class="note">Grouped counts · Facts ${verdict(quality.facts)} · Format ${verdict(quality.format)}</p>`:""}
    ${j?html`<p class="note">Replies ${j.turns} · Tool calls ${trial?.tool_calls??j.calls.length}${j.elapsed!=null?" · "+j.elapsed+" s":""}</p>
      ${j.guidance?html`<p class="note">${j.guidance==="adapter"?"PortalScope guide":"Portal description"} · ${j.sent?"sent with prompt":"delivery unconfirmed"}</p>`:""}
      ${j.calls.map(call=>{
        const facts=call.coverage;
        return html`<div class="step"><b>Call ${call.call} · Turn ${call.turn}${call.tool?" · "+call.tool:""}</b> <span class="mut">${label(call.state)}</span>
          <p class="note">${call.shown?(call.state==="error"?"Error delivered to a later turn":"Delivered to a later turn"):call.state==="refused"||call.state==="stopped"?"No tool result delivered":active(r)&&!trial?"Delivery pending":"Delivery unconfirmed"}</p>
          ${call.calculation?html`<p class="note wrap"><b>Verified by PortalScope</b> · ${call.calculation.operation} · ${call.calculation.scope}<br>
            Selected ${call.calculation.selected.length} · ${call.calculation.selected.join(", ")}<br>
            Result ${call.calculation.result} · ${call.answerAgrees==null?"Answer comparison unavailable":call.answerAgrees?"Final answer matches":"Final answer differs"}</p>`:
            call.verified?html`<p class="note">Verified whole-table result</p>`:facts?.state==="measured"?html`<p class="note">${facts.rows} rows returned · ${facts.rows_kept} complete rows in the prepared message${facts.total!=null?" · "+facts.total+" reported total":""}</p>`:
            call.data?html`<p class="note">${call.chars??"Unknown"} characters prepared${call.clipped?" · clipped":""} · Row coverage unknown</p>`:""}
          ${call.requests.map(seq=>{
            const req=r.requests.find(x=>x.seq===seq);
            return req?html`<p class="note wrap">Request ${seq} · ${req.method} ${req.status||req.outcome} · ${req.elapsed_ms??"—"} ms<br><code>${req.url}</code></p>`:"";
          })}</div>`;
      })}
      ${!j.calls.length&&!j.fixedEvidence?html`<p class="note">No tool call recorded.</p>`:""}`:html`<p class="note">No recorded journey for this attempt.</p>`}</section>`;
}
function matrix(state,data){
  const {run:r,before,delta}=data, v=r.view, t=v?.tasks, s=r.settings, list=$("#trial-list");
  if(!v?.questions.length)return;
  const matched=(q,c,n)=>delta?.matched.some(([id,name,attempt])=>id===q&&name===c&&attempt===n);
  const keys=[];
  for(const [i,q] of v.questions.entries())for(let n=1;n<=s.attempts;n++)keys.push({q,n,i});
  if(!list.children.length){
    put(list,html`<table><thead><tr><th>Question / attempt</th>${s.conditions.map(c=>html`<th>${methodName(c)}</th>`)}</tr></thead>
      <tbody>${keys.map(({q,n,i},k)=>html`<tr><td><span class="k">Q${i+1} · ${n}</span> &nbsp; ${gradingName(q)}
      <p class="note">${q.grading?.mode==="supplied"?"User-supplied · ":q.grading?"":"Portal · "}${topic(q)}${q.fields.column?" · "+q.fields.column:""}</p>${s.aggregates||s.scope_guide||s.evidence?html`<span class="trial-menu k"></span>`:""}</td>
      ${s.conditions.map(c=>html`<td><button type="button" class="cell" data-idx="${k}" data-method="${c}"></button></td>`)}</tr>`)}</tbody></table>`);
    list.querySelectorAll(".cell").forEach(b=>on(b,()=>{
      state.pin=b;state.scroll=scrollY;matrix(state,state.data);
      $("#work").classList.add("detail");$("#inspector").scrollTop=0;
      if(matchMedia("(max-width:780px)").matches)$("#inspector").focus();
    }));
  }
  const last=v.journeys.at(-1);
  const focus=state.pin||[...list.querySelectorAll(".cell")].find(b=>{
    const x=keys[+b.dataset.idx];
    return last&&x.i===last.number-1&&x.n===last.attempt&&b.dataset.method===last.condition;
  })||list.querySelector(".cell");
  list.querySelectorAll(".cell").forEach(b=>{
    const {q,n,i}=keys[+b.dataset.idx], c=b.dataset.method, value=grade(r,q.id,c,n);
    const prev=matched(q.id,c,n)?grade(before,q.id,c,n)+" → ":"";
    const menu=b.closest("tr").querySelector(".trial-menu");
    if(menu)menu.textContent=t?menuName(r,q):"";
    b.textContent=prev+value;
    b.setAttribute("aria-label","Question "+(i+1)+", "+methodName(c)+", attempt "+n+", "+b.textContent);
    b.setAttribute("aria-pressed",b===focus);
    b.className="cell"+(value==="Correct"?" good":value==="Wrong"?" warn":"");
  });
  const {q,n,i}=keys[+focus.dataset.idx], c=focus.dataset.method;
  const others=s.conditions.filter(x=>x!==c);
  $("#follow").hidden=!active(r);
  $("#follow").textContent=state.pin?"Follow live ↓":"Following latest";
  put($("#case"),html`${section("Journey & evidence / Q"+(i+1))}<h2 class="sub">${gradingName(q)}</h2><div class="sub">${provenance(q)}</div>${questionText(q)}${before?"":routes(r,q,n)}
    ${before?html`<p class="space k">Current · ${short(r.id)} · ${s.model}</p>`:""}
    ${attemptPanel(r,q,c,n)}
    ${before?html`<p class="space k">Baseline · ${short(before.id)} · ${before.settings.model}</p>
      ${matched(q.id,c,n)?"":html`<p class="note warn">${active(r)?"No matched completion yet.":"Unpaired evidence. Inspect each run separately."}</p>`}${attemptPanel(before,q,c,n)}`:
      others.map(m=>attemptPanel(r,q,m,n))}
    <p class="note">Delivery records what was sent. It cannot establish how the agent interpreted it.</p>`);
  bindReview(data);
  put($("#totals"),html`${totals(r)}`);
  const ops=v.journeys.filter(j=>hasAggregates(r,v.questions[j.number-1])).flatMap(j=>j.calls).filter(x=>x.tool&&x.tool!=="other"&&x.tool!=="fetch");
  const toolsLabel=run=>run.settings.scope_guide==="brief"?"Brief guide + fetch":run.settings.scope_guide?(run.settings.aggregates?"Scope guide + calculations":"Scope guide + fetch"):run.view?.tasks?.aggregate_tools==="procurement-v1"?"Procurement tools":
    run.settings.evidence?.startsWith("fix-")?"Fixed evidence":run.settings.aggregates||run.settings.evidence?"Grant tools":"Fetch only";
  const fixed=s.evidence?.startsWith("fix-");
  put($("#paired"),html`${r.grouped?html`<div class="callout"><b>Grouped answers · ${r.grouped.checked} checked of ${r.grouped.scheduled} scheduled</b>
      <p>Correct counts ${r.grouped.facts.passed} · Format passed ${r.grouped.format.passed} · Both ${r.grouped.both}</p>
      <p class="note">Discovery and retry were unmeasured. <a href="#discovery/payments">Explore the separate payment study →</a></p></div>`:""}
    ${s.scope_guide?html`<p class="callout"><b>${s.scope_guide==="brief"?"Brief procurement guide v1":"Procurement scope guide v2"}</b> · ${s.aggregates?"Business rules included with verified operations.":"Business rules included with fetch. No calculation tool offered."}</p>`:""}${fixed?html`<p class="callout"><b>Fixed correction · ${proofTitle(s.evidence)}</b><br>
    Verified evidence supplied on ${v.journeys.filter(j=>j.fixedEvidence).length} attempts · Draft result sent on ${v.journeys.filter(j=>j.draftResult).length}. ${s.evidence.includes("-align")?"At most one consistency review per attempt.":"One reply per attempt."} No tools.</p>`:s.evidence?html`<p class="callout"><b>Manual grant evidence · ${proofTitle(s.evidence)}</b>${lookupSummary(v)}.<br>Model requests for /llms.txt · ${r.guideRequests??"—"} attempts sent a request. Setup reads excluded. Review the explanation privately.</p>`:""}${s.aggregates?html`<p class="callout"><b>Aggregate operations</b> · ${v.questions.filter(q=>hasAggregates(r,q)).length} of ${v.questions.length} questions · ${ops.length} recorded calls · ${ops.filter(x=>x.verified).length} verified · ${ops.filter(x=>x.verified&&x.shown).length} delivered to a later turn</p>`:""}
    ${v.questions.every(q=>q.grading?.mode==="manual")?"":t?.pairs.map(x=>html`<p class="callout">Matched trials · ${x.both} completed in both methods. ${methodName(x.a)} got ${x.a_correct} correct and ${methodName(x.b)} got ${x.b_correct} correct.</p>`)}
    ${t?.ended?html`<p class="warn sub">Run ended early · ${label(t.ended)}</p>`:""}
    ${before?html`<section class="panel pad space"><h2>${delta.mode==="models"?"Model comparison":delta.provisional?"Provisional comparison":"Comparison"} · ${short(before.id)} → ${short(r.id)}</h2>
      <p>${site(before)} · ${before.settings.model} · ${toolsLabel(before)} → ${site(r)} · ${s.model} · ${toolsLabel(r)}</p>
      ${s.evidence||before.settings.evidence?html`<p class="note">Manual evidence · ${proofTitle(before.settings.evidence)} → ${proofTitle(s.evidence)}. These explanations stay outside automatic grades.</p>`:""}
      ${delta.mode==="models"?html`<a href="#run/${r.id}/${before.id}">Return to portal comparison</a>`:
        canCompareModels(before,r)?html`<a class="btn" href="#run/${r.id}/${before.id}/models">Compare models →</a>`:
        r.state==="finished"&&delta.comparable?repeatPanel(r,before):""}
      ${delta.why.map(x=>html`<p class="warn sub">No paired verdict · ${x}</p>`)}
      ${delta.mode==="models"?(delta.comparable?modelScores(delta):""):delta.conditions.map(x=>html`<p class="sub"><b>${methodName(x.condition)}</b> · ${x.before} → ${x.after} correct on ${x.pairs} shared completions · ${x.scheduled} scheduled in common</p>
        <p class="note">${x.runs[0].tool_calls} → ${x.runs[1].tool_calls} tool calls · ${x.runs[0].tokens} → ${x.runs[1].tokens} tokens including estimates</p>`)}
      ${delta.coverage.map(x=>html`<p class="note">${x}</p>`)}
      <details><summary>Baseline results · ${short(before.id)}</summary><div class="metrics">${totals(before)}</div>${before.view.questions.map((q,i)=>html`<p class="note">Q${i+1} · ${provenance(q)}</p>`)}<a href="#run/${before.id}">Inspect all baseline trials →</a></details></section>`:""}`);
  if(before)bindRepeat(r,before);
}
function canCompareModels(a,b){
  return [a,b].every(x=>x?.kind==="agent"&&x.state==="finished"&&x.settings.model!=="scripted")&&a.settings.model!==b.settings.model;
}
function modelScores(delta){
  return html`<p class="note">Scores use only graded attempts completed by both models. Each pair shares a question, answer key, method and attempt number.</p>
    ${delta.conditions.map(x=>html`<h3>${methodName(x.condition)} · ${x.pairs} matched of ${x.scheduled} scheduled in common</h3>
      <p class="note">Grading sources · ${x.grading.portal} portal-rechecked · ${x.grading.supplied} user-supplied</p>
      <div class="metrics">${x.runs.map((side,i)=>metric(delta.models[i],html`${side.paired.correct} correct · ${side.paired.wrong} wrong · ${side.paired["no-answer"]} no answer (${side.paired_declined} declined) · ${side.scheduled-x.pairs} outside pairs`))}</div>
      <p class="note">All attempts · ${x.runs.map((s,i)=>delta.models[i]+" · "+s.tool_calls+" tool calls · "+s.tokens+" tokens").join(" / ")} including estimates</p>`)}`;
}
async function agentDetail(row,baseline,my,copy,models=false){
  const id=row.id, isSet=row.kind==="questions", s=row.settings;
  const state={pin:null,seq:-1};
  put(page,html`<div class="row">${heading(short(id)+" / "+typeName(row))}<span id="state"></span></div>
    <div class="row"><h1 class="wrap">${display(row)}</h1><div class="row right" id="actions"></div></div>
    <div class="row"><span class="mut wrap">${s.url} · ${date(row.started)}</span><button class="link" id="edit">Name or pin run</button>
    ${isSet?"":html`<select id="base" class="short right" aria-label="Baseline"><option value="">No baseline</option>${options(sorted().filter(r=>r.kind==="agent"&&r.state==="finished"&&r.id!==id))}</select>`}</div>
    <section class="status panel space" id="stats"></section><div id="warning"></div>
    ${!isSet&&s.finding?html`<p class="callout">From ${title(s.finding)}. Table answers alone cannot prove the agent used this route.</p>`:""}
    ${!isSet&&nativeMode(s.evidence)?html`<div class="row callout"><b>Guidance visibility</b>
      <span>Follow metadata from the portal to the answer.</span><a class="right" href="#guidance/${id}/${baseline}">Open dashboard →</a></div>`:""}
    ${isSet?html`<div id="resource-coverage"></div><div id="schedule"></div>`:html`<div id="paired"></div>
    <div class="split" id="work"><section id="list" class="panel"><div class="pad"><div class="row"><h2>Trial matrix</h2>
      <button class="link right" id="follow">Follow live ↓</button></div><div id="totals" class="metrics"></div>
      <p class="note">Select an attempt to pin its journey. Correct counts use completed trials.</p></div>
      <div id="trial-list" class="scroll"></div></section><aside tabindex="-1" class="panel pad" id="inspector" aria-label="Journey and evidence">
      <button id="back" class="link mobile">← All trials</button><div id="case">Waiting for trial details…</div></aside></div>`}
    <details><summary>Activity and request log</summary><div id="agent-log"></div></details>`);
  on($("#edit"),()=>edit(row));
  if(!isSet){
    $("#base").value=baseline;$("#base").onchange=()=>go("run/"+id+"/"+$("#base").value);
    on($("#follow"),()=>{state.pin=null;matrix(state,state.data)});
    on($("#back"),()=>{$("#work").classList.remove("detail");state.pin?.focus({preventScroll:true});scrollTo(0,state.scroll||0)});
  }
  function actions(r){
    if(active(r)){
      put($("#actions"),html`<button id="stop">Stop run</button>`);
      $("#stop").disabled=r.state==="stopping";
      on($("#stop"),async()=>{$("#stop").disabled=true;await api("stop",{id})});
    }else if(isSet){
      put($("#actions"),html`${byId(s.parent)?html`<a id="parent-set" href="#run/${s.parent}">Original set ${short(s.parent)}</a>`:""}
        <a class="btn" href="#agent/${id}">Generate new set</a>`);
      if(r.view?.coverage){
        const rows=r.view.coverage, n=rows.filter(x=>x.represented).length;
        put($("#resource-coverage"),html`<details class="panel pad"><summary>Targeted questions · ${n} of ${rows.length} resources represented</summary>
          <p class="note">Eligibility, request limits and per-template caps can leave a resource without questions. This tests known tables.</p>
          ${rows.map(x=>html`<p class="mono sub">${x.dataset} / ${x.resource} · ${x.represented?"Represented":"No question"}</p>`)}</details>`);
      }
      if(r.state==="finished"&&r.questionCount)setupTrials(r,copy);
      else if(r.state==="finished")put($("#schedule"),html`<p class="callout">No eligible questions. Review the sample and request limit. ${r.view.skipped.join(", ")}</p>`);
    }else{
      put($("#actions"),html`<a class="btn" href="#new/${id}">Rerun</a>${r.state==="finished"&&byId(s.source)?html`<button id="save-config">${r.configuration?"Edit configuration":"Save configuration"}</button>`:""}<button id="report" class="primary">Generate report</button>`);
      if($("#save-config"))on($("#save-config"),()=>saveSetup(r));
      planButton($("#report"),()=>({id}));
      on($("#report"),()=>preview({id,baseline:r.state==="finished"?baseline:"",models}));
    }
  }
  async function poll(){
    if(my!==epoch)return;
    try{
      const data=await api("read",{id,baseline,cursor:state.seq,models});
      if(my!==epoch)return;
      if(data.run){
        const r=data.run, v=r.view, last=state.data?.run.state, planned=isSet?0:s.selected.length*s.conditions.length*s.attempts;
        state.data=data;state.seq=r.seq;
        if(!active(r)&&index.active===id){index.active=null;$("#host").textContent="●  Local workspace"}
        if(last!==r.state){actions(r);$("#announce").textContent="Run "+r.state}
        if(models&&$("#report"))$("#report").disabled=!data.delta?.comparable;
        put($("#state"),status(r.state));
        put($("#stats"),html`${metric("Activity",r.activity||label(r.state))}${metric("Elapsed",html`<span id="agent-time">${r.elapsed} s</span>`)}
          ${metric("Portal requests",r.requests.filter(x=>x.sent).length+" / "+s.budget)}
          ${isSet?metric("Questions",r.questionCount):html`${metric("Trials recorded",(v?.tasks?.trials.length||0)+" / "+planned)}
          ${metric("Tokens",(v?.tokens||0)+" / "+s.tokens)}${metric("Trace",label(v?.trace||"off"))}`}`);
        put($("#warning"),html`${r.error?html`<p class="callout warn">${r.error}</p>`:""}
          ${isSet?"":html`<p class="note">${s.model==="scripted"?"Scripted first-page probe · No AI model was tested.":(v?.written||0)+" model requests written."} Time limit ${s.seconds} s · ${s.interval} s pacing · ${s.guidance==="portal"?"Portal":"PortalScope"} guidance for guided trials.</p>`}`);
        put($("#agent-log"),html`<p>Workspace ID · <code>${r.id}</code></p>${r.events.map(x=>html`<p>${x.at} s · ${x.text}</p>`)}${r.requests.map(x=>html`<p>${x.seq} · ${x.purpose} · ${x.status||x.outcome} · ${x.url}</p>`)}`);
        if(!isSet)matrix(state,data);
        if(!active(r)&&last&&r.state==="finished")$("#announce").textContent=isSet?"Questions ready":"Trials finished";
      }
      if(state.lost){say();state.lost=false}
      if(active(state.data.run)){
        $("#agent-time").textContent=Math.max(0,Math.floor((Date.now()-Date.parse(row.started))/1000))+" s";
        timer=setTimeout(poll,650);
      }
    }catch(e){
      if(my!==epoch)return;
      if(e instanceof TypeError){say("Connection lost. Reconnecting…");state.lost=true;timer=setTimeout(poll,2200)}
      else error(e);
    }
  }
  await poll();
}

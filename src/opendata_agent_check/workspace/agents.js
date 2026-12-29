"use strict";
// Uses the workspace's escaped templates, authenticated API and route epoch.
const methodName = c => c==="alone"?"Fixed pages":c==="mcp"?"MCP":c==="fetch"?"Direct":"Guided";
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
  put(page,html`${heading("New run / Agent tests")}<div class="row"><h1>Prepare questions</h1><a class="btn right" href="#questions">Saved question sets</a><a href="#new">Portal checks →</a></div>
    <p>Start with a fresh sample or reuse a set from this portal. You’ll review the questions before any trials begin.</p>
    ${saved.length?html`<section class="panel pad space"><h2>Saved configurations</h2>
      ${saved.map(r=>html`<p class="sub"><a href="#new/${r.id}">${r.configuration} →</a> · ${r.settings.model} · ${r.questionCount} questions</p>`)}</section>`:""}
    <form class="split setup" id="generate"><section class="panel pad"><h2><span class="ordinal">1</span>Choose a portal</h2>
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
    put($("#cost"),html`${matching?html`<p class="sub">From check ${short(check.id)} · ${pinned?"Pinned resources":"Fresh sample. Choose specific datasets on the scan to pin resources."}</p>`:""}${kv("Sample",pinned?"Selected resources · "+check.sample.size+" datasets":"Up to "+$("#sample").value+" datasets")}${kv("Portal requests","Up to "+$("#budget").value)}${kv("Minimum interval",$("#interval").value+" s")}${kv("Model requests","None")}`);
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

// Read-only rendering. Only expand known, unmodified templates. Field values
// are data and never participate in a second pass through the template.
const promptTemplates=new Map([
  ["row-count",'How many rows does the table "table" of the dataset "dataset" have?'],
  ["distinct-values",'How many different values does the column "column" have in the table "table" of the dataset "dataset"?'],
  ["keyed-value",'In the table "table" of the dataset "dataset", exactly one row has the value "key_value" in the column "key_column". What is that row\'s value in the column "column"?'],
  ["sum",'What is the sum of the values in "column" across the entire table?'],
  ["average",'What is the arithmetic mean of "column" across the entire table? Round to two decimal places, with ties rounded away from zero.'],
  ["minimum",'What is the smallest value in "column" across the entire table?'],
  ["maximum",'What is the largest value in "column" across the entire table?'],
  ["grouped-counts",'Across the entire table, how many rows have each listed category in "column"?']
]);
function readableQuestion(q){
  const {sentence,template,fields:f}=q;
  if(q.custom||q.grading||!f||!promptTemplates.has(template)||promptTemplates.get(template)!==sentence)return sentence;
  const filled=k=>typeof f[k]==="string"&&f[k].trim().length>0;
  if(!filled("table")||!filled("dataset")||template!=="row-count"&&!filled("column"))return sentence;
  const quote=s=>"“"+s+"”", table=quote(f.table), dataset=quote(f.dataset), column=quote(f.column);
  if(template==="row-count")return "In "+dataset+", how many rows does "+table+" contain?";
  if(template==="distinct-values")return "In "+dataset+", how many distinct "+column+" values are in "+table+"?";
  if(template==="keyed-value"){
    if(!filled("key_column")||!filled("key_value"))return sentence;
    return dataset+" · In "+table+", what is "+column+" for the single row where "+quote(f.key_column)+" equals "+quote(f.key_value)+"?";
  }
  if(template==="grouped-counts"){
    const keys=Object.keys(f).filter(k=>/^category \d+$/.test(k)).sort((a,b)=>Number(a.slice(9))-Number(b.slice(9)));
    if(!keys.length||!keys.every((key,i)=>key==="category "+(i+1)&&filled(key)))return sentence;
    return dataset+" · In "+table+", how many rows have each of these values in "+column+"? "+keys.map(k=>quote(f[k])).join(", ");
  }
  return dataset+" · "+table+" · "+sentence.replace('"column"',()=>column);
}
function questionLine(q){
  const text=readableQuestion(q);
  return html`<p class="question-line">${text!==q.sentence?html`<span class="reading-label">In plain language</span>`:""}${text}</p>`;
}
function questionFields(q){
  return html`<div class="fields">${Object.entries(q.fields||{}).map(([k,v])=>html`<div><span>${k.replaceAll("_"," ")}</span> ${v??"—"}</div>`)}</div>`;
}
function questionText(q){
  return html`${questionLine(q)}
    <details class="prompt-detail"><summary>Original prompt and fields</summary>
      <p class="question-line">${q.sentence}</p>${questionFields(q)}</details>`;
}
// Source positions are display hints only. Attempts, reports and the CLI
// keep their run-local numbers, even when the source is no longer available.
async function sourcePositions(id){
  const row=byId(id);
  if(row?.kind!=="questions"||row.state!=="finished")return;
  let data;
  try{data=await api("read",{id})}catch{return}
  const source=data.run, questions=source?.view?.questions;
  if(source?.id!==id||source.kind!=="questions"||source.state!=="finished"||!Array.isArray(questions))return;
  const positions=new Map();
  for(const [i,q] of questions.entries()){
    if(typeof q?.id!=="string"||!q.id||positions.has(q.id))return;
    positions.set(q.id,i+1);
  }
  return positions;
}
function sourceSuffix(positions,q,i,spoken=false){
  const number=positions?.get(q.id);
  return number&&number!==i+1?(spoken?", source question ":" · Source Q")+number:"";
}
function topic(q){
  return q.fields.table||q.fields.dataset||q.fields.table_id;
}
function setupTrials(row,copy){
  const questions=row.view.questions, s=copy?.settings||{}, launch=nonce();
  const bases=sorted().filter(r=>r.kind==="agent"&&r.state==="finished"&&r.settings.url===row.settings.url);
  const pinned=copy?.state==="finished"?copy:bases.find(r=>r.pinned&&!r.needsNewBaseline);
  const priorVersion=!!copy?.needsNewBaseline;
  const indexModels=index.models;
  const connection=index.mcp.find(m=>m.origin+"/"===row.settings.url&&m.platform===row.view.platform);
  const procurementIds=row.procurementIds||[];
  const metrics=questions.filter(q=>!q.custom&&row.aggregateIds?.includes(q.id)&&
    ["sum","average","minimum","maximum","grouped-counts"].includes(q.template)).map(q=>q.id);
  put($("#schedule"),html`<form class="split setup" id="trial-form">
    <section class="panel pad question-chooser"><div class="row"><h2 id="question-heading" tabindex="-1"><span class="ordinal">2</span>Review questions</h2><a class="btn right" id="add-question" href="#build/${row.id}">+ Add question</a><a class="btn" id="import-questions" href="#import/${row.id}">Import questions</a></div>
      <p class="sub">Choose up to 15 questions. PortalScope rechecks portal answers. User-supplied keys stay fixed. Manual questions are excluded from accuracy.</p>
      <div class="row space chooser-tools">
        <input type="search" id="find-question" aria-label="Filter questions by number, topic or prompt" placeholder="Find a question…">
        <span id="picked" role="status"></span>
        <button class="link" type="button" id="all">Select all</button>
        <button type="button" class="link" id="selection">Show selected</button>
        <button type="button" class="link right" id="to-settings">Review trial settings →</button>
        ${procurementIds.length&&procurementIds.length<=15?html`<button type="button" class="link" id="procurement-metrics">Select procurement calculations (${procurementIds.length})</button>`:""}
        ${metrics.length?html`<button type="button" class="link right" id="grant-metrics">Select grant calculations (${metrics.length})</button>`:""}</div>
      ${row.settings.finding?html`<p class="callout">From ${title(row.settings.finding)}. A correct answer alone cannot establish how the agent discovered the API.</p>`:""}
      <div class="choices" role="group" aria-labelledby="question-heading" tabindex="0">
      <p id="no-questions" class="empty" hidden>No questions match this filter.</p>
      ${questions.map((q,i)=>html`<div class="pick"><label><input name="question" type="checkbox" value="${q.id}">
        <span class="k">Q${i+1}</span> &nbsp; ${gradingName(q)} · ${topic(q)}${q.fields.column?" · "+q.fields.column:""}</label>
        <span class="tag menu" hidden></span>
        ${q.custom?provenance(q):""}${questionText(q)}</div>`)}</div>
      <details class="sample-notes"><summary>Sampled datasets and exclusions</summary><p>${row.view.datasets.join(" · ")}</p>
        <p>Skipped candidates · ${row.view.skipped.join(", ")||"None"}</p></details>
    </section>
    <section class="panel pad preview"><div class="row"><h2 id="settings-heading" tabindex="-1"><span class="ordinal">3</span>Configure trials</h2>
      <button type="button" class="link right" id="to-questions">Back to questions</button></div>
      ${priorVersion?html`<p class="callout">These settings come from a different or unknown PortalScope version. No baseline selected. Review the questions and settings before running a new test.</p>`:
      copy?html`<p class="callout">Rerunning ${short(copy.id)}. Review the model and settings. Private trace capture and model consent reset for every run.</p>`:""}
      <button class="plan-jump" type="button" id="to-estimate"><span id="trial-total"></span><span>Review plan ↓</span></button>
      <label class="sub">Model<select id="agent-model">${indexModels.map(m=>html`<option value="${m}">${m==="scripted"?"Scripted · first page":m}</option>`)}</select></label>
      <div id="model-note" class="note"></div>
      <h3 class="sub">Access methods</h3><div class="methods"><label><input id="direct" type="checkbox">Direct</label><label><input id="guided" type="checkbox">Guided</label>
        <label><input id="mcp" type="checkbox" aria-describedby="mcp-note">MCP</label></div>
      <p class="note">Direct and Guided use the portal API. Guided also receives API instructions when available.</p>
      <div id="mcp-note" class="note" aria-live="polite"></div>
      <details id="trial-extras"><summary>Pagination, counts &amp; aggregate tools <span id="active-extras"></span></summary>
      <label class="space"><input type="checkbox" id="fixed-pages" aria-describedby="page-note">Supply fixed pages without tools</label>
      <label><input type="checkbox" id="page-guidance" aria-describedby="page-note">Suggest the next page</label>
      <label><input type="checkbox" id="retain-extrema" aria-describedby="page-note">Keep a running minimum or maximum</label>
      <p id="page-note" class="note" aria-live="polite"></p>
      <label><input type="checkbox" id="count-guidance" aria-describedby="count-note">Explain how to get an MCP row count</label>
      <label><input type="checkbox" id="minimal-count" aria-describedby="count-note">Remove column selection from the count query</label>
      <p id="count-note" class="note">Select MCP and only row-count questions. Tool descriptions explain how to request a total and when a sample is insufficient.</p>
      <label class="space"><input type="checkbox" id="aggregates" aria-describedby="aggregate-note">Dedicated aggregate operations</label>
      <p class="note" id="aggregate-note" aria-live="polite"></p>
      <div id="scope-options" hidden>
        <label><input type="checkbox" id="scope-guide" aria-describedby="scope-note">Explain procurement scopes</label>
        <label id="guide-length" hidden>Guidance length<select id="guide-style">
          <option value="full">Full glossary</option><option value="brief">Brief glossary · Fetch only</option>
        </select></label>
        <p class="note" id="scope-note" aria-live="polite"></p>
      </div>
      </details>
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
      <div id="retest-scope" aria-live="polite"></div>
      <h3 class="space">Run limits</h3><div class="options agent-options">
      ${[["attempts","Attempts",1,3,1],["budget","Portal requests",1,200,120],["interval","Interval (s)",0,30,row.settings.interval],
         ["seconds","Time limit (s)",1,3600,600],["tokens","Token allowance",10000,2000000,100000]].map(([k,name,min,max,v])=>html`<label>${name}<input id="${k}" type="number" required min="${min}" max="${max}" value="${s[k]??v}"></label>`)}
      </div>
      <label class="space"><input id="trace" type="checkbox">Save private trace</label>
      <p id="trace-note" class="note">Optional trace files can contain portal data, prompts and answers. Call metadata is always saved.</p>
      <div class="callout" id="estimate" tabindex="-1" role="region" aria-label="Trial plan"></div>
      <label class="space" id="authorize" hidden><input type="checkbox" id="consent">Send the target, prompts, guidance and returned portal data to this local model.</label>
      <p class="note">Local models require fully visible question fields. Masked questions are available to the script only.</p>
      <button id="test-agent" class="primary space">Start agent test →</button>
    </section></form>`);
  function jump(selector){
    const heading=$(selector);
    heading.focus({preventScroll:true});
    heading.closest("section").scrollIntoView({block:"start"});
  }
  on($("#to-settings"),()=>jump("#settings-heading"));
  on($("#to-questions"),()=>jump("#question-heading"));
  const picks=[...document.querySelectorAll("[name=question]")];
  on($("#to-estimate"),()=>{
    $("#estimate").focus({preventScroll:true});
    $("#estimate").scrollIntoView({block:"start"});
  });
  const search=$("#find-question");
  // Search changes visibility only. Enter must never launch a trial.
  search.onkeydown=e=>{if(e.key==="Enter")e.preventDefault()};
  const terms=questions.map((q,i)=>["Q"+(i+1),gradingName(q),topic(q),q.fields.column,readableQuestion(q),q.sentence].join(" ").toLowerCase());
  const initial=s.selected||row.settings.addedIds||(row.settings.added?[row.settings.added]:[questions[0].id]);
  picks.forEach(b=>b.checked=initial.includes(b.value));
  $("#direct").checked=!s.conditions||s.conditions.includes("fetch");
  $("#guided").checked=!s.conditions||s.conditions.includes("fetch-guided");
  const mcp=$("#mcp");
  mcp.checked=!!connection&&!!s.conditions?.includes("mcp");
  if(!connection&&s.conditions?.includes("mcp"))say("MCP is unavailable. Restore the local registration or review the remaining methods.");
  const paging=$("#page-guidance");
  const retain=$("#retain-extrema"), countGuide=$("#count-guidance");
  const controlled=$("#fixed-pages");
  controlled.checked=["fixed","fixed-retain"].includes(s.page_guidance);
  paging.checked=!!s.page_guidance&&!controlled.checked;
  retain.checked=["retain","fixed-retain"].includes(s.page_guidance);
  countGuide.checked=!!s.count_guidance;
  const minimal=$("#minimal-count");
  minimal.checked=s.count_guidance==="minimal";
  const countMode=()=>minimal.checked?"minimal":countGuide.checked;
  const pageMode=()=>controlled.checked?(retain.checked?"fixed-retain":"fixed"):retain.checked?"retain":paging.checked;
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
  $("#agent-base").value=priorVersion?"":pinned?.id||"";
  if(s.model&&indexModels.includes(s.model))$("#agent-model").value=s.model;
  else if(s.model)say("The original model is unavailable. This setup uses the scripted probe.");
  let selectedOnly=!!copy||!!row.settings.added;
  const selected=()=>picks.filter(b=>b.checked).map(b=>b.value);
  const methods=()=>controlled.checked?["alone"]:[$("#direct").checked&&"fetch",$("#guided").checked&&"fetch-guided",mcp.checked&&"mcp"].filter(Boolean);
  function mcpReview(){
    if(!mcp.checked)return null;
    const calls=selected().length*+$("#attempts").value*connection.callsPerTrial;
    return {...connection,calls,requests:calls+connection.extraRequests};
  }
  function update(){
    const real=$("#agent-model").value!=="scripted";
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
    const local=index.sites.some(site=>site===new URL(row.settings.url).origin);
    const extrema=local&&selected().length&&!questions.some(q=>selected().includes(q.id)&&!["minimum","maximum"].includes(q.template));
    controlled.disabled=!extrema||$("#aggregates").checked||$("#scope-guide").checked||$("#trace").checked;
    if(controlled.disabled)controlled.checked=false;
    $("#direct").disabled=$("#guided").disabled=controlled.checked;
    if(controlled.checked){
      $("#direct").checked=$("#guided").checked=false;
      $("#trace").disabled=true;
      $("#guidance").value="adapter";
    }
    mcp.disabled=controlled.checked||!connection||privateItems.length>0||useProof;
    if(mcp.disabled)mcp.checked=false;
    const count=selected().length*methods().length*+$("#attempts").value;
    const limit=mcpReview()?.calls;
    if(connection||!$("#mcp-note").children.length)put($("#mcp-note"),!connection?html`<details class="mcp-help"><summary>Enable local MCP</summary>
        <p>Register this local portal root on the workspace owner with <code>--local</code> and
        <code>${row.view.platform==="ckan"?"--ckan-mcp ORIGIN --ckan-mcp-entry FILE":"--dkan-mcp ORIGIN"}</code>.
        See the workspace guide for the trusted profile and loopback requirements.</p></details>`:
      controlled.checked?"No tools are available during fixed pages.":mcp.disabled?"MCP requires generated questions without private grading.":html`<div class="mcp-setup">
        <div class="row"><b>Local MCP · ${connection.transport}</b><span class="tag right">Read only</span></div>
        <div class="wrap">${connection.profile} · ${connection.version}</div>
        ${mcp.checked?html`<p>Up to ${limit} tool calls · ${limit+connection.extraRequests} protocol requests</p>
          <p>Permitted operations · ${connection.operations.join(" · ")}</p>
          <p>PortalScope checks the server’s tools at launch. ${connection.transport==="stdio"?"The local CKAN program makes its own portal requests.":"DKAN uses this site's /mcp endpoint."}</p>`:
          "Select MCP to review operations and limits."}</div>`);
    const allowed=!controlled.checked&&real&&eligible.length>0&&!mixed&&!mcp.checked;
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
    paging.disabled=!extrema||controlled.checked||aggregate.checked||guide.checked||$("#trace").checked;
    if(paging.disabled)paging.checked=false;
    retain.disabled=!paging.checked&&!controlled.checked;
    if(retain.disabled)retain.checked=false;
    countGuide.disabled=!local||!mcp.checked||$("#trace").checked||!selected().length||
      questions.some(q=>selected().includes(q.id)&&q.template!=="row-count");
    if(countGuide.disabled)countGuide.checked=false;
    minimal.disabled=!countGuide.checked;
    if(minimal.disabled)minimal.checked=false;
    $("#page-note").textContent=controlled.checked?"The model receives one numeric column from a table of 101–300 rows, in cumulative pages of 100. Each reply is scored against the rows supplied so far. Earlier replies and scores stay private.":
      paging.disabled?"Select only local minimum or maximum questions. Turn off traces and extra operations.":
      retain.checked?"PortalScope suggests the next offset and asks the agent to remember its best value across pages. No calculation is added.":
      "PortalScope asks the agent to check all pages and gives the next offset on complete pages that report more rows. Existing limits still apply.";
    const numbers=picks.flatMap((p,i)=>eligible.includes(p.value)?["Q"+(i+1)]:[]);
    $("#aggregate-note").textContent=mcp.checked?"MCP runs use the registered read tools without dedicated aggregates.":brief?"Brief guidance verifies the assigned table at setup. Execution is disabled.":!ids.length?"Available on registered local grant and procurement tables only.":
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
    const query=search.value.trim().toLowerCase();
    if(!picked)selectedOnly=false;
    $("#selection").textContent=selectedOnly?"Show all "+picks.length:"Show selected";
    picks.forEach((b,i)=>{
      b.disabled=!b.checked&&picked>=15;
      const pick=b.closest(".pick"), badge=$(".menu",pick);
      pick.hidden=(selectedOnly&&!b.checked)||!terms[i].includes(query);
      const manualTools=useProof&&row.evidenceIds.includes(b.value);
      badge.hidden=(!aggregate.checked&&!guide.checked&&!useProof)||!b.checked;
      badge.textContent=brief?"Brief guide + fetch":guide.checked?(aggregate.checked?"Guide + aggregates":"Guide + fetch"):manualTools?proofTitle(mode()):aggregate.checked&&ids.includes(b.value)?"Fetch + aggregates":"Fetch only";
    });
    const visible=picks.filter(b=>!b.closest(".pick").hidden);
    const hidden=picked-visible.filter(b=>b.checked).length;
    const notice=picked+" of "+picks.length+" selected"+(hidden?" · "+hidden+" hidden":"")+
      (picks.length>15&&picked===15?" · Limit reached, clear one to change":"")+
      (query||selectedOnly?" · "+visible.length+" shown":"");
    if($("#picked").textContent!==notice)$("#picked").textContent=notice;
    $("#no-questions").hidden=!!visible.length;
    $("#all").textContent=picks.length>15||picked===picks.length?"Clear all":"Select all";
    $("#all").hidden=!!query||selectedOnly||(!picked&&picks.length>15);
    if(query)$("#selection").textContent="Clear filters";
    $("#selection").disabled=!picked&&!query;
    const extra=[...$("#trial-extras").querySelectorAll("input:checked")].map(b=>b.parentElement.textContent.trim());
    $("#active-extras").textContent=extra.length?" · "+extra.length+" active":"";
    $("#trial-total").textContent=amount(count,"planned trial");
    $("#model-note").textContent=controlled.checked&&!real?"The script exercises each checkpoint and submits no answer. Choose a local model to measure accuracy.":real?"Local OpenAI-compatible model. Only operator-enabled models are available.":
      (privateItems.length?"The script fetches one page and always declines user-supplied and manual questions. Choose a local model to test answers.":"A fixed script reads one API page using table IDs. This exercises the route and grader. No AI model is involved.")+
      (indexModels.length===1?" Enable a local model at startup with --agent-model NAME.":"");
    const baseline=byId($("#agent-base").value), previous=baseline?.settings;
    const overlap=selected().filter(id=>previous?.selected?.includes(id)&&!manual.some(q=>q.id===id)).length;
    const shared=methods().filter(method=>previous?.conditions?.includes(method));
    put($("#estimate"),html`<b>${amount(picked,"question")} × ${amount(methods().length,"method")} × ${amount($("#attempts").value,"attempt")}</b>
      <h2 class="sub">${amount(count,"planned trial")}</h2>
      <p>${$("#agent-model").selectedOptions[0]?.textContent} · ${methods().map(methodName).join(" + ")||"Choose an access method"}</p>
      ${picked?html`<p>${picks.flatMap((b,i)=>b.checked?["Q"+(i+1)]:[]).join(" · ")}</p>`:""}
      ${extra.length?html`<p class="sky">${extra.join(" · ")}</p>`:""}
      ${baseline?html`<p>Baseline ${short(baseline.id)} · ${amount(overlap,"shared non-manual question")} · ${amount(shared.length,"shared method")}</p>
        ${baseline.needsNewBaseline?html`<p class="warn">Version mismatch. This trial uses your request budget but cannot count as a named repeat of this baseline. Choose No baseline to start a fresh evaluation.</p>`:""}
        ${previous.model!==$("#agent-model").value?html`<p class="warn">Different model. Same-model scores unavailable.</p>`:""}`:""}
      ${hidden?html`<p class="warn">${hidden} selected outside this filter</p>`:""}
      <p>Up to ${fixed||controlled.checked?0:count*8} tool calls · ${count*(controlled.checked?3:fixed?(consistency.checked?2:1):12)*(real?3:1)} ${real?"model requests including retries":"scripted turns"} · 4,096 tokens per reply. One request may exceed the token allowance.</p>`);
    put($("#retest-scope"),baseline?html`<div class="callout"><b>Retest against ${short(baseline.id)}</b>
      <p>${amount(overlap,"non-manual question")} in common · ${shared.map(methodName).join(" + ")||"No shared methods"} ·
      up to ${amount(Math.max(0,Math.min(previous.attempts||0,+$("#attempts").value)),"attempt")} each</p>
      ${previous.model!==$("#agent-model").value?html`<p class="warn">Model changed. Same-model retest scores will be unavailable.</p>`:""}
      ${shared.includes("fetch-guided")&&previous.guidance!==$("#guidance").value?html`<p class="warn">Guidance changed. Guided scores may be excluded.</p>`:""}
      <p class="note">Matching also requires compatible settings, unchanged answer keys and completed attempts on both sides.</p></div>`:"");
    $("#test-agent").textContent=real?(baseline?"Start model retest →":"Start model test →"):(baseline?"Start scripted retest →":"Start scripted test →");
    $("#test-agent").disabled=!count||fixed&&picked!==1||real&&!$("#consent").checked;
  }
  $("#trial-form").oninput=e=>{
    if(e.target===search)$(".choices").scrollTop=0;
    if(e.target.name==="question"||["guided","direct","mcp","attempts","budget","interval","seconds","tokens","guidance","aggregates","fixed-pages","page-guidance","retain-extrema","count-guidance","minimal-count","trace","scope-guide","guide-style","proof-mode","evidence-fields","consistency","skeleton","lookup-first"].includes(e.target.id))$("#consent").checked=false;
    update();
    if(e.target.name==="question"&&e.target.closest(".pick").hidden)$("#selection").focus();
  };
  on($("#selection"),()=>{
    selectedOnly=!search.value.trim()&&!selectedOnly;
    search.value="";
    update();
    $(".choices").scrollTop=0;
    if($("#selection").disabled)search.focus();
  });
  $("#agent-model").onchange=()=>{$("#consent").checked=false;update()};
  on($("#all"),()=>{const clear=picks.length>15||picks.every(b=>b.checked);picks.forEach(b=>b.checked=!clear);$("#consent").checked=false;update()});
  function chooseCalculations(ids){
    picks.forEach(b=>b.checked=ids.includes(b.value));
    search.value="";selectedOnly=true;$("#consent").checked=false;update();$(".choices").scrollTop=0;
  }
  if(metrics.length)on($("#grant-metrics"),()=>chooseCalculations(metrics));
  if($("#procurement-metrics"))on($("#procurement-metrics"),()=>chooseCalculations(procurementIds));
  update();
  $("#trial-extras").open=!!$("#active-extras").textContent;
  planButton($("#test-agent"),()=>({step:{op:"trials",source:row.id,selected:selected(),conditions:methods(),
    page_guidance:pageMode(),count_guidance:countMode(),scope_guide:guideMode(),baseline:$("#agent-base").value,model:$("#agent-model").value,evidence:mode(),aggregates:$("#aggregates").checked,
    guidance:$("#guidance").value,attempts:+$("#attempts").value,interval:+$("#interval").value,
    budget:+$("#budget").value,seconds:+$("#seconds").value,tokens:+$("#tokens").value,trace:$("#trace").checked}}));
  form($("#trial-form"),async()=>{
    const b=$("#test-agent"); b.disabled=true;
    const baseline=$("#agent-base").value;
    try{
      const result=await api("trials",{nonce:launch,source:row.id,selected:selected(),conditions:methods(),baseline,mcp_review:mcpReview(),
        page_guidance:pageMode(),count_guidance:countMode(),scope_guide:guideMode(),model:$("#agent-model").value,evidence:mode(),aggregates:$("#aggregates").checked,guidance:$("#guidance").value,attempts:+$("#attempts").value,interval:+$("#interval").value,
        budget:+$("#budget").value,seconds:+$("#seconds").value,tokens:+$("#tokens").value,trace:$("#trace").checked,consent:$("#consent").checked});
      go("run/"+result.id+"/"+baseline);
    }finally{b.disabled=false}
  });
}

const amount=(n,word)=>n+" "+word+(Number(n)===1?"":"s");
function grade(r,q,c,n){
  const tasks=r?.view?.tasks, match=t=>t.question===q&&t.condition===c&&t.attempt===n;
  if(!r||!r.settings.selected.includes(q)||!r.settings.conditions.includes(c)||n>r.settings.attempts)return "Absent";
  const admission=tasks?.admission.find(x=>x.id===q);
  if(admission&&admission.status!=="asked")return label(admission.status);
  const trial=tasks?.trials.find(match);
  if(trial?.outcome==="no-answer"&&trial.declined===true)return "Declined";
  if(trial)return trial.reason==="manual-review"?"Manual review":label(trial.outcome);
  if(tasks?.skipped.some(match))return "Skipped";
  if(tasks?.conditions[c]?.available===false)return "Unavailable";
  return active(r)?"Pending":"Unfinished";
}
function changedOutcomes(a){
  if(!a.matched||!a.methods.some(m=>m.method==="fetch"))return "";
  if(a.version!==2)return html`<p class="note">Changed attempts unavailable.</p>`;
  if(!a.changes.length)return html`<p class="note">No matched outcomes changed against Direct.</p>`;
  return html`<div class="access-changes">
    <div class="row"><h3>Changed outcomes</h3><span class="mut">${a.changes.length} comparisons vs Direct</span></div>
    <p class="note">Open an attempt to compare delivered previews. Wrong to no answer is a tie in correctness.</p>
    <div class="scroll" role="group" aria-label="Changed outcomes against Direct">${a.changes.map((x,i)=>html`
      <button type="button" data-access-change="${i}">
        <span class="${x.movement==="gained"?"good":x.movement==="lost"?"warn":"mut"}">${label(x.movement)}</span>
        <b>Q${x.question} · Attempt ${x.attempt}</b>
        <span>Direct ${label(x.direct.outcome)} → ${methodName(x.method)} ${label(x.alternative.outcome)}</span>
        <span class="right">Inspect →</span>
      </button>`)}</div>
  </div>`;
}
function fieldCounts(p){
  if(p.values_kept==null)return "";
  if(p.values!=null)return " · "+p.values_kept+" of "+p.values+" tracked values";
  return " · "+p.values_kept+" tracked values · "+p.nulls+" null · "+p.missing+" missing in preview";
}
function mcpPage(p){
  return html`<p class="note mcp-page"><b>${p.scope==="sample"?"Sample":"Page"} · ${p.rows_kept} of ${p.rows} returned rows fit</b>
    ${p.clipped?" · Preview clipped":""}${fieldCounts(p)}
    ${p.limit==null?"":" · Requested "+p.limit}${p.offset==null?"":" · Offset "+p.offset}
    ${p.total==null?"":" · Server reported "+p.total+" total"}${p.partial?" · Server marked partial":""}</p>`;
}
function evidenceSide(method,side){
  const delivery={sent:"Preview sent",returned_only:"Returned only",none:"No data preview",unknown:"Delivery unknown"};
  return html`<div class="access-side">
    <div class="row"><b>${method} · ${label(side.outcome)}</b><span class="mut">${delivery[side.delivery]}</span></div>
    <div class="note">Initial guidance · ${side.guidance==null?"Unknown":side.guidance?"Recorded":"None"}</div>
    ${side.previews.map(p=>html`<p class="note"><b>Call ${p.call} · ${p.tool}</b> ·
      ${p.rows==null?"Row coverage unknown":p.rows_kept+" of "+p.rows+" complete rows in preview · "+label(p.scope)}
      ${p.offset==null?"":" · Offset "+p.offset}
      ${fieldCounts(p)}${p.total==null?"":" · Server reported "+p.total+" total"}${p.partial?" · Server marked partial":""}
      ${p.clipped==null?" · Clipping unknown":p.clipped?" · Preview clipped":" · Preview intact"}</p>`)}
  </div>`;
}
function accessEvidence(a,i,n,c){
  const changes=a?.changes?.filter(x=>x.question===i+1&&x.attempt===n&&(c==="fetch"||x.method===c))||[];
  return changes.map(x=>html`<section class="access-evidence"><h3>${methodName(x.method)} · ${label(x.movement)} vs Direct · Attempt ${n}</h3>
    ${evidenceSide("Direct",x.direct)}${evidenceSide(methodName(x.method),x.alternative)}
    <p class="note">Counts apply to each preview. Pages may overlap. Delivery cannot establish use or explain the grade by itself.</p>
  </section>`);
}
function accessPanel(a){
  const matched=a.matched;
  return html`<section class="panel pad space" id="access-methods">
    <div class="row"><h2>Access methods</h2><span class="mut">${a.scripted?"Scripted exercise":"Single model run"} · ${matched} of ${a.planned} planned attempts matched${a.manual?" · "+a.manual+" manual excluded":""}</span></div>
    ${matched?html`<div class="metrics">${a.methods.map(m=>html`<section>
      <div class="row"><span class="k">${methodName(m.method)}</span><b>${m.correct} / ${matched} correct</b></div>
      <p class="note">${m.gained===undefined?"Reference for this run":m.gained+" gained · "+m.lost+" lost · "+m.tied+" tied vs Direct"}</p>
      <p class="note">${m.delivery.unknown===matched?"Tool delivery unknown":"Tool data sent on "+m.delivery.sent+" of "+matched+(m.delivery.unknown?" · "+m.delivery.unknown+" unknown":"")}</p>
    </section>`)}</div>`:
      html`<p class="note warn">No shared completions. ${a.methods.filter(m=>!m.available).map(m=>methodName(m.method)+" unavailable. ").join("")}Scores withheld.</p>`}
    ${changedOutcomes(a)}
    ${a.methods.filter(m=>Object.keys(m.stops||{}).length).map(m=>html`<p class="note">${methodName(m.method)} cut short · ${Object.entries(m.stops||{}).map(([reason,n])=>label(reason)+" "+n).join(" · ")}</p>`)}
    <details><summary>How coverage and delivery were counted</summary>
      <p class="note">Each requested method must finish the same question and attempt with a grade. A no-answer outcome counts as completed. The trial matrix below includes unmatched results.</p>
      ${a.methods.map(m=>html`<p class="note"><b>${methodName(m.method)}</b> · ${m.completed} completed · ${m.unadmitted} outside admission · ${m.unavailable} unavailable · ${m.cut} cut short · ${m.skipped} skipped · ${m.ungraded} ungraded · ${m.outside_correct} correct outside the match</p>
        ${matched?html`<p class="note">Matched · ${m.wrong} wrong · ${m.no_answer} no answer · Tool data · ${m.delivery.returned_only} returned only · ${m.delivery.none} without data</p>`:""}`)}
      <p class="note">Sent means a successful tool preview reached a later turn. It may be partial. Delivery cannot establish use.</p>
    </details></section>`;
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
  if(r.settings.conditions.length<2)return "";
  const sides=r.settings.conditions.map(c=>journeyFor(r,q,c,n)?.calls||[]);
  const count=Math.max(...sides.map(calls=>calls.length));
  if(!count)return "";
  function received(call){
    if(!call)return "—";
    const state=call.shown?(call.state==="error"?"Error delivered":"Delivered"):label(call.state);
    return (call.tool?call.tool+" · ":"")+state;
  }
  return html`<div class="scroll space"><table class="routes" aria-label="Calls by access method">
    <thead><tr><th>Call</th>${r.settings.conditions.map(c=>html`<th>${methodName(c)}</th>`)}</tr></thead>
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
function targetLabel(status){
  return ({row:"Row ID and target value matched",value:"Target value only · row identity unverified",
    clipped:"Target value beyond preview cutoff","not-seen":"No target match in measured preview",
    "no-values":"No tracked values in preview",unknown:"Target delivery unknown"})[status];
}
// Keep the grade independent of the strongest confirmed target observation.
// Only display counts from the corresponding call. Overlapping pages cannot be added.
function targetComparison(r,q,n){
  const tv=r.targetVisibility, cs=r.settings.conditions;
  if(!tv||cs.length<2||r.state!=="finished")return "";
  const rows=cs.map(c=>{
    const j=journeyFor(r,q,c,n);
    const t=j&&tv.trials.find(x=>x.trial===j.trial&&x.method===c&&x.attempt===n&&x.question===j.number);
    const observedCalls=t?.calls.filter(x=>x.confirmed)||[];
    const observation=observedCalls.find(x=>x.state===t.status);
    const call=observation&&j.calls.find(k=>k.trial===t.trial&&k.call===observation.call);
    const page=call&&(c==="mcp"?r.mcpVisibility?.pages.find(p=>p.trial===t.trial&&p.call===call.call&&p.confirmed):call.coverage);
    const g=grade(r,q.id,c,n);
    const missing=!j&&["Skipped","Unavailable","Absent"].includes(g);
    return {c,g,t,call,kept:page?.rows_kept,missing,count:observedCalls.length};
  });
  if(!rows.some(x=>x.t))return "";
  const observed={row:"Row and value matched",value:"Value only · Row unverified",clipped:"Value beyond cutoff",
    "not-seen":"No match in preview","no-values":"No values in preview"};
  return html`<section class="target-comparison" aria-labelledby="target-head">
    <h3 id="target-head">Evidence and answer · Attempt ${n}</h3>
    <ul>${rows.map(({c,g,t,call,kept,missing,count})=>html`<li>
      <div class="row"><b>${methodName(c)}</b><span class="right ${g==="Correct"?"good":g==="Wrong"?"warn":"mut"}">${g}</span></div>
      <p>${missing?"No attempt":observed[t?.status]||"Target delivery unknown"}</p>
      ${Number.isInteger(kept)?html`<span>Call ${call.call} · ${amount(kept,"whole row")} in preview${count>1?" · Showing 1 of "+count+" measured calls":""}</span>`:""}
      ${t?.unmeasured?html`<span> · ${amount(t.unmeasured,"unmeasured data call")}</span>`:""}
    </li>`)}</ul>
    <p class="note">One preview per method, favoring a confirmed row match. Delivery cannot establish use.</p>
  </section>`;
}
function attemptPanel(r,q,c,n){
  const t=r.view?.tasks;
  const match=x=>x.attempt===n&&x.condition===c;
  const j=journeyFor(r,q,c,n);
  const target=r.targetVisibility?.trials.find(x=>x.trial===j?.trial);
  const trial=t?.trials.find(x=>x.question===q.id&&match(x));
  const quality=trial?.answer_quality, verdict=value=>value==null?"Unknown":value?"Pass":"Fail";
  const why=trial?.reason||t?.skipped.find(x=>x.question===q.id&&match(x))?.reason||
    t?.admission.find(x=>x.id===q.id)?.reason||t?.conditions[c]?.reason;
  return html`<section class="attempt"><div class="row"><b>${methodName(c)} · Attempt ${n}</b>
    <span class="tag right">${grade(r,q.id,c,n)}</span></div>
    ${t?html`<span class="tag menu">${c==="alone"?"No tools":c==="mcp"?"MCP · Read only":menuName(r,q)}</span>`:""}
    ${!r.settings.evidence?.startsWith("fix-")&&(hasAggregates(r,q)||q.grading?.mode==="manual"&&r.settings.evidence)?operationPath(j):""}
    ${target?html`<p class="callout target-observation"><b>Target row · ${targetLabel(target.status)}</b><br>
      ${target.status==="unknown"?"No confirmed measurement for this attempt.":"Measured in a preview followed by a reply. This does not establish use."}
      ${target.unmeasured?html`<br>Delivered data calls without a target check · ${target.unmeasured}`:""}</p>`:""}
    ${j?.fixedPages?html`<div class="checkpoints"><b>Answers as rows arrive</b>
      ${j.fixedPages.map(p=>html`<p>${p.rows} rows · ${label(p.outcome)}</p>`)}</div>`:""}
    ${reviewControls(r,trial)}
    ${why&&why!=="manual-review"?html`<p>${label(why)}</p>`:""}
    ${quality?html`<p class="note">Grouped counts · Facts ${verdict(quality.facts)} · Format ${verdict(quality.format)}</p>`:""}
    ${j?html`<p class="note">Replies ${j.turns} · Tool calls ${trial?.tool_calls??j.calls.length}${j.elapsed!=null?" · "+j.elapsed+" s":""}</p>
      ${j.guidance?html`<p class="note">${j.guidance==="adapter"?"PortalScope guide":"Portal description"} · ${j.sent?"sent with prompt":"delivery unconfirmed"}</p>`:""}
      ${j.calls.map(call=>{
        const facts=call.coverage;
        const observation=target?.calls.find(x=>x.call===call.call);
        const page=r.mcpVisibility?.pages.find(x=>x.trial===j.trial&&x.call===call.call);
        return html`<div class="step"><b>Call ${call.call} · Turn ${call.turn}${call.tool?" · "+call.tool:""}</b> <span class="mut">${label(call.state)}</span>
          <p class="note">${call.shown&&call.turn<j.turns?(call.state==="error"?"Error delivered to a later turn":"Delivered to a later turn"):call.state==="refused"||call.state==="stopped"?"No tool result delivered":active(r)&&!trial?"Delivery pending":"Delivery unconfirmed"}</p>
          ${call.pageStatus==="next"?html`<p class="note"><b>PortalScope suggested offset ${call.nextOffset}</b></p>`:""}
          ${call.pageStatus&&call.pageStatus!=="next"?html`<p class="note">No hint · ${({last:"last page",partial:"incomplete page",masked:"masked",unmeasured:"page unverified","no-total":"no confirmed total"})[call.pageStatus]||"unavailable"}</p>`:""}
          ${call.resourceMatch===false?html`<p class="note">Requested a different resource</p>`:""}
          ${call.queryRefusal?html`<p class="note">Query argument check · ${({"missing-resource":"Missing resource","extra-argument":"Unexpected argument","empty-columns":"Empty column list","invalid-resource":"Invalid resource","invalid-limit":"Invalid limit","invalid-offset":"Invalid offset","invalid-columns":"Invalid column selection"})[call.queryRefusal]||"Other argument issue"}</p>`:""}
          ${call.queryShape?html`<p class="note">Column selection · ${call.queryShape.projection} · Page size · ${call.queryShape.size} · ${call.queryShape.offsetSet?"Offset supplied":"Default offset"}</p>`:""}
          ${call.rowError?html`<p class="note">MCP row request failed · ${call.rowError==="rpc"?"protocol error":call.rowError==="tool"?"tool error":"other error"}</p>`:""}
          ${observation?html`<p class="note"><b>${targetLabel(observation.state)}</b>${observation.confirmed?"":" · Delivery unconfirmed"}</p>`:""}
          ${call.calculation?html`<p class="note wrap"><b>Verified by PortalScope</b> · ${call.calculation.operation} · ${call.calculation.scope}<br>
            Selected ${call.calculation.selected.length} · ${call.calculation.selected.join(", ")}<br>
            Result ${call.calculation.result} · ${call.answerAgrees==null?"Answer comparison unavailable":call.answerAgrees?"Final answer matches":"Final answer differs"}</p>`:
            call.verified?html`<p class="note">Verified whole-table result</p>`:facts?.state==="measured"?html`<p class="note">${facts.rows} rows returned · ${facts.rows_kept} complete rows in the prepared message${facts.total!=null?" · "+facts.total+" reported total":""}</p>`:
            page?mcpPage(page):call.data?html`<p class="note">${call.chars??"Unknown"} characters prepared${call.clipped?" · clipped":""} · Row coverage unknown</p>`:""}
          ${call.requests.map(seq=>{
            const req=r.requests.find(x=>x.seq===seq);
            return req?html`<p class="note wrap">Request ${seq} · ${req.method} ${req.status||req.outcome} · ${req.elapsed_ms??"—"} ms<br><code>${req.url}</code></p>`:"";
          })}</div>`;
      })}
      ${!j.calls.length&&!j.fixedEvidence?html`<p class="note">No tool call recorded.</p>`:""}`:html`<p class="note">No recorded journey for this attempt.</p>`}</section>`;
}
function movementPanel(r,delta){
  if(!delta.comparable||!delta.transitions)return "";
  const byQuestion=new Map(r.view.questions.map((q,i)=>[q.id,i+1]));
  const changed=delta.transitions.length;
  const matched=delta.matched.length;
  return html`<div class="movement">
    <div class="row"><h3>${delta.provisional?"So far · ":""}${matched?"Matched attempts · "+changed+" of "+matched+" gained or lost":delta.provisional?"Waiting for paired answers":"No shared graded completions"}</h3>
      ${delta.mode==="models"?html`<span class="note">${delta.models.join(" → ")}</span>`:""}</div>
    ${delta.conditions.filter(x=>x.pairs).map(x=>{
      const m=x.movement;
      const revised=delta.transitions.filter(t=>t.condition===x.condition);
      return html`<section class="movement-method">
        <div class="row"><strong>${methodName(x.condition)}</strong><span class="mut">${x.before} → ${x.after} correct of ${x.pairs} matched</span></div>
        <div class="movement-counts">
          <span class="good"><strong>${m.gained}</strong> Gained</span>
          <span class="warn"><strong>${m.lost}</strong> Lost</span>
          <span><strong>${m.both_correct}</strong> Correct both times</span>
          <span><strong>${m.neither_correct}</strong> Neither answer correct</span>
        </div>
        ${revised.length?html`<div class="row changes">${revised.map(t=>html`<button type="button"
          class="${t.direction==="lost"?"warn":"good"}" data-change="${delta.transitions.indexOf(t)}"
          aria-label="Inspect ${methodName(t.condition)}, question ${byQuestion.get(t.question)}, attempt ${t.attempt}, ${t.direction}">
          ${label(t.direction)} · Q${byQuestion.get(t.question)} · Attempt ${t.attempt} →</button>`)}</div>`:""}
        ${delta.mode==="models"?"":html`<p class="note">Matched · ${x.runs.map(side=>side.paired.wrong+" wrong, "+side.paired["no-answer"]+" no answer ("+side.paired_declined+" explicit declines)").join(" → ")}</p>`}
        ${x.pairs>x.moved.up+x.moved.down+x.moved.same?html`<p class="note">By question · ${x.moved.up} improved · ${x.moved.down} declined · ${x.moved.same} unchanged across matched attempts</p>`:""}
      </section>`;
    })}
    ${delta.outside?html`<p class="sub">Excluded trials · Baseline ${delta.outside[0]} · Current ${delta.outside[1]}. Counts can overlap.</p>`:
      html`<p class="note">Provisional. Pending attempts stay outside the score.</p>`}
    <p class="note">A gain means an answer became correct. A loss means it stopped being correct. This comparison alone cannot establish the cause.</p>
  </div>`;
}
function matrix(state,data){
  const {run:r,before,delta}=data, v=r.view, t=v?.tasks, s=r.settings, list=$("#trial-list");
  if(!v?.questions.length)return;
  const matched=(q,c,n)=>delta?.matched.some(([id,name,attempt])=>id===q&&name===c&&attempt===n);
  const keys=[];
  for(const [i,q] of v.questions.entries())for(let n=1;n<=s.attempts;n++)keys.push({q,n,i});
  if(!list.children.length){
    put(list,html`<table><thead><tr><th>Question / attempt</th>${s.conditions.map(c=>html`<th>${methodName(c)}</th>`)}</tr></thead>
      <tbody>${keys.map(({q,n,i},k)=>html`<tr><td><span class="k">Q${i+1}${sourceSuffix(state.positions,q,i)} · Attempt ${n}</span> &nbsp; ${gradingName(q)}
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
    b.setAttribute("aria-label","Question "+(i+1)+sourceSuffix(state.positions,q,i,true)+", "+methodName(c)+", attempt "+n+", "+b.textContent);
    b.setAttribute("aria-pressed",b===focus);
    b.className="cell"+(value==="Correct"?" good":value==="Wrong"?" warn":"");
  });
  const {q,n,i}=keys[+focus.dataset.idx], c=focus.dataset.method;
  const others=s.conditions.filter(x=>x!==c);
  $("#follow").hidden=!active(r);
  $("#follow").textContent=state.pin?"Follow live ↓":"Following latest";
  const comparison=before?"":targetComparison(r,q,n);
  const head=comparison?html`<div class="row sub"><h2>${gradingName(q)}</h2>${q.grading?provenance(q):html`<span class="tag on">Portal-verified answer key</span>`}</div>
    <p class="note">${topic(q)} · ${q.fields.column}</p>
    ${comparison}${questionText(q)}`:
    html`<h2 class="sub">${gradingName(q)}</h2><div class="sub">${provenance(q)}</div>${questionText(q)}`;
  put($("#case"),html`${section("Journey & evidence / Q"+(i+1)+sourceSuffix(state.positions,q,i))}${head}${before?"":accessEvidence(r.access,i,n,c)}${before?"":routes(r,q,n)}
    ${before?html`<p class="space k">Current · ${short(r.id)} · ${s.model}</p>`:""}
    ${attemptPanel(r,q,c,n)}
    ${before?html`<p class="space k">Baseline · ${short(before.id)} · ${before.settings.model}</p>
      ${matched(q.id,c,n)?"":html`<p class="note warn">${active(r)?"No matched completion yet.":"Unpaired evidence. Inspect each run separately."}</p>`}${attemptPanel(before,q,c,n)}`:
      others.map(m=>attemptPanel(r,q,m,n))}
    <p class="note">Delivery records what was sent. It cannot establish how the agent interpreted it.</p>`);
  bindReview(data);
  put($("#totals"),html`${totals(r)}`);
  const ops=v.journeys.filter(j=>hasAggregates(r,v.questions[j.number-1])).flatMap(j=>j.calls).filter(x=>x.tool&&x.tool!=="other"&&x.tool!=="fetch");
  const toolsLabel=run=>run.settings.conditions.includes("alone")?"Fixed pages":run.settings.mcp?run.settings.conditions.map(methodName).join(" + "):run.settings.scope_guide==="brief"?"Brief guide + fetch":run.settings.scope_guide?(run.settings.aggregates?"Scope guide + calculations":"Scope guide + fetch"):run.view?.tasks?.aggregate_tools==="procurement-v1"?"Procurement tools":
    run.settings.evidence?.startsWith("fix-")?"Fixed evidence":run.settings.aggregates||run.settings.evidence?"Grant tools":"Fetch only";
  const fixed=s.evidence?.startsWith("fix-");
  put($("#paired"),html`${s.mcp?html`<section class="callout" id="mcp-run"><div class="row">
    <b>Local MCP · ${s.mcp.profile} · ${s.mcp.version}</b>
    <span class="right">${s.mcp.transport} · ${t?.used?.mcp_calls??r.requests.filter(x=>x.sent&&x.purpose==="mcp:tools/call").length} / ${s.mcp.calls} tool calls · ${r.requestsSent.mcp} protocol requests sent${t?.used?.mcp_requests!=null?" · "+t.used.mcp_requests+" / "+s.mcp.requests+" charged":""}</span></div>
    ${t?.conditions.mcp?.available?html`<p>Available at setup · ${v.mcpTools?.join(" · ")||"See trial details"}</p>`:
      html`<p>${active(r)?"Checking server and tool permissions":"MCP unavailable · "+label(t?.conditions.mcp?.reason||"not-reached")}</p>`}
    ${r.mcpVisibility?html`<p class="note"><b>Row visibility</b> · ${r.mcpVisibility.pages.length} calls measured · ${r.mcpVisibility.confirmed} followed by a reply · ${r.mcpVisibility.clipped} with rows omitted to fit · ${r.mcpVisibility.partial} marked partial by the server<br>
      ${r.mcpVisibility.withValues} of ${r.mcpVisibility.tracked} field checks included a non-null value. Select a cell for page details. Pages may overlap.</p>`:""}
    </section>`:""}${r.targetVisibility?html`<section class="callout" id="target-rows"><b>Target rows · unique minimum and maximum</b>
      <p>Across ${r.targetVisibility.trials.length} attempts · Row and value ${r.targetVisibility.counts.row} · Value only ${r.targetVisibility.counts.value} · Beyond cutoff ${r.targetVisibility.counts.clipped} · No match ${r.targetVisibility.counts["not-seen"]} · No values ${r.targetVisibility.counts["no-values"]} · Unknown ${r.targetVisibility.counts.unknown}</p>
      <p class="note">One result per attempt. Select a minimum or maximum cell to inspect individual previews.</p></section>`:""}${r.grouped?html`<div class="callout"><b>Grouped answers · ${r.grouped.checked} checked of ${r.grouped.scheduled} scheduled</b>
      <p>Correct counts ${r.grouped.facts.passed} · Format passed ${r.grouped.format.passed} · Both ${r.grouped.both}</p>
      <p class="note">Discovery and retry were unmeasured. <a href="#discovery/payments">Explore the separate payment study →</a></p></div>`:""}
    ${s.count_guidance?html`<p class="callout" id="count-summary"><b>${s.count_guidance==="minimal"?"Minimal MCP count · No column selector":"MCP count guidance"}</b> · Tool descriptions distinguish a reported total from a sample.</p>`:""}
    ${s.conditions.includes("alone")?html`<section id="fixed-summary" class="callout"><b>Fixed pages · ${s.page_guidance==="fixed-retain"?"Running value reminder":"Neutral instructions"}</b>
      <p>Each checkpoint uses all rows supplied so far, without tools or previous answers. The final grade uses the full table.</p></section>`:s.page_guidance?html`<section id="page-summary" class="callout"><b>${s.page_guidance==="retain"?"Running minimum or maximum":"Next-page guidance"} · PortalScope</b>
      ${r.pagination?html`<p>${r.pagination.prepared} hints prepared · ${r.pagination.delivered} followed by a reply · ${r.pagination.followed} later pages returned at a suggested offset</p><p class="note">A matching offset alone cannot confirm the agent received the target value.</p>`:html`<p>Only the agent can request another page.</p>`}</section>`:""}
    ${s.scope_guide?html`<p class="callout"><b>${s.scope_guide==="brief"?"Brief procurement guide v1":"Procurement scope guide v2"}</b> · ${s.aggregates?"Business rules included with verified operations.":"Business rules included with fetch. No calculation tool offered."}</p>`:""}${fixed?html`<p class="callout"><b>Fixed correction · ${proofTitle(s.evidence)}</b><br>
    Verified evidence supplied on ${v.journeys.filter(j=>j.fixedEvidence).length} attempts · Draft result sent on ${v.journeys.filter(j=>j.draftResult).length}. ${s.evidence.includes("-align")?"At most one consistency review per attempt.":"One reply per attempt."} No tools.</p>`:s.evidence?html`<p class="callout"><b>Manual grant evidence · ${proofTitle(s.evidence)}</b>${lookupSummary(v)}.<br>Model requests for /llms.txt · ${r.guideRequests??"—"} attempts sent a request. Setup reads excluded. Review the explanation privately.</p>`:""}${s.aggregates?html`<p class="callout"><b>Aggregate operations</b> · ${v.questions.filter(q=>hasAggregates(r,q)).length} of ${v.questions.length} questions · ${ops.length} recorded calls · ${ops.filter(x=>x.verified).length} verified · ${ops.filter(x=>x.verified&&x.shown).length} delivered to a later turn</p>`:""}
    ${r.access&&!before?accessPanel(r.access):!before&&r.state==="finished"&&s.conditions.length>1&&!fixed&&v.questions.some(q=>q.grading?.mode!=="manual")?html`<p class="note">Access comparison unavailable. Inspect the individual attempts below.</p>`:""}
    ${t?.ended?html`<p class="warn sub">Run ended early · ${label(t.ended)}</p>`:""}
    ${before?html`<section class="panel pad space"><h2>${delta.mode==="models"?"Model comparison":delta.provisional?"Provisional comparison":"Comparison"} · ${short(before.id)} → ${short(r.id)}</h2>
      <p>${site(before)} · ${before.settings.model} · ${toolsLabel(before)} → ${site(r)} · ${s.model} · ${toolsLabel(r)}</p>
      ${s.evidence||before.settings.evidence?html`<p class="note">Manual evidence · ${proofTitle(before.settings.evidence)} → ${proofTitle(s.evidence)}. These explanations stay outside automatic grades.</p>`:""}
      ${movementPanel(r,delta)}
      ${delta.mode==="models"?html`<a href="#run/${r.id}/${before.id}">Return to portal comparison</a>`:
        canCompareModels(before,r)?html`<a class="btn" href="#run/${r.id}/${before.id}/models">Compare models →</a>`:
        r.state==="finished"&&delta.comparable?repeatPanel(r,before):""}
      ${delta.why.map(x=>html`<p class="warn sub">No paired verdict · ${x}</p>`)}
      ${delta.mode==="models"?(delta.comparable?modelScores(delta):""):delta.conditions.length?html`<details><summary>Trial schedule and usage</summary>
        ${delta.conditions.map(x=>html`<p class="sub"><b>${methodName(x.condition)}</b> · ${x.pairs} matched completions · ${x.scheduled} scheduled in common</p>
        <p class="note">${x.runs[0].tool_calls} → ${x.runs[1].tool_calls} tool calls · ${x.runs[0].tokens} → ${x.runs[1].tokens} tokens including estimates</p>`)}
        </details>`:""}
      ${delta.coverage.map(x=>html`<p class="note">${x}</p>`)}
      <details><summary>Baseline results · ${short(before.id)}</summary><div class="metrics">${totals(before)}</div>${before.view.questions.map((q,i)=>html`<p class="note">Q${i+1} · ${provenance(q)}</p>`)}<a href="#run/${before.id}">Inspect all baseline trials →</a></details></section>`:""}`);
  if(before)bindRepeat(r,before);
  for(const button of $("#paired").querySelectorAll("[data-change],[data-access-change]"))on(button,()=>{
    const access=button.hasAttribute("data-access-change");
    const t=access?r.access.changes[Number(button.dataset.accessChange)]:delta.transitions[Number(button.dataset.change)];
    const index=keys.findIndex(x=>(access?x.i+1:x.q.id)===t.question&&x.n===t.attempt);
    const cell=[...list.querySelectorAll(".cell")].find(b=>+b.dataset.idx===index&&b.dataset.method===(access?t.method:t.condition));
    if(!cell)return;
    state.pin=cell;state.scroll=scrollY;
    matrix(state,state.data);
    $("#work").classList.add("detail");
    $("#inspector").scrollTop=0;
    $("#inspector").focus();
    $("#work").scrollIntoView({block:"start"});
    if(cell.offsetHeight)cell.scrollIntoView({block:"nearest"});
  });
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
    <div class="row"><span class="mut wrap">${s.url} · ${date(row.started)}</span><button class="link" id="edit">${row.evaluationRun?"Name this repeat":"Name or pin run"}</button>
    ${isSet?"":html`<select id="base" class="short right" aria-label="Baseline"><option value="">No baseline</option>${options(sorted().filter(r=>r.kind==="agent"&&r.state==="finished"&&r.id!==id))}</select>`}</div>
    <div id="publisher-context">${isSet?publisherPath(id):""}</div>
    ${isSet?relatedWork(row):""}
    <section class="status panel space" id="stats"></section><div id="warning"></div>
    ${!isSet&&s.finding?html`<p class="callout">From ${title(s.finding)}. Table answers alone cannot prove the agent used this route.</p>`:""}
    ${!isSet&&nativeMode(s.evidence)?html`<div class="row callout"><b>Guidance visibility</b>
      <span>Follow metadata from the portal to the answer.</span><a class="right" href="#guidance/${id}/${baseline}">Review guidance →</a></div>`:""}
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
      put($("#actions"),html`<a class="btn" href="#new/${id}">${r.state==="finished"&&byId(s.source)?"Retest these questions":"Rerun"}</a>${r.state==="finished"&&byId(s.source)?html`<button id="save-config">${r.configuration?"Edit configuration":"Save configuration"}</button>`:""}<button id="report" class="primary">Generate report</button>`);
      if($("#save-config"))on($("#save-config"),()=>saveSetup(r));
      const saved=index.evaluations?.find(e=>e.baseline===id);
      const origin=index.evaluations?.find(e=>e.id===r.evaluationRun);
      put($("#publisher-context"),html`${publisherPath(s.source,origin||(!r.evaluationRun&&saved),r)}${seriesHistory(r)}`);
      if(saved||origin||r.manualCount||$("#save-config")){
        const panel=document.createElement("div");
        $("#paired").before(panel);
        put(panel,html`<div class="row callout">
          ${r.state==="finished"&&r.manualCount?html`<a href="#evidence/${id}">Review evidence →</a>`:""}
          ${origin&&r.state==="finished"?html`<a href="#decision/${origin.id}/${id}">Use this repeat as edited →</a>`:""}
          ${origin&&r.state==="finished"?html`<a href="#evaluations/${origin.id}/${id}">Check regression limits →</a>`:""}
          ${saved?html`<a href="#evaluations/${saved.id}">Baseline for ${saved.name} →</a>`:
            byId(id)?.needsNewBaseline?html`<p>This test uses a different or unknown PortalScope version.</p>
            ${byId(r.settings.source)?.state==="finished"?html`<a href="#run/${r.settings.source}">Review questions for a new baseline →</a>`:html`<a href="#agent">Prepare new questions →</a>`}`:
            $("#save-config")?html`<p>${r.baselineOrigin?"Review coverage and answers, then save a new evaluation.":"Keep this test as a fixed baseline for future comparisons."}</p>
            <button class="right" id="save-evaluation">Save evaluation</button>`:""}
        </div>`);
        if($("#save-evaluation"))on($("#save-evaluation"),()=>nameEvaluation(r));
      }
      planButton($("#report"),()=>({id}));
      on($("#report"),()=>preview({id,baseline:r.state==="finished"?baseline:"",models}));
    }
  }
  const positions=isSet?undefined:sourcePositions(s.source);
  async function poll(){
    if(my!==epoch)return;
    try{
      const data=await api("read",{id,baseline,cursor:state.seq,models});
      state.positions=await positions;
      if(my!==epoch)return;
      if(data.run){
        const r=data.run, v=r.view, last=state.data?.run.state, planned=isSet?0:s.selected.length*s.conditions.length*s.attempts;
        state.data=data;state.seq=r.seq;
        if(!active(r)&&index.active===id){index.active=null;$("#host").textContent="●  Local workspace"}
        if(last!==r.state){actions(r);$("#announce").textContent="Run "+r.state}
        if(models&&$("#report"))$("#report").disabled=!data.delta?.comparable;
        put($("#state"),status(r.state));
        put($("#stats"),html`${metric("Activity",r.activity||label(r.state))}${metric("Elapsed",html`<span id="agent-time">${r.elapsed} s</span>`)}
          ${metric(s.mcp?"Direct portal requests":"Portal requests",(isSet?r.requests.filter(x=>x.sent).length:r.requestsSent.portal)+" / "+s.budget)}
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

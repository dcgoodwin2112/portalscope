"use strict";

const calculations = [
  ["row-count","Row count","How many rows are in this table?"],
  ["distinct-values","Distinct values","How many distinct values appear in this column?"],
  ["sum","Sum","What is the total across all rows?"],
  ["average","Average","What is the average value across all rows?"],
  ["minimum","Minimum","What is the smallest value in this column?"],
  ["maximum","Maximum","What is the largest value in this column?"],
  ["grouped-counts","Grouped counts","How many rows are in each listed category?"]
];

async function questionBuilder(source,my){
  const {run}=await api("read",{id:source});
  if(my!==epoch)return;
  const datasets=new Map();
  for(const q of run.view.questions){
    const f=q.fields;
    if(!datasets.has(f.dataset_id))datasets.set(f.dataset_id,new Map());
    const tables=datasets.get(f.dataset_id);
    if(!tables.has(f.table_id))tables.set(f.table_id,q);
  }
  put(page,html`${heading("Agent tests / "+short(source))}
    <div class="row"><h1>Add question</h1><a class="right" href="#run/${source}">← Review questions</a></div>
    <p>${run.platform.toUpperCase()} · ${run.settings.url} · Based on ${run.questionCount} questions</p>
    <div class="row space"><span class="tag on">Portal verification</span>
      <a id="own-key" href="#grading/${source}">Supply an answer or review manually →</a></div>
    <div class="split builder">
      <form class="panel pad" id="author">
       <fieldset id="editor">
        <h2>1 &nbsp; Choose a table</h2>
        <label class="space">Dataset<select id="dataset">${[...datasets].map(([id,tables])=>html`<option value="${id}">${tables.values().next().value.fields.dataset||id}</option>`)}</select></label>
        <label class="sub">Table<select id="table"></select></label>
        <p class="note mono" id="binding"></p>
        <div class="row sub"><button type="button" id="inspect">Load fields</button><span class="note" id="loaded"></span></div>
        <div id="compose" hidden>
          <div class="line"></div><h2>2 &nbsp; Write your question</h2>
          <div class="measure space">
            <label>Calculation<select id="operation">${calculations.map(([k,name])=>html`<option value="${k}">${name}</option>`)}</select></label>
            <label id="pick-column">Field<select id="column"></select></label>
          </div>
          <label class="space">Question wording<input id="wording" maxlength="300" required autocomplete="off"></label>
          <p class="note">Use one line without secrets or answers. The model sees your words. PortalScope grades the calculation you choose.</p>
          <button id="verify" class="primary space">Check answer from portal →</button>
        </div>
       </fieldset>
       <div class="row" id="pending" hidden><p role="status" id="progress"></p><button type="button" id="cancel-check">Stop</button></div>
       <p class="warn sub" role="alert" id="builder-error"></p>
      </form>
      <section class="panel pad preview" id="proof" aria-label="Question preview"></section>
    </div>`);
  const dataset=$("#dataset"),table=$("#table"),editor=$("#editor"),compose=$("#compose");
  const op=$("#operation"),column=$("#column"),word=$("#wording"),proof=$("#proof");
  const progress=$("#progress"),pending=$("#pending"),problem=$("#builder-error");
  let fields={},verified=null,expiry;
  function clearAnswer(){
    clearTimeout(expiry);
    verified=null;
    const answer=$("#answer",proof);
    if(answer)answer.textContent="";
  }
  function reset(){
    clearAnswer();
    problem.textContent="";
    put(proof,html`${section("Portal verification")}
      <h2 class="sub">${compose.hidden?"Start with a saved table":"Review the grading rule"}</h2>
      ${compose.hidden?html`<p class="sub">Choose a table from this set and load its fields. You can use eligible fields even if the generator skipped them.</p>`:
        html`<p class="sub"><b>${op.selectedOptions[0].text}</b> ${column.value?"· "+column.value:""} · All rows</p>
          <p class="sub">${op.value==="average"?"Round to two decimal places, with ties away from zero.":op.value==="grouped-counts"?"Return space-separated counts in the listed category order.":"Return one number."}</p>
          <p class="sub">Check that your wording asks for this calculation. Filters and date ranges in the text won’t change the answer key.</p>`}
      <div class="line"></div>${section("Portal only · No model")}
      <p class="sub">Loading fields and checking the answer each read the table with a limit of ${run.settings.budget} requests and ${run.settings.interval} s pacing. Only complete tables of up to 2,000 rows qualify.</p>
      <p class="sub">Saving creates a separate question set. Your original stays available.</p>`);
  }
  function tableChanged(){
    compose.hidden=true;
    fields={};
    op.value="row-count";
    column.replaceChildren();
    word.value="";
    $("#loaded").textContent="";
    $("#binding").textContent=dataset.value+" / "+table.selectedOptions[0].dataset.key;
    reset();
  }
  function datasetChanged(){
    put(table,[...datasets.get(dataset.value)].map(([key,q])=>html`<option value="${q.id}" data-key="${key}">${q.fields.table||key}</option>`));
    tableChanged();
  }
  function operationChanged(){
    const options=Object.keys(fields).filter(k=>fields[k].includes(op.value));
    put(column,options.map(k=>html`<option value="${k}">${k}</option>`));
    $("#pick-column").hidden=op.value==="row-count";
    const suggestion=calculations.find(([k])=>k===op.value)[2];
    word.value=suggestion;
    reset();
  }
  function showFields(data){
    fields=data.fields;
    compose.hidden=false;
    $("#loaded").textContent=Object.keys(fields).length+" eligible fields";
    $("#inspect").textContent="Reload fields";
    for(const option of op.options)option.disabled=option.value!=="row-count"&&!Object.values(fields).some(list=>list.includes(option.value));
    const old=column.value;
    const lost=old&&!fields[old]?.includes(op.value);
    if(lost){op.value="row-count";word.value=""}
    const previous=word.value;
    operationChanged();
    if(!lost&&previous)word.value=previous;
    if(!lost&&old)column.value=old;
    reset();
    if(lost)problem.textContent="The previous field no longer supports that calculation. Choose a new calculation and wording.";
  }
  function showVerified(id,data){
    verified=id;
    const launch=nonce();
    put(proof,html`<div class="row"><span class="tag on">✓ Portal verified</span><span class="note">Complete table · ${data.requests} requests</span></div>
      <h2 class="space">What the agent sees</h2>${questionText(data.question)}
      <details><summary>Exact question before guidance</summary><pre class="mono">${data.prompt}</pre></details>
      <div class="line"></div>${section("Private reference · Portal API")}
      <p class="sub">${op.selectedOptions[0].text} ${column.value?"· "+column.value:""} · All rows</p>
      <div class="row sub"><button id="reveal">Reveal answer</button><strong id="answer" aria-live="polite" hidden></strong></div>
      <p class="note">Available for 10 minutes. The answer is checked again before each test. Changed answers are excluded.</p>
      <div class="line"></div><button id="save-question" class="primary">Save as new set →</button>
      <p class="note">${run.questionCount+1} questions · This question will be selected.</p>`);
    const answer=$("#answer"),reveal=$("#reveal"),save=$("#save-question");
    expiry=setTimeout(()=>{
      if(my!==epoch||verified!==id)return;
      reset();
      problem.textContent="Verification expired. Check the answer from the portal again.";
    },data.remainingMs);
    on(reveal,async()=>{
      if(answer.hidden){
        const result=await api("reveal",{id});
        if(my!==epoch||verified!==id)return;
        answer.textContent=result.answer;
      }else answer.textContent="";
      answer.hidden=!answer.hidden;
      reveal.textContent=answer.hidden?"Reveal answer":"Hide answer";
    });
    on(save,async()=>{
      editor.disabled=save.disabled=true;
      try{
        const result=await api("saveQuestion",{id,nonce:launch});
        if(my===epoch)go("run/"+result.id);
      }finally{editor.disabled=save.disabled=false}
    });
  }
  async function check(verify){
    if(editor.disabled||verify&&compose.hidden)return;
    reset();
    const params={nonce:nonce(),source,anchor:table.value};
    if(verify)Object.assign(params,{template:op.value,column:column.value,wording:word.value.trim()});
    editor.disabled=true;
    pending.hidden=false;
    progress.textContent="Connecting to portal…";
    const stop=$("#cancel-check");
    stop.disabled=true;
    try{
      const {id}=await api("build",params);
      if(my!==epoch)return;
      stop.disabled=false;
      on(stop,async()=>{await api("stop",{id});stop.disabled=true;progress.textContent="Stopping…"});
      while(my===epoch){
        const data=await api("draft",{id});
        if(my!==epoch)return;
        if(data.state==="running"){
          progress.textContent=data.activity+" · "+(data.requests||0)+" requests";
          await new Promise(resolve=>setTimeout(resolve,350));
        }else{
          if(data.state==="ready")showFields(data);
          else if(data.state==="verified")showVerified(id,data);
          else throw Error(data.error);
          break;
        }
      }
    }catch(e){problem.textContent=e.message}
    finally{
      pending.hidden=true;
      editor.disabled=false;
      if(my===epoch&&verified)$("#reveal").focus();
      else if(my===epoch&&!verify&&!compose.hidden)op.focus();
    }
  }
  window.addEventListener("hashchange",clearAnswer,{once:true});
  dataset.onchange=datasetChanged;
  table.onchange=tableChanged;
  op.onchange=operationChanged;
  column.onchange=()=>{word.value=calculations.find(([k])=>k===op.value)[2];reset()};
  word.oninput=reset;
  on($("#inspect"),()=>check(false));
  form($("#author"),()=>check(true));
  datasetChanged();
}

function monitorVerification(id,my){
  const bar=$("#verification");
  bar.hidden=false;
  put(bar,html`<span role="status">Portal verification in progress</span>
    <button id="stop-build" class="right">Stop verification</button>`);
  on($("#stop-build"),async()=>{await api("stop",{id})});
  async function poll(){
    if(my!==epoch)return;
    try{
      const result=await api("draft",{id});
      if(my!==epoch)return;
      if(result.state==="running"){setTimeout(poll,650);return}
    }catch(e){if(my!==epoch)return}
    bar.hidden=true;
  }
  poll();
}

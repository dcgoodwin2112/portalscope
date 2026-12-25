"use strict";

// The unparsed file goes only to the local preview endpoint, preserving duplicate keys.
async function importQuestions(source,my){
  const {run}=await api("read",{id:source});
  if(my!==epoch)return;
  const sample=run.view.questions.find(q=>q.template==="sum")||run.view.questions[0];
  const binding={dataset:sample.fields.dataset_id,table:sample.fields.table_id};
  const examples=[{...binding,operation:"row-count",question:"How many records are in the full table?"}];
  if(sample.template==="sum")examples.push({...binding,column:sample.fields.column,operation:"sum",
    question:"What is the total value of this field across all records?"});
  const template=JSON.stringify({format:"portalscope/questions/1",questions:examples},null,2);
  put(page,html`${heading("Agent tests / "+short(source))}
    <div class="row"><h1>Import questions</h1><a class="right" href="#run/${source}">← Review questions</a></div>
    <p>${run.platform.toUpperCase()} · ${run.settings.url} · Based on ${run.questionCount} questions</p>
    <div class="row space"><span class="tag on">Portal verification</span>
      <a href="#grading/${source}/bulk" id="import-keys">Import private answers or manual questions →</a></div>
    <section class="split builder" id="import-start">
      <div class="panel pad">
        ${section("1 / Local preview")}<h2 class="sub">Choose a question file</h2>
        <p class="sub">Check a JSON file against this saved set. Review the wording and fix table matches before contacting the portal.</p>
        <label class="space">JSON file<input type="file" accept=".json,application/json" id="batch-file"></label>
        <p class="note">UTF-8 · Up to 32 KiB · 1–15 questions · No answer keys</p>
        <div class="line"></div><div class="row"><button id="try-batch">Try example</button>
        <button id="download-batch" class="link">Download template ↓</button></div>
      </div>
      <div class="panel pad preview">${section("Template for this portal")}
        <pre class="mono sub">${template}</pre>
        <p class="note">Use a table ID or exact title. Add a dataset ID for repeated titles. Omit the column for row counts.</p>
        <details><summary>Supported calculations</summary>
        <p class="mono">${calculations.map(([name])=>name).join(" · ")}</p></details>
      </div>
    </section>
    <section id="batch" class="builder space" hidden>
      <div class="panel pad" id="batch-actions">
        <div class="row"><h2 id="batch-title"></h2><span class="tag" id="batch-total" role="status"></span>
          <div class="row right"><button id="replace-file" class="link">Change file</button>
          <button id="edit-batch" hidden>Edit rows</button>
          <button id="check-batch" class="primary">Check answers →</button>
          <button id="stop-batch" hidden>Stop</button>
          <button id="save-batch" class="primary" hidden>Save as new set →</button></div>
        </div>
        <p id="batch-info" class="sub"></p>
      </div>
      <fieldset id="batch-rows"></fieldset>
    </section>
    <p class="warn space" role="alert" id="batch-error"></p>`);
  const start=$("#import-start"),batch=$("#batch"),file=$("#batch-file"),list=$("#batch-rows");
  const check=$("#check-batch"),save=$("#save-batch"),stop=$("#stop-batch"),edit=$("#edit-batch");
  const change=$("#replace-file"),problem=$("#batch-error"),info=$("#batch-info"),total=$("#batch-total");
  let preview,mode="input",draft=null,expiry,launch;
  const boxes=()=>[...list.querySelectorAll('input[type="checkbox"]')];
  const selected=()=>boxes().filter(b=>b.checked);
  function counts(){
    const n=selected().length;
    total.textContent=mode==="verified"?n+" selected · "+preview.capacity+" spaces left":n+" of "+boxes().length+" selected";
    check.disabled=!n;
    save.disabled=!n||n>preview.capacity;
  }
  function stage(next){
    mode=next;
    start.hidden=mode!=="input";
    batch.hidden=!start.hidden;
    change.hidden=mode==="checking"||mode==="saving";
    edit.hidden=mode!=="verified";
    check.hidden=mode!=="editing";
    stop.hidden=mode!=="checking";
    save.hidden=mode!=="verified";
    list.disabled=mode==="checking"||mode==="saving";
    problem.textContent="";
  }
  function clear(){
    clearTimeout(expiry);
    draft=null;
    list.replaceChildren();
  }
  function editing(){
    clear();
    stage("editing");
    $("#batch-title").textContent="Review imported questions";
    info.textContent="Preview only. Review all wording before use. Calculations cover all rows. Check answers uses one shared limit of "+
      run.settings.budget+" portal requests with "+run.settings.interval+" s pacing. No model runs.";
    put(list,preview.rows.map((r,i)=>html`<section class="panel pad batch-row">
      <div class="row"><label><input type="checkbox" class="include"> Row ${i+1}</label>
        <span class="note row-status"></span></div>
      <div class="batch-fields sub">
        <label>Dataset / table<select class="binding"><option value="">Choose a table…</option>
          ${Object.entries(preview.tables).map(([id,b])=>html`<option value="${id}">${b.dataset_title||b.dataset} / ${b.resource_title||b.resource} · ${b.resource}</option>`)}
        </select></label>
        <label>Calculation<select class="op"><option value="">Choose…</option>
          ${calculations.map(([id,name])=>html`<option value="${id}">${name}</option>`)}
        </select></label>
        <label>Field<input class="field" maxlength="80" value="${r.column}" autocomplete="off"></label>
      </div>
      <p class="note mono binding-note"></p>
      <label class="sub">Question wording<input class="word" maxlength="300" value="${r.question}" autocomplete="off"></label>
    </section>`));
    [...list.children].forEach((el,i)=>{
      const row=preview.rows[i],box=$(".include",el),table=$(".binding",el),op=$(".op",el);
      const field=$(".field",el),word=$(".word",el),status=$(".row-status",el);
      table.value=row.anchor;
      op.value=row.operation;
      box.checked=row.included??!row.issue;
      function update(event){
        if(event&&event.target!==box)row.issue="";
        if(event?.target===op&&op.value==="row-count")field.value="";
        field.disabled=op.value==="row-count"&&!field.value;
        const b=preview.tables[table.value];
        $(".binding-note",el).textContent=b?b.dataset+" / "+b.resource:"File table · "+(row.table||"Unavailable");
        const reason=row.issue||(!b?"Choose a table.":!op.value?"Choose a calculation.":
          op.value==="row-count"&&field.value?"Remove the field for a row count.":
          op.value!=="row-count"&&!field.value.trim()?"Enter a field.":!word.value.trim()?"Enter a question.":"");
        status.textContent=reason||"Ready to check";
        status.classList.toggle("warn",!!reason);
        const wasDisabled=box.disabled;
        box.disabled=!!reason;
        if(reason)box.checked=false;
        else if(wasDisabled)box.checked=true;
        Object.assign(row,{anchor:table.value,operation:op.value,column:field.value.trim(),question:word.value.trim(),included:box.checked});
        counts();
      }
      el.oninput=update;
      update();
    });
    counts();
  }
  async function load(read){
    file.disabled=$("#try-batch").disabled=true;
    problem.textContent="";
    try{
      const raw=await read();
      if(my!==epoch)return;
      preview=await api("previewImport",{source,file:raw});
      if(my!==epoch)return;
      editing();
      check.focus();
    }catch(e){problem.textContent=e.message}
    finally{file.disabled=false;if(my===epoch)$("#try-batch").disabled=false}
  }
  file.onchange=()=>{
    const f=file.files[0];
    if(!f)return;
    file.value="";
    load(async()=>{
      if(f.size>32768)throw Error("Choose a JSON file up to 32 KiB.");
      try{return new TextDecoder("utf-8",{fatal:true}).decode(await f.arrayBuffer())}
      catch{throw Error("Choose a readable UTF-8 JSON file.")}
    });
  };
  on($("#try-batch"),()=>load(()=>template));
  on($("#download-batch"),()=>{
    const a=document.createElement("a");
    a.href=URL.createObjectURL(new Blob([template],{type:"application/json"}));
    a.download="portalscope-questions.json";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
  });
  on(change,()=>{clear();stage("input");file.focus()});
  on(edit,()=>{editing();check.focus()});
  function verified(data){
    stage("verified");
    launch=nonce();
    const passed=data.rows.filter(r=>r.question);
    const n=passed.length;
    for(const r of data.rows){
      if(r.error)Object.assign(preview.rows[r.number-1],{issue:r.error,included:false});
    }
    $("#batch-title").textContent=n+" of "+data.rows.length+" verified";
    info.textContent=data.requests+" portal requests · Review each prompt. Only selected verified rows will be added to a copy. "+
      "Private answers expire after 10 minutes. Edit rows to correct errors and check again.";
    put(list,data.rows.map(r=>html`<section class="panel pad batch-row">
      ${r.error?html`<div class="row"><b>Row ${r.number}</b><span class="warn">${r.error}</span></div>
        <p class="sub">${preview.rows[r.number-1].question}</p>`:
        html`<div class="row"><label><input type="checkbox" value="${r.question.id}"> Row ${r.number} · ${label(r.question.template)}</label>
          <span class="tag on">✓ Portal verified</span>
          <button class="right reveal">Reveal answer</button><strong class="mono good" aria-live="polite"></strong></div>
          <p class="sub">${r.question.sentence}</p>
          <p class="note">${topic(r.question)} ${r.question.fields.column?"· "+r.question.fields.column:""}</p>
          <details><summary>Exact question before guidance</summary><pre class="mono">${r.prompt}</pre></details>`}
    </section>`));
    boxes().forEach((box,i)=>{
      box.checked=i<preview.capacity;
      const row=preview.rows[passed[i].number-1];
      row.included=box.checked;
      box.onchange=()=>{row.included=box.checked;counts()};
      const el=box.closest("section"),answer=$("strong",el),button=$(".reveal",el);
      on(button,async()=>{
        const id=draft;
        if(answer.textContent)answer.textContent="";
        else{
          const result=await api("reveal",{id,question:box.value});
          if(my!==epoch||draft!==id)return;
          answer.textContent=result.answer;
        }
        button.textContent=answer.textContent?"Hide answer":"Reveal answer";
      });
    });
    counts();
    if(n)expiry=setTimeout(()=>{
      if(my!==epoch)return;
      editing();problem.textContent="Verification expired. Check the selected rows again.";
    },data.remainingMs);
    (n?save:edit).focus();
  }
  on(check,async()=>{
    if(mode!=="editing")return;
    const rows=preview.rows.flatMap(({included,anchor,operation,column,question},i)=>
      included?[{number:i+1,anchor,operation,column,question}]:[]);
    const prior=info.textContent;
    stage("checking");stop.disabled=true;
    info.textContent="Starting portal verification…";
    try{
      const {id}=await api("checkImport",{source,nonce:nonce(),rows});
      if(my!==epoch)return;
      draft=id;
      stop.disabled=false;
      on(stop,async()=>{stop.disabled=true;await api("stop",{id})});
      while(my===epoch){
        const data=await api("draft",{id});
        if(my!==epoch)return;
        if(data.state==="running"){
          info.textContent=data.activity+" · "+(data.requests||0)+" portal requests";
          await new Promise(resolve=>setTimeout(resolve,350));
        }else if(["verified","invalid"].includes(data.state)){verified(data);return}
        else throw Error(data.error);
      }
    }catch(e){
      if(my!==epoch)return;
      stage("editing");info.textContent=prior;problem.textContent=e.message;
    }
  });
  on(save,async()=>{
    if(mode!=="verified")return;
    const ids=selected().map(b=>b.value);
    stage("saving");
    try{
      const result=await api("saveQuestion",{id:draft,nonce:launch,selected:ids});
      if(my===epoch)go("run/"+result.id);
    }catch(e){if(my===epoch){stage("verified");problem.textContent=e.message}}
  });
  window.addEventListener("hashchange",clear,{once:true});
}

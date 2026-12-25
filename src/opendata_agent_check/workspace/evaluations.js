"use strict";
// The server reconstructs the locked trial. The browser only returns the reviewed receipt.
function evaluationLibrary(){
  const entries=index.evaluations, tests=sorted().filter(r=>r.kind==="agent"&&r.state==="finished"&&
    byId(r.settings.source)?.state==="finished"&&!entries.some(e=>e.baseline===r.id));
  const first=!entries.length&&tests.length>0;
  put(page,html`<section class="skyline compact panel">${orbit()}<div class="hero-copy"><div class="k">Matched comparisons</div><h1>Evaluations</h1>
      <p>Repeat a test with the same questions and limits. Track what changed against a fixed baseline.</p>
      <a class="btn sub" href="#agent">New agent test →</a></div></section>
    <div class="split evaluation-start">
      <section class="panel pad" ${first?"hidden":""}><div class="row"><h2>Saved evaluations</h2><span class="tag right">${entries.length}</span></div>
      ${entries.length?entries.map(e=>{
        const base=byId(e.baseline), s=base.settings;
        return html`<div class="eval-row"><div><a class="eval-name" href="#evaluations/${e.id}">${e.name}</a>
          <p class="note">${base.platform?.toUpperCase()} · ${s.model} · ${s.selected.length} selected · ${s.conditions.map(methodName).join(" + ")}</p>
          <p class="note">Baseline ${short(base.id)} · ${date(base.started)} · Repeats ${e.runs.length}</p>
          ${base.state!=="finished"||byId(e.source)?.state!=="finished"?html`<p class="warn">Baseline or questions unavailable</p>`:""}</div>
          <a class="btn" href="#evaluations/${e.id}" aria-label="Review ${e.name}">Review →</a></div>`;
      }):html`<div class="empty"><h3>Start a repeatable evaluation</h3>
        <ol class="eval-steps"><li>${tests.length?"Choose one of "+tests.length+" eligible tests.":"Prepare questions and finish an agent test."}</li>
        <li>Name the evaluation to protect its baseline and question set.</li>
        <li>Review settings before each repeat, then inspect changes in the results.</li></ol></div>`}
      </section>
      <section class="panel pad preview"><h2>New evaluation</h2>
        ${tests.length?html`<form id="evaluation-form">
          <label class="space">Baseline test<select id="eval-base">${options(tests)}</select></label>
          ${first?"":html`<div id="eval-choice" aria-live="polite"></div>`}
          <label class="space">Private name<input required maxlength="72" id="eval-name" placeholder="Monthly grant checks"></label>
          <p class="note">Saving protects the test and its questions. You’ll review the settings before starting a repeat.</p>
          <button class="primary space">Save evaluation →</button></form>`:
          html`<p class="space">Finish an agent test with an available question set. Each baseline can have one active evaluation.</p><a href="#agent">Prepare questions →</a>`}
      </section>
      ${first?html`<section id="eval-choice" class="panel pad" aria-live="polite"></section>`:""}
    </div>`);
  if(!tests.length)return;
  const select=$("#eval-base");
  select.onchange=()=>{
    const r=byId(select.value), s=r.settings;
    const warning=!r.complete?html`<p class="warn sub">Incomplete coverage. Only shared graded attempts can be compared.</p>`:"";
    put($("#eval-choice"),first?html`<div class="row"><div class="k">Selected baseline</div><span class="tag right">${r.platform?.toUpperCase()}</span></div>
      <h2 class="space wrap">${display(r)}</h2><p class="sub">${s.model} · ${date(r.started)}</p>
      <div class="eval-recipe">${metric("Questions",s.selected.length)}${metric("Methods",s.conditions.length)}${metric("Attempts each",s.attempts)}</div>
      <p>${s.conditions.map(methodName).join(" + ")} · ${s.budget} portal request limit · ${s.seconds} s time limit</p>
      ${warning}
      <a class="btn space" href="#run/${r.id}">Inspect baseline ${short(r.id)} →</a>`:html`<div class="callout"><b>${display(r)}</b>
      <p>${r.platform?.toUpperCase()} · ${s.model}</p>
      <p>${amount(s.selected.length,"question")} · ${s.conditions.map(methodName).join(" + ")} · ${amount(s.attempts,"attempt")} per method</p>
      ${warning}<a href="#run/${r.id}">Inspect baseline ${short(r.id)} →</a></div>`);
  };
  select.onchange();
  bindEvaluationSave(()=>select.value);
}

function bindEvaluationSave(baseline){
  const formEl=$("#evaluation-form"), submit=$("button",formEl);
  form(formEl,async()=>{
    submit.disabled=true;
    try{
      const e=await api("saveEvaluation",{baseline:baseline(),name:$("#eval-name").value.trim()});
      go("evaluations/"+e.id);
    }catch(e){
      submit.disabled=false;
      if(modal.open)$("#eval-error").textContent=e.message;
      else throw e;
    }
  });
}

function nameEvaluation(r){
  show(html`<h2 id="dialog-title">Save evaluation</h2>
    <p class="sub">Use ${short(r.id)} as the fixed baseline for the selected questions. The question set and baseline stay protected until you retire the evaluation.</p>
    <form id="evaluation-form"><label class="space">Private name<input required id="eval-name" maxlength="72" autocomplete="off"></label>
      <p class="note">Review before each launch. Consent and private traces reset.</p>
      <p class="warn" id="eval-error" role="alert"></p><button class="primary space">Save evaluation →</button></form>`);
  bindEvaluationSave(()=>r.id);
}

function repeatHistory(runs){
  return html`${runs.length?runs.map(r=>html`<div class="eval-row"><div><a href="#${runPath(r)}">${short(r.id)} · ${date(r.started)}</a>
          <p>${runStatus(r)} · ${coverage(r)}</p><div data-decisions="${r.id}">${decisionLinks(r.id)}</div></div>
          <a class="btn" href="#${runPath(r)}">${r.state==="finished"?"Compare":"Inspect"} →</a></div>`):
          html`<p class="sub">No repeats yet. Finished runs open alongside the original baseline.</p>`}`;
}
function refreshRepeats(my){
  const history=$("#repeat-history"), id=history.dataset.evaluation;
  if(!index.evaluations.some(e=>e.id===id)){
    say("This evaluation was retired. Saved reports remain available.");
    $("#eval-preview").replaceChildren();$("#check-repeat").replaceChildren();
    $("#retire-eval").disabled=true;
    return;
  }
  const runs=sorted().filter(r=>r.evaluationRun===id), finished=runs.filter(r=>r.state==="finished");
  put(history,repeatHistory(runs));
  const select=$("#reg-repeat");
  if(select){
    if(document.activeElement===select){
      select.onblur=()=>{
        select.onblur=null;
        if(my===epoch)refreshRepeats(my);
      };
      return;
    }
    const selected=select.value;
    put(select,repeatOptions(finished));
    select.value=selected;
    if(!select.value){
      select.required=true;
      select.dispatchEvent(new Event("input",{bubbles:true}));
    }
  }else{
    put($("#check-repeat"),regressionForm(finished));
    bindRegression(my);
  }
}
async function evaluationPage(id,my,selectedRun){
  if(!id){evaluationLibrary();return}
  const item=index.evaluations.find(e=>e.id===id);
  if(!item){evaluationLibrary();say("This evaluation is unavailable.");return}
  const base=byId(item.baseline), runs=sorted().filter(r=>r.evaluationRun===id);
  put(page,html`<a href="#evaluations">← Evaluations</a>
    <div class="row"><h1 class="wrap">${item.name}</h1><button class="link right" id="retire-eval">Retire evaluation</button></div>
    <div class="row"><p class="mono">Evaluation ${id}</p><button class="link mobile" id="to-eval-preview">Review repeat ↓</button></div>
    <div class="split">
      <div class="panel pad"><div class="row"><span class="tag on">Fixed baseline</span><a href="#run/${base.id}">${short(base.id)} ↗</a><span class="mut">${date(base.started)}</span></div>
        <h2 class="sub wrap">${base.settings.url}</h2>
        ${!base.complete?html`<p class="callout warn">The baseline has incomplete coverage. Only shared graded attempts can be compared.</p>`:""}
        <div id="eval-selection"></div>
        <div id="check-repeat">${regressionForm(runs.filter(r=>r.state==="finished"))}</div>
        <div class="line"></div><h2>Repeat history</h2>
        <div id="repeat-history" data-evaluation="${id}">${repeatHistory(runs)}</div>
      </div>
      <section class="panel pad preview" id="eval-preview" tabindex="-1" aria-live="polite">Checking saved settings…</section>
    </div>`);
  bindRegression(my,selectedRun);
  on($("#to-eval-preview"),()=>{$("#eval-preview").focus();$("#eval-preview").scrollIntoView({block:"start"})});
  on($("#retire-eval"),async()=>{
    if(!confirm("Retire this evaluation? Existing runs, questions and reports will remain."))return;
    await api("retireEvaluation",{id,confirm:id});
    go("evaluations");
  });
  let plan,manual;
  try{
    const data=await api("read",{id:base.id});
    if(my!==epoch)return;
    const qs=data.run.view?.questions||[];
    manual=qs.some(q=>q.grading?.mode==="manual");
    put($("#eval-selection"),html`<p class="sub">${base.settings.model} · ${base.settings.conditions.map(methodName).join(" + ")} · <a href="#run/${item.source}">Question set ${short(item.source)} ↗</a></p>
      <div class="line"></div><h2>Selected questions · ${qs.length}</h2><div class="eval-questions">
      ${qs.map((q,i)=>html`<details><summary>Q${i+1} · ${gradingName(q)} · ${topic(q)}</summary>
        ${provenance(q)}${questionText(q)}</details>`)}</div>
      <p class="note">Portal answers are rechecked. Supplied keys stay fixed. Manual reviews stay outside paired scores.</p>`);
    plan=await api("evaluationPlan",{id,nonce:nonce()});
    const selected=plan.steps[0].selected;
    if(qs.length!==selected.length||!selected.every(key=>qs.some(q=>q.id===key))){
      throw Error("The saved questions do not match this evaluation.");
    }
  }catch(e){
    if(my===epoch)put($("#eval-preview"),html`<h2>Cannot run evaluation</h2><p class="warn sub">${e.message}</p>
      <p class="note">Check the original questions, local site registration and enabled model. No substitute was selected.</p><button class="space" id="eval-refresh">Check again</button>`);
    if(my===epoch)on($("#eval-refresh"),route);
    return;
  }
  if(my!==epoch)return;
  const [s]=plan.steps, [limit]=plan.bounds, model=plan.recipients.length>0;
  put($("#eval-preview"),html`<div class="row"><h2>Review repeat</h2><span class="tag right">${model?"Local model":"Scripted"}</span></div>
    <div class="eval-size"><b>${limit.trials}</b> planned trials</div>
    <p>${s.selected.length} selected × ${s.conditions.length} method${s.conditions.length===1?"":"s"} × ${s.attempts} attempt${s.attempts===1?"":"s"}</p>
    <div class="line"></div>
    ${kv("Model",s.model)}${kv("Portal access",Object.values(plan.targets).join(", "))}
    ${kv("Guidance",s.conditions.includes("fetch-guided")?s.guidance:"No guided trials")}
    ${limit.mcp?html`${kv("MCP",limit.mcp.profile+" · "+limit.mcp.transport)}
    ${kv("MCP limits",limit.mcp.calls+" tool calls · "+limit.mcp.requests+" requests")}
    ${kv("Permitted",limit.mcp.operations.join(" · "))}`:""}
    ${kv("Tools",limit.fixed_pages?"Fixed pages · One numeric column, 101–300 rows, no tools":limit.mcp?s.conditions.map(methodName).join(" + "):s.evidence!=="off"?proofTitle(s.evidence):s.aggregates?"Aggregates + fetch":"Fetch only")}
    ${s.count_guidance?kv("MCP count guidance",limit.count_guidance):""}
    ${s.page_guidance?kv("Page instructions",limit.page_guidance):""}
    ${s.scope_guide?kv("Procurement guide",limit.scope_guide):""}
    ${kv("Portal request limit",s.budget)}${kv("Minimum interval",s.interval+" s")}
    ${kv("Time limit",s.seconds+" s")}${kv("Token allowance",s.tokens.toLocaleString())}
    ${kv("Model requests",model?"Up to "+limit.max_model_requests:"None")}
    ${plan.ca_digest?html`<details><summary>Local CA fingerprint</summary><p class="mono">${plan.ca_digest}</p></details>`:""}
    <div class="callout"><b>${plan.changes[0].fields.trace?"Changed · Private trace turned off":"No changes to trial settings"}</b>
      <p class="note">The same settings can produce different answers. Only matched attempts count.</p></div>
    ${model?html`<p class="note wrap">${plan.endpoint}</p>
      ${manual?html`<p class="note">Manual replies are saved privately for review.</p>`:""}<label class="space"><input type="checkbox" id="eval-consent">
      Allow this run to send the target, questions, guidance and portal data to ${s.model}.</label>`:
      html`<p class="note">A script checks the route and grader. No AI model is used.</p>`}
    <button class="primary space" id="run-eval">Start ${model?"model":"scripted"} evaluation →</button>
    <p class="warn sub" role="alert" id="eval-warning"></p>`);
  const button=$("#run-eval"), consent=$("#eval-consent");
  if(model){
    button.disabled=true;
    consent.onchange=()=>{button.disabled=!consent.checked};
  }
  on(button,async()=>{
    if(button.disabled||model&&!consent.checked)return;
    button.disabled=true;
    if(model)consent.disabled=true;
    try{
      const result=await api("runEvaluation",{id,nonce:plan.request_id,approval:plan.approval,consent:model?plan.approval:null});
      if(my===epoch)go("run/"+result.id+"/"+result.baseline);
    }catch(e){
      if(my!==epoch)return;
      if(model){consent.checked=false;consent.disabled=false}
      button.disabled=model;
      $("#eval-warning").textContent=e.message;
    }
  });
}

function repeatLabel(r){
  const count=savedDecisions(r.id).length;
  return short(r.id)+" · "+date(r.started)+" · "+count+" saved check"+(count===1?"":"s");
}
function repeatOptions(runs){
  return runs.map(r=>html`<option value="${r.id}">${repeatLabel(r)}</option>`);
}
function regressionForm(runs){
  if(!runs.length)return "";
  return html`<section id="regression" class="space">
    <div class="row"><h2>Regression check</h2><span class="tag">Offline</span></div>
    <p class="note">Check a finished repeat against the fixed baseline. Limits apply separately to each method.</p>
    <form id="regression-form">
      <label>Finished repeat<select id="reg-repeat">${repeatOptions(runs)}</select></label>
      <label>Min. coverage (%)<input type="number" id="reg-coverage" min="1" max="100" value="100" required></label>
      <label>Max. losses<input type="number" id="reg-losses" min="0" max="45" value="0" required></label>
      <button id="reg-check">Check limits</button>
    </form>
    <p class="note">Coverage counts matched attempts across all selected, automatically graded questions. Gains never cancel losses.</p>
    <div id="reg-result" aria-live="polite"></div></section>`;
}

function bindRegression(my,selected){
  const controls=$("#regression-form"), repeat=$("#reg-repeat"), result=$("#reg-result");
  if(!controls)return;
  if(selected&&![...repeat.options].some(o=>o.value===selected)){
    repeat.selectedIndex=-1;
    repeat.required=true;
    say("This repeat is unavailable. Select a finished repeat to check.");
  }else if(selected){
    repeat.value=selected;
    repeat.focus();
  }
  let revision=0;
  controls.oninput=()=>{revision++;result.replaceChildren()};
  form(controls,async()=>{
    const request=++revision, args={id:repeat.value,min_coverage:$("#reg-coverage").valueAsNumber,
      max_losses:$("#reg-losses").valueAsNumber};
    put(result,html`<p class="sub">Checking saved attempts…</p>`);
    const current=()=>my===epoch&&request===revision;
    try{
      const d=await api("regression",args);
      if(!current())return;
      const titles=decisionTitles;
      put(result,html`<div class="callout">
        <div class="row"><h2 class="${d.decision==="within-limits"?"good":"warn"}">${titles[d.decision]}</h2>
          <a class="right" href="#run/${d.id}/${d.baseline}">Inspect attempts →</a></div>
        <p>${d.reason}</p>
        <div class="reg-methods">${d.methods.map(m=>html`<section>
          <div class="row"><h3>${m.method}</h3><span class="right ${m.covered?"":"warn"}">${m.matched} / ${m.planned} matched</span></div>
          <p>Correct on matched attempts · ${m.before} → ${m.after}</p>
          <div class="row sub"><b class="${m.lost?"warn":""}">${m.lost} lost</b><span>${m.gained} gained</span></div>
          ${!m.covered?html`<p class="warn">Below required coverage</p>`:""}
          ${m.exceeded?html`<p class="warn">Loss limit exceeded</p>`:""}
          ${m.unmatched_correct?html`<p class="warn">${m.unmatched_correct} previously correct without a match</p>`:""}
          ${m.reasons.map(text=>html`<p>${text}</p>`)}
        </section>`)}</div>
        ${d.manual?html`<p>Manual questions outside coverage · ${d.manual}</p>`:""}
        <p>One repeat cannot establish the cause of a change. Unmatched attempts affect coverage only.</p>
        <button id="reg-save" class="sub">Save decision report</button>
        <p class="warn" id="reg-error" role="alert"></p>
      </div>`);
      const save=$("#reg-save"), message=$("#reg-error");
      let report;
      on(save,async()=>{
        if(save.disabled)return;
        const fields=[...controls.elements,save];
        fields.forEach(el=>el.disabled=true);
        message.textContent="";
        try{
          if(!report){
            const saved=await api("regression",{...args,persist:true});
            if(!current())return;
            report=saved.report_id;
            save.textContent="Open saved report";
            if(saved.fingerprint!==d.fingerprint){
              message.textContent="Evidence changed. Review the saved report before using it.";
              return;
            }
            try{
              const updated=await workspaceIndex();
              if(!current())return;
              index=updated;
              refreshRepeats(my);
            }catch{
              if(!current())return;
              message.textContent="Report saved. Refresh to update repeat history.";
            }
          }
          await preview({id:report},true);
        }catch(e){
          if(current())message.textContent=report?"Report saved. Unable to open the preview. Try again or open Reports.":e.message;
        }finally{fields.forEach(el=>el.disabled=false)}
      });
    }catch(e){
      if(current())put(result,html`<p class="warn sub">${e.message}</p>`);
    }
  });
}

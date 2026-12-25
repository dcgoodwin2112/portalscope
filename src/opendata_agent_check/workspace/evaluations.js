"use strict";
// The server reconstructs the locked trial. The browser only returns the reviewed receipt.
function evaluationLibrary(){
  const entries=index.evaluations, tests=sorted().filter(r=>r.kind==="agent"&&r.state==="finished"&&!r.needsNewBaseline&&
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
          ${e.needsNewBaseline?html`<p class="warn">New baseline needed for future repeats</p>`:""}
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
    <div class="row sub"><a class="btn" href="#variation/${id}">Measure repeat variation →</a>
      <a class="btn" href="#intervention/${id}">Compare a portal change →</a>
      <a class="btn" href="#decision/${id}">Create decision report →</a>
      ${performanceLink(item)}</div>
    ${item.needsNewBaseline?html`<p class="note">Use saved repeats for historical comparisons. Start a new baseline for future runs.</p>`:
      html`<p class="note">Before editing, repeat the baseline without changes. After editing, repeat again. A decision report combines the regression check with any controls you select.</p>`}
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
    put($("#eval-selection"),html`<p class="sub">${base.settings.model} · ${base.settings.conditions.map(methodName).join(" + ")} · ${byId(item.source)?.state==="finished"?html`<a href="#run/${item.source}">Question set ${short(item.source)} ↗</a>`:"Question set unavailable"}</p>
      <div class="line"></div><h2>Selected questions · ${qs.length}</h2><div class="eval-questions">
      ${qs.map((q,i)=>html`<details><summary>Q${i+1} · ${gradingName(q)} · ${topic(q)}</summary>
        ${provenance(q)}${questionText(q)}</details>`)}</div>
      <p class="note">Portal answers are rechecked. Supplied keys stay fixed. Manual reviews stay outside paired scores.</p>`);
    if(item.needsNewBaseline){
      put($("#eval-preview"),html`<h2>Start a new baseline after upgrading</h2>
        <p class="sub">This baseline uses a different or unknown PortalScope version. You can still inspect past repeats and use their reports.</p>
        <p class="sub">Already made the edit? Restore and verify the original state before testing that change again. Otherwise use the current state only for future changes.</p>
        <p class="sub">Review the questions and settings, choose <b>No baseline</b> and run a new test. Save the finished test under a new evaluation name.</p>
        ${byId(item.source)?.state==="finished"?html`<a class="btn space" id="eval-restart" href="#run/${item.source}">Review saved questions →</a>`:
          html`<a class="btn space" href="#agent">Prepare new questions →</a>`}`);
      return;
    }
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
        <button id="reg-save" class="sub">Save regression report</button>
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

function performanceLink(item){
  return byId(item.source)?.settings.use_selection?
    html`<p><a id="open-performance" href="#performance/${item.id}">Compare suitability and answers →</a></p>`:"";
}
let performanceDraft;
function relatedPerformance(origin,scan){
  const candidates=index.evaluations.filter(e=>{
    const config=byId(e.source)?.settings;
    return config?.use_selection&&config.originRun===origin;
  });
  if(!candidates.length)return "";
  return html`<div class="line"></div><h3>How did agents answer?</h3>
    <p class="note">Compare the full selection with a named repeat. Choose a saved profile to connect the results.</p>
    <div class="row">${candidates.map(e=>html`<a class="btn wrap" data-fit-eval="${e.id}" href="#performance/${e.id}/${scan}">${e.name} →</a>`)}</div>`;
}

async function performancePage(id,my,scan){
  const entry=index.evaluations.find(e=>e.id===id), draft=performanceDraft;
  performanceDraft=null;
  const origin=byId(entry?.source)?.settings.originRun, base=byId(entry?.baseline);
  if(!base||!origin){evaluationLibrary();say("Choose a named evaluation based on a targeted scan.");return}
  const {profiles}=await api("profiles");
  if(my!==epoch)return;
  const scans=sorted().filter(r=>r.kind==="check"&&r.state==="finished"&&r.hasSuitability&&
    r.settings.reuse&&r.settings.baseline===origin&&Date.parse(r.started)>Date.parse(base.started)+1000*base.elapsed);
  const repeats=sorted().filter(r=>r.evaluationRun===id&&r.state==="finished");
  const runOptions=runs=>runs.map(r=>html`<option value="${r.id}">${short(r.id)} · ${date(r.started)}</option>`);
  const ready=profiles.length&&scans.length&&repeats.length;
  put(page,html`<a href="#evaluations/${id}">← Evaluation</a>
    <h1>Suitability and answers</h1>
    <div class="row"><h2 class="wrap">${entry.name}</h2><span class="tag wrap">${base.settings.model}</span>
      <a href="#run/${origin}">Original scan ${short(origin)}</a><a href="#run/${base.id}">Baseline ${short(base.id)}</a></div>
    <form class="panel pad space" id="performance-form">
      <p>Apply one saved profile to both scans. Compare the same questions and agent settings using saved results only.</p>
      <div class="performance-picks">
        <label>Requirements profile<select required id="perf-profile"><option value="">Choose a profile</option>
          ${profiles.map(p=>html`<option value="${p.id}">${p.name}</option>`)}</select></label>
        <label>Rescan after baseline<select required id="perf-scan"><option value="">Choose a rescan</option>${runOptions(scans)}</select></label>
        <label>Evaluation after rescan<select required id="perf-repeat"></select></label>
        <button class="primary" id="perf-compare">Compare</button></div>
      ${!profiles.length?html`<p><a href="#suitability/${origin}">Save a profile in Dataset suitability →</a></p>`:""}
      ${!scans.length?html`<p><a href="#new/${origin}/retest">Rescan the original selection →</a> Then repeat the named evaluation.</p>`:""}
      <p id="perf-next"></p>
    </form><section aria-live="polite" id="perf-result"></section>`);
  const controls=$("#performance-form"), profile=$("#perf-profile"), later=$("#perf-scan"),
    repeat=$("#perf-repeat"), result=$("#perf-result");
  const choose=(picker,items,value)=>{
    picker.value=items.find(x=>x.id===value)?.id||(items.length===1&&!value?items[0].id:"");
  };
  choose(profile,profiles,draft?.id===id&&draft.scan===scan?draft.profile:null);
  choose(later,scans,scan);
  let revision=0;
  function refresh(){
    const selected=byId(later.value);
    const eligible=selected?repeats.filter(r=>Date.parse(r.started)>Date.parse(selected.started)+1000*selected.elapsed):[];
    put(repeat,html`<option value="">Choose a repeat</option>${runOptions(eligible)}`);
    choose(repeat,eligible);
    put($("#perf-next"),selected&&!eligible.length?html`<a href="#evaluations/${id}">Review settings and repeat this evaluation after the rescan →</a>`:"");
    $("#perf-compare").disabled=!ready||!eligible.length;
  }
  refresh();
  controls.onchange=e=>{
    revision++;result.replaceChildren();
    if(e.target===later)refresh();
  };
  form(controls,async()=>{
    const request=++revision, args={profile:profile.value,scan:later.value,repeat:repeat.value};
    const current=()=>my===epoch&&request===revision;
    put(result,html`<p>Checking saved evidence…</p>`);
    try{
      const d=await api("performance",args);
      if(!current())return;
      put(result,performanceResults(d));
      $("#perf-evidence").onclick=()=>{fitDraft={id:d.origin,repeat:d.scan,profile:args.profile}};
      on($("#perf-save"),async()=>{
        const save=$("#perf-save");save.disabled=true;
        try{
          const saved=await api("performance",{...args,persist:true});
          if(current())put($("#perf-saved"),html`<a href="#reports/${saved.report_id}">Open saved report →</a>`);
        }catch(e){if(current()){save.disabled=false;$("#perf-saved").textContent=e.message}}
      });
    }catch(e){if(current())put(result,html`<p class="warn" role="alert">${e.message}</p>`)}
  });
}
function performanceResults(d){
  const f=d.fit, prior=f.comparison;
  const state={supported:"Match",contradicted:"Conflict",unknown:"Unknown"};
  function observation(item){
    if(!item)return "No observation";
    return html`${targetLabel(item.status)} · <b class="${item.outcome==="correct"?"good":"warn"}">${label(item.outcome)}</b>`;
  }
  function evidence(q){
    const methods=q.methods.filter(m=>m.delivery);
    if(!methods.length)return "";
    return html`<details class="delivery"><summary>Target row evidence by attempt</summary>
      <p class="note">Strongest confirmed observation in measured replies. A match cannot show whether the model used the value. Missing evidence leaves delivery unknown.</p>
      ${methods.map(m=>html`<div class="cap">${m.method}</div>
        ${m.delivery.map(slot=>html`<div class="delivery-pair">
          <b>Attempt ${slot.attempt}</b><div><small>Baseline</small><br>${observation(slot.baseline)}</div>
          <div><small>Repeat</small><br>${observation(slot.repeat)}</div></div>`)}`)}
    </details>`;
  }
  function score(m){
    return m.matched?m.before+" / "+m.matched+" → "+m.after+" / "+m.matched:"No matched attempts";
  }
  return html`<section class="panel pad space fit-summary">
    <div class="row"><span class="k">${d.platform} · ${d.runner}</span>
      <a class="right" href="#suitability/${d.scan}/${d.origin}" id="perf-evidence">Inspect scans →</a>
      <a href="#run/${d.repeat}/${d.baseline}">Inspect answers →</a></div>
    ${!d.complete?html`<p class="callout warn">Incomplete coverage · Inconclusive. Only paired completions contribute to the matched score.</p>`:""}
    <div class="fit-pair">
      <div><span class="cap">Profile matches · Resources with questions</span>
        <h2>${d.tested_fit.before} / ${d.tested} → ${d.tested_fit.after} / ${d.tested}</h2>
        <small>Across all resources · ${prior.counts.supported} / ${f.checked} → ${f.counts.supported} / ${f.checked} · ${d.questions} questions</small>
        ${d.metadata?html`<p>Scanned metadata changed for ${d.metadata.changed} of ${d.metadata.datasets} datasets.</p>`:"Metadata comparison unavailable."}
        ${prior.settingsChanged?html`<p class="warn">Scan budgets or pacing changed.</p>`:""}
        ${d.unverified?html`<p class="warn">Questions without matching verified revisions · ${d.unverified}</p>`:""}</div>
      <div>${d.methods.map(m=>html`<section><span class="cap">${m.method} · Correct across planned attempts</span>
        <h2>${m.baseline.correct} / ${m.planned} → ${m.repeat.correct} / ${m.planned}</h2>
        <p>Matched only · ${score(m)}</p><div class="row"><b class="good">${m.gained} gained</b><b class="${m.lost?"warn":""}">${m.lost} lost</b>
        <span>${m.planned-m.matched} unmatched</span></div>
        <small>Completed ${m.baseline.completed} → ${m.repeat.completed} · Limit reached ${m.baseline.limited} → ${m.repeat.limited} · Other or unverified ${m.baseline.other} → ${m.repeat.other}</small></section>`)}</div>
    </div>
    <p class="note">Evaluation history · ${d.finished_repeats} finished. Only the selected repeat is shown. Gains and losses compare the same attempt number. Independent attempts can vary. A completed no-answer counts as unsuccessful. The profile is applied after testing. A change in accuracy cannot identify its cause or confirm unchanged file contents.</p>
    <div class="row"><button id="perf-save">Save summary</button><span class="note" id="perf-saved" role="status">Exports omit names, question text and IDs. Source IDs stay in this workspace.</span></div>
    </section>
    <h2 class="space">Resource evidence</h2>
    <div class="fit-list">${f.resources.map(r=>html`<details class="panel fit-resource" ${r.questions.length?"open":""}>
      <summary><span>${state[r.before.state]} → ${state[r.state]}</span> · <span class="wrap">${r.name||r.resource}</span>
        <small class="mut">${r.questions.length?r.questions.length+" selected":"No selected questions"}</small></summary>
      <div class="fit-body"><p class="mono wrap">${r.dataset} · ${r.resource}</p>
        ${r.conditions.map(c=>html`<p class="wrap">${c.label} · ${c.requested} · ${c.before?state[c.before.state]+" → ":""}${state[c.state]}</p>`)}
        ${r.questions.map(q=>html`<div class="fit-evidence"><b class="wrap">${label(q.template)}</b>
          <div class="wrap">${q.sentence}
            ${Object.entries(q.fields).filter(([key])=>!["dataset","dataset_id","table","table_id"].includes(key))
              .map(([key,value])=>html`<p class="note wrap">${label(key.replaceAll("_"," "))} · ${value}</p>`)}
          </div>
          <div>${!q.verified?html`<p class="warn">Unverified pair</p>`:""}${q.methods.map(m=>html`<p>${m.method} · ${score(m)}<br>
          <small>${m.gained} gained · ${m.lost} lost · ${m.planned-m.matched} unmatched</small></p>`)}</div>${evidence(q)}</div>`)}
      </div></details>`)}</div>`;
}

// The three offline views share run selection, stale preview handling and saving.
function variationPage(id,my,action){
  const decision=action==="decision", controlled=action!=="variation";
  const item=index.evaluations.find(e=>e.id===id);
  if(!item){evaluationLibrary();say("Choose an active evaluation.");return}
  const base=byId(item.baseline);
  const finished=index.runs.filter(r=>r.evaluationRun===id&&r.state==="finished")
    .sort((a,b)=>a.started.localeCompare(b.started)||a.id.localeCompare(b.id));
  put(page,html`<a href="#evaluations/${id}">← Evaluation</a>
    <h1>${decision?"Create decision report":controlled?"Compare a portal change":"Measure repeat variation"}</h1>
    <div class="row"><h2 class="wrap">${item.name}</h2><span class="tag wrap">${base.settings.model}</span>
      <a href="#run/${base.id}">Fixed baseline ${short(base.id)} ↗</a></div>
    <div class="variation-layout space">
      <form class="panel pad" id="variation-form">
        ${controlled?html`<h2>Assign run roles</h2>
          <p class="sub">Choose one edited run and ${decision?"up to three optional":"one to three"} controls. Only mark a later run as restored if you undid the change first.</p>
          <label class="role-field">Portal change
            <select id="change-kind" required><option value="">Choose a change…</option>
              ${Object.entries(index.changes).map(([key,label])=>html`<option value="${key}">${label}</option>`)}
            </select>
          </label>`:html`<h2>Unchanged repeats</h2>
        <p class="sub">Choose one to four finished repeats where you made no edits. Leave out runs testing a change. Selected runs are numbered in list order.</p>`}
        <p class="note">History includes every finished repeat. Compatibility is checked when you compare.</p>
        ${finished.length>=(action==="intervention"?2:1)?html`<fieldset><legend class="cap">Finished runs · oldest first</legend>
          ${finished.map(r=>controlled?html`<label class="role-field">
            <span>${date(r.started)}<small class="mono">${r.id}</small></span>
            <select data-run="${r.id}">
              <option value="">Leave out</option><option value="control">Control before edit</option>
              <option value="edited">Edited</option><option value="restored">Restored after edit</option>
            </select></label>`:html`<label><input type="checkbox" value="${r.id}">
            <span>${date(r.started)}<small class="mono">${r.id}</small></span></label>`)}
          </fieldset>
          ${decision?html`<h3>Limits per method</h3>
            <div class="decision-limits">
              <label class="role-field">Min. coverage <span>1–100%</span><input id="decision-min" type="number" required min="1" max="100" value="100"></label>
              <label class="role-field">Max. losses <span>0–45</span><input id="decision-max" type="number" required min="0" max="45" value="0"></label>
            </div>
            <p class="note">These limits apply only to this report.</p>`:""}
          <button class="primary" disabled id="variation-compare">${decision?"Preview decision report":"Compare saved runs"}</button>
          <p class="note" id="variation-count" role="status">${decision?"Choose a change and one edited run.":"None selected"}</p>`:
          html`<p class="callout">${decision?"Finish an edited repeat to create a report. For a control, run once before making the change.":controlled?"Run an unchanged control, then edit the portal and run again.":"Finish one repeat with no edits first."}</p>
          <a href="#evaluations/${id}">Review repeat settings →</a>`}
      </form>
      <section class="panel pad" id="variation-result" aria-live="polite"></section>
    </div>`);
  const controls=$("#variation-form"), result=$("#variation-result"), button=$("#variation-compare");
  const hint=()=>put(result,html`
    ${decision?html`<h2>What can you conclude from these runs?</h2>
      <div class="decision-panels">
        <section><h3>Regression check</h3>
          <p>Compare the edited run with the fixed baseline. Each method must meet both limits. New gains never cancel losses.</p></section>
        <section><h3>Control evidence</h3>
          <p>Two or three controls can show an observed range. With one, you get a single comparison. Without controls, variation remains unassessed.</p></section>
      </div>
      <p class="sub">Choose runs and limits before reading scores. Leave a full second between runs. Only include restored controls if you confirmed the original state.</p>`:
    controlled?html`<h2>How did the edited run compare with the controls?</h2>
      <p class="sub">With one control, compare the two changes side by side. With two or three, see where the edited score falls and compare the size of each net change from baseline.</p>
      <p class="sub">Choose runs before looking at scores. Leave at least a second between runs. PortalScope checks their order but cannot verify edits or restoration.</p>`:
    html`<h2>How much do the answers move?</h2>
      <p class="sub">See whether the same attempts stayed correct. An unchanged score can hide a gain and a loss.</p>`}
    <p class="callout">Only saved evidence is used. No portal requests or model calls. This does not change your regression limits.</p>`);
  hint();
  if(!button)return;
  let revision=0, showingHint=true;
  const selected=()=>Array.from(controls.querySelectorAll("input:checked"),e=>e.value);
  const roles=role=>Array.from(controls.querySelectorAll("[data-run]"))
    .filter(e=>e.value===role).map(e=>e.dataset.run);
  controls.onchange=()=>{
    revision++;
    if(!showingHint){hint();showingHint=true}
    if(controlled){
      const edits=roles("edited").length, n=roles("control").length+roles("restored").length;
      const issue=!$("#change-kind").value?"Choose a portal change.":
        edits!==1?"Assign exactly one edited run.":
        n>3?"Choose at most three controls.":
        !decision&&!n?"Choose at least one control.":
        decision&&!$("#decision-min").validity.valid?"Enter coverage as a whole percentage from 1 to 100%.":
        decision&&!$("#decision-max").validity.valid?"Enter a whole number of losses from 0 to 45.":"";
      button.disabled=!!issue;
      const status=$("#variation-count"), message=issue||("Edited 1 / 1 · Controls "+n+" / 3");
      if(status.textContent!==message)status.textContent=message;
      return;
    }
    const n=selected().length;
    button.disabled=!n||n>4;
    $("#variation-count").textContent=n>4?"Choose at most four repeats.":n+" selected · "+finished.length+" finished";
  };
  if(decision){
    for(const input of controls.querySelectorAll("input[type=number]"))input.oninput=controls.onchange;
  }
  form(controls,async()=>{
    if(button.disabled)return;
    showingHint=false;
    const request=++revision;
    const args=controlled?{edited:roles("edited")[0],controls:roles("control"),restored:roles("restored"),
      change:$("#change-kind").value}:{repeats:selected()};
    if(decision){
      args.min_coverage=$("#decision-min").valueAsNumber;
      args.max_losses=$("#decision-max").valueAsNumber;
    }
    const current=()=>my===epoch&&request===revision;
    put(result,html`<p>Checking saved evidence…</p>`);
    try{
      const data=await api(action,args);
      if(!current())return;
      put(result,variationResults(data));
      $("#variation-title").focus();
      on($("#variation-save"),async()=>{
        const save=$("#variation-save");save.disabled=true;
        for(const input of controls.elements)input.disabled=true;
        try{
          const saved=await api(action,{...args,persist:true,expected:data.fingerprint});
          if(current())put($("#variation-saved"),html`<a href="#reports/${saved.report_id}">Open saved report →</a>`);
        }catch(e){
          if(current()){
            put(result,html`<div id="variation-error" role="alert" tabindex="-1"><p class="warn">${e.message}</p>
              <p>Check <a href="#reports">Reports</a> for a saved copy. If none appears, compare the saved runs again before retrying.</p></div>`);
            $("#variation-error").focus();
          }
        }
        finally{if(current())for(const input of controls.elements)input.disabled=false}
      });
    }catch(e){if(current())put(result,html`<p class="warn" role="alert">${e.message}</p>`)}
  });
}

function decisionSummary(d){
  return html`<div class="decision-panels">
    <section><span class="cap">Regression check · Baseline vs edited</span>
      <h3 class="${d.gate.decision==="within-limits"?"":"warn"}">${d.verdict}</h3>
      <p>${d.gate.reason}</p>${d.caution?html`<p class="warn">${d.caution}</p>`:""}
      <p class="note">${d.limits}</p></section>
    <section><span class="cap">Control evidence · All selected runs</span>
      <h3>${d.evidence}</h3>
      <p>An observed range cannot establish a cause or justify rollout by itself.</p></section>
  </div>`;
}

function decisionMethod(m){
  return html`<div class="decision-panels">
    <section><h4>Baseline vs edited</h4>
      ${m.pair_lines.map(line=>html`<p>${line}</p>`)}
    </section>
    <section><h4>Control evidence</h4>
      <p>${m.advice}</p>
      ${m.reason?html`<p class="warn">${m.reason}</p>`:""}
      ${m.contrast.edited_net!=null?html`<p>${m.contrast.summary}</p>`:""}
    </section>
  </div>
  <h4 class="space">All selected runs</h4>`;
}

function variationResults(d){
  const keys=[d.baseline,...d.repeats];
  const cell=n=>n==null?"—":n;
  return html`<div class="row"><h2 id="variation-title" tabindex="-1">${d.title}</h2>
      <span class="tag right">${d.selected} selected · ${d.finished} finished in history</span></div>
    ${d.roles?html`<p class="sub"><b>${d.change}</b> · ${d.roles.join(" → ")}</p>`:""}
    ${d.gate?decisionSummary(d):""}
    <p class="sub">${d.notice}</p>
    ${!d.gate&&d.selected===1?html`<p class="note">One repeat shows a difference. It cannot establish typical variation.</p>`:""}
    ${!d.gate&&d.identical?html`<p class="warn">Some result files are identical. Separate records may not provide independent evidence.</p>`:""}
    ${d.manual?html`<p>Manual questions excluded · ${d.manual}</p>`:""}
    ${d.methods.map(m=>html`<div class="line"></div>
      <div class="row"><h3>${m.method}</h3>
        ${d.gate?html`<span class="tag">${m.planned?"Shared attempts · "+m.common+" / "+m.planned:"No automatic grades"}</span>`:
        html`<span class="${m.coverage==="complete"?"good":"warn"}">${m.coverage==="complete"?"Full coverage":"Inconclusive"}</span>`}
      </div>
      ${d.gate?decisionMethod(m):""}
      ${m.planned?html`<p class="sub"><b>${m.common} of ${m.planned}</b> planned attempts shared · ${m.excluded} excluded</p>`:""}
      ${!d.gate&&m.reason?html`<p class="warn">${m.reason}</p>`:""}
      ${!d.gate&&m.contrast?html`<p class="variation-focus"><b>${m.contrast.summary}</b></p>`:""}
      ${m.switched!=null?html`<p class="${m.contrast?"sub":"variation-focus"}"><b>${m.switched} of ${m.common}</b> shared attempts changed correctness at least once.</p>`:""}
      <div class="scroll sub" tabindex="0" role="region" aria-label="${m.method} results"><table role="table">
        <thead role="rowgroup"><tr role="row"><th role="columnheader">Run</th><th role="columnheader">Correct / planned</th><th role="columnheader">Missing¹</th><th role="columnheader">Correct / shared</th><th role="columnheader">Gained</th><th role="columnheader">Lost</th></tr></thead>
        <tbody role="rowgroup">${m.runs.map((r,i)=>html`<tr role="row"><td role="cell"><a href="#run/${keys[i]}${i?"/"+d.baseline:""}">${d.roles?d.roles[i]:i?"Repeat "+i:"Baseline"} · ${short(keys[i])} ↗</a>
          ${r.net!=null?html`<br>Net ${r.net>=0?"+":""}${r.net}`:""}</td>
          <td role="cell" data-label="Correct / planned">${r.correct==null?"—":r.correct+" / "+m.planned}</td><td role="cell" data-label="Missing¹">${r.missing}</td>
          <td role="cell" data-label="Correct / shared">${r.shared_correct==null?"—":r.shared_correct+" / "+m.common}</td>
          <td role="cell" data-label="Gained" class="${r.gained?"good":""}">${cell(r.gained)}</td><td role="cell" data-label="Lost" class="${r.lost?"warn":""}">${cell(r.lost)}</td>
        </tr>`)}</tbody></table></div>`)}
    <p class="note">¹ Missing or unverified grades. A completed no-answer counts as unsuccessful. Gains and losses compare each repeat with the baseline on the same shared attempts.${d.roles?" Net is gains minus losses. The control range is descriptive only.":""}${d.gate?" Gains never cancel losses in the regression check.":""}</p>
    <div class="row space"><button id="variation-save">${d.gate?"Save decision report":"Save aggregate report"}</button><span id="variation-saved"></span></div>`;
}

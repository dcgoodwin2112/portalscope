"use strict";
// Use the authenticated workspace API and its text-escaping templates throughout.
const discoveryRuns=()=>sorted().filter(r=>r.kind==="discovery");
const dModel=m=>Object.hasOwn(index.discovery.labels,m)?index.discovery.labels[m]:m;
const dTitle=r=>site(r)+" · "+(r.label?r.label+" · ":"")+short(r.id)+(r.imported?" · saved study":" · "+date(r.started));
const dTotal=s=>s.models.length*s.sites.length*s.arms.length*s.cases.length;
const dNum=n=>Number(n).toLocaleString();
const dLimit=s=>s.reply_tokens??index.discovery.default_reply_tokens;
const dLimits=s=>s.workers+" max parallel · "+s.timeout+"s per call · "+dNum(dLimit(s))+" tokens per reply";
const dTime=n=>n<60?n.toFixed(1)+" s":Math.floor(n/60)+"m "+Math.floor(n%60)+"s";
const dKey=r=>JSON.stringify([r.model,r.site,r.case,r.arm]);
const dChoices=(keys,name)=>keys.map(k=>html`<option value="${k}">${name(k)}</option>`);
const dMethods={
  native:"Find API paths and retrieve records independently.",
  guided:"Add endpoint templates, field meanings and pagination instructions.",
  optimized:"Also offer a verified summary after table discovery.",
  continuation:"Guidance plus a next-page URL. The agent must still fetch it."
};
const dMetrics={passed:"Verified answers",found:"Table found",evidence:"Complete evidence",full:"All rows",
  counts:"Correct counts",example:"Valid example",calculation:"Correct calculation",format:"Format compliance",
  timeout:"Timeouts",capped:"Length stops",seconds:"Mean time",tokens:"Tokens",gets:"Agent GETs",requests:"Model calls",refused:"Refusals"};
function dOutcome(r){
  if(r.passed)return "Verified";
  if(r.reason==="output-tokens")return "Length stop";
  if(r.reason==="timeout"||r.reason==="time")return "Timed out";
  if(["auth","network","malformed","bad-request","rate-limit","overloaded"].includes(r.reason))return "Model error";
  if(!r.found)return "No table";
  if(!r.evidence)return r.covered?"Partial rows":"No evidence";
  return r.finished?"Answer failed":"No final answer";
}
function discoverySetup(copy,cell){
  const cfg=index.discovery, saved=discoveryRuns(), original=copy?.settings;
  const missing=!cfg.models.length||!cfg.sites.length;
  const seed=original||{models:cfg.models.slice(0,2),sites:cfg.sites,arms:["native","guided","optimized"],cases:["triple"],workers:1,timeout:120};
  const groups=[["models","Local models",cfg.models,dModel],["sites","Portals",cfg.sites,v=>v.toUpperCase()],
    ["cases","Grant scenarios",Object.keys(cfg.cases),k=>cfg.cases[k]],["arms","Access methods",Object.keys(cfg.arms),k=>cfg.arms[k]]];
  const prefill=cell?cell.split(",").map(Number):[];
  const prior=copy&&copy.state==="finished"?copy.id:"";
  let launch=nonce();
  function group([key,title,keys,name],pos){
    const choices=prefill.length===4?[seed[key][prefill[pos]]]:seed[key];
    return html`<fieldset><legend>${pos+1} &nbsp; ${title}</legend>
    ${keys.length>1?html`<button type="button" class="link d-all" data-group="${key}">Select all</button>`:""}
    <div class="d-picks">${keys.map(k=>html`<label><input type="checkbox" name="${key}" value="${k}" ${choices.includes(k)?"checked":""}>
      <span>${name(k)}${key==="arms"?html`<small>${dMethods[k]}</small>`:key==="models"&&k!==name(k)?html`<small>${k}</small>`:""}</span></label>`)}</div>
      ${choices.some(x=>!keys.includes(x))?html`<p class="warn">Some previous selections are unavailable. Review this group.</p>`:""}
    </fieldset>`;
  }
  put(page,html`<div class="k">Discovery / New comparison</div>
    <div class="row"><h1>Compare local models</h1><a class="btn" href="#discovery/procurement">Payments & inspections →</a><a href="#discovery/payments">Saved study</a>${saved.length?html`<a class="right" href="#discovery">Explore saved results →</a>`:""}</div>
    <p>Start each agent with a dataset ID. Measure whether it finds the table, retrieves evidence and verifies its answer.</p>
    ${missing?html`<div class="callout"><b>Register local models and grant portals to run this study.</b>
      <p>Start the workspace with the benchmark launcher from the PortalScope checkout.</p>
      <code>sh tools/serve_discovery.sh</code><p>Use the six installed synthetic tables and LM Studio on loopback port 1234.</p></div>`:""}
    <form id="d-launch" class="split space">
      <div class="panel pad d-config">${groups.map(group)}</div>
      <section class="panel pad d-review"><div class="k">Run preview</div><h2 id="d-count" class="space"></h2>
        <p class="note" id="d-plan"></p><div class="line"></div>
        <h3>FY 2025 · USD</h3><p class="note">${cfg.question}</p>
        <div class="options agent-options">
          <label>Parallel trials<select id="d-workers">${[1,2,3,4].map(n=>html`<option value="${n}">${n} at a time</option>`)}</select></label>
          <label>Model call limit<select id="d-timeout">${[60,120,240].map(n=>html`<option value="${n}">${n} seconds</option>`)}</select></label>
        </div>
        <label class="space">Response token limit<input id="d-reply-tokens" type="number" required
          min="${cfg.reply_limits[0]}" max="${cfg.reply_limits[1]}" step="1" aria-describedby="d-limit-note"></label>
        <p class="note" id="d-limit-note">${dNum(cfg.reply_limits[0])}–${dNum(cfg.reply_limits[1])} tokens per reply. A longer reply still has to finish within the model call limit.</p>
        <p class="note">One model at a time. Each trial allows ${seed.trial_seconds||360} seconds, 8 tool calls and one answer revision. Check model availability in LM Studio before starting.</p>
        <label class="space">Compare against<select id="d-baseline" aria-describedby="d-method"><option value="">No baseline</option>${dChoices(saved.filter(r=>r.state==="finished").map(r=>r.id),k=>dTitle(byId(k)))}</select></label>
        <p class="note" id="d-method" aria-live="polite"></p>
        <div class="line"></div>
        <label><input required id="d-consent" type="checkbox">Send these synthetic questions and portal records to the selected local models.</label>
        <p class="note">The workspace retains checks and delivery steps. Model replies stay out of saved results.</p>
        <button id="d-start" class="primary space">Start comparison →</button><p class="note" id="d-block"></p>
      </section>
    </form>`);
  $("#d-workers").value=seed.workers;$("#d-timeout").value=seed.timeout;$("#d-baseline").value=prior;
  const el=$("#d-launch"), reply=$("#d-reply-tokens");
  reply.value=dLimit(seed);
  function values(){
    const data=new FormData(el);
    return Object.fromEntries(groups.map(([k])=>[k,data.getAll(k)]));
  }
  function update(){
    const s=values(), n=dTotal(s);
    const baseline=byId($("#d-baseline").value);
    $("#d-method").textContent=baseline?"Baseline · "+dLimits(baseline.settings):"";
    $("#d-count").textContent=n+" planned trial"+(n===1?"":"s");
    $("#d-plan").textContent=groups.map(([k])=>s[k].length+" "+({models:"model",sites:"portal",arms:"method",cases:"case"})[k]+(s[k].length===1?"":"s")).join(" × ");
    const issue=index.active||index.building?"Another job is running. Wait for it to finish.":s.models.length>5?"Choose up to five models.":
      !n?"Select at least one option in each group.":"";
    $("#d-block").textContent=issue;
    $("#d-start").disabled=!!issue||!$("#d-consent").checked;
    el.querySelectorAll(".d-all").forEach(b=>{
      const choices=el.querySelectorAll("input[name="+b.dataset.group+"]");
      b.textContent=Array.from(choices).every(e=>e.checked)?"Clear all":"Select all";
    });
  }
  el.querySelectorAll(".d-all").forEach(b=>on(b,()=>{
    const picks=el.querySelectorAll("input[name="+b.dataset.group+"]");
    const all=Array.from(picks).every(x=>x.checked);
    picks.forEach(x=>x.checked=!all);update();
  }));
  el.onchange=update;update();
  if(index.active||index.building){
    const my=epoch;
    const check=async()=>{try{
      const next=await api("index");if(my!==epoch)return;index=next;update();
      if(index.active||index.building)timer=setTimeout(check,2200);
      else put($("#host"),"●  Local workspace");
    }catch(e){if(my===epoch)error(e)}};
    timer=setTimeout(check,2200);
  }
  planButton($("#d-start"),()=>({step:{op:"discover",...values(),workers:+$("#d-workers").value,
    timeout:+$("#d-timeout").value,reply_tokens:reply.valueAsNumber,trial_seconds:seed.trial_seconds||360,baseline:$("#d-baseline").value}}));
  form(el,async()=>{
    const baseline=$("#d-baseline").value;
    $("#d-start").disabled=true;
    try{
      const result=await api("discover",{...values(),nonce:launch,workers:+$("#d-workers").value,
        timeout:+$("#d-timeout").value,reply_tokens:reply.valueAsNumber,trial_seconds:seed.trial_seconds||360,consent:$("#d-consent").checked,baseline});
      if(el.isConnected)go("run/"+result.id+"/"+baseline);
    }catch(e){if(!(e instanceof TypeError))launch=nonce();if(el.isConnected)update();throw e}
  });
}

function dSum(rows,k){return rows.reduce((n,x)=>n+Number(x[k]),0)}
function dTokens(rows){return dSum(rows,"tokens_in")+dSum(rows,"tokens_out")+dSum(rows,"estimated")}
function dCount(rows,k){
  if(k==="timeout")return rows.filter(r=>dOutcome(r)==="Timed out").length;
  if(k==="capped")return rows.filter(r=>r.reason==="output-tokens").length;
  return dSum(rows,k);
}
function dValue(rows,k){
  if(!rows.length)return "—";
  if(k==="seconds")return dTime(dSum(rows,k)/rows.length);
  if(k==="tokens")return dNum(dTokens(rows));
  if(["gets","requests","refused"].includes(k))return dNum(dSum(rows,k));
  return dCount(rows,k)+" / "+rows.length;
}
function dInsight(r){
  if(r.passed)return "Evidence, counts, citation and calculation all verified.";
  if(r.reason==="output-tokens")return "The provider cut the reply short. Its length signal can reflect the response limit or the model’s context window.";
  if(r.reason==="tokens")return "The next request would exceed the total trial token budget.";
  if(dOutcome(r)==="Timed out")return r.evidence?"The deadline expired after a client write with complete evidence.":"The deadline expired before the agent finished gathering evidence.";
  if(dOutcome(r)==="Model error")return "The model request failed. Review LM Studio availability and the model identifier.";
  if(!r.found)return r.refused?"The agent did not reach a table. Check individual refusals before considering a catalogue change.":"No table appears in the grading path.";
  if(!r.evidence)return "The recorded path lacks a full set of required rows or a verified summary.";
  if(!r.finished)return "The request history includes complete evidence. The answer was unfinished.";
  if(!r.counts)return "The two reported counts were missing or incorrect.";
  if(!r.example)return "The cited example or the claim that no amount repeated could not be verified.";
  return "The proposed calculation or prediction failed verification.";
}
function dSearchDetail(trial){
  if(!trial)return "";
  const state={not_sent:"Not sent",unknown:"Dispatch unknown",response:"Response recorded"};
  return html`<section class="d-search"><h3>Search requests</h3>
    <p class="note">${trial.note}</p>
    ${trial.attempts.map(item=>html`<div class="step" data-dispatch="${item.dispatch}"><b>Call ${item.call} · ${state[item.dispatch]}</b>
      <p>${item.explanation}</p>
      ${item.delivery?html`<p class="note" data-write="${item.delivery.state}">${item.delivery.explanation}</p>`:""}</div>`)}
    ${trial.unclassified.map(item=>html`<p class="note">Other refusal · Call ${item.call} · ${item.explanation}</p>`)}
    ${trial.followups?.length?html`<h3>What followed the search?</h3>
      ${trial.followups.map(group=>html`<div class="d-followup"><b>${group.label}</b>
        <p>${group.explanation}</p>
        ${group.actions.map(step=>html`<p><strong>${step.label}</strong></p>`)}
        ${group.context?html`<p class="note">${group.context}</p>`:""}
      </div>`)}<p class="note">Each request counts once. Sequence cannot prove search use.</p>`:""}
  </section>`;
}
function dContrast(groups,title,within=false){
  if(!groups?.length)return "";
  return html`<div class="d-contrasts"><h3>${title}</h3>
    <p class="note">All scheduled fixtures · Open a comparison for costs and exclusions. Bounds include excluded pairs.</p>
    ${groups.map(g=>html`<details class="d-contrast" data-group="${title} ${g.title}" data-decision="${g.decision}">
      <summary><b>${g.title}</b><span>${g.measured}/${g.scheduled} measured · ${g.gained} gained · ${g.lost} lost</span>
        <strong>${g.next}</strong></summary>
      <p>${g.note}</p>${g.pairs.map(p=>html`<p class="note">${p.label}
        ${within&&p.beforeRow?html`<button class="link" data-evidence-row="${p.beforeRow}">Before · trial ${p.beforeRow}</button>`:""}
        ${p.afterRow?html`<button class="link" data-evidence-row="${p.afterRow}">After · trial ${p.afterRow}</button>`:""}</p>`)}
    </details>`)}
  </div>`;
}
function dWritten(t){
  if(!t)return "";
  const c=t.coverage;
  return html`<section class="d-written"><h3>Written evidence</h3>
    <p>${t.next}</p>${t.stop?html`<p>Trial stopped · ${t.stop}</p>`:""}
    ${(c.steps||[]).map(step=>html`<div class="d-write-step"><b>${step.label}</b>
      <progress aria-label="Rows covered after request ${step.request}" max="${c.needed}" value="${step.covered}"></progress></div>`)}
    ${c.outsidePath?html`<p>Data results outside the grading path · ${c.outsidePath}</p>`:""}
    ${t.submissions.map(a=>html`<p class="note">${a.label}</p>`)}
  </section>`;
}
function dInspect(r,s,base,trial,measurement){
  if(!r)return html`<p>No trial selected.</p>`;
  const cfg=index.discovery,ref=cfg.references[r.case];
  const steps={root:"API version",spec:"API description",search:"Dataset search",help:"API help",metadata:"Metadata",
    table:"Table identified",summary:"Verified summary"};
  const reasons={"arguments":"Invalid arguments","other-route":"Unsupported route","invalid-url":"Invalid URL",
    "query-or-id":"Query or ID outside scope","summary-id":"Table ID required"};
  const code=[s.models.indexOf(r.model),s.sites.indexOf(r.site),s.cases.indexOf(r.case),s.arms.indexOf(r.arm)].join(",");
  const checks=[["Table found","found"],["Complete evidence","evidence"],["Both counts","counts"],["Example or absence","example"],
    ["Distinct-ID calculation","calculation"],["Answer format","format"]];
  return html`<div class="row"><div class="k">Trial details</div><span class="tag right ${r.passed?"on":"warn"}">${dOutcome(r)}</span></div>
    <h2 class="sub">${dModel(r.model)}</h2><p>${r.site.toUpperCase()} · ${cfg.cases[r.case]} · ${cfg.arms[r.arm]}</p>
    <p class="callout">${dInsight(r)}</p>
    ${base?html`<p class="sub">Baseline · ${dOutcome(base)} · ${dTime(base.seconds)}</p>`:""}
    <div class="d-checks">${checks.map(([name,k],i)=>kv(name,i>=2&&!r.finished?"No answer":r[k]?html`<i>✓ Yes</i>`:"No"))}</div>
    <p class="note">Format is separate from passing. Prose is ungraded.</p>
    <details><summary>Reference answer</summary>
      <p>${ref.award_count} awards · ${ref.distinct_amounts} distinct non-null amounts</p>
      <p>Count distinct award IDs for FY 2025 in USD. The table has ${ref.copies} copied rows, ${ref.missing} awards without amounts and ${ref.excluded} rows outside scope.</p>
    </details>
    ${dWritten(measurement)}
    ${dSearchDetail(trial)}
    <div class="line"></div><h3>Evidence used for grading</h3>
    ${kv("In-scope rows",r.covered+" / "+ref.rows)}
    ${r.summary?html`<p class="good">Summary covered the full scope.</p>`:""}
    ${r.path.map(step=>html`<div class="step">${step.kind==="page"?step.rows+" rows · offset "+step.offset+(step.filters.length?" · "+step.filters.join(", "):""):steps[step.kind]}</div>`)}
    ${!r.path.length?html`<p>No verified data in the grading path.</p>`:""}
    ${trial?.recorded?"":[...new Set(r.refusals)].map(k=>html`<p class="note warn">${reasons[k]} × ${r.refusals.filter(x=>x===k).length}</p>`)}
    <div class="line"></div><h3>Request history</h3>
    ${kv("Finish",r.reason==="manual-review"?"Submitted":r.reason==="output-tokens"?"Length stop":label(r.reason))}
    ${kv("Answer revision",r.retry?"Submitted":"None")}
    ${kv("Trial duration",dTime(r.seconds))}${kv("Batch size",r.parallel)}
    ${kv("Model requests",r.requests)}${kv("Agent GETs",r.gets)}${kv("Tool calls",r.tool_calls+" / 8")}
    ${kv("Response limit",dNum(dLimit(s))+" tokens per reply")}
    ${kv("Trial input / output tokens",dNum(r.tokens_in)+" / "+dNum(r.tokens_out))}
    ${r.estimated?kv("Estimated additional tokens",dNum(r.estimated)):""}
    <a id="d-retry" class="btn space" href="#new/${s.id}/${code}">Repeat this trial →</a>`;
}

async function discoveryDetail(header,baseline,my){
  const cfg=index.discovery,id=header.id,s={...header.settings,id},saved=discoveryRuns();
  let r,previous,chosen="",metric="passed",focusModel="",focusArm="",outcome="",offset=0;
  const perPage=12;
  const read=await api("read",{id,baseline});
  if(my!==epoch)return;
  r=read.run;previous=read.before;
  let firstCheck=read.evidenceDecision;
  const linked=read.delta?.linkBaseline;
  const past=new Map((previous?.view?.rows||[]).filter(x=>!linked||x.arm==="guided")
    .map(x=>[dKey(linked?{...x,arm:"continuation"}:x),x]));
  const keys=saved.map(x=>x.id);
  const baselines=saved.filter(x=>x.id!==id&&x.state==="finished").map(x=>x.id);
  put(page,html`<div class="k">Discovery / Grant benchmark</div>
    <div class="row"><h1>Model comparison</h1>
      <div class="row right"><a class="btn" href="#discovery/procurement">Payments & inspections →</a><a href="#discovery/payments">Saved study</a><button id="d-report">Report</button>
      ${r.imported?"":html`<button id="d-edit">Manage</button>`}
      <a class="btn" href="#new/${id}">Repeat setup</a>
      <a class="btn primary" href="#discovery/new">New comparison →</a></div>
    </div>
    <div id="d-first-check"></div>
    <div class="d-controls">
      <label>Experiment<select id="d-saved">${dChoices(keys,k=>dTitle(byId(k)))}</select></label>
      <label>Baseline<select id="d-before"><option value="">None</option>${dChoices(baselines,k=>dTitle(byId(k)))}</select></label>
      <label>Portal<select id="d-site"><option value="">All portals</option>${dChoices(s.sites,v=>v.toUpperCase())}</select></label>
      <label>Scenario<select id="d-case"><option value="">All scenarios</option>${dChoices(s.cases,v=>cfg.cases[v])}</select></label>
    </div>
    ${previous?html`<a class="btn space" href="#run/${previous.id}">Inspect baseline trials →</a>`:""}
    <section id="d-progress" class="space"></section>
    <section class="panel d-results space">
      <div class="row d-head"><div><h2>Model × access method</h2>
        <p class="note">Choose a cell to explore its trials. Totals include timeouts and failed answers.</p></div>
        <label class="right"><span class="sr">Matrix metric</span><select id="d-metric">${dChoices(Object.keys(dMetrics),k=>dMetrics[k])}</select></label>
      </div>
      <div id="d-matrix" class="scroll"></div>
      <div class="d-foot"><div id="d-delta"></div>
        <details><summary>Question, methods and scoring</summary>
          <p>${cfg.question}</p>
          ${s.arms.map(k=>html`<p><b>${cfg.arms[k]}</b> · ${dMethods[k]}</p>`)}
          <p>Each model starts with the dataset ID. Only supported local API paths are available. GETs count agent requests and exclude setup checks.
          A verified answer needs complete evidence, correct counts, a valid example or explicit absence and the right calculation.
          One revision is available. Format is checked separately. Explanations are ungraded.</p>
          <p>Token totals include estimates. A length stop can reflect a reply or context limit. Times are per trial. Batch durations can overlap.</p>
        </details>
      </div>
    </section>
    <section class="space" id="d-explore">
      <div class="row"><h2 id="d-focus">All trials</h2><button class="link" id="d-clear">Clear selection</button>
        <label class="right"><span class="sr">Trial outcome</span><select id="d-outcome"><option value="">All outcomes</option>
          ${dChoices(["Verified","No table","No evidence","Partial rows","Timed out","Length stop","No final answer","Model error","Answer failed"],x=>x)}</select></label></div>
      <div id="d-stage"></div>
      <div class="split d-browser"><div class="panel"><div class="scroll" id="d-trials"></div><div id="d-pager" class="row"></div></div>
        <aside id="d-inspect" tabindex="-1" class="panel pad"></aside></div>
    </section>`);
  $("#d-saved").value=id;$("#d-before").value=baseline;
  $("#d-saved").onchange=e=>go(runPath(byId(e.target.value)));
  $("#d-before").onchange=e=>go("run/"+id+"/"+e.target.value);
  if($("#d-edit"))on($("#d-edit"),()=>edit(r));
  planButton($("#d-report"),()=>({id}));
  on($("#d-report"),()=>preview({id,baseline}));
  $("#d-metric").onchange=e=>{metric=e.target.value;matrix()};
  $("#d-site").onchange=$("#d-case").onchange=()=>{chosen="";offset=0;matrix();trials()};
  $("#d-outcome").onchange=e=>{outcome=e.target.value;chosen="";offset=0;trials()};
  on($("#d-clear"),()=>{focusModel=focusArm=chosen=outcome="";offset=0;$("#d-outcome").value="";matrix();trials()});
  function filtered(){
    const site=$("#d-site").value,scenario=$("#d-case").value;
    return (r.view?.rows||[]).filter(x=>(!site||x.site===site)&&(!scenario||x.case===scenario));
  }
  function progress(){
    const opened=new Set(Array.from($("#d-progress").querySelectorAll(".d-contrast[open]"),node=>node.dataset.group));
    const oldGroup=document.activeElement?.closest(".d-contrast")?.dataset.group;
    const oldRow=document.activeElement?.dataset.evidenceRow;
    const done=r.view?.rows?.length||0,total=dTotal(s);
    put($("#d-first-check"),r.evidenceReview?html`<p class="note">${r.evidenceReview.note}</p>
      ${firstCheck?html`<p><b>First check</b> · ${firstCheck.label}</p>`:""}`:"");
    $("#d-report").disabled=active(r)||!!baseline&&r.state!=="finished";
    const running=r.view?.running||[];
    put($("#d-progress"),html`<div class="row"><div class="row">${status(r.state)}
      <b>${done} / ${total} trials</b></div>
      <span class="mut">${dLimits(s)} · ${s.trial_seconds||360}s per trial</span>
      ${r.imported?html`<span class="tag right">Read only</span>`:html`<span class="mut" id="d-elapsed">${dTime(r.elapsed)} elapsed</span>`}
      ${active(r)?html`<button class="right warn" id="d-stop" ${r.state==="stopping"?"disabled":""}>${r.state==="stopping"?"Stopping…":"Stop run"}</button>`:""}</div>
      ${active(r)?html`<progress aria-label="Trials complete" max="${total}" value="${done}"></progress>
        <p class="note">${r.state==="stopping"?"Waiting for outstanding requests to settle.":running.length?
        dModel(running[0].model):"Preparing trials…"}</p>
        ${running.map(x=>html`<div class="d-active"><b>${x.site.toUpperCase()} · ${cfg.cases[x.case]} · ${cfg.arms[x.arm]}</b>
          <span>${!x.turn?"Checking portal and requesting first reply…":"Turn "+x.turn+" · "+
            (x.evidence?"Full evidence":x.found?"Table found · "+x.covered+" rows":"Looking for table")+" · "+x.refused+" refused"}</span></div>`)}`:""}
      ${r.evidenceReview?html`<section class="d-written"><b>Written evidence · Entire comparison</b>
        ${dContrast(r.evidenceReview.baseline,"Matched evidence with baseline")}
        ${dContrast(r.evidenceReview.contrasts,"Access methods in this run",true)}</section>`:""}
      ${r.searchReview?html`<section class="d-search-summary"><b>Search requests · Entire comparison</b>
        <p>${r.searchReview.note}</p>
        ${(r.searchReview.trials||[]).filter(x=>x.partial).map(x=>html`<h3>${x.label}</h3>${dWritten(r.evidenceReview?.trials?.[r.searchReview.trials.indexOf(x)])}${dSearchDetail(x)}`)}
      </section>`:""}
      ${r.error?html`<p class="warn sub">${r.error}</p>`:""}`);
    $("#d-progress").querySelectorAll(".d-contrast").forEach(node=>{
      node.open=opened.has(node.dataset.group);
      if(node.dataset.group===oldGroup){
        const target=Array.from(node.querySelectorAll("button")).find(b=>b.dataset.evidenceRow===oldRow);
        (target||node.querySelector("summary")).focus({preventScroll:true});
      }
    });
    $("#d-progress").querySelectorAll("[data-evidence-row]").forEach(b=>on(b,()=>{
      const i=Number(b.dataset.evidenceRow)-1;
      const row=r.view?.rows?.[i];
      if(!row)return;
      $("#d-site").value=$("#d-case").value=$("#d-outcome").value="";
      outcome=focusModel=focusArm="";offset=Math.floor(i/perPage)*perPage;chosen=dKey(row);
      matrix();trials();$("#d-inspect").focus();
    }));
    if($("#d-stop"))on($("#d-stop"),async()=>{await api("stop",{id});if(epoch===my)$("#d-stop")?.setAttribute("disabled","")});
    $("#announce").textContent=done+" of "+total+" trials · "+r.state;
  }
  function matrix(){
    const rows=filtered();
    function cell(model,arm){
      const group=rows.filter(x=>(!model||x.model===model)&&x.arm===arm);
      const base=group.map(x=>past.get(dKey(x))).filter(Boolean);
      const selected=focusModel===model&&focusArm===arm;
      const ratio=["passed","found","evidence","full","counts","example","calculation","format","timeout","capped"].includes(metric);
      const count=dCount(group,metric);
      return html`<td><button class="d-cell" data-m="${model}" data-a="${arm}" aria-pressed="${selected}" ${!group.length?"disabled":""}
        aria-label="${model?dModel(model):"All models"} · ${cfg.arms[arm]} · ${dMetrics[metric]} ${dValue(group,metric)}">
        <b>${dValue(group,metric)}</b>
        ${group.length&&ratio?html`<progress class="${["timeout","capped"].includes(metric)?"d-bad":""}" aria-hidden="true" value="${count}" max="${group.length}"></progress>`:""}
        ${previous?html`<small>${base.length===group.length&&base.length?"Was "+dValue(base,metric):"No full match"}</small>`:""}</button></td>`;
    }
    put($("#d-matrix"),html`<table><thead><tr><th scope="col">${dMetrics[metric]}</th>${s.arms.map(k=>html`<th scope="col">${cfg.arms[k]}</th>`)}</tr></thead>
      <tbody>${[...s.models,""].map(m=>html`<tr><th scope="row">${m?dModel(m):"All models"}</th>${s.arms.map(a=>cell(m,a))}</tr>`)}</tbody></table>`);
    $("#d-matrix").querySelectorAll("button").forEach(b=>on(b,()=>{
      const reset=b.getAttribute("aria-pressed")==="true";
      focusModel=reset?"":b.dataset.m;focusArm=reset?"":b.dataset.a;
      offset=0;chosen=outcome="";$("#d-outcome").value="";
      matrix();trials();
      $("#d-explore").scrollIntoView({block:"start"});$("#d-outcome").focus({preventScroll:true});
    }));
    if(previous){
      const shared=rows.filter(x=>past.has(dKey(x)));
      const gain=shared.filter(x=>x.passed&&!past.get(dKey(x)).passed).length;
      const loss=shared.filter(x=>!x.passed&&past.get(dKey(x)).passed).length;
      put($("#d-delta"),shared.length?html`<b>${shared.length} matched trials · unadjusted</b>${linked?" · Next link vs guided":""} · ${gain} gained passes · ${loss} lost passes ·
        ${rows.length-shared.length} unmatched in this view. Baseline · ${dLimits(previous.settings)}.`:
        html`<p>No shared trials for these filters. Matches require the same model, portal, scenario and access method.</p>`);
    }
  }
  function trials(){
    const all=filtered().filter(x=>(!focusModel||x.model===focusModel)&&(!focusArm||x.arm===focusArm));
    $("#d-focus").textContent=focusArm?(focusModel?dModel(focusModel):"All models")+" · "+cfg.arms[focusArm]:"All trials";
    $("#d-clear").hidden=!focusArm&&!outcome;
    const items=all.filter(x=>!outcome||dOutcome(x)===outcome);
    put($("#d-stage"),html`<div class="panel status sub">${[["Trials",items.length],["Table found",dSum(items,"found")],
      ["Full evidence",dSum(items,"evidence")],["Verified",dSum(items,"passed")],["Timed out",items.filter(x=>dOutcome(x)==="Timed out").length],
      ["Model calls",dNum(dSum(items,"requests"))]].map(([k,v])=>html`<div><span class="cap">${k}</span><strong>${v}</strong></div>`)}</div>`);
    const slice=items.slice(offset,offset+perPage);
    const current=slice.find(x=>dKey(x)===chosen)||slice[0];
    chosen=current?dKey(current):"";
    put($("#d-trials"),slice.length?html`<table><thead><tr><th>Model / portal</th><th>Scenario</th><th>Result</th><th>Time</th></tr></thead><tbody>
      ${slice.map((x,i)=>html`<tr class="${x===current?"active":""}"><td><button class="link" data-trial="${i}" aria-pressed="${x===current}">
        ${dModel(x.model)}</button><p class="note">${x.site.toUpperCase()} · ${cfg.arms[x.arm]}</p></td>
        <td>${cfg.cases[x.case]}</td><td class="${x.passed?"good":"warn"}">${dOutcome(x)}</td><td>${dTime(x.seconds)}</td></tr>`)}</tbody></table>`:
      html`<div class="empty">${active(r)?"Waiting for matching trials to finish…":"No trials match these filters."}</div>`);
    $("#d-trials").querySelectorAll("button").forEach(b=>{
      b.closest("tr").onclick=()=>{
        chosen=dKey(slice[+b.dataset.trial]);trials();
        if(matchMedia("(max-width:780px)").matches)$("#d-inspect").focus();
        else $("#d-trials [aria-pressed=true]")?.focus({preventScroll:true});
      };
    });
    put($("#d-pager"),items.length>perPage?html`<span>${offset+1}–${offset+slice.length} of ${items.length}</span>
      <button class="right" id="d-prev" ${!offset?"disabled":""}>Previous</button>
      <button id="d-next" ${offset+perPage>=items.length?"disabled":""}>Next</button>`:"");
    if($("#d-prev")){
      on($("#d-prev"),()=>{offset-=perPage;trials()});
      on($("#d-next"),()=>{offset+=perPage;trials()});
    }
    const position=(r.view?.rows||[]).findIndex(row=>current&&dKey(row)===dKey(current));
    put($("#d-inspect"),dInspect(current,s,past.get(chosen),r.searchReview?.trials?.[position],r.evidenceReview?.trials?.[position]));
  }
  function render(){
    const focused=document.activeElement;
    progress();matrix();trials();
    if(focused?.dataset?.trial)$("#d-trials [aria-pressed=true]")?.focus({preventScroll:true});
    if(focused?.dataset?.a)Array.from($("#d-matrix").querySelectorAll("button"))
      .find(b=>b.dataset.a===focused.dataset.a&&b.dataset.m===focused.dataset.m)?.focus({preventScroll:true});
    if(!active(r)&&index.active===id)put($("#host"),"●  Local workspace");
  }
  render();
  async function poll(){
    try{
      const data=await api("read",{id,baseline,cursor:r.seq});
      if(my!==epoch)return;
      if(data.run){
        const changed=active(r)!==active(data.run)||(r.view?.rows?.length||0)!==(data.run.view?.rows?.length||0);
        r=data.run;firstCheck=data.evidenceDecision;
        if(changed)render();else progress();
      }
      if(active(r)&&$("#d-elapsed"))$("#d-elapsed").textContent=dTime(Math.max(r.elapsed,(Date.now()-Date.parse(r.started))/1000))+" elapsed";
      if(active(r))timer=setTimeout(poll,1300);
    }catch(e){if(my===epoch){error(e);if(token)timer=setTimeout(poll,4200)}}
  }
  if(active(r))timer=setTimeout(poll,1300);
}

// Read-only bundled evidence. Filters and matched cohorts share the terminal's implementation.
const paymentRuns=()=>sorted().filter(r=>r.kind==="procurement");

function procurementSetup(copy,proposal=null){
  const cfg=index.procurement, saved=paymentRuns(), seed=proposal?.step||copy?.settings;
  if(!cfg?.inspectionYears||!cfg.inspectionProfiles||!cfg.placements){
    put(page,html`<h1>Update the discovery workspace</h1>
      <p>Let any active study finish. Restart PortalScope and reload this page to set up a new study.</p>
      <a class="btn" href="#discovery">Back to discovery</a>`);
    return;
  }
  const groups=[
    ["models","Local models",cfg.models],
    ["sites","Portals",Object.fromEntries(cfg.sites.map(k=>[k,k.toUpperCase()]))],
    ["ledgers","Study inventory",Object.fromEntries([...cfg.ledgers,...cfg.freshLedgers,...cfg.inspectionYears].map(k=>[k,label(k)]))],
    ["catalogues","Catalogue detail",cfg.catalogues],
    ["timings","Follow-up policy",cfg.timings]
  ];
  const hints={links:"20 dataset links",titles:"Links and titles",concise:"Titles and a short description of each event and unit",
    summaries:"Links, titles and full descriptions",
    original:"Standard question only",late:"Repeat the JSON rule with the first grouped calculation",
    combined:"Both follow-ups are available once each, in either order, within the same limits.",
    recover:"Discard the rejected reply and request a fresh call once. The same tools and limits apply.",
    continue:"Keep the late note. Allow one more chance to investigate after an early answer, with tools enabled."};
  const missing=!cfg.sites.length||!Object.keys(cfg.models).length;
  put(page,html`<div class="k">Discovery / Publisher studies</div>
    <div class="row"><h1>Test independent discovery</h1><a class="btn right" href="#discovery/payments">Saved study</a>
      <a class="btn" href="#discovery">Grant discovery →</a></div>
    <p>Compare published titles, documentation placement or agent follow-ups on local payments and facility inspections.</p>
    ${proposal?html`<div class="callout" id="publisher-repeat"><b>Matched retest · ${proposal.title}</b>
      <p>Baseline ${short(copy.id)} · Study settings must match. Publish the candidate on the disposable local sites before launching. PortalScope only reads the sites.</p>
      <a href="#run/${copy.id}">Back to the proposed changes</a></div>`:""}
    ${saved.length?html`<label class="space">Open a workspace run<select id="p-history"><option value="">Choose a run</option>${options(saved)}</select></label>`:""}
    ${missing?html`<div class="callout">Register a local portal and Gemma 4 E2B or GPT-OSS 20B. From a checkout with the synthetic study fixtures, use <code>sh tools/serve_discovery.sh</code>.</div>`:""}
    <form id="p-launch" class="split space"><div class="panel pad d-config">
      ${groups.map(([key,title,items],i)=>html`<fieldset><legend>${i+1} &nbsp; ${title}</legend>
        ${key==="ledgers"?html`<label class="space">Inventory<select id="p-inventory">
          <option value="standard">Original ledgers</option><option value="fresh">Unfamiliar ledgers</option>
          <option value="inspection">Facility inspections · title test</option>
          <option value="placement">Payments · documentation placement</option></select></label>
          <p class="note" id="p-description">Each inventory shows 20 datasets. The unfamiliar set replaces four ledgers and their payment views.</p>
          <label id="p-profile-label" class="space">Study condition<select id="p-profile">
          <option value="">Compare catalogue views</option>${dChoices(Object.keys(cfg.profiles),k=>cfg.profiles[k])}</select></label>
          <p class="note" id="p-native" hidden>The portal must already publish this profile. Verification is read-only. Each test uses full native summaries, the combined policy and the same calculations. Select a saved published baseline to compare.</p>`:""}
        ${key==="timings"?html`<label class="space">Experiment<select id="p-experiment">
          <option value="format">Test the late JSON note</option><option value="neutral">Test neutral continuation</option>
          <option value="recover">Test tool-name recovery</option>
          <option value="combined">Add recovery to neutral continuation</option></select></label>
          <p class="note" id="p-recovery-hint" hidden>Both conditions use the late JSON note. Only an isolated invalid tool name can trigger a reminder. An unknown tool or a formatting error does not qualify.</p>
          <p class="note" id="p-trigger" hidden>After the catalogue or a dataset, an answer before any accepted row or calculation request qualifies, even if correct. Refused calls do not count. The extra turn uses the existing limits.</p>`:""}
        <div class="d-picks">${Object.entries(items).map(([k,v])=>html`<label>
          <input name="${key}" type="checkbox" value="${k}" ${!seed||seed[key].includes(k)?"checked":""}>
          <span>${v}${hints[k]?html`<small>${hints[k]}</small>`:""}</span></label>`)}</div>
        ${seed?.[key].some(k=>!Object.hasOwn(items,k)&&!(key==="catalogues"&&Object.hasOwn(cfg.profiles,k)))?html`<p class="warn">Some selections are unavailable.</p>`:""}</fieldset>`)}
    </div><section class="panel pad d-review"><div class="k">Run preview</div>
      <h2 id="p-count" aria-live="polite"></h2><p id="p-plan" class="note"></p><div class="line"></div>
      <h3 id="p-subject"></h3><p class="note" id="p-question"></p>
      <div class="options agent-options"><label>Rounds<select id="p-rounds">${dChoices([1,2,3,4],n=>n)}</select></label>
        <label>Parallel trials<select id="p-workers">${dChoices([1,2,3,4],n=>n)}</select></label></div>
      <p class="note">One model at a time. Each trial allows 360 seconds, 8 tool calls, 4,096 tokens per reply and one tool-free format retry after a grouped result.</p>
      <label class="space">Compare against<select id="p-base"><option value="">No baseline</option>${options(saved.filter(r=>r.state==="finished"))}</select></label>
      <div class="line"></div><label><input id="p-consent" type="checkbox" required> Send synthetic questions and verified portal data to the selected local models.</label>
      <p class="note">PortalScope verifies the inventory and calculates results locally. Only measurements are saved.</p>
      <button class="primary space" id="p-start">Start comparison →</button><p id="p-block" class="note"></p>
    </section></form>`);
  if($("#p-history"))$("#p-history").onchange=e=>{if(e.target.value)go(runPath(byId(e.target.value)))};
  const el=$("#p-launch"), submit=$("#p-start"), consent=$("#p-consent");
  const inventory=$("#p-inventory"), experiment=$("#p-experiment");
  function family(s){
    return Object.hasOwn(cfg.inspectionProfiles,s.catalogues[0])?"inspection":
      Object.hasOwn(cfg.placements,s.catalogues[0])?"placement":
      s.ledgers.some(k=>cfg.freshLedgers.includes(k))?"fresh":"standard";
  }
  inventory.value=seed?family(seed):"standard";
  experiment.value=seed?.timings.includes("combined")?"combined":seed?.timings.includes("recover")?"recover":seed?.timings.includes("continue")?"neutral":"format";
  const profile=$("#p-profile");
  function configure(changed){
    const fresh=inventory.value==="fresh", neutral=experiment.value==="neutral";
    const visit=inventory.value==="inspection", placement=inventory.value==="placement";
    if(changed===inventory||!changed){
      const choices=visit?Object.keys(cfg.inspectionProfiles):placement?Object.keys(cfg.placements):
        Object.keys(cfg.profiles).filter(k=>!Object.hasOwn(cfg.inspectionProfiles,k)&&!Object.hasOwn(cfg.placements,k));
      put(profile,html`${visit||placement?"":html`<option value="">Compare catalogue views</option>`}${dChoices(choices,k=>cfg.profiles[k])}`);
      if(!changed&&seed&&choices.includes(seed.catalogues[0]))profile.value=seed.catalogues[0];
      const valid=saved.filter(r=>r.state==="finished"&&family(r.settings)===inventory.value);
      put($("#p-base"),html`<option value="">No baseline</option>${options(valid)}`);
    }
    $("#p-profile-label").hidden=!(fresh||visit||placement);
    $("#p-subject").textContent=visit?"Facility inspections · failed visits":"2025 · USD payments";
    $("#p-question").textContent=visit?cfg.inspectionQuestion:cfg.question;
    $("#p-description").textContent=visit?"Choose file years. The same 19 public sample entries appear in both title conditions.":
      placement?"Choose payment ledgers. The reader moves one fixed note while keeping all links and operations available.":
      "Each inventory shows 20 datasets. The unfamiliar set replaces four ledgers and their payment views.";
    $("#p-native").textContent=visit?"Requires the selected titles on the local inspection files. Compare against Original inspection titles.":
      placement?"Requires the native reference description on both selected sites. Compare against Note hidden. The length control adds neutral text of the same character count.":
      "The portal must already publish this profile. Each test uses full native summaries, the combined policy and the same calculations.";
    const native=!!profile.value;
    $("#p-native").hidden=!native;
    for(const name of ["timings","catalogues"]){
      const field=el.querySelector("input[name="+name+"]").closest("fieldset");
      field.hidden=field.disabled=native;
    }
    if((changed===profile||changed===inventory)&&!native&&seed&&Object.hasOwn(cfg.profiles,seed.catalogues[0]))
      for(const box of el.querySelectorAll("input[name=catalogues]"))box.checked=true;
    const combined=experiment.value==="combined";
    const policies=combined?["continue","combined"]:["late",neutral?"continue":experiment.value==="recover"?"recover":"original"];
    for(const box of el.querySelectorAll("input[name=ledgers],input[name=timings]")){
      const ledger=box.name==="ledgers";
      const allowed=visit?cfg.inspectionYears:fresh||placement?cfg.freshLedgers:cfg.ledgers;
      const hide=ledger?!allowed.includes(box.value):!policies.includes(box.value);
      box.disabled=hide;
      box.closest("label").hidden=hide;
      if(changed===(ledger?inventory:experiment))box.checked=!hide;
    }
    $("#p-trigger").hidden=!neutral&&!combined;
    $("#p-recovery-hint").hidden=!combined&&experiment.value!=="recover";
  }
  configure(null);
  $("#p-rounds").value=seed?.rounds||1;
  $("#p-workers").value=seed?.workers||1;
  if(copy?.state==="finished")$("#p-base").value=copy.id;
  let launch=nonce(),busy=false;
  function values(){
    const data=new FormData(el);
    const selected=k=>{
      const v=data.getAll(k);
      return seed&&v.length===seed[k].length&&seed[k].every(x=>v.includes(x))?seed[k]:v;
    };
    return {...Object.fromEntries(groups.map(([k])=>[k,selected(k)])),
      ...(profile.value?{catalogues:[profile.value],timings:["combined"]}:{}),workers:+$("#p-workers").value,
      rounds:+$("#p-rounds").value,baseline:$("#p-base").value};
  }
  const differs=s=>proposal&&Object.entries(s).some(([k,v])=>JSON.stringify(v)!==JSON.stringify(seed[k]));
  const exportPlan=planButton(submit,()=>{
    const s=values();
    return differs(s)?null:{step:{op:"procurement",...s}};
  });
  function update(){
    const s=values(), cases=s.models.length*s.sites.length*s.ledgers.length*s.rounds, arms=s.catalogues.length*s.timings.length;
    $("#p-count").textContent=cases*arms+" planned trials";
    $("#p-plan").textContent=cases+" cases × "+arms+(arms===1?" condition":" conditions")+
      (profile.value?" · "+cfg.profiles[profile.value]+" · Combined policy":"");
    exportPlan.disabled=!!differs(s);
    const issue=index.active||index.building?"Another job is running.":differs(s)?"Restore the proposed settings or open a new discovery test.":cases*arms?"":"Choose at least one option in each group.";
    $("#p-block").textContent=issue;
    submit.disabled=busy||!!issue||!consent.checked;
  }
  el.onchange=e=>{configure(e.target);if(e.target!==consent)consent.checked=false;update()};
  update();
  if(index.active||index.building){
    async function monitor(){
      try{
        const next=await api("index");
        if(!el.isConnected)return;
        index=next;update();
        if(index.active||index.building)timer=setTimeout(monitor,2200);
        else put($("#host"),"●  Local workspace");
      }catch(e){if(el.isConnected)error(e)}
    }
    timer=setTimeout(monitor,2200);
  }
  form(el,async()=>{
    if(submit.disabled||differs(values()))return;
    const s=values();
    busy=true;update();
    try{
      const result=await api("procurement",{...s,nonce:launch,consent:consent.checked});
      if(el.isConnected)go("run/"+result.id+"/"+s.baseline);
    }catch(e){if(!(e instanceof TypeError))launch=nonce();busy=false;if(el.isConnected)update();throw e}
  });
}

function paymentHeadline(data){
  const v=data.readiness;
  if(!v)return "";
  const r=v.routes,n=v.starts;
  const metric=(title,value,note)=>html`<div><span>${title}</span>
    <b>${n?(100*value/n).toFixed(1)+"%":"—"}</b>
    <progress value="${value}" max="${n||1}" aria-label="${title}"></progress>
    <small>${value} of ${n} · ${note}</small></div>`;
  return html`<section id="p-readiness" class="panel pad" aria-label="Independent discovery and assisted completion">
    <div class="row"><h2>First pass</h2><span class="note right">${data.matched?"Matched only":"All starts"} · ${n} trials${v.pending?" · "+v.pending+" outstanding":""}</span></div>
    <p class="note">Before continuation, tool-name reminders or format retries. Outstanding assignments count as unknown. The configured calculation tools and any late JSON note remain available.</p>
    <div class="p-metrics">
      ${metric("Independent discovery",v.evidence,"target evidence received")}
      ${metric("Correct counts",v.facts,v.wrong+" wrong · "+v.unknown+" unknown")}
      ${metric("Valid JSON",v.compliant,"meet the JSON contract")}
      ${metric("Supported answer",v.supported,"correct JSON with evidence")}
    </div>
    <div class="p-completion"><div><span class="k">Final answer with evidence</span>
      <h2>${v.final} of ${n} correct · ${v.assisted} with help</h2></div>
      <div><svg class="p-stack" aria-hidden="true" viewBox="0 0 ${n||1} 1" preserveAspectRatio="none"><rect width="${r.direct}" height="1"/><rect x="${r.direct}" width="${v.assisted}" height="1"/></svg>
      <p class="note">${r.direct} direct · ${r.format} format only · ${r.continuation} continuation · ${r.reminder} reminder · ${r.both} both messages</p></div>
    </div>
    <details><summary>See first-pass results by condition</summary>
      <p class="note">Each row uses recorded trials only. Correct counts can be in the wrong format. A supported answer requires correct counts, valid JSON and evidence from the target rows or calculation. Assistance paths can also include a format retry.</p>
      <div class="scroll"><table class="p-grid"><thead><tr><th>Condition</th><th>Starts</th><th>Evidence</th><th>Correct counts</th><th>Valid JSON</th><th>Supported</th><th>With help</th><th>Final supported</th></tr></thead>
      <tbody>${Object.entries(data.conditions).map(([key,{readiness:x}])=>html`<tr><th scope="row">${data.labels[key]}</th>
        <td>${x.starts}</td><td>${x.evidence}</td><td>${x.facts}</td><td>${x.compliant}</td><td>${x.supported}</td><td>${x.assisted}</td><td>${x.final}</td></tr>`)}</tbody></table></div>
    </details></section>`;
}

function paymentSequence(sequence){
  const row=(title,v)=>html`<tr><th scope="row">${title}</th><td>${v.early}</td><td>${v.continued}</td>
    <td>${v.reached}</td><td>${v.gained}</td><td>${v.lost}</td><td>${v.total.requests}</td>
    <td>${dNum(v.total.measured)}</td><td>${dNum(v.total.estimated)}</td></tr>`;
  const order=sequence.treatment.order;
  return html`<section id="p-sequence" class="panel d-results" aria-label="Follow-up order and cost">
    <div class="d-head"><h2>After an early answer</h2>
      <p class="note">Gains and losses compare the early answer with the final grade in trials sent a continuation.</p></div>
    <div class="scroll"><table class="p-grid"><thead><tr><th>Policy</th><th>Early answers</th><th>Continued</th>
      <th>Reached evidence</th><th>Became correct</th><th>Lost correct</th><th>Extra requests</th>
      <th>Measured tokens</th><th>Estimated</th></tr></thead><tbody>
      ${row("Continuation only",sequence.control)}${row("Combined",sequence.treatment)}</tbody></table></div>
    <div class="d-foot"><b>Combined policy · order of messages sent</b>
      <p>${order["stop-recovery"]||0} continuation → reminder · ${order["recovery-stop"]||0} reminder → continuation · ${order.stop||0} continuation only · ${order.recovery||0} reminder only · ${order.none||0} neither</p>
      <p>Cost starts at the first continuation or reminder. Each later request counts once, including format retries.</p>
      <details><summary>Cost by message and blocked continuations</summary>
        ${[["Continuation only",sequence.control],["Combined",sequence.treatment]].map(([title,v])=>html`<p><b>${title}</b> · ${v.blocked} blocked (${v.blockedCorrect} initially correct)</p>
          ${[["Continuation",v.costs.stop],["Reminder",v.costs.recovery],["Format retry",v.costs.format]].map(([label,c])=>html`<p>${label} · ${c.requests} requests · ${dNum(c.measured)} measured tokens · ${dNum(c.estimated)} estimated</p>`)}`)}
      </details></div></section>`;
}

function paymentRecovery(c,matched){
  const card=(title,v)=>html`<div class="panel pad"><div class="row"><b>${title}</b><span class="right note">${v.starts} starts</span></div>
    <div class="p-stat">${v.starts?(100*v.supported/v.starts).toFixed(1)+"%":"—"} <small>correct with evidence · ${v.supported} of ${v.starts}</small></div>
    <p class="note">${v.invalid} initial name failures · ${v.terminalNames} terminal name failures</p>
    <p class="note">${v.selected} of ${v.offered} offers selected · ${v.evidence} with evidence · ${v.correct} correct JSON · ${v.incomplete} incomplete</p></div>`;
  return html`<section id="p-recovery" aria-label="Tool-name recovery">
    <div class="k">Tool-name recovery · ${matched?"Matched only · incomplete trials excluded":"All recorded starts including errors"}</div>
    <div class="p-catalogues">
      ${card(c.sequence?"Continuation only":"Stop on rejection",c.control)}${card(c.sequence?"Continuation + recovery":"Allow one reminder",c.treatment)}
      <div class="panel pad"><b>After a reminder</b>
        <div class="p-stat">${c.after.supported} / ${c.sent} <small>correct with evidence</small></div>
        <p class="note">${c.attempted} attempted · ${c.sent} sent · ${c.newSelection} newly selected · ${c.newEvidence} newly reached evidence</p>
        <p class="note">${c.after.correct} correct JSON including ${c.viaFormat} via format retry · ${c.after.incomplete} incomplete</p></div>
    </div>
    <div class="panel pad p-pairs"><b>${c.pairs} paired starts</b>
      ${c.pairs?html`<span> · Correct with evidence gained in ${c.supported.gained}, lost in ${c.supported.lost} · Correct JSON gained in ${c.correct.gained}, lost in ${c.correct.lost}</span>
        <p class="note">Each pair uses separate conversations with the same model, portal, ledger, round and catalogue.</p>`:
        html`<p class="note">Pairs require both comparison conditions for the same case and catalogue.</p>`}
      <p class="note">Recovery condition · ${c.beforeCorrect} correct JSON without a reminder → ${c.treatment.correct} at the end. After rejection · ${c.extraRequests} further requests · ${dNum(c.extraTokens)} measured tokens · ${dNum(c.extraEstimated)} estimated.</p>
    </div>${c.sequence?paymentSequence(c.sequence):""}</section>`;
}

function paymentContinuation(c){
  const n=c.neutral, a=c.control;
  const rate=(v,d)=>d?(100*v/d).toFixed(1)+"%":"—";
  const card=(title,v)=>html`<div class="panel pad"><div class="row"><b>${title}</b><span class="right note">${v.starts} starts</span></div>
    <div class="p-stat">${rate(v.evidence,v.starts)} <small>with evidence · ${v.evidence} of ${v.starts}</small></div>
    <p class="note">${v.selected} of ${v.offered} offers selected · ${rate(v.selected,v.offered)}</p>
    <p class="note">${v.correct} correct JSON · ${v.stops} early answers · ${v.incomplete} incomplete · ${dNum(v.tokens)} tokens</p></div>`;
  return html`<section id="p-continuation" aria-label="Neutral continuation">
    <div class="k">Neutral continuation · same late JSON note</div>
    <div class="p-catalogues">
      ${card("Without continuation",a)}${card("With continuation",n)}
      <div class="panel pad"><b>After an early answer</b>
        <div class="p-stat">${n.after.evidence} / ${n.sent} <small>reached evidence after a follow-up</small></div>
        <p class="note">${n.stops} early answers · ${n.attempted} follow-ups attempted · ${n.sent} sent</p>
        <p class="note">After delivery · ${n.newlyCorrect} became correct (${n.viaFormatRetry} via format retry) · ${n.lostCorrect} lost a correct answer</p></div>
    </div>
    <div class="panel pad p-pairs"><b>${c.pairs} paired starts</b>
      ${c.pairs?html`<span> · Evidence gained in ${c.evidence.gained}, lost in ${c.evidence.lost} · Correct JSON gained in ${c.correct.gained}, lost in ${c.correct.lost} · ${c.tokenDelta>0?"+":""}${dNum(c.tokenDelta)} measured tokens</span>
        <p class="note">Both trials offered the target link in ${c.bothOffered} pairs. Selection improved in ${c.selection.gained} and declined in ${c.selection.lost}. Each pair uses separate conversations with the same model, site, ledger, round and catalogue.</p>`:
        html`<p class="note">Pairs require both the late note alone and the continuation condition.</p>`}
      <p class="note">Evidence by furthest page before follow-up · Catalogue ${n.stages.catalogue.evidence} of ${n.stages.catalogue.sent} · Dataset ${n.stages.dataset.evidence} of ${n.stages.dataset.sent} · ${dNum(n.additionalTokens)} measured tokens after follow-ups${n.blockedCorrect?" · "+n.blockedCorrect+" initially correct before a blocked follow-up":""}</p>
    </div></section>`;
}

function paymentCatalogues(data){
  const percent=(n,d)=>d?(100*n/d).toFixed(1)+"%":"—";
  return html`<section class="p-catalogues" aria-label="Comparison across selected timings">
    ${Object.entries(data.catalogues).map(([name,v])=>{
      const op=v.operations;
      return html`<div class="panel pad"><div class="row"><b>${data.catalogueLabels[name]}</b>
        <span class="right note">${v.starts} starts</span></div>
        <div class="p-stat">${percent(op.evidence,v.starts)} <small>with evidence</small></div>
        <p class="note">${op.selected} of ${op.offered} offers selected · ${percent(op.selected,op.offered)}</p>
        <p class="note">${v.starts?dNum(Math.round(v.tokens/v.starts)):"—"} measured tokens per start</p></div>`;
    })}
    </section>`;
}

function paymentPath(rows,data){
  return html`<div class="scroll"><table class="p-grid" id="p-path"><thead><tr>
    <th>Condition</th><th>Starts</th><th>Dataset found</th><th>Link offered</th><th>Selected</th>
    <th>Dispatched</th><th>Result sent</th><th>Evidence sent</th><th>Correct JSON</th></tr></thead>
    <tbody>${rows.map(([key,v])=>{
      const ops=v.operations;
      return html`<tr><th scope="row"><button class="link" data-condition="${key}">${data.labels[key]}</button></th>
        <td>${v.starts}</td><td>${v.found}</td><td>${ops.offered}</td>
        <td><div class="gv-bar"><b>${ops.selected}</b>
          <progress value="${ops.selected}" max="${ops.offered||1}" aria-label="${data.labels[key]} · selections out of links offered"></progress></div></td>
        <td>${ops.dispatched}</td><td>${v.delivered}</td><td>${ops.evidence}</td><td class="good"><b>${v.final.both}</b></td></tr>`;
    })}</tbody></table></div>
    <p class="d-foot">Each trial counts once per column. Offered means the model was sent the half-year link for the requested file.
    Selected means it asked for that exact link. Bars show the share of offers selected. Dispatched means the reader started the calculation.
    Evidence can also come from source rows. Correct JSON uses the final reply.</p>`;
}

function paymentDiagnostics(data){
  const d=data.diagnostics;
  if(!d)return "";
  const list=counts=>Object.entries(counts).map(([k,n])=>n+" "+data.diagnosticLabels[k]).join(" · ");
  return html`<section id="p-diagnostics" class="panel pad p-pairs" aria-label="Reply diagnostics">
    <div class="row"><b>Reply diagnostics</b><span class="note">${data.protocol}</span><span class="right note">${data.trials.length} starts shown</span></div>
    ${data.protocol==="payment-discovery/4"?html`<p class="note">This run grouped all provider validation failures into a single category.</p>`:""}
    ${data.matched?html`<p class="note">Matched cases exclude incomplete trials. Select All starts to inspect malformed replies.</p>`:
      html`<p class="space"><b>${d.malformed} ${data.recovery?"terminal malformed replies":"malformed replies"}</b>${d.malformed?" · "+list(d.failures):""}</p>
      ${d.malformed?html`<p class="note">${list(d.phases)}. Only malformed replies that ended a trial are counted here.</p>`:""}`}
    <p class="space"><b>${d.refusedCalls} refused calls</b> in ${d.refusedTrials} trials · ${d.correctAfterRefusal} finished with correct JSON</p>
    ${d.refusedCalls?html`<p class="note">${list(d.refusals)}</p>`:""}
    <p class="note">Use Show below to inspect all conditions. These labels describe what PortalScope received. They cannot identify whether the model or server caused a failure.</p>
  </section>`;
}

function paymentSteps(t,labels,diagnosticLabels){
  let i=0;
  const steps=t.steps.map(s=>(s.action==="refused"&&diagnosticLabels?diagnosticLabels[t.refusals[i++]]:labels[s.action])+(s.sent||s.action==="refused"?"":" (unsent)")+
    (s.placement&&s.placement!=="none"?" ("+s.placement+" note)":""));
  for(const event of [t.stop,t.recovery].filter(Boolean).sort((a,b)=>b.turn-a.turn)){
    const pos=t.steps.filter(s=>s.turn<event.turn).length;
    if(event===t.stop)steps.splice(pos,0,event.sent?"Follow-up sent":event.attempted?"Follow-up blocked":"Early answer");
    else steps.splice(pos,0,"Invalid tool name on request "+event.turn,event.sent?"Reminder sent":"Reminder blocked");
  }
  if(t.fault)steps.push(diagnosticLabels[t.fault]);
  if(t.selected&&!t.steps.some(s=>s.action==="halves"))steps.push("Selected but never dispatched");
  return html`<td class="p-steps">${steps.join(" → ")||"No tool calls"}</td>`;
}

function paymentGaps(ops,labels){
  const g=ops.gaps;
  return html`<div class="d-foot"><b>Where trials stopped before the result</b>
    <p>${g.noDataset||0} missed the dataset · ${g.unavailable||0} found it without the link ·
      ${g.unselected||0} did not select an offered link · ${g.notDispatched||0} selected without dispatch · ${g.unsent||0} dispatched without delivery</p>
    <p>First calculation dispatched · ${Object.entries(ops.firstChoice).map(([k,n])=>(labels[k]||"None")+" "+n).join(" · ")||"No trials"}</p></div>`;
}

function publisherPanel(r,delta){
  const p=r.publisher, impact=delta?.publisher;
  if(!p)return "";
  const metrics=[["evidence","Independent evidence"],["supported","Supported first answer"],["final","Final with evidence"]];
  const pair=x=>x.before+" → "+x.after;
  const editList=x=>html`<div class="pub-edits">${x.edits.map(e=>html`<div><span class="k">${e.dataset} · ${e.field}</span>
      <p>${e.before}</p><p class="good">→ ${e.after}</p></div>`)}</div>`;
  const preview=x=>html`<details class="pub-option"><summary>${x.title} · ${x.edits.length} field edits</summary>
    <p>All affected records on each portal, including files outside this question selection. CKAN stores descriptions in notes.</p>
    ${editList(x)}
    <p>Have the local fixture operator publish <code>${x.profile}</code> for this test, then restore the originals. The workspace cannot write to the portal.</p>
    <a class="btn primary" href="#new/${r.id}/optimize/${x.profile}">Set up matched retest →</a></details>`;
  return html`<section class="panel pad space publisher" id="publisher">
    <div class="row"><h2>Publisher optimization</h2><span class="tag right">${impact?.matched?impact.pairs+(impact.pairs===1?" pair · ":" pairs · ")+impact.direction:"Review"} · All starts</span></div>
    ${impact?.matched?html`<p>${index.procurement.profiles[impact.before]} → ${index.procurement.profiles[impact.after]}</p>
      <div class="pub-metrics">${metrics.map(([k,title])=>html`<div><span>${title}</span><b>${pair(impact[k])}</b>
        <span>${impact[k].gained} gained · ${impact[k].lost} lost</span></div>`)}</div>
      <p>${impact.message}</p><details><summary>Check for regressions by model and portal</summary>
        <div class="scroll"><table><thead><tr><th>Model / site</th>${metrics.map(([,title])=>html`<th>${title}</th>`)}<th>Change</th></tr></thead>
        <tbody>${impact.cohorts.map(g=>html`<tr><th>${index.procurement.models[g.model]||label(g.model)} · ${g.site.toUpperCase()}</th>
          ${metrics.map(([k])=>html`<td>${pair(g[k])}</td>`)}<td>${g.direction}</td></tr>`)}</tbody></table></div></details>
      <details id="p-measured"><summary>Measured metadata changes · ${impact.edits.length} field edits</summary>
        <p>Verified native fields per portal. Description maps to CKAN notes.</p>${editList(impact)}</details>`:""}
    ${!impact?.matched||p.proposals.length?html`<p>${p.message}</p>`:""}
    <details><summary>Where to investigate · ${p.files[0].file} first</summary>
      <p>Before follow-ups, across all models and portals. Check diagnostics for incomplete starts.</p>
      <div class="scroll"><table><thead><tr><th>File</th><th>Starts</th><th>No target link</th><th>Missing evidence</th><th>Evidence without a supported answer</th><th>Incomplete</th></tr></thead>
      <tbody>${p.files.map(f=>html`<tr><th>${f.file}</th><td>${f.starts}</td><td>${f.noOffer}</td><td>${f.missed}</td><td>${f.unsupported}</td><td>${f.incomplete}</td></tr>`)}</tbody></table></div>
    </details>${p.proposals.map(preview)}
  </section>`;
}

async function paymentStudy(my,run=null,baseline=""){
  const id=run?.id;
  const initial=await api("paymentStudy",{id});
  const mode=run?.settings.catalogues[0], visit=!!run&&Object.hasOwn(index.procurement?.inspectionProfiles||{},mode);
  if(my!==epoch)return;
  put(page,html`<div class="k">Discovery / ${run?"Workspace run · "+short(id):"Saved research · 19 December 2026"}</div>
    <div class="row"><h1>${visit?"Finding failed inspections":"Finding payment data"}</h1>
      <a class="btn right" href="#discovery/procurement">New discovery test</a>
      ${run?html`<a class="btn" href="#new/${id}">Repeat</a><button id="p-report" disabled>Report</button>`:""}
      <a class="btn" href="#discovery">Grant discovery →</a></div>
    ${run&&index.procurement.profiles?.[run.settings.catalogues[0]]?html`<p class="k">${initial.placement?"Documentation placement":"Native metadata"} · ${index.procurement.profiles[mode]} · Combined policy</p>`:""}
    <p class="p-intro">${visit?"Can the agent find the correct year and count failed visits by calendar half, excluding conditional passes?":"Can an agent find the right ledger and return both half-year payment counts as JSON?"}</p>
    ${run?html`<div id="d-progress" class="panel pad space">
      <div class="row"><b id="p-state"></b><button class="right" id="p-stop" hidden>Stop run</button></div>
      <progress id="p-bar" aria-label="Trials recorded"></progress>
      <p class="note" id="p-running"></p><p id="p-delta"></p><div id="p-by-site"></div></div>`:""}
    <div id="p-publisher"></div>
    <div class="d-controls">
      <label>Model<select id="p-model"><option value="">All models</option>${dChoices(Object.keys(initial.models),m=>initial.models[m])}</select></label>
      <label>Portal<select id="p-site"><option value="">All portals</option>${dChoices(initial.sites,s=>s.toUpperCase())}</select></label>
      <label>${visit?"File year":"Ledger"}<select id="p-ledger"><option value="">${visit?"All years":"All ledgers"}</option>${dChoices(initial.ledgers,label)}</select></label>
      <label>Cases<select id="p-cohort"><option value="">All starts</option><option value="matched">Matched only</option></select></label>
    </div>
    ${run&&!initial.diagnostics?html`<p class="note">This earlier run did not record reply diagnostics.</p>`:""}
    ${initial.pathLabels?html`<div class="row space"><label>Results view
      <select id="p-view"><option value="path">Operation selection</option><option value="answers">Answer quality</option></select></label>
      <p class="note">Choose a condition in the table to inspect its trials.</p></div>`:run?html`<p class="note">This earlier run did not track operation selection.</p>`:""}
    <div id="p-results" class="space"></div>
    <details class="panel pad space"><summary>Study design and limitations</summary>
      ${visit?html`<p class="space">Each trial starts from the same 19 public sample datasets. Only the inspection files offer rows and calculations. PortalScope verifies all pages and counts Fail visits by inspection date within the selected file. Descriptive titles add date and result categories. The original title already includes the subject and year.</p>`:html`<p class="space">Each trial starts with a URL and a question about USD payments in 2025. Summaries add verified titles and descriptions to the same 20 links.
      ${run?"Titles omit descriptions. Concise adds short descriptions written for this experiment. The late note repeats the JSON rule with the first grouped calculation, even on the wrong ledger. Sent means a request carried it, including requests that later timed out.":"The reminder repeats the system’s plain JSON rule beside the question."}
      PortalScope supplies the reader and calculations on local synthetic data.</p>`}
      ${initial.placement?html`<p>All conditions read the same verified native calculation note. The reader can hide it, show it in the catalogue, include it in the dataset description or place it beside the calculation. The dataset and menu arrive together. The neutral control matches the note’s character count.</p>`:run&&!visit&&index.procurement.profiles[mode]?html`<p>Only the titles and descriptions of eight synthetic datasets may vary. The catalogue uses a verified snapshot from admission. Dataset reads verify those fields again. The portal publishes the metadata and PortalScope provides the calculations.</p>`:""}
      ${initial.recovery?html`<p class="space">Only one rejected nonempty tool name in an otherwise valid call can trigger a reminder. The rejected reply never enters history. Initial name failures count trials before the first reminder or format retry, including ineligible name errors. Terminal failures count only trials that ended on that error. The recovery policy keeps the same late JSON note and limits.</p>`:""}
      ${initial.continuation||initial.recovery?.sequence?html`<p class="space">One neutral message may follow an answer after the catalogue or dataset, before any accepted row or calculation request. Refused calls do not count. The model keeps its tools. First means before any tool-free format retry. Recorded pairs include errors in the all-starts view.</p>`:""}
      <p class="space">Matched cases have first and final grades in every selected condition for the same model, portal, file and round.
      Provider errors and limits are incomplete. Repeated observations are correlated. Both means correct counts in valid JSON.</p>
      <p class="space">Inspect these results with <code>portalscope workspace payments${run?" --id "+id:""}</code>.</p>
    </details>`);
  let revision=0, selected=Object.keys(initial.labels)[0], outcome="all", currentData=initial;
  const fraction=(n,total)=>total?n+" / "+total:"—";
  function render(data){
    currentData=data;
    const path=$("#p-view")?.value==="path";
    const rows=Object.entries(data.conditions);
    const pairs=data.deliveryPairs;
    const pairBlock=pairs?.count?html`<div class="d-foot"><b>When PortalScope sent the right calculation in both trials</b>
      <p>${pairs.count} graded pairs matched on model, portal, ledger, round and catalogue. Original → late note</p>
      <p>Correct JSON on first reply <b>${pairs.original.first} → ${pairs.late.first}</b> · Retries <b>${pairs.original.retries} → ${pairs.late.retries}</b> ·
      Correct JSON at the end <b>${pairs.original.final} → ${pairs.late.final}</b></p></div>`:"";
    const change=(v,k)=>v.first[k]+" → "+v.final[k];
    const readings=new Map(data.trials.map((r,i)=>[r,data.observations?.[i]]));
    const native=run&&index.procurement.profiles[run.settings.catalogues[0]];
    put($("#p-results"),html`${paymentHeadline(data)}${data.placement?html`<section class="panel pad p-pairs" id="p-placement">
        <h2>Where the note reached the model</h2>
        <p>Catalogue ${data.placement.catalogue} · Dataset description ${data.placement.dataset} · Operation menu ${data.placement.operation} · Neutral control ${data.placement.neutral}</p>
        <p class="note">Trials with a delivery before follow-ups, including other ledgers. A trial can receive the same note in two places. The JSON reminder is separate.</p>
      </section>`:""}${data.recovery&&!native?paymentRecovery(data.recovery,data.matched):""}${data.continuation?paymentContinuation(data.continuation):""}${path&&!native?html`<div class="k">Catalogue comparison · selected timings combined</div>
      ${paymentCatalogues(data)}`:""}${paymentDiagnostics(data)}<section class="panel d-results">
      <div class="d-head"><h2>${path?"From dataset to calculation":"Discovery and answer quality"}</h2>
        <p class="note" role="status">${data.trials.length} starts shown · ${data.comparable} of ${data.planned} cases matched across all selected conditions. ${path?"":"Arrows start after any continuation or reminder and show before format retry → final."}</p></div>
      ${path?paymentPath(rows,data):html`
      <div class="scroll"><table class="p-grid"><thead><tr><th>Condition</th><th>Starts</th><th>Dataset found</th><th>Result sent</th>${run?html`<th>Late JSON note</th>`:""}
        <th>Correct counts</th><th>Valid JSON</th><th>Both</th><th>Recovered</th><th>Incomplete</th></tr></thead><tbody>
        ${rows.map(([key,v])=>html`<tr><th scope="row"><button class="link" data-condition="${key}">${data.labels[key]}</button></th>
        <td>${v.starts}</td><td>${v.found}</td><td>${v.delivered}</td>${run?html`<td>${v.exposed}</td>`:""}<td>${change(v,"facts")}</td><td>${change(v,"compliant")}</td>
        <td class="good"><b>${change(v,"both")}</b></td><td>${fraction(v.recovered,v.retries)}</td><td>${v.final.incomplete}</td></tr>`)}
      </tbody></table></div>
      ${pairBlock}
      <p class="d-foot">Select a condition to inspect its trials. Recovered shows successful replies out of tool-free retries sent. A dash means no retries.</p>`} </section>
      <section class="panel space"><div class="d-head row"><h2 id="p-title"></h2>
        <label class="right">Show <select id="p-outcome"><option value="all">All attempts</option><option value="miss">Unsuccessful</option>
        ${data.readiness?html`<option value="independent">First-pass success</option><option value="help">Success with help</option><option value="gap">No first-pass evidence</option>`:""}
        <option value="retry">Retried</option><option value="early">No dataset found</option>
        ${data.recovery?html`<option value="recovery">Reminder attempted · all conditions</option><option value="recovered">Correct with evidence after reminder · all conditions</option>`:""}
        ${data.diagnostics?html`<option value="malformed">${data.recovery?"Terminal malformed replies":"Malformed replies"} · all conditions</option><option value="refusal">Refused calls · all conditions</option>`:""}
        ${data.recovery?.sequence?html`<option value="both">Both messages sent · all conditions</option><option value="lost">Lost a correct early answer · all conditions</option>`:""}
        ${data.continuation||data.recovery?.sequence?html`<option value="stopped">Early answer</option><option value="continued">Follow-up sent</option><option value="rescued">Evidence after follow-up</option>`:""}
        ${data.pathLabels?html`<option value="missing">Dataset without link</option><option value="skip">Offered but not selected</option>
          <option value="unsent">Selected without result</option><option value="delivered">Target result sent</option>`:""}</select></label></div>
        <div id="p-detail"></div></section>`);
    $("#p-outcome").value=outcome;
    const allConditions=["malformed","refusal","recovery","recovered","both","lost"];
    function inspect(){
      const v=data.conditions[selected], mode=$("#p-outcome").value;
      outcome=mode;
      const across=allConditions.includes(mode);
      const trials=across?data.trials.filter(r=>mode==="malformed"?r.fault:mode==="refusal"?r.refusals.length:
        mode==="both"?r.recovery?.sent&&r.stop?.sent:mode==="lost"?r.stop?.sent&&r.stop.grade.correct&&!r.final.correct:
        mode==="recovery"?r.recovery:r.recovery?.sent&&r.evidence&&r.final.correct):
        data.trials.filter(r=>r.condition===selected&&(mode==="all"||mode==="miss"&&!(readings.get(r)?.final??r.final.correct)||
        mode==="independent"&&readings.get(r).supported||mode==="gap"&&!readings.get(r).evidence||
        mode==="help"&&readings.get(r).final&&readings.get(r).route!=="direct"||
        mode==="stopped"&&r.stop||mode==="continued"&&r.stop?.sent||mode==="rescued"&&r.stop?.sent&&r.evidence||
        mode==="retry"&&r.sent||mode==="early"&&!r.found||mode==="missing"&&r.found&&!r.offered||
        mode==="skip"&&r.offered&&!r.selected||mode==="unsent"&&r.selected&&!r.delivered||mode==="delivered"&&r.delivered));
      $("#p-title").textContent=(across?"All conditions":data.labels[selected])+" · "+trials.length+" shown";
      document.querySelectorAll("[data-condition]").forEach(b=>b.setAttribute("aria-pressed",!across&&b.dataset.condition===selected));
      const state=x=>x.incomplete?"Incomplete · "+x.reason:x.correct?"Correct JSON":x.compliant?"Wrong counts":
        x.facts===true?"Correct · "+x.shape:x.facts===false?"Wrong · "+x.shape:"Unknown · "+x.shape;
      put($("#p-detail"),html`${across?"":html`${v.operations?paymentGaps(v.operations,data.pathLabels):""}<p class="d-foot">Whole condition · ${v.supported} correct with evidence · ${run?v.unsupported+" valid without evidence · ":""} ${v.final.wrong} wrong counts · ${v.final.unknown} unknown ·
        ${dNum(v.tokens)} measured tokens · ${dNum(v.estimated)} estimated · ${dNum(v.retry_tokens)} measured on retries</p>`}
        ${trials.length?html`<div class="scroll"><table class="p-grid"><thead><tr><th>Model</th><th>Portal</th><th>${visit?"Year":"Ledger"} · round</th>${data.readiness?html`<th>First pass</th><th>Final path</th>`:""}${across?html`<th>Condition</th>`:""}<th>${path?"Tool calls in order":"Furthest step"}</th>
        ${run?html`<th>Late JSON note</th>`:""}${data.continuation||data.recovery?.sequence?html`<th>Early answer</th>`:""}<th>Before format retry</th><th>Retry</th></tr></thead><tbody>${trials.map(t=>html`<tr>
        <td>${data.models[t.model]}</td><td>${t.site.toUpperCase()}</td><td>${label(t.ledger)} · ${t.round}</td>
        ${data.readiness?html`<td>${readings.get(t).supported?"Supported":readings.get(t).evidence?"Evidence only":"No evidence"}</td>
        <td>${readings.get(t).final?"Supported":"Unsuccessful"} · ${label(readings.get(t).route)}</td>`:""}
        ${across?html`<td>${data.labels[t.condition]}</td>`:""}
        ${path?paymentSteps(t,data.pathLabels,data.diagnosticLabels):html`<td>${t.delivered?"Grouped result":t.evidence?"Source rows":t.found?"Dataset":t.catalogue?"Catalogue":"No catalogue"}${t.refusals?.length?html`<p class="note">${t.refusals.map(k=>data.diagnosticLabels[k]).join(" · ")}</p>`:""}</td>`}
        ${run?html`<td>${t.exposed?"Sent":"—"}</td>`:""}${data.continuation||data.recovery?.sequence?html`<td>${t.stop?state(t.stop.grade):"—"}</td>`:""}<td>${state(t.first)}${!path&&t.fault&&!t.sent?" · "+data.diagnosticLabels[t.fault]:""}</td><td>${t.sent?state(t.final):t.eligible?"Blocked":"—"}${!path&&t.fault&&t.sent?" · "+data.diagnosticLabels[t.fault]:""}</td></tr>`)}</tbody></table></div>`:
        html`<p class="d-foot">No attempts match this filter.</p>`}`);
    }
    document.querySelectorAll("[data-condition]").forEach(b=>on(b,()=>{selected=b.dataset.condition;if(allConditions.includes(outcome))$("#p-outcome").value="all";inspect()}));
    $("#p-outcome").onchange=inspect;
    inspect();
  }
  async function filter(refresh=false){
    const request=++revision;
    if(!refresh)say();
    const data=await api("paymentStudy",{id,model:$("#p-model").value,site:$("#p-site").value,ledger:$("#p-ledger").value,
      matched:$("#p-cohort").value==="matched"});
    if(my!==epoch||revision!==request)return;
    const focus=document.activeElement;
    const restore=focus.id==="p-outcome"?"#p-outcome":focus.dataset.condition?"[data-condition="+selected+"]":null;
    const offsets=Array.from($("#p-results").querySelectorAll(".scroll"),e=>e.scrollLeft);
    render(data);
    $("#p-results").querySelectorAll(".scroll").forEach((e,i)=>e.scrollLeft=offsets[i]||0);
    if(restore)$(restore)?.focus({preventScroll:true});
  }
  for(const key of ["model","site","ledger","cohort"])$("#p-"+key).onchange=()=>filter().catch(error);
  if($("#p-view"))$("#p-view").onchange=()=>render(currentData);
  render(initial);
  if(!run)return;
  const full=initial.planned*Object.keys(initial.labels).length,stop=$("#p-stop"),report=$("#p-report");
  planButton(report,()=>({id}));
  let reportBaseline=baseline;
  on(report,()=>preview({id,baseline:reportBaseline}));
  on(stop,async()=>{await api("stop",{id});stop.disabled=true});
  let cursor;
  async function monitor(){
    try{
      const data=await api("read",{id,baseline,cursor});
      if(my!==epoch)return;
      if(data.run){
        const r=data.run,v=r.view||{},n=v.rows?.length||0;
        const first=cursor===undefined;
        cursor=r.seq;
        $("#p-state").textContent=label(r.state)+" · "+n+" of "+full+" recorded · "+dTime(r.elapsed);
        $("#p-bar").max=full;$("#p-bar").value=n;
        $("#p-running").textContent=r.error||(v.running||[]).map(j=>initial.models[j.model]+" · "+j.site.toUpperCase()+
          " · "+label(j.ledger)+" · "+initial.labels[j.condition]+" · round "+j.round).join("  /  ")||
          (active(r)?"Checking portal inventories…":r.settings.rounds+(r.settings.rounds===1?" round · ":" rounds · ")+r.settings.ledgers.map(label).join(", "));
        stop.hidden=!active(r);stop.disabled=r.state==="stopping";
        report.disabled=active(r);
        reportBaseline=r.state==="finished"?baseline:"";
        if(!active(r)&&r.state!=="finished"){
          report.textContent="Single-run report";
          $("#p-running").textContent+=" Outstanding attempts count as unknown in the first-pass summary. Token use is a lower bound.";
        }
        if(!active(r))put($("#p-publisher"),publisherPanel(r,data.delta));
        if(data.delta)$("#p-delta").textContent=(data.delta.publisher?.matched===false?"Exploratory overlap only. "+data.delta.publisher.message+" ":"")+"All filters combined vs "+short(baseline)+" · "+data.delta.count+" shared graded trials · "+
          data.delta.gained+" gained · "+data.delta.lost+" lost (correct JSON)";
        if(data.delta?.readiness){
          const q=data.delta.readiness;
          const previous=data.before.settings.catalogues[0];
          put($("#p-by-site"),q.starts?html`<details><summary>Compare each model and portal against ${index.procurement.profiles[previous]}</summary>
            <p class="note">Shared recorded starts, including errors · ${q.beforeOnly} baseline only · ${q.afterOnly} current only. Counts show baseline → current. The last column counts final successes that needed help.</p>
            <div class="scroll"><table class="p-grid"><thead><tr><th>Model</th><th>Portal</th><th>Pairs</th><th>Evidence</th><th>Correct counts</th><th>Valid JSON</th><th>Supported</th><th>With help</th></tr></thead><tbody>
            ${q.cohorts.map(c=>html`<tr><th scope="row">${initial.models[c.model]||label(c.model)}</th><td>${c.site.toUpperCase()}</td><td>${c.starts}</td>
            ${["evidence","facts","compliant","supported","assisted"].map(k=>c[k]?html`<td>${c[k].before} → ${c[k].after}</td>`:html`<td>Unavailable</td>`)}</tr>`)}</tbody></table></div></details>`:
            html`<p class="warn">No shared trials. Choose a baseline from the same study and inventory.</p>`);
          $("#p-delta").textContent+=" · "+q.starts+" paired starts including errors · Independent evidence "+
            q.evidence.before+" → "+q.evidence.after+" · First-pass success "+q.supported.before+" → "+q.supported.after+
            " · Final supported "+q.final.before+" → "+q.final.after;
        }
        if(!first||n!==initial.trials.length)await filter(true);
        if(!active(r)){
          if(my===epoch&&index.active===id)put($("#host"),"●  Local workspace");
          return;
        }
      }
      if(my===epoch)timer=setTimeout(monitor,1800);
    }catch(e){if(my===epoch)error(e)}
  }
  await monitor();
}

"use strict";
// Use the authenticated workspace API and its text-escaping templates throughout.
const discoveryRuns=()=>sorted().filter(r=>r.kind==="discovery");
const dModel=m=>Object.hasOwn(index.discovery.labels,m)?index.discovery.labels[m]:m;
const dTitle=r=>(r.label||short(r.id)+" · "+site(r))+(r.imported?" · saved study":" · "+date(r.started));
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
    <div class="row"><h1>Compare local models</h1>${saved.length?html`<a class="right" href="#discovery">Explore saved results →</a>`:""}</div>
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
  if(dOutcome(r)==="Timed out")return r.evidence?"The deadline expired after complete evidence reached the model.":"The deadline expired before the agent finished gathering evidence.";
  if(dOutcome(r)==="Model error")return "The model request failed. Review LM Studio availability and the model identifier.";
  if(!r.found)return r.refused?"The agent did not reach a table. Refused calls never reached the portal.":"The model did not locate a table.";
  if(!r.evidence)return "The agent did not receive all required rows or a verified summary.";
  if(!r.finished)return "Complete evidence arrived, but the model did not finish its answer.";
  if(!r.counts)return "The two reported counts were missing or incorrect.";
  if(!r.example)return "The cited example or the claim that no amount repeated could not be verified.";
  return "The proposed calculation or prediction failed verification.";
}
function dInspect(r,s,base){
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
    <div class="line"></div><h3>What reached the model</h3>
    ${kv("In-scope rows",r.covered+" / "+ref.rows)}
    ${r.summary?html`<p class="good">Summary covered the full scope.</p>`:""}
    ${r.path.map(step=>html`<div class="step">${step.kind==="page"?step.rows+" rows · offset "+step.offset+(step.filters.length?" · "+step.filters.join(", "):""):steps[step.kind]}</div>`)}
    ${!r.path.length?html`<p>No verified data delivered.</p>`:""}
    ${[...new Set(r.refusals)].map(k=>html`<p class="note warn">${reasons[k]} × ${r.refusals.filter(x=>x===k).length}</p>`)}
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
  const linked=read.delta?.linkBaseline;
  const past=new Map((previous?.view?.rows||[]).filter(x=>!linked||x.arm==="guided")
    .map(x=>[dKey(linked?{...x,arm:"continuation"}:x),x]));
  const keys=saved.map(x=>x.id);
  const baselines=saved.filter(x=>x.id!==id&&x.state==="finished").map(x=>x.id);
  put(page,html`<div class="k">Discovery / Grant benchmark</div>
    <div class="row"><h1>Model comparison</h1>
      <div class="row right"><button id="d-report">Report</button>
      ${r.imported?"":html`<button id="d-edit">Manage</button>`}
      <a class="btn" href="#new/${id}">Repeat setup</a>
      <a class="btn primary" href="#discovery/new">New comparison →</a></div>
    </div>
    <div class="d-controls">
      <label>Experiment<select id="d-saved">${dChoices(keys,k=>dTitle(byId(k)))}</select></label>
      <label>Baseline<select id="d-before"><option value="">None</option>${dChoices(baselines,k=>dTitle(byId(k)))}</select></label>
      <label>Portal<select id="d-site"><option value="">All portals</option>${dChoices(s.sites,v=>v.toUpperCase())}</select></label>
      <label>Scenario<select id="d-case"><option value="">All scenarios</option>${dChoices(s.cases,v=>cfg.cases[v])}</select></label>
    </div>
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
    const done=r.view?.rows?.length||0,total=dTotal(s);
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
      ${r.error?html`<p class="warn sub">${r.error}</p>`:""}`);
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
      put($("#d-delta"),shared.length?html`<b>${shared.length} matched trials</b>${linked?" · Next link vs guided":""} · ${gain} gained passes · ${loss} lost passes ·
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
    put($("#d-inspect"),dInspect(current,s,past.get(chosen)));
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
      const data=await api("read",{id,cursor:r.seq});
      if(my!==epoch)return;
      if(data.run){
        const changed=active(r)!==active(data.run)||(r.view?.rows?.length||0)!==(data.run.view?.rows?.length||0);
        r=data.run;
        if(changed)render();else progress();
      }
      if(active(r)&&$("#d-elapsed"))$("#d-elapsed").textContent=dTime(Math.max(r.elapsed,(Date.now()-Date.parse(r.started))/1000))+" elapsed";
      if(active(r))timer=setTimeout(poll,1300);
    }catch(e){if(my===epoch){error(e);if(token)timer=setTimeout(poll,4200)}}
  }
  if(active(r))timer=setTimeout(poll,1300);
}

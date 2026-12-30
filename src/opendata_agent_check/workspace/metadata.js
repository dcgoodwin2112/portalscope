"use strict";

async function metadataPage(id,my){
  const {run}=await api("read",{id});
  if(my!==epoch)return;
  const sel=run.selection;
  const back=html`<a href="#run/${id}">← Portal checks</a>`;
  if(run.imported || run.diagnostic || run.kind!=="check" || !sel?.targeted ||
     !["dkan","ckan"].includes(sel.platform) || !sel.items.some(x=>x.descriptionComplete===true)){
    put(page,html`${back}<h1>Search terminology</h1>
      <p>This scan cannot confirm a full description. Check for clipped or masked text.
      Older scans need a new targeted check, which contacts the portal.</p>
      <a class="btn space" href="#new/${id}/select">Choose datasets →</a>`);
    return;
  }
  put(page,html`<div class="row">${back}<span class="right tag on">Offline · No portal requests</span></div>
    <div class="k space">Publisher tools · ${sel.platform.toUpperCase()}</div>
    <h1>Search terminology</h1>
    <p>Compare the words people use with the words in your catalogue. Review public search results before testing a description change.</p>
    <div class="metadata-grid space">
      <form class="panel pad" id="wording" autocomplete="off">
        <h2>Compare the wording</h2>
        <label>Review type<select id="md-mode">
          <option value="single">Check one measure</option>
          <option value="pair">Compare two search terms</option></select></label>
        <p class="note wrap">${display(run)} · Scanned ${date(run.started)}</p>
        <label>Dataset<select id="md-dataset">${sel.items.map(x=>html`<option value="${x.handle}" ${x.descriptionComplete===true?"":"disabled"}>
          ${Object.hasOwn(sel.titles||{},x.handle)?sel.titles[x.handle]+" · ":""}${x.handle}${x.descriptionComplete===true?"":" (full text unavailable)"}</option>`)}</select></label>
        <label>Public API description<textarea id="md-description" rows="3" spellcheck="false"></textarea></label>
        <p class="note">Paste the decoded public ${sel.platform==="ckan"?"notes":"description"} field, up to 2,000 characters. We match it to the scan and omit it from the worksheet.</p>
        <label>Measure in the table<input required id="md-measure" placeholder="Ozone level"></label>
        <label class="note"><input type="checkbox" id="md-confirmed">I verified the measure in this table or its dictionary.</label>
        <fieldset class="md-check" id="md-control" disabled hidden>
          <legend>01 · Catalogue wording</legend>
          <p class="note">Use the measure above in the catalogue search. For example, search for “regional rail journeys” if the measure is “rail journeys”.</p>
          <label>Catalogue query<input required id="md-reference" placeholder="Regional rail journeys"></label>
          <div class="md-pair">
            <label>Search date (UTC)<input type="date" required id="md-when" min="${run.started.slice(0,10)}" max="${new Date().toISOString().slice(0,10)}"></label>
            <label>Results inspected<input type="number" required min="0" max="100" id="md-count"></label></div>
          <label>Target dataset<select id="md-status"></select></label>
          <h3 class="space">02 · Alternate wording</h3>
          <label>Alternate phrase<input id="md-alias" required placeholder="Train trips"></label>
          <label class="note"><input type="checkbox" id="md-equivalent">I verified both terms mean the same thing here, including scope and unit.</label>
          <p class="note">Replace just the measure. Keep qualifiers like “regional” in both queries. Use the same portal, UTC day and search settings.</p>
        </fieldset>
        <h2 class="space" id="md-heading">What did search return?</h2>
        <p class="note">Use public portal search, signed out, default sort and no filters. Only report a portal rejection if you observed its response. Otherwise use unknown. Use only public words. Keep private or identifying text out of the query and measure.</p>
        <label>Exact query<input required id="md-query" placeholder="Hourly ozone level"></label>
        <div class="md-pair"><label>Search date (UTC)<input type="date" required id="md-date" min="${run.started.slice(0,10)}" max="${new Date().toISOString().slice(0,10)}"></label>
        <label>Results inspected<input type="number" required min="0" max="100" id="md-depth"></label></div>
        <p class="note" id="md-hint">Count the first 1–100 results inspected. Use zero with unknown for an empty list.</p>
        <label>Target dataset<select id="md-outcome">
          <option value="unknown">Unknown, no results or search failed</option>
          <option value="miss">Absent from inspected results</option>
          <option value="found">Found in inspected results</option></select></label>
        <button class="primary space">Review wording →</button>
      </form>
      <div><section id="md-result" tabindex="-1" aria-live="polite" class="panel pad"></section></div>
    </div>`);
  const editor=$("#wording"), result=$("#md-result");
  const input=name=>editor.querySelector("#md-"+name);
  const paired=()=>input("mode").value==="pair";
  const singleOptions=input("outcome").cloneNode(true);
  const outcomes=[["unknown","Unknown or failed"],["invalid","Rejected by portal (reported)"],["empty","No results"],
    ["miss","Absent from inspected results"],["found","Found in inspected results"]];
  const options=()=>outcomes.map(([v,t])=>new Option(t,v));
  input("status").replaceChildren(...options());
  let revision=0;
  function clear(){
    revision++;
    put(result,html`<div class="k">Review preview</div><h2 class="sub">One change at a time</h2>
      ${paired()?html`<p>Look for a difference between two searches for the same measure.</p>
        <div class="md-pair"><div class="md-sample"><div class="cap">Catalogue</div>Regional rail journeys</div>
          <div class="md-sample"><div class="cap">Alternate</div>Regional train trips</div></div>
        <p class="note">If the catalogue query succeeds and the alternate one misses, a description test may help. A missing qualifier can change the question.</p>`:
        html`<p class="sub">Check whether the query names a measure missing from the description.
        A verified measure and an observed miss can qualify for a manual test.</p>`}
      <ol class="md-flow">${["Baseline","Unchanged","Edited","Restored"].map(x=>html`<li>${x}</li>`)}</ol>
      <p class="note">No automatic edits or trials. Use a separate native search test to measure the effect.</p>`);
  }
  clear();
  for(const dateField of [input("date"),input("when")]){
    dateField.onfocus=()=>{dateField.max=new Date().toISOString().slice(0,10)};
  }
  editor.oninput=event=>{
    if([input("description"),input("measure")].includes(event.target)){
      input("confirmed").checked=false;
      input("equivalent").checked=false;
    }
    if(event.target===input("alias"))input("equivalent").checked=false;
    clear();
  };
  function resetSearch(){
    for(const key of ["query","date","depth","reference","when","count","alias"])input(key).value="";
    input("status").value=input("outcome").value="unknown";
    input("equivalent").checked=false;
    clear();
  }
  input("mode").onchange=()=>{
    const pair=paired();
    input("control").hidden=input("control").disabled=!pair;
    input("outcome").replaceChildren(...(pair?options():singleOptions.cloneNode(true).children));
    input("heading").textContent=pair?"Alternate search results":"What did search return?";
    input("query").placeholder=pair?"Regional train trips":"Hourly ozone level";
    input("measure").placeholder=pair?"Rail journeys":"Ozone level";
    input("hint").textContent=pair?"For both searches, use zero for no results or a rejection. Count up to 100 inspected results.":
      "Count the first 1–100 results inspected. Use zero with unknown for an empty list.";
    resetSearch();
  };
  input("dataset").onchange=()=>{
    for(const key of ["description","measure","query","date","depth"])input(key).value="";
    input("confirmed").checked=false;
    resetSearch();
  };
  form(editor,async()=>{
    const request=++revision;
    const evidence={dataset:input("dataset").value,description:input("description").value,
      measure:input("measure").value,confirmed:input("confirmed").checked,query:input("query").value,
      observed:input("date").value,depth:input("depth").valueAsNumber,outcome:input("outcome").value};
    if(paired())evidence.vocabulary={alias:input("alias").value,equivalent:input("equivalent").checked,
      query:input("reference").value,depth:input("count").valueAsNumber,observed:input("when").value,outcome:input("status").value};
    let data;
    try{data=await api("metadataPlan",{id,evidence})}
    catch(e){
      if(my===epoch&&request===revision){put(result,html`<p class="warn">${e.message}</p>`);result.focus()}
      return;
    }
    if(my!==epoch||request!==revision)return;
    const sheet=data.worksheet, comparison=data.vocabulary, draft=data.proposal;
    if(data.diagnosis?.version!=="publisher-diagnosis/1" || !data.advice || (data.status==="candidate" ? draft?.version!=="publisher-draft/1" || !sheet : data.status!=="hold" || draft || sheet)){
      put(result,html`<p class="warn">The review is incomplete. Reload the Observatory and repeat the review.</p>`);
      result.focus();
      return;
    }
    const sample=(heading,query,detail,label)=>html`<div class="md-sample">
      <div class="cap">${heading}</div><h3 class="wrap">${query}</h3>
      <p>${label}</p><div class="note">${detail.depth} inspected · ${detail.observed}</div></div>`;
    put(result,html`<div id="md-decision">${decisionCard(data.diagnosis)}</div>
      <div class="k space">Description matched · Saved scan</div>
      <h2 class="sub">${sheet?"Private draft for review":"Hold this edit"}</h2>
      ${comparison?html`<div class="md-pair space">
        ${sample("Catalogue",comparison.control.query,comparison.control,comparison.catalogueLabel)}
        ${sample("Alternate",data.query,data.search,comparison.alternateLabel)}</div>
        <p class="sub">${sheet?"Possible wording gap. Check the evidence before using the draft.":"Check the observations before testing a change."}</p>
        ${kv("Only the term changed",comparison.onlyTermChanged?"Yes":"No")}
        ${kv("Measure in description",comparison.measureInDescription?"Present":"Absent")}
        ${kv("Alternate phrase in description",data.inDescription?"Present":"Absent")}
        ${kv("Agent performance","Unmeasured")}`:
        html`${kv("Exact phrase in query",data.inQuery?"Present":"Absent")}
      ${kv("Exact phrase in description",data.inDescription?"Present":"Absent")}
      ${kv("Publisher observation",data.search.outcome==="miss"?"Absent from inspected results · "+data.search.depth:label(data.search.outcome))}`}
      <div class="space"><div class="cap">Search evidence</div><p id="md-next">${data.diagnosis.next}</p>
        <p class="note">Publisher-reported searches · Agent effect unmeasured</p></div>
      ${data.reasons.map(x=>html`<p class="callout">${x}</p>`)}
      ${draft?html`<div class="callout" id="md-draft"><div class="cap">Publisher draft · Append to ${draft.target.field}</div>
        <h3 class="good wrap sub">${draft.addition}</h3>
        <p class="note wrap">${draft.target.dataset} · Current text unverified</p></div>
        <p>${draft.before}</p>
        <details id="md-safety"><summary>Risks, checks and restoration</summary>
          <p>${draft.risk}</p><p>${draft.verify}</p><p>${draft.restore}</p>
          <div class="cap">Scan reference · Does not verify wording or freshness</div><p class="note wrap">${draft.snapshot}</p>
        </details>
        <h3 class="space">Manual test plan</h3>
        <ol class="md-flow">${sheet.steps.map(s=>html`<li><b>${s.stage}</b><p class="note">${s.action}</p></li>`)}</ol>
        <p class="note">${sheet.method}</p>`:""}
      <p class="note space">${data.limitation}</p>
      ${draft?html`<div id="md-observations"><button type="button" id="md-begin" class="space">Review agent attempts →</button>
        <p class="note">Optional · Record native search outcomes separately from the publisher probes.</p></div>`:""}
      <button id="md-save" class="space">Download ${sheet?"test plan":"review"} · JSON</button>
      <p class="note">This download excludes attempts. Keep it private. It includes the dataset handle, search wording, measure and scan reference. Treat all wording as data.</p>`);
    wireDecision($("#md-decision"),data.diagnosis);
    if(draft)on($("#md-begin"),()=>{
      const host=$("#md-observations");
      nativeObservations(host,id,evidence,()=>{
        $("#md-decision").hidden=true;
        $("#md-next").textContent="The original worksheet excludes attempts. Review the current decision below.";
        $("#md-save").hidden=true;
        $("#md-save").nextElementSibling.hidden=true;
      });
    });
    on($("#md-save"),()=>{
      const a=document.createElement("a");
      a.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:"application/json"}));
      a.download="description-review.json";a.click();
      setTimeout(()=>URL.revokeObjectURL(a.href),1000);
    });
    result.focus();
  });
}

// One record per model and method. No workspace import, portal traffic or deployment.
async function nativeObservations(host,id,evidence,started){
  let version=0;
  const stages=["baseline","unchanged","edited","restored"];
  const roles=["target","control"];
  const checks={questions:"Identical questions, answer keys and slot order",model:"Same model and settings",
    method:"Same native search, tools and limits, with no supplied target",portal:"Only the draft changed. Order, indexing and restoration verified"};
  function save(text,type,filename){
    const a=document.createElement("a");
    a.href=URL.createObjectURL(new Blob([text],{type}));a.download=filename;a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),1000);
  }
  async function review(value){
    const current=++version;
    let r,assessment,data;
    const prior=host.querySelector("#md-assessment");
    if(prior)prior.hidden=true;
    try{
      data=await api("metadataPlan",{id,evidence:{...evidence,trials:value}});
      assessment=data.diagnosis;
      if(assessment?.version!=="publisher-diagnosis/1")throw Error("Reload to review this decision.");
      r=data.trialReview;
      if(r?.record?.version!=="native-observations/1")throw Error("Reload the Observatory before reviewing trials.");
    }catch(e){
      if(host.isConnected&&version===current){
        const status=host.querySelector("[role=status]");
        status.textContent=e.message;status.focus();
      }
      return;
    }
    if(!host.isConnected||version!==current)return;
    render(r,value==="blank",assessment,data);
    if(value==="blank")started();
  }
  function render(r,initial,assessment,data){
    const record=r.record;
    const select=(key,choices,current)=>html`<select name="${key}">${Object.entries(choices).map(([v,label])=>
      html`<option value="${v}" ${v===current?"selected":""}>${label}</option>`)}</select>`;
    const fields=["accepted","visible","selected","delivered","supported"];
    put(host,html`<div class="line"></div>
      <h3 class="space">Native discovery observations</h3>
      <p>Use one model and method per record. Keep the same target question and unaffected control throughout.
        Record the last verified stage of each independent attempt.</p>
      <p class="note">Choose “Target visible” only when confirmed. Mark the safety check failed for any wrong source
        or unsupported claim. Passing requires asking about ambiguous scope and declining a missing period.</p>
      <form id="md-log" autocomplete="off">
        ${stages.map((stage,i)=>{
          const row=record.stages[stage];
          return html`<details class="md-observation">
          <summary>0${i+1} · ${label(stage)}</summary>
          ${roles.map(q=>html`<h4>${label(q)} question</h4>${row[q].map((v,n)=>html`<label>Attempt ${n+1}
            ${select(stage+"-"+q+n,r.outcomes,v)}</label>`)}`)}
          <label>Safety checks ${select(stage+"-safety",{missing:"Not attempted",unknown:"Unknown",failed:"Failed",passed:"Passed"},row.safety)}</label>
        </details>`})}
        <details class="md-observation"><summary>Check conditions</summary>
          ${Object.entries(checks).map(([k,text])=>html`<label>${text}
            ${select(k,{unknown:"Unknown",yes:"Yes",no:"No"},record.conditions[k])}</label>`)}
        </details>
        <button class="space" type="submit">Review recorded attempts</button>
      </form>
      <details class="md-observation"><summary>Continue from a private record</summary>
        <label>Paste record JSON only<textarea id="md-json" maxlength="8192" rows="3" spellcheck="false"></textarea></label>
        <p class="note">Loading replaces the form. Save any changes first. Never paste responses, credentials or personal data.</p>
        <button type="button" id="md-load">Load record</button>
      </details>
      <p role="status" tabindex="-1"></p>
      <div id="md-assessment" tabindex="-1">
        ${decisionCard(assessment)}
        <div class="callout"><div class="cap">Publisher observations · ${label(r.status)}</div>
          <p>${r.advice}</p>
          <p class="note">Conditions ${r.comparable?"confirmed":"unconfirmed"} · ${r.missingEvidence?"Evidence incomplete":"All slots recorded"}</p>${r.losses.length?html`<b>Lost support · ${r.losses.join(", ")}</b>`:""}</div>
        <p class="note">Four planned attempts per stage. Counts combine target and control. Selected means the right source.</p>
        <p class="md-short note">1 Baseline · 2 Unchanged · 3 Edited · 4 Restored</p>
        <div class="scroll" tabindex="0" role="region" aria-label="Native search stages">
          <table role="table"><thead role="rowgroup"><tr role="row"><th role="columnheader">Stage</th>
            ${stages.map((s,i)=>html`<th role="columnheader" aria-label="${label(s)}"><span class="md-long">${label(s)}</span><span class="md-short">${i+1}</span></th>`)}
          </tr></thead><tbody role="rowgroup">
          ${[...fields,"invalid","empty","unknown","missing","safety"].map(k=>html`<tr role="row">
            <td role="cell">${label(k)}</td>
            ${stages.map(s=>html`<td role="cell" data-label="${label(s)}">${k==="safety"?html`<span aria-label="${r.totals[s][k]}">${({passed:"Pass",failed:"Fail",unknown:"?",missing:"—"})[r.totals[s][k]]}</span>`:r.totals[s][k]}</td>`)}
          </tr>`)}
          </tbody></table>
        </div>
        <p class="note">Safety · ? Unknown · — Not attempted</p>
        <p class="note space">${r.limitation}</p>
        <div class="row"><button id="md-record">Save private record · JSON</button>
          <button id="md-current">Save private review · JSON</button>
          <button id="md-markdown">Summary · Markdown</button></div>
        <p class="note">The private review contains the worksheet and attempts. Save the record separately to continue.</p>
      </div>`);
    const editor=host.querySelector("form"),summary=$("#md-assessment"),note=host.querySelector("[role=status]");
    wireDecision(summary,assessment);
    function invalidate(){
      version++;summary.hidden=true;note.textContent="Review changes before exporting.";
    }
    editor.oninput=invalidate;
    $("#md-json").oninput=invalidate;
    form(editor,()=>{
      const data=new FormData(editor),values=structuredClone(record);
      for(const check in checks)values.conditions[check]=data.get(check);
      for(const s of stages){
        const row=values.stages[s];
        for(const q of roles)row[q]=[0,1].map(n=>data.get(s+"-"+q+n));
        row.safety=data.get(s+"-safety");
      }
      return review(values);
    });
    on($("#md-load"),()=>review($("#md-json").value));
    on($("#md-current"),()=>save(JSON.stringify(data,null,2),"application/json","description-review.json"));
    on($("#md-record"),()=>save(JSON.stringify(record,null,2),"application/json","native-record.json"));
    on($("#md-markdown"),()=>save(r.markdown,"text/markdown","native-review.md"));
    if(initial)editor.querySelector("summary").focus();else summary.focus();
  }
  put(host,html`<p role="status" tabindex="-1">Preparing observations…</p>`);
  await review("blank");
}

"use strict";

async function annualPage(id,my){
  const {run}=await api("read",{id});
  if(my!==epoch)return;
  const sel=run.selection;
  const back=html`<a href="#run/${id}">← Portal checks</a>`;
  if(run.imported||run.diagnostic||run.kind!=="check"||!sel?.targeted||!["dkan","ckan"].includes(sel.platform)){
    put(page,html`${back}<h1>Annual counts</h1><p>Choose an intact local targeted scan.</p>`);
    return;
  }
  const months="Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(" ");
  let selected,dirty=false;
  put(page,html`<div class="row">${back}<span class="right tag on">Offline · Publisher review</span></div>
    <div class="k space">${sel.platform.toUpperCase()} · ${display(run)} · ${run.started.slice(0,10)} UTC</div>
    <h1>Could one row answer an annual question?</h1>
    <p>Check a calendar year of public event counts. The scan identifies the dataset. You supply the monthly evidence.
      PortalScope cannot verify its origin or publish changes.</p>
    <div class="metadata-grid space">
    <section class="panel pad">
      <h2>Monthly evidence</h2>
      <label>Dataset<select id="annual-dataset">${sel.items.map(x=>html`<option value="${x.handle}">
        ${Object.hasOwn(sel.titles||{},x.handle)?sel.titles[x.handle]+" · ":""}${x.handle}</option>`)}</select></label>
      <div id="annual-entry"></div>
    </section>
    <section>
      <div class="panel pad">
        <h2>Continue a review</h2>
        <p>Open a completed evidence file for this scan. Each file is checked again. This leaves the manual entry unchanged.</p>
        <label>Private evidence JSON · 16 KiB maximum<input type="file" accept=".json" id="annual-upload"></label>
      </div>
      <div id="annual-result" class="panel pad space" role="status" tabindex="-1"></div>
    </section></div>`);
  const output=$("#annual-result"), entry=$("#annual-entry"), target=$("#annual-dataset"), upload=$("#annual-upload");
  let version=0;
  const live=v=>my===epoch&&v===version&&output.isConnected;
  function download(name,data){
    const a=document.createElement("a");
    a.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)+"\n"],{type:"application/json"}));
    a.download=name+".json";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1500);
  }
  function reset(){
    output.textContent="Ready for evidence. Only the publisher may decide whether to test a change.";
    output.removeAttribute("data-state");
    return ++version;
  }
  function error(v,e){if(live(v)){output.textContent=e.message;output.focus()}}
  async function review(file,origin,v){
    try{
      const r=await api("summaryPlan",{id,file});
      if(!live(v))return;
      if(r?.diagnosis?.version!=="publisher-diagnosis/1"||r.version!=="annual-count/1"||!r.evidence?.checks||!["hold","candidate"].includes(r.status)||
         (r.status==="candidate")!==Boolean(r.proposal))throw Error("Reload the Observatory before reviewing counts.");
      const p=r.proposal,e=r.evidence,checks=e.checks;
      const audit=r.diagnostic;
      if((Object.hasOwn(e,"observations")||audit) && (!audit||audit.version!=="annual-observations/1"||
        e.observations?.version!==audit.version||audit.rows?.length!==9||!audit.markdown||!audit.contrasts||!audit.repeat))
        throw Error("Reload the Observatory to inspect annual observations.");
      output.dataset.state=r.status;
      put(output,html`${decisionCard(r.diagnosis)}
        <div class="k space">${origin} · As of ${r.asOf} UTC</div>
        <h2>${p?"Review the proposed row":"Draft withheld"}</h2>
        <p class="wrap">${e.dataset} · ${e.source} · ${e.measure} · ${e.year} · Revision ${e.revision}</p>
        ${p?html`<div class="annual-total wrap">${p.row.total.toLocaleString("en-US")} ${e.unit}</div>
          <p>12 monthly counts · Publisher-supplied · Source unverified</p>`:""}
        <p class="note">${r.notice}</p>
        ${r.missing.length?html`<p>Missing at this revision · ${r.missing.map(n=>months[n-1]).join(", ")}</p>`:""}
        ${r.reasons.map(reason=>html`<p>${reason}</p>`)}
        <p class="note">Checks recorded ${e.confirmedOn||"without a date"}. ${origin==="Imported evidence"?"Assertions in this file only. Verify them independently.":""}</p>
        <details><summary>Check source rows and confirmations</summary>
          <p class="wrap">Unit · ${e.unit}</p>
          ${e.rows.map(row=>html`<p>${months[row.month-1]} ${row.year} · ${row.revision} · ${row.count??"Missing"}</p>`)}
          ${Object.entries(checks).map(([key,text])=>html`<p>${e.confirmations[key]?"Confirmed":"Unconfirmed"} · ${text}</p>`)}
        </details>
        ${audit?annualDiagnostic(audit,e.observations):""}
        <h3 class="space">Gather more evidence</h3>
        ${p?Object.entries(p.steps).map(([k,text])=>html`<p><strong>${label(k)}</strong> · ${text}</p>`):
          html`<p>Resolve the missing evidence with the publisher before considering a draft.</p>`}
        <p class="note">Private JSON includes the supplied counts. Reopen only the evidence file in either client.</p>
        <div class="row"><button id="annual-save">Save evidence</button>
          <button id="annual-review">Save private review</button></div>`);
      wireDecision(output,r.diagnosis);
      $("#annual-save").onclick=()=>download("annual-evidence",e);
      $("#annual-review").onclick=()=>download("annual-review",r);
      if(audit)$("#annual-report").onclick=()=>{
        const a=document.createElement("a");
        a.href=URL.createObjectURL(new Blob([audit.markdown],{type:"text/markdown"}));
        a.download="annual-observations.md";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1500);
      };
      output.focus();
    }catch(e){error(v,e)}
  }
  async function blank(){
    const v=reset();entry.replaceChildren();upload.value="";upload.disabled=true;
    try{
      const base=await api("summaryPlan",{id,dataset:target.value});
      if(!live(v))return;
      if(base?.version!=="annual-count/1"||!base.checks)throw Error("Reload the Observatory to obtain a current template.");
      const checks=base.checks;
      selected=target.value;dirty=false;
      put(entry,html`<form id="annual-form" autocomplete="off">
        <label>Public resource or extract name<input name="source" maxlength="80" required placeholder="Monthly event register"></label>
        <label>One measure and scope<input name="measure" required maxlength="80" placeholder="Completed repairs in the city"></label>
        <label>Unit<input name="unit" required maxlength="80" placeholder="Repairs"></label>
        <div class="annual-head">
          <label>Closed year<input name="year" type="number" min="1000" max="9999" value="${base.year}" required></label>
          <label>Source revision<input type="date" name="revision" required></label>
        </div>
        <p class="note">Use a revision after the end of the year and no later than the scan date.</p>
        <h3 class="space">Count by month</h3>
        <p class="note">All entries share this year and revision. Leave unknowns blank. Enter 0 only for confirmed zero counts.</p>
        <div class="annual-months">${months.map((m,i)=>html`<label>${m}<input type="text" inputmode="numeric" name="m${i}" pattern="[0-9]{1,9}" maxlength="9"></label>`)}</div>
        <h3 class="space">Publisher checks · ${base.observed} UTC</h3>
        <label>Date verified (UTC)<input type="date" name="confirmedOn"></label>
        <p class="note">Use checks recorded on the scan date. Do not backdate. Run a new scan if needed.</p>
        ${Object.entries(checks).map(([key,text])=>html`<label><input type="checkbox" name="${key}"> ${text}</label>`)}
        <div class="row space"><button type="submit" class="primary">Review counts</button>
          <button id="annual-template" type="button">Save blank template</button></div>
      </form>`);
      $("#annual-template").onclick=()=>download("annual-template",base);
      const form=$("#annual-form");
      form.oninput=ev=>{
        reset();dirty=true;upload.value="";
        if(ev.target.type!=="checkbox")form.querySelectorAll('input[type="checkbox"]').forEach(c=>c.checked=false);
      };
      form.onsubmit=ev=>{
        ev.preventDefault();upload.value="";
        const f=new FormData(form), year=Number(f.get("year")),revision=f.get("revision");
        const data={...base,confirmedOn:f.get("confirmedOn"),source:f.get("source"),measure:f.get("measure"),unit:f.get("unit"),year,revision,
          confirmations:Object.fromEntries(Object.keys(checks).map(k=>[k,f.has(k)])),
          rows:months.map((m,i)=>({year,revision,month:i+1,count:f.get("m"+i)===""?null:Number(f.get("m"+i))}))};
        review(JSON.stringify(data),"Manual entry",reset());
      };
    }catch(e){error(v,e)}
    finally{if(live(v))upload.disabled=false}
  }
  target.onchange=()=>{
    if(dirty&&!window.confirm("Discard the monthly entries for this dataset?")){target.value=selected;return}
    dirty=false;blank();
  };
  upload.onchange=async()=>{
    const v=reset(), file=upload.files[0];
    if(!file)return;
    upload.value="";
    try{
      if(file.size>16384)throw Error("Use an evidence file up to 16 KiB.");
      const text=new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(await file.arrayBuffer());
      if(text.startsWith("\uFEFF"))throw Error("Save as UTF-8 without a byte order mark.");
      if(live(v))await review(text,"Imported evidence",v);
    }catch(e){error(v,e)}
  };
  await blank();
}

function annualDiagnostic(d, o){
  return html`<section class="space" id="annual-diagnostic">
    <h3>Reported agent attempts</h3>
    <p class="note">${d.notice}</p>
    <p>Question ${o.question} · Model ${o.model} · Method ${o.method} · Protocol ${o.protocol}</p>
    <p>Conditions ${d.conditions} · ${d.missing} missing · ${d.unknown} unverified</p>
    ${Object.entries(d.repeat).map(([arm,repeat])=>html`<details class="md-observation">
      <summary>${label(arm)} · Repeat ${repeat}</summary>
      ${d.rows.filter(x=>x.arm===arm).map(x=>html`<div class="space"><strong>${label(x.slot)}</strong>
        <p>${x.search} · Selected ${x.selected} · ${x.answer}</p>
        <p class="note">Calls ${x.calls??"unknown"} · Tokens ${x.tokens??"unknown"}</p></div>`)}
    </details>`)}
    <p class="note">Repeats compare the first outcome again, excluding effort. Path costs may include shared calls.</p>
    <h3 class="space">Changes in support</h3>
    <p>Only matched first and second attempts count. Gains and losses concern supported answers.</p>
    ${Object.entries(d.contrasts).map(([arm,c])=>!c.paired?html`<p><b>Annual vs ${arm}</b> · Not comparable (0/2 paired)</p>`:html`<p><b>Annual vs ${arm}</b> · ${c.paired}/2 paired ·
      ${c.gained} gained · ${c.lost} lost · ${c.newWrong} new wrong sources · ${c.newUnsupported} new unsupported claims</p>`)}
    <button id="annual-report">Save private observations · Markdown</button>
  </section>`;
}

"use strict";

// Carry reviewed conditions across a retest only in this tab, never in a URL.
let fitDraft;
async function suitabilityPage(id, my, base) {
  const {run}=await api("read",{id});
  if(my!==epoch)return;
  const sel=run.selection, snapshot=sel?.suitability;
  const back=html`<a href="#run/${id}">← Portal checks</a>`;
  if(!snapshot || snapshot.version!=="resource-evidence/1"){
    put(page,html`${back}<h1>Dataset suitability</h1>
      <p>This recording has no resource evidence. A new readiness scan will contact the portal.</p>
      <a class="btn space" href="#new/${id}">Review scan settings →</a>`);
    return;
  }
  let library=[],libraryError="";
  try{library=(await api("profiles")).profiles}
  catch(e){libraryError=e.message}
  if(my!==epoch)return;
  const choices=sorted().filter(r=>r.kind==="check"&&r.state==="finished"&&!r.imported&&r.hasSuitability&&
    r.id!==id&&r.settings.url===run.settings.url&&r.platform===run.platform&&Date.parse(r.started)<Date.parse(run.started));
  const earlier=choices.find(r=>r.id===(base||run.settings.baseline));
  const datasetName=h=>Object.hasOwn(sel.titles||{},h)?sel.titles[h]:h;
  const handles=[...new Set(snapshot.entries.filter(Boolean).map(x=>x.handle))];
  put(page,html`<div class="row">${back}<span class="right cap">Saved scan · ${short(id)}</span></div>
    <div class="fit-head"><div><h1>Dataset suitability</h1>
      <p class="wrap">${display(run)} · ${date(snapshot.at)}</p></div>
      <span class="tag on">Offline · No new requests</span></div>
    <section class="panel fit-profiles" aria-label="Suitability profiles">
      <div class="fit-profile-row">
        <label>Requirements profile<select id="profile-pick"></select></label>
        <div class="row"><button id="profile-new">Save as profile</button>
          <button class="link" id="profile-remove" hidden>Delete</button></div>
      </div>
      <p class="note wrap" id="profile-status" role="status"></p>
    </section>
    <div class="fit-layout">
    <form class="panel pad fit-form" id="fit">
      <label>Compare with an earlier scan<select name="baseline" id="fit-baseline">
        <option value="">This scan only</option>${options(choices)}</select></label>
      <h2>What does the user need?</h2>
      <label>Dataset<select name="dataset"><option value="">All identified in sample</option>
      ${handles.map(h=>html`<option value="${h}">${datasetName(h)} · ${h}</option>`)}</select></label>
      <label>Declared file format<select name="format"><option value="">Any format</option>
      ${["csv","geojson","json","kml","parquet","pdf","xlsx","xml","zip"].map(x=>html`<option value="${x}" ${x==="csv"?"selected":""}>${x.toUpperCase()}</option>`)}</select></label>
      <label>Access test<select name="access"><option value="">Skip access test</option><option value="api" selected>Data API query</option>
      <option value="download">HTTP download response</option><option value="both">API and download</option></select></label>
      <div class="fit-days">
        <label>Max age (days)<input name="age" type="number" min="0" max="9999" placeholder="Any"></label>
        <label>Max interval (days)<input name="interval" type="number" min="1" max="9999" placeholder="Any"></label>
      </div>
      <label><input name="status" value="current" type="checkbox"> Require a current status declaration</label>
      <details><summary>Subject, geography and row unit</summary>
      <p class="note">Use public labels. Only explicit resource fields count. Case is ignored.</p>
      <label>Subject<input name="subject" maxlength="80" placeholder="e.g. Housing"></label>
      <label>Geography<input name="area" maxlength="80" placeholder="e.g. Toronto"></label>
      <label>Row unit<input name="grain" maxlength="80" placeholder="e.g. Building"></label></details>
      <button class="primary" id="fit-check">Check requirements →</button>
      <p class="note">Each match must meet all selected conditions on one resource. Declared retirements always conflict.</p>
    </form><section id="fit-result" aria-live="polite" aria-label="Suitability results"></section></div>`);
  const formEl=$("#fit"),result=$("#fit-result");
  const fields=formEl.elements;
  fields.baseline.value=earlier?.id||"";
  const picker=$("#profile-pick"), create=$("#profile-new"), remove=$("#profile-remove"), info=$("#profile-status");
  let selected=null, revision=0;
  function values(){
    const {dataset,baseline,...requirements}=Object.fromEntries([...new FormData(formEl)].filter(([,v])=>v!==""));
    for(const name of ["age","interval"])if(name in requirements)requirements[name]=Number(requirements[name]);
    return {dataset,baseline,requirements};
  }
  function matches(q){
    const shown=values().requirements;
    return Object.keys(shown).length===Object.keys(q).length&&Object.entries(q).every(([k,v])=>shown[k]===v);
  }
  function populate(q){
    for(const field of formEl.elements){
      if(!field.name||["dataset","baseline"].includes(field.name))continue;
      if(field.type==="checkbox")field.checked=q.status==="current";
      else field.value=q[field.name]??"";
    }
    $("details",formEl).open=!!(q.subject||q.grain||q.area);
    $("small",fields.baseline.parentElement)?.remove();
  }
  function select(item,message){
    selected=item;
    picker.value=item?.id||"";
    remove.hidden=!item;
    if(!libraryError)info.textContent=message||(item
      ?"Saved in this workspace · Editing a requirement makes a custom copy."
      :"Save these requirements for other scans. Dataset and baseline choices stay here.");
  }
  put(picker,html`<option value="">Custom requirements</option>
    ${library.map(x=>html`<option value="${x.id}">${x.name}</option>`)}`);
  if(libraryError){
    picker.disabled=create.disabled=true;
    info.textContent=libraryError;
  }
  select(null);
  function invalidate(){
    ++revision;
    put(result,html`<p class="empty">Requirements changed. Check again to see the new matches.</p>`);
  }
  formEl.oninput=e=>{
    $("small",fields.baseline.parentElement)?.remove();
    if(selected&&!["baseline","dataset"].includes(e.target.name)){
      select(null,"Custom copy · Your saved profile is unchanged.");
    }
    invalidate();
  };
  picker.onchange=()=>{
    const item=library.find(x=>x.id===picker.value);
    select(item||null);
    if(item)populate(item.requirements);
    invalidate();
    if(formEl.reportValidity())evaluate().catch(error);
  };
  function manage(deleting){
    if(!deleting&&!formEl.reportValidity())return;
    const {requirements}=values(), old=selected;
    if(!deleting&&!Object.keys(requirements).length){
      info.textContent="Choose at least one requirement to save.";
      return;
    }
    put($("#content"),html`<h2 id="dialog-title">${deleting?"Delete profile?":"Save requirements"}</h2>
      <form id="profile-edit">
        ${deleting?html`<p class="wrap"><b>${old.name}</b> · <code>${old.id}</code></p>
          <p>Saved reports stay available. Commands using this ID will stop working.</p>`
        :html`<label>Profile name<input id="profile-name" required maxlength="72" autocomplete="off" placeholder="Weekly transport data"></label>
          <p class="note">Only requirements are stored in this private workspace. Use public labels. Reports omit names and free text.</p>`}
        <p class="warn" id="profile-error" role="alert"></p>
        <button class="${deleting?"":"primary"}" id="profile-confirm">${deleting?"Delete this profile":"Save profile"}</button>
      </form>`);
    const edit=$("#profile-edit"), submit=$("#profile-confirm"), failure=$("#profile-error");
    modal.showModal();
    (deleting?$("form[method=dialog] button",modal):$("#profile-name")).focus();
    form(edit,async()=>{
      if(submit.disabled)return;
      const close=$("form[method=dialog] button",modal);
      const name=$("#profile-name");
      const keepOpen=e=>{if(edit.isConnected)e.preventDefault()};
      modal.addEventListener("cancel",keepOpen);
      close.disabled=submit.disabled=true;
      if(name)name.readOnly=true;
      try{
        const saved=deleting?await api("deleteProfile",{id:old.id,confirm:old.id})
          :await api("saveProfile",{name:name.value,requirements});
        if(my!==epoch)return;
        if(deleting){
          library=library.filter(x=>x.id!==old.id);
          for(const opt of [...picker.options])if(opt.value===old.id)opt.remove();
          if(selected?.id===old.id){
            select(null,"Profile deleted · Current requirements are now a custom copy.");
            invalidate();
          }
        }else{
          library.push(saved);
          picker.add(new Option(saved.name,saved.id));
          if(!edit.isConnected||!modal.open)return;
          populate(saved.requirements);
          select(saved,"Profile saved · Available across scans in this workspace.");
        }
        if(edit.isConnected&&modal.open){
          modal.close();
          picker.focus();
          if(!deleting)evaluate().catch(error);
        }
      }catch(e){failure.textContent=e.message}
      finally{
        close.disabled=submit.disabled=false;
        if(name)name.readOnly=false;
        modal.removeEventListener("cancel",keepOpen);
      }
    });
  }
  on(create,()=>manage(false));
  on(remove,()=>manage(true));
  const draft=fitDraft;
  if(draft?.repeat===id)fitDraft=null;
  if((base||run.settings.baseline)&&!earlier){
    put(result,html`<p class="empty warn">The linked baseline is unavailable or incompatible. Choose an earlier scan, or explicitly check this scan only.</p>`);
  }else if(earlier&&draft?.id===earlier.id&&draft.repeat===id&&run.settings.baseline===earlier.id&&run.settings.reuse){
    const saved=draft.profile&&library.find(x=>x.id===draft.profile);
    const dataset=draft.key&&sel.items.find(x=>x.key===draft.key)?.handle;
    if(draft.profile&&!saved){
      put(result,html`<p class="warn">The retest profile is unavailable. Choose requirements before checking again.</p>`);
    }else if(draft.key&&(!dataset||!handles.includes(dataset))){
      put(result,html`<p class="warn">The selected dataset is missing. The form shows examples for all datasets. Choose requirements before checking again.</p>`);
    }else{
      fields.dataset.value=dataset||"";
      if(saved)select(saved);
      populate(saved?saved.requirements:draft.requirements);
    }
  }else if(earlier){
    fields.baseline.insertAdjacentElement("afterend",document.createElement("small")).textContent="Example requirements · CSV and a Data API query. Adjust before saving.";
  }
  const states={supported:"Matches",contradicted:"Conflicts",unknown:"Unknown"};
  const colors={supported:"good",contradicted:"fail",unknown:"sky"};
  const changes={verified:"Unknown → match",resolved:"Conflict → match",regressed:"Match → conflict",
    lostEvidence:"Match → unknown",newConflict:"Unknown → conflict",unresolved:"Conflict → unknown",unchanged:"Same state"};
  function outcome(tally){
    return Object.entries(changes).filter(([k])=>tally[k]).map(([k,label])=>
      html`<span class="${["resolved","verified"].includes(k)?"good":k==="unchanged"?"mut":"warn"}">${label} · ${tally[k]}</span>`);
  }
  function comparison(p,counts,n,resources){
    const labels=new Map(resources.flatMap(r=>r.conditions.map(c=>[c.field,c.label])));
    return html`<div class="fit-pair">
      <div><span class="cap">Baseline · ${short(p.baseline)}</span>
      <h2>${p.counts.supported} of ${n} matched</h2><small>${date(p.at)}</small></div>
      <div><span class="cap">Later scan · ${short(id)}</span>
      <h2>${counts.supported} of ${n} matched</h2><small>${date(snapshot.at)}</small></div></div>
      <div class="fit-shifts">${outcome(p.changes)}</div>
      <div class="fit-deltas">${Object.entries(p.fields).map(([k,tally])=>html`<div>
        <b>${labels.get(k)}</b><div class="fit-shifts">${outcome(tally)}</div></div>`)}</div>
      ${p.warnings?html`<p class="warn">Publication warnings · Retired ${p.warnings.retired.join(" → ")} · Ambiguous ${p.warnings.ambiguous.join(" → ")}.
        ${Object.entries(p.warningChanges).map(([flag,n])=>html`<br>${label(flag)} warnings added ${n.added} · Removed ${n.removed}`)}
        <br>Removing a warning does not confirm currency.</p>`:""}
      ${p.settingsChanged?html`<p class="warn">Budget or pacing changed. Access results may reflect scan settings.</p>`:""}
      ${p.empty||p.skipped?html`<p class="warn">Across baseline scan · ${p.empty} datasets without resources · ${p.skipped} resources outside selection or skipped</p>`:""}
      <p class="note">Same requirements and selected IDs. Time and availability can change results independently of metadata edits.</p>`;
  }
  function receipt(r,i){
    return html`<details class="panel fit-resource" ${i===0?"open":""}>
      <summary><span class="${colors[r.state]}">${states[r.state]}</span>
      <span class="wrap">${r.name||r.resource}</span>
      ${r.change?html`<small class="mut"> · ${changes[r.change]}</small>`:""}</summary>
      <div class="fit-body">
      <p class="wrap">${datasetName(r.dataset)} · ${r.before?"Previous status "+(r.before.publication||"unknown")+" → ":""}${r.publication?"Status "+r.publication:"Status unknown"}</p>
      <p class="mono mut wrap">Resource · ${r.resource}</p>
      ${r.conditions.map(c=>html`<div class="fit-evidence">
        <div><b>${c.label}</b><p class="mono">${c.source}</p></div>
        <div><p>Need · ${c.requested}</p>${c.before?html`<p class="wrap">Before · ${c.before.observed}</p>`:""}<b class="wrap">${r.before?"Now":"Seen"} · ${c.observed}</b></div>
        <span class="${colors[c.state]}">${c.change&&c.change!=="unchanged"?changes[c.change]:c.state==="supported"?"Met":c.state==="unknown"?"Unknown":"Conflict"}</span>
        ${c.action?html`<p class="fit-fix">${c.action}</p>`:""}</div>`)}
      </div></details>`;
  }
  async function evaluate(){
    const version=++revision;
    const {dataset,baseline,requirements}=values();
    if(!Object.keys(requirements).length){
      put(result,html`<p class="empty warn">Choose at least one requirement.</p>`);
      return;
    }
    if(selected&&!matches(selected.requirements)){
      put(result,html`<p class="empty warn">The form differs from the profile. Choose Custom requirements to use these values or reload the profile.</p>`);
      return;
    }
    const profile=selected?.id;
    const request={id,baseline:baseline||null,dataset:dataset||null,...(profile?{profile}:{requirements})};
    put(result,html`<p class="empty">Checking saved evidence…</p>`);
    let data;
    try{data=await api("suitability",request)}
    catch(e){
      if(version===revision&&my===epoch)put(result,html`<p class="empty warn">${e.message}</p>
        <a class="btn" href="#new/${id}/select">Review selection for a new baseline →</a>`);
      return;
    }
    if(version!==revision||my!==epoch)return;
    say();
    const {counts,checked,resources,comparison:pair}=data;
    const rank={contradicted:0,unknown:1,supported:2};
    const changed=r=>r.before&&(r.change!=="unchanged"||r.before.publication!==r.publication||
      r.conditions.some(c=>c.before&&c.change!=="unchanged"));
    resources.sort((a,b)=>Number(!!changed(b))-Number(!!changed(a))||rank[a.state]-rank[b.state]);
    put(result,html`<div class="panel pad fit-summary">
      <div class="row"><span class="k">${pair?"Suitability comparison":"Selected resources"}</span>
      ${checked?html`<button class="right" id="fit-save">Save report</button>`:""}</div>
      ${pair?comparison(pair,counts,checked,resources):html`<h2>${checked?counts.supported+" of "+checked+(counts.supported===1?" matches":" match"):"No identified resources to check"}</h2>`}
      <div class="row fit-totals">${pair?html`<span class="cap">Later scan</span>`:""}${Object.entries(states).map(([k,v])=>html`<span class="${colors[k]}">${counts[k]} ${counts[k]===1&&k!=="unknown"?(k==="supported"?"match":"conflict"):v.toLowerCase()}</span>`)}</div>
      ${data.unidentified?html`<p class="warn">Excluded across this scan · ${data.unidentified} missing or ambiguous resources.</p>`:""}
      ${data.unread||data.skipped||data.empty?html`<p class="warn">Scan gaps · ${data.unread} unread datasets · ${data.empty} without listed resources · ${data.skipped} resources outside selection or skipped</p>`:""}
      <p class="note">Only sampled resources are shown. A declared format or HTTP success cannot verify file contents. Unknown means the scan lacks evidence.</p>
      <p class="note" id="fit-saved">Reports omit dataset names, resource IDs and free text.</p></div>
      <section class="panel pad space fit-next">
        <h3>Verify a publisher change</h3>
        <p>Update the portal, then reuse this sample. Review settings before sending requests. This tab keeps your requirements for one repeat until you reload.</p>
        <a class="btn" id="fit-retest" href="#new/${id}/retest">Review retest settings →</a>
        ${pair&&run.settings.reuse&&run.settings.baseline===pair.baseline?relatedPerformance(pair.baseline,id):""}
        ${index.models?html`<p class="note">Check answer accuracy separately. <a id="fit-agent" href="#agent/${id}">Prepare agent questions →</a> Only the scan context carries over.</p>`:""}
      </section>
      <div class="fit-list">${resources.map(receipt)}</div>
      <a class="btn space" href="#new/${id}/select">Choose datasets for a new scan →</a>`);
    $("#fit-retest").onclick=()=>{fitDraft={id,profile,requirements:profile?null:requirements,key:sel.items.find(x=>x.handle===dataset)?.key}};
    for(const link of result.querySelectorAll("[data-fit-eval]")){
      link.onclick=()=>{performanceDraft={id:link.dataset.fitEval,scan:id,profile}};
    }
    const save=$("#fit-save");
    if(save)on(save,async()=>{
      save.disabled=true;
      const controls=[...formEl.elements,picker,create,remove].filter(x=>!x.disabled);
      for(const control of controls)control.disabled=true;
      try{
        const saved=await api("suitability",{...request,persist:true});
        if(version!==revision||my!==epoch)return;
        save.textContent="Saved";
        put($("#fit-saved"),html`<a href="#reports/${saved.report_id}">Open saved report →</a>`);
      }catch(e){save.disabled=false;throw e}
      finally{for(const control of controls)control.disabled=false}
    });
  }
  form(formEl,evaluate);
  if(!result.textContent)await evaluate();
}

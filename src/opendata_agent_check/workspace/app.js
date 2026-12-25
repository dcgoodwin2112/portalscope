"use strict";
const $ = (sel, root=document) => root.querySelector(sel);
const page = $("#page"), modal = $("#modal"), notice = $("#notice");
const layers = ["All layers","Access","Catalogue","Dataset pages","Data API"];
const names = {
  "access.robots":"Robots policy","access.home":"Home page","access.api-link":"API discovery link",
  "access.robots-agents":"Crawler rules","access.robots-api":"API crawler rules","access.llms-txt":"llms.txt",
  "access.markdown":"Markdown response","api.platform":"Platform detection","api.sql":"SQL query",
  "catalogue.native":"Native catalogue","catalogue.dcat-us":"DCAT-US catalogue","api.description":"API description",
  "api.datastore":"DataStore query","api.download":"File download","api.pagination":"Pagination",
  "pages.content":"Dataset content","pages.json-ld":"Structured data"
};
const title = id => names[id] || id;
const active = r => ["queued","running","stopping"].includes(r.state);
const short = id => "#" + id.slice(0,6);
const date = value => Number.isFinite(Date.parse(value)) ? new Date(value).toLocaleString() : "Unknown time";
const site = r => r.kind==="discovery"?r.settings.sites.join(" + ").toUpperCase():r.settings.url.replace(/^https?:\/\//,"").replace(/\/$/,"");
const display = r => r.label || site(r);
const typeName = r => r.kind==="discovery"?"API discovery · "+r.settings.models.length+(r.settings.models.length===1?" model":" models"):r.kind==="agent"?"Agent test · "+r.settings.model+(r.settings.aggregates?" · Aggregates":"")+(r.settings.evidence?" · Evidence "+proofTitle(r.settings.evidence):""):r.kind==="questions"?(r.settings.addedIds?"Question set · Bulk":r.settings.added?"Question set · Custom":"Question set"):"Portal checks";
const label = s => (s || "unknown").replaceAll("-"," ").replace(/^./, c=>c.toUpperCase());
const nonce = () => crypto.randomUUID().replaceAll("-","");
let index, timer, epoch=0, current, token=sessionStorage.getItem("session") || "";

// Interpolation is text by default, including values used inside quoted attributes.
class Markup {constructor(value){this.value=value}}
function escape(value) {
  if(value instanceof Markup) return value.value;
  if(Array.isArray(value)) return value.map(escape).join("");
  return String(value ?? "").replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;")
    .replaceAll('"',"&quot;").replaceAll("'","&#39;");
}
function html(parts,...args){return new Markup(parts.map((s,i)=>s+escape(args[i])).join(""))}
function put(el,markup){el.innerHTML=escape(markup)}
function say(message=""){notice.hidden=!message; notice.textContent=message}
function error(e){say(e.message || "Unable to complete this action.")}
function on(button, action){button.onclick=ev=>{ev.preventDefault(); Promise.resolve().then(()=>action(ev)).catch(error)}}
function form(el, action){el.onsubmit=ev=>{ev.preventDefault(); Promise.resolve().then(action).catch(error)}}
function showSession(open){
  $("#login").hidden=open;
  $("#verification").hidden=true;
  $("nav").hidden=$("#new").hidden=!open;
  if(!open){page.replaceChildren(); modal.close(); clearTimeout(timer); ++epoch; token=""; sessionStorage.removeItem("session"); $("#code").focus()}
}
async function api(action,params={}){
  const endpoint=["previewImport","checkImport","stageGrading","studyPlan"].includes(action)?"/api/import":"/api";
  const res=await fetch(endpoint,{method:"POST",headers:{"Content-Type":"application/json","Authorization":"Bearer "+token},
    body:JSON.stringify({action,...params}),cache:"no-store",credentials:"omit",redirect:"error"});
  if(res.status===401){showSession(false); throw Error("Session expired. Use the latest code in your terminal to reconnect.")}
  if(res.status===403) throw Error("Check the current one-time code and workspace address.");
  const answer=await res.json();
  if(!res.ok) throw Error(answer.error || "Workspace unavailable.");
  return answer;
}
form($("#unlock"),async()=>{
  const result=await api("unlock",{code:$("#code").value.trim()});
  $("#code").value=""; token=result.token; sessionStorage.setItem("session",token); route();
});
function go(hash){if(location.hash==="#"+hash)route();else location.hash=hash}
function sorted(){return [...index.runs].sort((a,b)=>Number(active(b))-Number(active(a)) || Number(b.pinned)-Number(a.pinned) || b.started.localeCompare(a.started))}
function options(rows){return rows.map(r=>html`<option value="${r.id}">${r.pinned?"★ ":""}${short(r.id)} · ${display(r)} · ${typeName(r)} · ${date(r.started)}</option>`)}
function byId(id){return index.runs.find(r=>r.id===id)}
function runPath(r){return "run/"+r.id+"/"+(r.settings.baseline||"")}
function status(value){return html`<span class="${value}">${value==="pass"?"✓ ":value==="fail"?"× ":""}${label(value)}</span>`}
function coverage(r){return active(r)?"In progress":r.state!=="finished"?"Partial":r.complete?"Complete":html`<span class="warn">Incomplete</span>`}
function kv(key,value){return html`<div class="kv"><span>${key}</span><b>${value}</b></div>`}
function heading(value){return html`<div class="k">Runs &nbsp; / &nbsp; ${value}</div>`}
function section(value){return html`<div class="cap">${value}</div>`}
async function route(){
  const my=++epoch; clearTimeout(timer); modal.close(); say(); current=null;
  if(!token){showSession(false);return}
  const [path,id,base]=location.hash.slice(1).split("/");
  try{
    const list=await api("index");
    if(my!==epoch)return;
    index=list; showSession(true);
    if(!index.models){
      for(const r of index.runs)r.kind="check";
      if(path==="agent"){say("Restart the workspace to enable agent tests.");setup();return}
    }
    const nav=path==="discovery"||byId(id)?.kind==="discovery"?"discovery":
      ["compare","reports","evidence","guidance"].includes(path)?path:"runs";
    document.querySelectorAll("nav a").forEach(a=>a.toggleAttribute("aria-current",a.hash==="#"+nav));
    put($("#host"),index.active?html`<a href="#${runPath(byId(index.active))}">● Running ${short(index.active)}</a>`:"●  Local workspace");
    if(index.building)monitorVerification(index.building.id,my);
    if(path==="discovery" || (path==="new" && byId(id)?.kind==="discovery")){
      if(!index.discovery){
        put(page,html`<h1>Discovery requires a workspace restart</h1><p>This server started before the update.
          Launch the benchmark workspace from the PortalScope checkout.</p>
          <p class="callout"><code>sh tools/serve_discovery.sh --workspace ~/.portalscope/discovery</code></p>`);
        return;
      }
      const saved=discoveryRuns();
      if(path==="new" || id==="new" || !saved.length) discoverySetup(byId(id),base);
      else {const item=saved[0];await discoveryDetail(item,byId(item.settings.baseline)?.state==="finished"?item.settings.baseline:"",my)}
      return;
    }
    if(path==="grading"&&byId(id)?.kind==="questions"&&byId(id).state==="finished"&&byId(id).questionCount){
      await gradingEditor(id,base==="bulk",my);return;
    }
    if(path==="import"&&byId(id)?.kind==="questions"&&byId(id).state==="finished"&&byId(id).questionCount){
      await importQuestions(id,my);return;
    }
    if(path==="build"&&byId(id)?.kind==="questions"&&byId(id).state==="finished"&&byId(id).questionCount){
      await questionBuilder(id,my);return;
    }
    if(path==="run" && byId(id)){
      const match=base&&base!==id&&byId(base)?.state==="finished";
      if(base&&!match)say("The saved baseline is unavailable. Showing this run on its own.");
      if(byId(id).kind==="discovery")await discoveryDetail(byId(id),match?base:"",my);
      else if(byId(id).kind!=="check")await agentDetail(byId(id),match?base:"",my);
      else await detail(id,match?base:"",my);
      return;
    }
    if(path==="guidance")await guidancePage(id,base,my);
    else if(path==="evidence")await evidencePage(id,base,my);
    else if(path==="agent") agentSetup(byId(id),base);
    else if(path==="new"&&byId(id)?.kind==="agent"){
      const copy=byId(id),source=byId(copy.settings.source);
      if(source?.state==="finished")await agentDetail(source,"",my,copy);
      else{draftSite=copy.settings.url;agentSetup();say("The original question set is unavailable. Generate a new set.")}
    }
    else if(path==="new"&&byId(id)?.kind==="questions")agentSetup(byId(id));
    else if(path==="reports") reports();
    else if(path==="compare") compareForm();
    else if(path==="new" || !index.runs.length) setup(byId(id));
    else historyPage();
    if(index.active && !path?.startsWith("new")) refreshHistory(my);
  }catch(e){if(my===epoch)error(e)}
}
function refreshHistory(my){
  timer=setTimeout(async()=>{
    try{
      const old=index.active, next=await api("index");
      if(my!==epoch)return;
      index=next;
      if($("#runs"))historyRows();
      if(index.active)refreshHistory(my);
      else if(old)put($("#host"),html`<a href="#${runPath(byId(old))}">Open ${short(old)}</a>`);
    }catch(e){error(e)}
  },2200);
}
function historyPage(){
  put(page,html`<div class="row"><h1>Runs</h1><input class="right" id="search" type="search" aria-label="Filter by name, target or state" placeholder="Find a run">
    <a class="btn" href="#agent">Agent tests</a><a class="btn primary" href="#new">New portal check →</a></div>
    <p>Open a run to inspect its evidence, pin a baseline or generate a report.</p><div class="panel scroll space" id="runs"></div>`);
  $("#search").oninput=historyRows; historyRows();
}
function historyRows(){
  const query=($("#search")?.value||"").toLowerCase();
  const runs=sorted().filter(r=>[r.id,r.label,r.state,r.platform,typeName(r),site(r),...(r.settings.models||[]),...(r.kind==="discovery"?r.settings.models.map(dModel):[])].join(" ").toLowerCase().includes(query));
  put($("#runs"),runs.length?html`<table><thead><tr><th>Run</th><th>Portal</th><th>Started</th><th>State</th><th>Coverage</th><th>Actions</th></tr></thead><tbody>
    ${runs.map(r=>html`<tr><td><a href="#${runPath(r)}">${r.pinned?"★ ":""}${short(r.id)} · ${display(r)}</a><p class="note">${typeName(r)}</p></td>
    <td>${r.kind==="discovery"?site(r):r.platform?.toUpperCase()||"—"}<p class="note">${r.label?site(r):""}</p></td><td>${r.kind==="discovery"&&r.imported?"Saved study":date(r.started)}</td>
    <td>${status(r.state)}</td><td>${coverage(r)}</td><td><div class="row"><a href="#${runPath(r)}">Inspect</a>
    ${active(r)?"":html`<a href="#new/${r.id}">Rerun</a>`}</div></td></tr>`)}
    </tbody></table>`:html`<p class="empty">No runs match this filter.</p>`);
}
function setup(copy){
  const s=copy?.settings || {url:index.sites.length===1?index.sites[0]:"",sample:5,budget:60,interval:1};
  let launch=nonce();
  put(page,html`${heading(copy?"Rerun "+short(copy.id):"New run")}
    <div class="row"><h1>What would you like to test?</h1><a class="btn right" href="#discovery/new">Multi-model discovery</a><a id="agent-setup" class="btn" href="#agent">Agent tests →</a></div>
    <form id="setup" class="split setup">
      <section class="panel pad">
        <div class="row"><h2>Portal checks</h2><span class="tag on right">No model</span></div>
        <p class="sub">Check automated access, the catalogue, dataset pages and the data API.</p>
        <div class="line"></div>
        <label>Portal URL<input id="target" type="url" required maxlength="600" autocomplete="off" placeholder="https://…" list="sites" value="${s.url}"></label>
        <datalist id="sites">${[...new Set([...index.sites,...index.runs.map(r=>r.settings.url)])].map(u=>html`<option value="${u}"></option>`)}</datalist>
        <p class="note">Use public HTTPS or an approved local site. Detection starts when you run.</p>
        <div class="row sub">${index.sites.map(u=>html`<button type="button" class="tag" data-site="${u}">${u}</button>`)}</div>
        <label class="space">Compare with<select id="baseline"></select></label>
        <label class="sub"><input type="checkbox" id="reuse">Reuse the baseline sample and distribution selection</label>
        <div class="options">
          <label>Datasets<input type="number" required id="sample" min="1" max="20" value="${s.sample}"></label>
          <label>Request limit<input type="number" required id="budget" min="1" max="200" value="${s.budget}"></label>
          <label>Interval (seconds)<input type="number" required id="interval" min="0" max="30" value="${s.interval}"></label>
        </div>
      </section>
      <section class="panel pad preview"><h2>Run preview</h2><div class="line"></div><div id="preview"></div>
      <div class="row space"><a href="#runs">History</a><button class="primary right" id="start">Start portal checks →</button></div></section>
    </form>
    ${index.runs.length?html`<div class="row space"><h2>Recent runs</h2><a class="right" href="#runs">All runs →</a></div><div class="panel scroll sub" id="runs"></div>`:""}`);
  const target=$("#target"), baseline=$("#baseline"), reuse=$("#reuse"), sample=$("#sample");
  function normalize(value){
    try{
      const u=new URL(value);
      if(u.username||u.password||/[?#]/.test(value)||!["https:","http:"].includes(u.protocol))return "";
      return u.origin+u.pathname;
    }catch{return ""}
  }
  function update(){
    const base=byId(baseline.value), url=normalize(target.value);
    const local=url&&index.sites.includes(new URL(url).origin);
    const policy=!target.value?"Select a target":local?"Registered local site":
      url.startsWith("https:")?"HTTPS · public addresses only":"Check your portal URL";
    const size=reuse.checked?base?.sample?.size:+sample.value;
    sample.disabled=reuse.checked;
    const pace=+$("#interval").value, budget=+$("#budget").value;
    put($("#preview"),html`${kv("Platform","Auto-detect")}${kv("Requests per origin","Up to "+budget)}
      ${kv("Minimum interval",pace+" s")}${kv("Sample",reuse.checked?size+" from "+short(base.id):"Up to "+size+" datasets")}
      ${kv("External providers","None")}
      ${copy?html`<p class="note">${[["url",target.value],["budget",budget],["sample",size],["interval",pace]].filter(([k,v])=>s[k]!==v).map(([k])=>label(k)+" changed. ")}</p>`:""}
      ${budget<20+4*size?html`<p class="warn">Some checks may exceed this request limit.</p>`:""}
      <div class="callout"><b>${policy}</b><p>${local?"Only this origin is approved for this run.":"Private addresses require an exact --local registration at startup."} Robots rules apply. Non-loopback requests are at least one second apart.</p></div>
      ${index.active?html`<p class="space"><a href="#${runPath(byId(index.active))}">One run is active. Open it →</a></p>`:""}`);
  }
  function choose(){
    const base=byId(baseline.value);
    reuse.disabled=!base?.sample?.size;
    reuse.checked=!reuse.disabled; update();
  }
  function targets(){
    const rows=sorted().filter(r=>r.kind==="check"&&r.state==="finished"&&normalize(r.settings.url)===normalize(target.value));
    put(baseline,html`<option value="">No baseline</option>${options(rows)}`);
    baseline.value=rows.find(r=>r.id===copy?.id)?.id||rows.find(r=>r.pinned)?.id||""; choose();
  }
  $("#agent-setup").onclick=()=>{if(index.models)draftSite=target.value};
  target.oninput=targets; baseline.onchange=choose;
  document.querySelectorAll("[data-site]").forEach(b=>on(b,()=>{target.value=b.dataset.site;targets()}));
  $("#setup").oninput=update;
  targets(); if($("#runs"))historyRows();
  planButton($("#start"),()=>({target:target.value.trim(),step:{op:"scan",baseline:baseline.value,reuse:reuse.checked,
    sample:reuse.checked?byId(baseline.value).sample.size:+sample.value,budget:+$("#budget").value,interval:+$("#interval").value}}));
  form($("#setup"),async()=>{
    $("#start").disabled=true; say();
    try{
      const result=await api("start",{nonce:launch,url:target.value.trim(),baseline:baseline.value,reuse:reuse.checked,
        sample:reuse.checked?byId(baseline.value).sample.size:+sample.value,budget:+$("#budget").value,interval:+$("#interval").value});
      go("run/"+result.id+"/"+baseline.value);
    }catch(e){if(!(e instanceof TypeError))launch=nonce();throw e}
    finally{if($("#start"))$("#start").disabled=false}
  });
}
function compareForm(){
  const rows=sorted().filter(r=>r.kind!=="questions"), ready=rows.filter(r=>r.state==="finished"&&rows.some(other=>other.id!==r.id&&other.kind===r.kind));
  put(page,html`<div class="row"><h1>Compare runs</h1><a class="btn right" href="#discovery">Multi-model discovery →</a></div><p>Choose a saved baseline and a second run. Different sites can be inspected side by side.</p>
    ${ready.length && rows.length>1?html`<form id="pair" class="panel pad space">
      <label>Baseline<select id="left">${options(ready)}</select></label>
      <label class="space">Compare with<select id="right">${options(rows)}</select></label>
      <button class="primary space">Compare findings →</button></form>`:html`<p class="empty">You need two runs, including a finished baseline. <a href="#new">Start a check →</a></p>`}`);
  if(!$("#pair"))return;
  $("#left").value=(ready.find(r=>r.pinned)||ready.at(-1)).id;
  function peers(){
    const base=byId($("#left").value);
    put($("#right"),options(rows.filter(r=>r.id!==base.id&&r.kind===base.kind)));
    $("#pair button").textContent=base.kind==="discovery"?"Compare discovery trials →":base.kind==="agent"?"Compare agent trials →":"Compare findings →";
  }
  $("#left").onchange=peers;peers();
  form($("#pair"),()=>{
    if($("#right").value===$("#left").value)throw Error("Choose two different runs.");
    go("run/"+$("#right").value+"/"+$("#left").value);
  });
}
async function detail(id,baseline,my){
  const row=byId(id);
  const state=current={id,baseline,tab:"Findings",filter:"All",layer:0,query:"",key:null,seq:0,follow:true};
  put(page,html`<div class="row">${heading(short(id)+" / Portal checks")}<span id="state"></span></div>
    <div class="row"><h1 class="wrap">${display(row)}</h1><span class="mono mut wrap">${row.label?site(row):date(row.started)}</span>
      <select class="right short" id="base" aria-label="Baseline"><option value="">No baseline</option>${options(sorted().filter(r=>r.kind==="check"&&r.state==="finished"&&r.id!==id))}</select>
      <div class="row" id="actions"></div>
    </div>
    <div class="row"><span class="mut" id="context"></span>${row.imported?html`<span class="tag">Read-only CLI import</span>`:html`<button id="edit" class="link">Name or pin run</button>`}</div>
    <section class="status panel space" id="stats"></section><div id="warning"></div>
    <div class="tabs">${["Findings","Requests","Sample","Activity"].map(t=>html`<button data-tab="${t}">${t}</button>`)}
    <span class="right" id="tracking"></span></div>
    <div class="split" id="work"><div id="list" class="panel">
      <div class="row tools" id="tools"><select id="layer" aria-label="Filter by layer">${layers.map((s,i)=>html`<option value="${i}">${s}</option>`)}</select>
        ${["All","Changed","Failed","Coverage"].map(f=>html`<button data-filter="${f}">${f}</button>`)}
        <input class="right" id="filter" type="search" placeholder="Find a check" aria-label="Find a check" size="13"></div>
      <div class="scroll"><table><thead></thead><tbody id="rows"></tbody></table></div>
      <p class="empty" id="none" hidden></p>
      <div class="row tools"><span id="hint" class="mut"></span><button class="right" id="follow">Follow live ↓</button></div>
    </div>
    <aside class="panel pad" id="inspector" tabindex="-1" aria-label="Selected evidence"></aside></div>
    <details><summary>Run configuration and limits</summary>
    <p>${row.settings.url} · Up to ${row.settings.budget} requests · Minimum interval ${row.settings.interval} s ·
    ${row.settings.reuse?"Reused":"Requested"} sample of ${row.settings.sample}. Pacing and robots rules can reduce coverage.</p>
    <p>${row.imported?"Imported findings only. Request numbers refer to the original CLI files.":"The private CLI files for finished runs are in the workspace folder under "+id+"."}</p></details>`);
  $("#base").value=baseline;
  $("#base").onchange=()=>go("run/"+id+"/"+$("#base").value);
  if($("#edit"))on($("#edit"),()=>edit(row));
  document.querySelectorAll("[data-tab]").forEach(b=>on(b,()=>switchTab(b.dataset.tab)));
  document.querySelectorAll("[data-filter]").forEach(b=>on(b,()=>{state.filter=b.dataset.filter;redraw()}));
  $("#filter").oninput=e=>{state.query=e.target.value.toLowerCase();redraw()};
  $("#layer").onchange=e=>{state.layer=Number(e.target.value);redraw()};
  on($("#follow"),()=>{state.follow=true;state.key=null;redraw();$("#rows tr.active")?.scrollIntoView({block:"nearest"})});
  async function poll(){
    if(my!==epoch)return;
    try{
      const data=await api("read",{id,baseline,cursor:state.seq});
      if(my!==epoch)return;
      if(!data.run && state.data && active(state.data.run)){
        const row=state.data.run;
        $("#elapsed").textContent=Math.max(0,Math.floor((Date.now()-Date.parse(row.started))/1000))+" s";
      }
      if(data.run){
        const last=state.data?.run.state;
        state.data=data;state.seq=data.run.seq;
        if(last!==data.run.state){
          if(last)$("#announce").textContent="Run "+data.run.state;
          setActions(data.run);
        }
        redraw();
      }
      if(state.lost){say();state.lost=false}
      if(active(state.data.run))timer=setTimeout(poll,750);
      else if(index.active===id)$("#host").textContent="●  Local workspace";
    }catch(e){
      if(my!==epoch)return;
      if(e instanceof TypeError){say("Connection lost. Reconnecting to the workspace…");state.lost=true;timer=setTimeout(poll,2200)}
      else error(e);
    }
  }
  await poll();
}
function setActions(r){
  put($("#actions"),active(r)?html`<button id="stop">■ Stop run</button>`:html`
    <a class="btn" href="#new/${r.id}">Rerun</a>
    ${r.state==="finished"?html`<a class="btn" href="#agent/${r.id}">Test with an agent</a>`:""}<button class="primary" id="report">Generate report</button>`);
  if(active(r)){
    $("#stop").disabled=r.state==="stopping";
    on($("#stop"),async()=>{await api("stop",{id:r.id});$("#stop").disabled=true});
  }else{
    on($("#report"),()=>preview({id:r.id,baseline:r.state==="finished"?current.baseline:""}));
    planButton($("#report"),()=>({id:r.id}));
  }
}
function switchTab(tab,key=null){
  Object.assign(current,{tab,key,follow:key===null});
  $("#work").classList.toggle("detail",key!==null);
  redraw();
}
function choose(key){
  current.key=key;current.follow=false;current.at=current.seq;
  current.scroll=window.scrollY;
  $("#work").classList.add("detail");redraw();
  if(matchMedia("(max-width:780px)").matches)$("#inspector").focus();
}
function metric(name,value){return html`<div>${section(name)}<strong>${value}</strong></div>`}
function redraw(){
  const s=current;
  if(!s?.data)return;
  const {run:r,before,delta}=s.data, v=r.view||{}, sample=v.sample, live=active(r);
  const rows=v.rows||[], prior=before?.view.rows||[], old=new Map(prior.map(f=>[f.id,f]));
  const changes=delta?.changes||{}, changed=Object.values(changes).filter(x=>x.kind==="changed").length;
  const passed=rows.filter(f=>f.status==="pass").length, failed=rows.filter(f=>f.status==="fail").length;
  const age=live?Math.max(0,Math.floor((Date.now()-Date.parse(r.started))/1000)):r.elapsed;
  put($("#state"),html`<span class="tag">${status(r.state)}</span>`);
  put($("#context"),html`${v.platform?.toUpperCase()||"Portal checks"} · <span id="elapsed">${age===null?date(r.started):age+" s"}</span> · ${coverage(r)}`);
  const events=r.events, latest=events.at(-1);
  put($("#stats"),html`${metric(live?"Current activity":"Outcome",live?(r.activity||latest?.text||"Starting…"):status(r.state))}
    ${metric("Requests sent",(v.requests||0)+" of "+r.settings.budget+" allowed")}
    ${metric("Findings"+(live?" so far":""),html`<i>${passed} passed</i> · <span class="warn">${failed} failed</span>`)}
    ${before?metric("Versus baseline",delta?.paired?changed+" changed · "+delta.unchanged+" same":live?"Awaiting match":"Side by side"):""}
    ${metric("Sample coverage",sample?sample.found+" of "+sample.size+" located":"No sample")}`);
  const notes=[r.error,...(delta?.notes||[])].filter(Boolean);
  if(v.waived || before?.view?.waived)notes.push("Includes API requests made despite robots rules.");
  if(before&&before.view.complete===false&&v.complete===false&&!live){
    for(const phrase of ["the first run is incomplete","the second run is incomplete"]){
      const pos=notes.indexOf(phrase); if(pos!==-1)notes.splice(pos,1);
    }
    notes.push("Both runs have incomplete coverage");
  }
  if(!live&&v.complete===false&&!before)notes.push("Some items were refused or untested. Inspect coverage below.");
  if(before && delta?.paired){
    const count=Object.values(changes).filter(c=>c.kind==="coverage").length;
    if(count)notes.push(count+" coverage differences");
  }
  const warning=notes.join(" · ");
  if($("#warning").textContent!==warning){
    $("#warning").textContent=warning;$("#warning").className=warning?"note warn":"";
  }
  put($("#tracking"),before?html`${live?"Provisional · ":""}Baseline ${short(before.id)} · ${coverage(before)}`:"");
  const finding=s.tab==="Findings";
  $("#tools").hidden=!finding;
  document.querySelectorAll("[data-tab]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.tab===s.tab));
  document.querySelectorAll("[data-filter]").forEach(b=>{
    b.hidden=!before&&b.dataset.filter==="Changed";
    b.setAttribute("aria-pressed",b.dataset.filter===s.filter);
  });
  let columns, entries, empty="Waiting for results…";
  if(finding){
    const keys=new Set(rows.map(f=>f.id));
    const all=[...rows,...prior.filter(f=>!keys.has(f.id)).map(f=>({id:f.id,layer:f.layer,items:[],missing:true}))];
    columns=before?["Check","Layer","Baseline",live?"Live":"After","Change"]:["Check","Layer","Outcome","Items"];
    entries=all.map(f=>{
      const prev=old.get(f.id), diff=Object.hasOwn(changes,f.id)?changes[f.id]:null;
      const pending=f.missing&&live;
      const missed=[f,...f.items].some(x=>["refused","not-tested"].includes(x.status));
      const change=pending?"Pending":!delta?.paired?"—":diff?.kind==="changed"?html`<i>↗ Changed</i>`:diff?"Coverage":"—";
      return {key:f.id,name:title(f.id),f,prev,diff,missed,
        cells:[layers[f.layer],...(before?[status(prev?.status||"absent")]:[]),f.missing?(pending?"Pending":"Not run"):status(f.status),
          before?change:(f.items.length||"—")]};
    }).filter(x=>(!s.layer||x.f.layer===s.layer)&&[x.key,x.name,x.f.summary].join(" ").toLowerCase().includes(s.query)
      &&(s.filter==="All"||s.filter==="Changed"&&x.diff?.kind==="changed"||s.filter==="Failed"&&x.f.status==="fail"
        ||s.filter==="Coverage"&&(x.missed||x.diff?.kind==="coverage")));
    if(rows.length)empty="No checks match these filters.";
  }else if(s.tab==="Requests"){
    columns=["Request","Route","Status","Duration"];
    entries=r.requests.map(q=>({key:String(q.seq),name:"#"+q.seq+" "+q.method,q,
      cells:[q.url.replace(/^https?:\/\/[^/]+/,""),q.status||q.outcome,q.elapsed_ms===null?"—":q.elapsed_ms+" ms"]}));
    empty=r.imported?"Request details stay in the original CLI files.":"No requests recorded.";
  }else if(s.tab==="Sample"){
    columns=["Dataset","Located","Distributions"];
    entries=(v.datasets||[]).map((d,i)=>({key:String(i),name:d.key,d,cells:[d.found?"Yes":"No",d.recorded?d.distributions.length:"Unknown"]}));
    empty="No datasets selected.";
  }else{
    columns=["Event","Elapsed","Activity"];
    entries=events.map(e=>({key:String(e.n),name:"#"+e.n,e,cells:[e.at+" s",e.text]}));
    empty="No activity recorded.";
  }
  if(s.follow||!entries.some(e=>e.key===s.key)){
    const recommended=entries.find(e=>e.diff?.kind==="changed")||entries.find(e=>e.f?.status==="fail");
    s.key=(live&&s.follow?entries.findLast(x=>!x.f?.missing):recommended||entries[0])?.key;
  }
  const choice=entries.find(e=>e.key===s.key);
  drawRows(columns,entries);
  $("#none").hidden=!!entries.length;$("#none").textContent=live?empty:(rows.length||!finding?empty:"No completed findings.");
  $("#follow").hidden=!live||s.follow;
  $("#hint").textContent=live?(s.follow?"Following new results":"Selection pinned · "+Math.max(0,s.seq-(s.at||s.seq))+" new updates"):entries.length+" shown";
  inspector(choice,r,before);
}
function drawRows(columns,entries){
  const body=$("#rows");
  const heads=columns.join("|");
  if(body.dataset.heads!==heads){
    put($("thead"),html`<tr>${columns.map(c=>html`<th scope="col">${c}</th>`)}</tr>`);
    body.dataset.heads=heads;
  }
  const previous=new Map(Array.from(body.children,tr=>[tr.dataset.key,tr]));
  entries.forEach((x,i)=>{
    let tr=previous.get(x.key);
    if(!tr){
      tr=document.createElement("tr");tr.dataset.key=x.key;
      tr.onclick=()=>choose(x.key);
    }
    previous.delete(x.key);
    const content=html`<td><button class="link">${x.name}</button></td>${x.cells.map(c=>html`<td>${c}</td>`)}`;
    if(tr.cached!==content.value){
      const focused=tr.contains(document.activeElement);
      put(tr,content);tr.cached=content.value;
      if(focused)$("button",tr).focus({preventScroll:true});
    }
    if(body.children[i]!==tr)body.insertBefore(tr,body.children[i]||null);
    tr.classList.toggle("active",x.key===current.key);
  });
  previous.forEach(tr=>tr.remove());
}
function inspector(x,r,before){
  const panel=$("#inspector");
  let detail;
  if(!x)detail=html`<p>Select a result to inspect its evidence.</p>`;
  else if(x.f){
    const f=x.f, prev=x.prev, links=f.requests||[], items=f.items||[];
    const evidence=Object.entries(f.evidence||{}).filter(([,v])=>v!==null);
    const linkCheck=x.key==="access.api-link" && typeof f.evidence?.links==="number";
    const linkCount=record=>typeof record?.evidence?.links==="number"?record.evidence.links+" links":status(record?.status||"absent");
    const matched=x.diff?.kind==="changed"?x.diff.items:[];
    const seen=new Map((prev?.items||[]).filter(i=>matched.includes(i.key)).map(i=>[i.key,i]));
    detail=html`${section("Evidence / "+layers[f.layer])}<h2 class="sub">${x.name}</h2><code class="mut">${x.key}</code>
      ${before?html`<div class="metrics"><section>${section("Baseline")}<h2>${linkCheck?linkCount(prev):status(prev?.status||"absent")}</h2></section>
        <section>${section(active(r)?"Now":"After")}<h2>${linkCheck?linkCount(f):status(f.status||(active(r)?"pending":"not run"))}</h2></section></div>
        <p class="note warn">${x.diff?.why}</p><details><summary>Baseline evidence</summary>
        <p>${prev?.summary||"Check absent from baseline."}</p>
        ${Object.entries(prev?.evidence||{}).map(([k,v])=>kv(label(k.replaceAll("_"," ")),String(v)))}
        ${(prev?.items||[]).map(i=>html`<p class="note">${label(i.status)} · ${i.key} · ${i.detail}</p>`)}
        ${(prev?.requests||[]).map(n=>requestBox(before,n))}</details>`:""}
      <p class="space">${f.summary||"No result available yet."}</p>
      ${f.reason?html`<p class="note warn">${label(f.reason)}</p>`:""}
      ${linkCheck&&f.evidence.first_target?kv("First link",f.evidence.first_target):""}
      ${evidence.length?html`<details><summary>Check metadata</summary>
        ${evidence.map(([k,v])=>kv(label(k.replaceAll("_"," ")),String(v)))}</details>`:""}
      ${links.length?html`<div class="space">${section("Related requests")}</div>
        ${links.map(n=>requestBox(r,n,true))}`:""}
      ${items.length?html`<div class="line"></div>${section("Affected items")}
        ${items.map(i=>html`<details><summary class="wrap">${seen.has(i.key)&&seen.get(i.key).status!==i.status?label(seen.get(i.key).status)+" → ":""}${label(i.status)} · ${i.key}</summary>
        <p>${i.detail||i.reason||i.status}</p>${seen.has(i.key)?html`<p>Before · ${seen.get(i.key).detail||seen.get(i.key).status}</p>`:""}</details>`)}
        ${f.omitted?html`<p>${f.omitted} items omitted.</p>`:""}`:""}
      ${f.id==="access.api-link"?html`<p class="callout">This check measures whether clients can discover the API from the home page. A separate agent test can measure whether a model follows the link.</p>`:""}
      ${r.state==="finished"&&f.id?html`<a class="btn space" href="#agent/${r.id}/${f.id}">Test with an agent →</a>`:""}
      ${f.id==="api.sql"?html`<p class="callout">The SQL check tests a one-row query. It does not measure whether a model chose this operation.</p>`:""}`;
  }else if(x.q){
    const q=x.q, matches=r.view.rows.filter(f=>f.requests.includes(q.seq));
    detail=html`${section("Request / "+q.seq)}<h2 class="sub">${q.method} · ${q.status||q.outcome}</h2>
      <p class="mono sub">${q.url}</p>${kv("Purpose",q.purpose)}${kv("Sent",q.sent?"Yes":"No")}
      ${kv("Outcome",q.outcome)}${kv("Bytes",q.bytes??"—")}${kv("Truncated",q.truncated?"Yes":"No")}
      <p>${q.detail}</p><div class="line"></div>${section("Related findings")}
      ${matches.map(f=>html`<div><button class="link" data-finding="${f.id}">${title(f.id)} →</button></div>`)}`;
  }else if(x.d){
    const metadata=r.view.rows.find(f=>f.id==="api.metadata")?.items.find(i=>i.key===x.d.key);
    detail=html`${section("Sample")}<h2 class="sub">${x.d.key}</h2>${kv("Located",x.d.found?"Yes":"No")}
      ${kv("Catalogue size",r.view.sample.enumerated??"Unknown")}${kv("Truncated",r.view.sample.truncated===null?"Unknown":r.view.sample.truncated?"Yes":"No")}
      ${!x.d.found?html`<p class="warn">${metadata?.detail||"Metadata unavailable. Distribution availability is unknown."}</p>`:""}
      ${kv("Distribution selection",x.d.recorded?"Recorded":"Unknown")}${kv("Unmatched",x.d.unmatched)}
      ${section("Selected distributions")}${x.d.distributions.map(k=>html`<p class="mono sub">${k} · ${!x.d.found?"Unverified":x.d.missing.includes(k)?"Missing":"Located"}</p>`)}`;
  }else detail=html`${section("Activity / "+x.e.n)}<h2 class="sub">${x.e.text}</h2><p class="sub">${x.e.at} s after launch</p>`;
  if(panel.cached===detail.value)return;
  panel.cached=detail.value;
  put(panel,html`<button class="mobile link" id="back">← Back to results</button>${detail}`);
  panel.scrollTop=0;
  on($("#back"),()=>{$("#work").classList.remove("detail");$("#rows tr.active button")?.focus({preventScroll:true});window.scrollTo(0,current.scroll||0)});
  panel.querySelectorAll("[data-request]").forEach(b=>on(b,()=>switchTab("Requests",b.dataset.request)));
  panel.querySelectorAll("[data-finding]").forEach(b=>on(b,()=>{
    current.filter="All";current.layer=0;current.query="";$("#layer").value="0";$("#filter").value="";
    switchTab("Findings",b.dataset.finding);
  }));
}
function requestBox(run,n,link=false){
  const q=run.requests.find(q=>q.seq===n);
  if(!q)return html`<p>Request #${n} · See original log</p>`;
  return html`<div class="callout"><b>#${n} · ${q.method} · ${q.status||q.outcome}</b><p class="mono">${q.url}</p>
    ${link?html`<button class="link" data-request="${n}">Inspect request →</button>`:""}</div>`;
}
function show(content){put($("#content"),content);if(!modal.open)modal.showModal()}
function edit(r){
  show(html`<h2 id="dialog-title">Manage run ${short(r.id)}</h2><form id="editRun"><label>Run name<input id="name" maxlength="72" value="${r.label}"></label>
    <label class="space"><input id="pin" type="checkbox">Pin as a baseline</label>
    <div class="row space"><button class="primary">Save</button>${active(r)?"":html`<button type="button" class="warn right" id="remove">Remove run</button>`}</div></form>`);
  $("#pin").checked=r.pinned;
  form($("#editRun"),async()=>{await api("edit",{id:r.id,label:$("#name").value,pinned:$("#pin").checked});route()});
  if($("#remove"))on($("#remove"),async()=>{
    if(confirm("Delete this run and its local files? Saved report copies will remain.")){
      modal.close();await api("remove",{id:r.id});go("runs");
    }
  });
}
function reports(){
  const rows=index.reports.sort((a,b)=>b.created.localeCompare(a.created));
  put(page,html`<h1>Reports</h1><p>Generate a report from a finished run or comparison. Reports omit site addresses, raw evidence and run labels.</p>
    <div class="panel scroll space">${rows.length?html`<table><thead><tr><th>Generated</th><th>Source runs</th><th>Actions</th></tr></thead><tbody>
      ${rows.map(r=>html`<tr><td>${r.created}</td><td>${r.sources.map(id=>byId(id)?html`<a href="#run/${id}">${short(id)} </a>`:short(id)+" ")}</td>
      <td><div class="row"><button class="link" data-report="${r.id}">Open report</button><button class="link" data-delete="${r.id}">Delete</button></div></td></tr>`)}
      </tbody></table>`:html`<p class="empty">No reports saved. <a href="#runs">View runs →</a></p>`}</div>`);
  document.querySelectorAll("[data-report]").forEach(b=>on(b,()=>preview({id:b.dataset.report},true)));
  document.querySelectorAll("[data-delete]").forEach(b=>on(b,async()=>{
    if(confirm("Delete this report? Source runs will remain.")){await api("deleteReport",{id:b.dataset.delete});route()}
  }));
}
// Match the blocks emitted by reports.py. All report text stays escaped.
function reportBody(markdown){
  const blocks=[];
  let items=[];
  function endList(){
    if(items.length) blocks.push(html`<ul>${items}</ul>`);
    items=[];
  }
  for(const line of markdown.split(/\r?\n/)){
    if(!line.trim()) continue;
    if(line.startsWith("- ")){
      items.push(html`<li>${line.slice(2)}</li>`);
      continue;
    }
    endList();
    if(!blocks.length && line.startsWith("# PortalScope · ")) blocks.push(html`<p class="k">${line.slice(2)}</p>`);
    else if(line.startsWith("# ")) blocks.push(html`<h3>${line.slice(2)}</h3>`);
    else if(line.startsWith("## ")) blocks.push(html`<h4>${line.slice(3)}</h4>`);
    else if(line.startsWith("### ")) blocks.push(html`<h5>${line.slice(4)}</h5>`);
    else blocks.push(html`<p>${line}</p>`);
  }
  endList();
  return html`<article class="report-body">${blocks}</article>`;
}
async function preview(params,saved=false){
  const result=await api(saved?"report":"preview",params);
  show(html`<h2 id="dialog-title">${saved?"Saved report":"Report preview"}</h2><p class="sub">Download HTML and use Print to save a PDF. No site addresses or raw responses are included.</p>
    <div class="row space">${saved?"":html`<button class="primary" id="save">Save report</button>`}
      <button id="html">Printable HTML ↓</button><button id="md">Markdown ↓</button></div>
    ${reportBody(result.markdown)}`);
  if(!saved)on($("#save"),async()=>{await api("preview",{...params,persist:true});go("reports")});
  function download(text,type,ext){
    const a=document.createElement("a");
    a.href=URL.createObjectURL(new Blob([text],{type}));a.download="portalscope-"+params.id+"."+ext;
    a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000);
  }
  on($("#html"),()=>download(result.html,"text/html","html"));
  on($("#md"),()=>download(result.markdown,"text/markdown","md"));
}

// A study recipe never carries grants, input paths, private prompts or launch consent.
function planButton(anchor,request){
  const button=document.createElement("button");
  button.type="button";button.textContent="Study plan";button.className="study-open";
  anchor.after(button);
  on(button,async()=>{
    const data=request();
    if(data)renderPlan(await api("studyPlan",data));
  });
}
function renderPlan({plan,preview}){
  const target=plan.steps.some(x=>["scan","questions"].includes(x.op));
  const command='portalscope workspace plan study.json'+(target?' --target "$SITE"':'')+' --workspace "$WORKSPACE"'+(index.attachCLI?' --attach':'');
  show(html`<h2 id="dialog-title">Study plan</h2>
    <p class="note">Preview only. No requests were sent. This file excludes site grants, keys and consent.</p>
    ${preview?html`<div class="callout">${preview.bounds.map(b=>html`<p>Step ${b.step} · ${b.maximum?"up to ":""}${b.trials} trials</p>
      <p class="note">Up to ${b.max_model_requests} model requests · ${b.reply_tokens} tokens per reply ·
      ${b.synthetic?b.trial_seconds+" s per trial · "+b.call_seconds+" s per call":b.run_seconds+" s per run"}</p>`)}
    ${kv("Model recipients",preview.recipients.join(", ")||"None")}
    ${kv("Targets",Object.keys(preview.targets).join(", "))}
    ${preview.changes.map(c=>html`<p>Step ${c.step} · Changes from ${short(c.baseline)}</p>
      ${Object.entries(c.fields).length?Object.entries(c.fields).map(([k,v])=>kv(label(k),String(v.before)+" → "+String(v.after))):"Same settings"}`)}
    </div>`:""}
    <pre class="study-json">${JSON.stringify(plan,null,2)}</pre>
    <div class="row"><button id="study-export" class="primary">Export study plan ↓</button>
    <button id="study-copy">Copy CLI command</button></div>
    <p class="note">Set WORKSPACE to the private directory${target?" and SITE to the portal URL":""}. ${index.attachCLI?"Connect to the running owner.":"Stop the server before previewing locally and register the same grants, or restart with --attach-cli."}</p>
    <code class="study-command">${command}</code>`);
  on($("#study-export"),()=>{
    const a=document.createElement("a");
    a.href=URL.createObjectURL(new Blob([JSON.stringify(plan,null,2)],{type:"application/json"}));
    a.download="study.json";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000);
  });
  on($("#study-copy"),async()=>{
    const b=$("#study-copy");
    try{await navigator.clipboard.writeText(command);b.textContent="Copied"}
    catch{b.textContent="Select the command below"}
  });
}
on($("#study-import"),()=>{
  show(html`<h2 id="dialog-title">Preview a study plan</h2>
    <p class="note">Validate the file against this workspace. No scan or model will start.</p>
    <form id="plan-preview"><label>Study JSON<input type="file" accept=".json" required id="plan-file"></label>
      <label class="space">Portal URL for scans or generation<input type="url" id="plan-target" placeholder="https://…"></label>
      <p id="plan-message" role="alert"></p><button class="primary">Preview plan</button></form>`);
  form($("#plan-preview"),async()=>{
    const file=$("#plan-file").files[0], message=$("#plan-message");
    try{
      if(!file||file.size>65536)throw Error("Choose a study up to 64 KiB.");
      const result=await api("studyPlan",{file:await file.text(),target:$("#plan-target").value.trim()});
      if(message.isConnected&&modal.open)renderPlan(result);
    }catch(e){message.textContent=e.message}
  });
});


addEventListener("hashchange",route);
route();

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
  "api.metadata":"Dataset metadata","api.error-names-columns":"Valid columns in errors","api.dictionary":"Data dictionary",
  "catalogue.licence":"Reuse licence","catalogue.modified":"Modification date","catalogue.description":"Dataset description",
  "catalogue.distribution":"Distributions","catalogue.dictionary-link":"Dictionary link","catalogue.dcat-us-fields":"DCAT-US fields",
  "pages.content":"Dataset content","pages.json-ld":"Structured data"
};
const title = id => names[id] || id;
const active = r => ["queued","running","stopping"].includes(r.state);
const short = id => "#" + id.slice(0,6);
const date = value => Number.isFinite(Date.parse(value)) ? new Date(value).toLocaleString() : "Unknown time";
const site = r => ["discovery","procurement"].includes(r.kind)?r.settings.sites.join(" + ").toUpperCase():r.settings.url.replace(/^https?:\/\//,"").replace(/\/$/,"");
const display = r => r.label || site(r);
const typeName = r => r.kind==="source"?"Source choice · "+r.settings.model:r.kind==="procurement"?(index?.procurement?.inspectionYears?.includes(r.settings.ledgers[0])?"Inspection discovery · ":"Payment discovery · ")+(index?.procurement?.profiles?.[r.settings.catalogues[0]]||r.settings.models.join(" + ")):r.kind==="discovery"?"API discovery · "+r.settings.models.length+(r.settings.models.length===1?" model":" models"):r.kind==="agent"?"Agent test · "+r.settings.model+(r.settings.count_guidance==="minimal"?" · Minimal count":r.settings.count_guidance?" · Count guidance":r.settings.conditions?.includes("alone")?" · Fixed pages":r.settings.page_guidance==="retain"?" · Running extreme":r.settings.page_guidance?" · Next-page guidance":"")+(r.settings.scope_guide==="brief"?" · Brief guide":r.settings.scope_guide?" · Scope guide":"")+(r.settings.aggregates?" · Aggregates":"")+(r.settings.evidence?" · Evidence "+proofTitle(r.settings.evidence):""):r.kind==="questions"?(r.settings.addedIds?"Question set · Bulk":r.settings.added?"Question set · Custom":"Question set"):"Portal checks";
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
  if(!open){
    clearTimeout(activityTimer);clearTimeout(timer);
    $("#tools-back").hidden=$("#activity").hidden=true;
    $("#activity").replaceChildren();$("#verification").replaceChildren();
    page.replaceChildren();modal.close();$("#content").replaceChildren();
    ++epoch;token="";sessionStorage.removeItem("session");$("#code").focus();
  }
}
async function api(action,params={}){
  const endpoint=["previewImport","checkImport","stageGrading","studyPlan","sourceImpact","metadataPlan","summaryPlan"].includes(action)?"/api/import":"/api";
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
function options(rows){return rows.map(r=>html`<option value="${r.id}">${r.pinned?"★ ":""}${short(r.id)} · ${display(r)} · ${typeName(r)} · ${date(r.started)}${r.needsNewBaseline?" · Different or unknown version":""}</option>`)}
function byId(id){return index.runs.find(r=>r.id===id)}
function runPath(r){return "run/"+r.id+"/"+(r.settings.baseline||"")}
function status(value){return html`<span class="${value}">${value==="pass"?"✓ ":value==="fail"?"× ":""}${label(value)}</span>`}
function runStatus(r){return r.diagnostic?html`<span class="warn">Blocked</span>`:status(r.state)}
function coverage(r){return r.diagnostic?html`<span class="warn">No HTTP response</span>`:active(r)?"In progress":r.state!=="finished"?"Partial":r.complete?"Complete":html`<span class="warn">Incomplete</span>`}
function kv(key,value){return html`<div class="kv"><span>${key}</span><b>${value}</b></div>`}
function heading(value){return html`<div class="k">Runs &nbsp; / &nbsp; ${value}</div>`}
function section(value){return html`<div class="cap">${value}</div>`}
async function workspaceIndex(){
  const data=await api("index");
  if(!data.models)for(const r of data.runs)r.kind="check";
  return data;
}
async function route(){
  clearTimeout(activityTimer);
  $("#tools-back").hidden=$("#activity").hidden=$("#verification").hidden=true;
  const my=++epoch; clearTimeout(timer); modal.close(); say(); current=null;
  if(!token){showSession(false);return}
  const [path,id,base,mode]=location.hash.slice(1).split("/");
  try{
    const list=await workspaceIndex();
    if(my!==epoch)return;
    index=list; showSession(true);
    const sectionId=currentSection(path,id);
    document.querySelectorAll("nav a,#new").forEach(a=>{
      if(a.hash==="#"+sectionId)a.setAttribute("aria-current","page");
      else a.removeAttribute("aria-current");
    });
    $("#tools-back").hidden=sectionId!=="tools"||path==="tools";
    put($("#host"),"●  Local workspace");
    workspaceActivity(my);
    if(index.building)monitorVerification(index.building.id,my);
    if(!index.models&&path==="agent"){say("Restart the workspace to enable agent tests.");setup();return}
    if(["variation","intervention","decision"].includes(path)){variationPage(id,my,path,base);return}
    if(path==="performance"){await performancePage(id,my,base);return}
    if(path==="welcome" || !path&&!index.runs.length){welcomePage();return}
    if(path==="starter"){await starterPage(id,my);return}
    if(path==="annual"){await annualPage(id,my);return}
    if(path==="metadata"){await metadataPage(id,my);return}
    if(path==="suitability"){await suitabilityPage(id,my,base);return}
    if(path==="questions"){questionLibrary();return}
    if(path==="tools"){specialistTools();return}
    if(path==="discovery" || (path==="new" && ["discovery","procurement"].includes(byId(id)?.kind))){
      if(!index.discovery){
        put(page,html`<h1>Discovery requires a workspace restart</h1><p>This server started before the update.
          Launch the benchmark workspace from the PortalScope checkout.</p>
          <p class="callout"><code>sh tools/serve_discovery.sh --workspace ~/.portalscope/discovery</code></p>`);
        return;
      }
      if(id==="procurement"||byId(id)?.kind==="procurement"){
        if(path==="new" && base==="optimize"){
          const {run}=await api("read",{id});
          if(my!==epoch)return;
          const proposal=run.publisher?.proposals?.find(x=>x.profile===mode);
          if(!proposal){say("This run does not offer that retest.");return}
          procurementSetup(run,proposal);
        }else procurementSetup(byId(id));
        return;
      }
      if(id==="payments"){await paymentStudy(my);return}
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
    if(path==="impact"){impactSetup(my);return}
    if(path==="find-source" || (path==="new" && byId(id)?.kind==="source")){
      const copy=path==="new"?byId(id):null;
      await sourceSetup(copy?.settings.source||id,my,copy);
      return;
    }
    if(path==="run" && byId(id)){
      const match=base&&base!==id&&byId(base)?.state==="finished";
      if(base&&!match)say("The saved baseline is unavailable. Showing this run on its own.");
      if(byId(id).kind==="source")await sourceDetail(id,match?base:"",my);
      else if(byId(id).kind==="procurement")await paymentStudy(my,byId(id),match?base:"");
      else if(byId(id).kind==="discovery")await discoveryDetail(byId(id),match?base:"",my);
      else if(byId(id).kind!=="check")await agentDetail(byId(id),match?base:"",my,null,mode==="models"&&!!match);
      else await detail(id,match?base:"",my,mode==="failures");
      return;
    }
    if(path==="evaluations"){await evaluationPage(id,my,base);return}
    if(path==="guidance")await guidancePage(id,base,my);
    else if(path==="evidence")await evidencePage(id,base,my);
    else if(path==="agent") agentSetup(byId(id),base);
    else if(path==="new"&&byId(id)?.kind==="agent"){
      const copy=byId(id),source=byId(copy.settings.source);
      if(source?.state==="finished")await agentDetail(source,"",my,copy);
      else{draftSite=copy.settings.url;agentSetup();say("The original question set is unavailable. Generate a new set.")}
    }
    else if(path==="new"&&byId(id)?.kind==="questions")agentSetup(byId(id));
    else if(path==="reports"){
      reports();
      if(id&&index.reports.some(r=>r.id===id))await preview({id},true);
      else if(id)say("This saved report is unavailable. Choose another report.");
    }
    else if(path==="compare") compareForm();
    else if(path==="new"){
      const copy=byId(id);
      const full=copy?.kind==="check"&&copy.state==="finished"?(await api("read",{id})).run:copy;
      if(my===epoch)setup(full,base==="select",base==="retest");
    }
    else historyPage();
  }catch(e){if(my===epoch)error(e)}
}
function currentSection(path,id){
  if(["performance","variation","intervention","decision"].includes(path))return "evaluations";
  const kind=byId(id)?.kind;
  if(["tools","discovery","guidance","evidence","impact","find-source"].includes(path)||
      (["run","new"].includes(path)&&["source","discovery","procurement"].includes(kind)))return "tools";
  if(["agent","build","grading","import","questions"].includes(path)||
      (["run","new"].includes(path)&&kind==="questions")||path==="new"&&kind==="agent")return "questions";
  if(["compare","reports","evaluations","new"].includes(path))return path;
  return path==="starter"||path==="welcome"||!path&&!index.runs.length?"welcome":"runs";
}
let activityTimer;
function workspaceActivity(my){
  const bar=$("#activity");
  const libraryVersion=data=>JSON.stringify([
    data.runs.map(r=>[r.id,r.state,r.label,r.pinned,r.complete,r.failedChecks,r.questionCount]),
    data.evaluations,data.reports.map(r=>r.id)
  ]);
  let prior, building=index.building?.id, version=libraryVersion(index);
  function update(data){
    const r=data.runs.find(run=>run.id===data.active);
    if(r){
      if(prior!==r.id){
        put(bar,html`<span class="activity-dot" aria-hidden="true"></span>
          <a href="#${runPath(r)}">Open active run ${short(r.id)} · ${typeName(r)}</a>
          <button id="stop-active" class="right">Stop run</button>`);
        on($("a",bar),()=>{
          go(runPath(r));
          page.tabIndex=-1;page.focus();
        });
        $("#announce").textContent="Active run "+short(r.id);
        const stop=$("#stop-active");
        on(stop,async()=>{
          if(stop.disabled)return;
          if(document.activeElement===stop)$("a",bar).focus();
          stop.disabled=true;
          try{await api("stop",{id:r.id});stop.textContent="Stopping…"}
          catch(e){stop.disabled=false;if(my===epoch)error(e)}
        });
      }
      if(r.state==="stopping"&&!$("#stop-active").disabled){
        $("#stop-active").textContent="Stopping…";
        $("#stop-active").disabled=true;
      }
      bar.hidden=false;
    }else if(prior){
      const done=data.runs.find(run=>run.id===prior);
      bar.hidden=!done;
      if(done){
        const focused=bar.contains(document.activeElement);
        put(bar,html`<a href="#${runPath(done)}">Run ${short(done.id)} · ${label(done.state)} · View results →</a>`);
        $("#announce").textContent="Run "+short(done.id)+" "+label(done.state);
        if(focused)$("a",bar).focus();
      }
    }
    prior=r?.id;
  }
  update(index);
  async function check(){
    if(my!==epoch)return;
    try{
      const data=await workspaceIndex();
      if(my!==epoch)return;
      const changed=version!==libraryVersion(data);
      version=libraryVersion(data);
      index=data;
      update(data);
      if(data.building?.id&&data.building.id!==building)monitorVerification(data.building.id,my);
      building=data.building?.id;
      const opened=$("#dialog-title",modal)?.dataset.snapshot;
      if(modal.open&&opened&&!data.reports.some(r=>r.id===opened)){
        $("#dialog-title",modal).textContent="Report removed from library · Preview copy";
      }
      const list=$("#run-history")||$("#question-library")||$("#report-library")||$("#repeat-history");
      if(list&&changed){
        const refresh=()=>{
          if(my!==epoch)return;
          if(list.contains(document.activeElement)){
            list.onfocusout=()=>setTimeout(refresh,0);
            return;
          }
          list.onfocusout=null;
          if($("#run-history")){refreshLatest();historyRows()}
          else if($("#set-search"))$("#set-search").oninput();
          else if($("#report-library"))reportLibrary(reportRows());
          else refreshRepeats(my);
        };
        refresh();
      }
    }catch(e){
      if(my!==epoch)return;
      error(e);
    }
    if(my===epoch&&(prior||index.attachCLI||building))activityTimer=setTimeout(check,prior?1600:4000);
  }
  if(prior||index.attachCLI||building)activityTimer=setTimeout(check,1600);
}
function questionLibrary(){
  put(page,html`<div class="row"><h1>Question sets</h1><a class="btn primary right" href="#agent">Prepare questions →</a></div>
    <p>Open a set to choose questions, add your own or review trial settings. Opening a set sends no requests to a portal or model.</p>
    <div class="row space"><h2>Saved sets</h2><span id="set-count" role="status" class="tag"></span>
      <input id="set-search" class="right" type="search" placeholder="Find a portal or set" aria-label="Find a portal or question set"></div>
    <div class="panel sub" id="question-library"></div>`);
  const input=$("#set-search");
  input.oninput=()=>{
    const needle=input.value.trim().toLowerCase();
    const rows=sorted().filter(r=>r.kind==="questions");
    const sets=rows.filter(r=>[r.id,r.platform,r.label,site(r),typeName(r)].join(" ").toLowerCase().includes(needle));
    $("#set-count").textContent=sets.length+" of "+rows.length;
    put($("#question-library"),sets.length?sets.map(r=>{
      const origin=byId(r.settings.originRun), used=index.evaluations.filter(e=>e.source===r.id);
      return html`<article class="set-row">
        <div><div class="row"><span class="tag">${r.platform?.toUpperCase()||"Portal"}</span>${runStatus(r)}</div>
          <h3 class="wrap sub"><a href="#run/${r.id}">${display(r)}</a></h3>
          <p class="note">${short(r.id)} · ${date(r.started)}${r.label?" · "+site(r):""}</p></div>
        <div><b>${r.questionCount} question${r.questionCount===1?"":"s"}</b>
          <p class="note">${r.settings.parent?"Revised set":origin?html`<a href="#run/${origin.id}">Source check ${short(origin.id)}</a>`:"Generated set"}</p>
          ${used.map(e=>html`<p class="note"><a href="#evaluations/${e.id}">${e.name}</a></p>`)}</div>
        <a class="btn" href="#run/${r.id}">${r.state==="finished"&&r.questionCount?"Review questions":"Inspect"} →</a></article>`;
    }):html`<p class="empty">${rows.length?"No matching question sets.":"No question sets yet. Prepare questions from a portal or start with a readiness check."}</p>`);
  };
  input.oninput();
}
function specialistTools(){
  const runs=sorted(), scans=runs.filter(r=>r.kind==="check"&&r.state==="finished"&&r.targeted);
  const guidance=runs.filter(r=>r.kind==="agent"&&nativeMode(r.settings.evidence));
  const manual=runs.filter(r=>r.kind==="agent"&&r.state==="finished"&&r.manualCount);
  function tool(key,title,description,links){
    const commands=index.specialists?.[key]||[];
    return html`<article class="tool-entry">
      <h3>${title}</h3><p>${description}</p>
      <div class="row">${links}</div>
      ${commands.length?html`<p class="tool-cli"><span class="cap">CLI</span> ${commands.map(cmd=>html`<code>${cmd}</code>`)}</p>`:""}
    </article>`;
  }
  put(page,html`<h1>Specialist tools</h1>
    <p>Investigate a result, compare agent behavior or prepare a study. Opening a tool starts no trials.</p>
    <div class="tool-layout">
      <section class="panel pad"><div class="k">Experiments</div><h2>Test discovery</h2>
        ${tool("discovery","API discovery","Compare local models on grant questions, starting with a dataset ID.",
          html`<a href="#discovery/new">Set up a comparison →</a>
          ${discoveryRuns().length?html`<a href="#discovery">View results</a>`:""}`)}
        ${tool("procurement","Payments and inspections","Start with a portal and a business question. Track which ledger and operations the agent finds.",
          html`<a href="#discovery/procurement">Set up a test →</a><a href="#discovery/payments">Saved study</a>`)}
        ${tool("source","Source choice","Choose competing tables from a targeted scan and check the source behind an answer.",
          scans.length?html`<label>Targeted scan<select id="source-scan">${options(scans)}</select></label>
            <a id="open-source" href="#find-source/${scans[0].id}">Review sources →</a>`:
            html`<a href="#new">Start a check and choose datasets →</a>`)}
      </section>
      <section class="panel pad"><div class="k">Diagnostics</div><h2>Explore evidence</h2>
        ${tool("guidance","Guidance visibility","See which field instructions agents discovered, received and used.",
          html`<a href="#guidance">${guidance.length?"Open tracked runs":"How to track guidance"} →</a>`)}
        ${tool("evidence","Evidence review","Check claims against recorded portal evidence. Private replies stay hidden until requested.",
          html`${manual.length?html`<a href="#evidence">Review replies →</a>`:""}<a href="#evidence/maximum">Explore a saved example →</a>`)}
        ${tool("impact","Dataset title changes","Compare original and revised titles against an unchanged control using saved source tests.",
          html`<a href="#impact">Review title tests →</a>`)}
      </section>
    </div>
    <section class="panel pad space plan-tools"><div><div class="k">Study plans</div><h2>Review a plan before running it</h2>
      <p class="sub">Check a local JSON file against the available portals, models and limits. Previewing grants no permissions.</p></div>
      <button id="study-import">Preview plan →</button>
    </section>
    <details class="panel pad"><summary>Use these tools from the command line</summary>
      <p class="sub">Run <code>portalscope workspace capabilities</code> to see the available commands. For details, use <code>portalscope workspace COMMAND --help</code>.</p>
      <p class="sub">Study plans · ${index.specialists?.plans.join(" · ")}. ${index.attachCLI?"Use --attach with this workspace.":"Close the dashboard before using this workspace in the CLI, or start the server with --attach-cli."}</p>
    </details>`);
  on($("#study-import"),previewStudy);
  if(scans.length)$("#source-scan").onchange=()=>{$("#open-source").hash="find-source/"+$("#source-scan").value};
}

// A decorative orbital mark. Its tracks illustrate the brand, never a run or score.
function orbit(){
  const rings=Array.from({length:10},(_,i)=>(i+1)*8);
  return html`<svg class="orbit" viewBox="0 0 500 220" fill="none" aria-hidden="true" focusable="false">
    <g stroke="currentColor" opacity=".23">
      ${[136,159,182,207,235].map(r=>html`<circle cx="270" cy="112" r="${r}" stroke-dasharray="${r===159?'1 5':'none'}"/>`)}
      <path d="M12 112h476M270 0v220" stroke-dasharray="3 6"/>
    </g>
    <g transform="translate(270 112) rotate(23)">
      <circle r="93" fill="#0b2441" stroke="currentColor"/>
      <g stroke="currentColor" stroke-width=".8" opacity=".48">
        ${rings.map(a=>html`<ellipse rx="${93*Math.sin(a*Math.PI/180)}" ry="93"/>`)}
        ${[0,...rings,...rings.map(a=>-a)].map(a=>html`<ellipse cy="${90*Math.sin(a*Math.PI/180)}" rx="${93*Math.cos(a*Math.PI/180)}" ry="${23*Math.cos(a*Math.PI/180)}"/>`)}
      </g>
      <circle r="93" stroke="currentColor" stroke-width="2"/>
    </g>
    <g transform="rotate(-19 270 112)" stroke-linecap="round">
      <path d="M194 79C-96 91 79 178 357 149S543 75 356 74" stroke="#929bff" stroke-width="1.6"/>
      <path d="M181 89C-23 110 85 162 341 137S526 81 362 85" stroke="currentColor" stroke-width="2"/>
      ${[[132,136],[400,143],[328,138],[95,95],[456,88]].map(([x,y],i)=>html`<g transform="translate(${x} ${y})">
        <circle r="13" fill="${i%2?'#afacff':'currentColor'}" opacity=".17"/>
        <circle r="5" stroke="#0d223b" stroke-width="2" fill="${i%2?'#c6bcff':'#bafff6'}"/></g>`)}
    </g>
    <path d="M128 18v14m-7-7h14M425 171v16m-8-8h16M67 94v8m-4-4h8" stroke="currentColor"/>
  </svg>`;
}
put($("#login-art"),orbit());

function runIcon(kind){
  const path=kind==="check"?"M3 9V4h5m8 0h5v5m0 6v5h-5M8 20H3v-5m5-3 3 3 5-6":
    kind==="questions"?"M3 4h18v13H9l-5 4v-4H3z M10 8a2 2 0 1 1 3 2l-1 1m0 3h.01":
    kind==="agent"?"M3 8h18v12H3zM12 4v4M8 12v3m8-3v3":"M4 17l5-6 4 3 7-9m-6 0h6v6";
  return html`<svg aria-hidden="true" class="kind-icon kind-${kind}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="${path}"/></svg>`;
}

function coverageLabel(r){return r.diagnostic?"No HTTP response":active(r)?"Coverage in progress":html`${coverage(r)} coverage`}
function latestCheck(){
  // Pinned runs still lead the table. This shortcut always follows start time.
  const r=index.runs.filter(r=>r.kind==="check").sort((a,b)=>b.started.localeCompare(a.started))[0];
  if(!r)return html`<p>Check a portal’s readiness, then test how agents use its data.</p>
    <a class="btn primary sub" href="#new">Check a portal →</a>`;
  const failed=!active(r)&&!r.diagnostic&&r.failedChecks>0;
  return html`<p class="wrap">Latest portal check &nbsp; / &nbsp; <b>${display(r)}</b> · ${runStatus(r)} · ${coverageLabel(r)}</p>
    <div class="row sub"><a class="btn ${failed?'attention':'primary'}" href="#${runPath(r)}${failed?'/failures':''}">${failed?'Review '+amount(r.failedChecks,'failed check'):active(r)?'Follow check':r.diagnostic?'Inspect blocked scan':'Inspect findings'} →</a>
      ${failed?html`<a href="#${runPath(r)}">All findings</a>`:r.failedChecks===0&&!r.diagnostic&&r.state==="finished"&&r.complete?"0 failed checks recorded":!active(r)?"Readiness unknown":""}</div>`;
}
function refreshLatest(){
  const el=$("#latest-check");
  if(!el)return;
  if(el.contains(document.activeElement)){
    el.onfocusout=()=>setTimeout(refreshLatest,0);
    return;
  }
  el.onfocusout=null;
  put(el,latestCheck());
}

function historyPage(){
  put(page,html`<section class="skyline panel">
      ${orbit()}<div class="hero-copy"><div class="k">PortalScope &nbsp; / &nbsp; Workspace</div>
      <h1>Observatory</h1><div id="latest-check">${latestCheck()}</div><a class="btn sub" href="#welcome">Getting started →</a></div>
    </section>
    <div class="row log-tools"><h2>Run history</h2><span id="run-count" class="mut" role="status"></span>
      <input class="right" id="search" type="search" aria-label="Filter by name, target or state" placeholder="Find a run…"><label class="sr" for="run-kind">Run type</label><select id="run-kind">
      <option value="">All runs</option><option value="check">Portal checks</option><option value="questions">Question sets</option>
      <option value="agent">Agent tests</option><option value="discovery">API discovery</option><option value="source">Source choice</option>
      <option value="procurement">Payments and inspections</option></select><a class="btn" href="#agent">New agent test →</a></div><div class="panel scroll" id="run-history"></div>`);
  $("#run-kind").onchange=$("#search").oninput=historyRows; historyRows();
}
function historyOutcome(r){
  if(r.sourceResult)return html`<a href="#${runPath(r)}">${r.sourceResult} →</a>`;
  if(r.kind!=="check"||active(r))return "";
  if(r.diagnostic||r.failedChecks==null||(!r.failedChecks&&(r.state!=="finished"||!r.complete)))return html`<p class="note">Readiness unknown</p>`;
  if(!r.failedChecks)return html`<p class="note">0 failed checks recorded</p>`;
  return html`<p><a class="warn" href="#${runPath(r)}/failures">${r.failedChecks} failed check${r.failedChecks===1?"":"s"} →</a></p>`;
}
function historyRows(){
  const query=($("#search")?.value||"").toLowerCase();
  const kind=$("#run-kind")?.value;
  const runs=sorted().filter(r=>(!kind||kind===r.kind)&&[r.id,r.label,r.state,r.platform,typeName(r),site(r),evaluationLabel(r),...(r.settings.models||[]),...(r.kind==="discovery"?r.settings.models.map(dModel):[])].join(" ").toLowerCase().includes(query));
  if($("#run-count"))$("#run-count").textContent=runs.length+" of "+index.runs.length;
  put($("#run-history"),runs.length?html`<table><thead><tr><th>Run</th><th>Portal</th><th>Started</th><th>State</th><th>Coverage</th><th>Actions</th></tr></thead><tbody>
    ${runs.map(r=>html`<tr><td><div class="run-name">${runIcon(r.kind)}<div><a href="#${runPath(r)}">${r.pinned?html`<span class="pin" aria-label="Pinned">★</span> `:""}${display(r)}</a><p class="note">${typeName(r)} · ${short(r.id)}</p>
        ${evaluationLabel(r)?html`<p class="note wrap">${evaluationLabel(r)}</p>`:""}${decisionLinks(r.id)}</div></div></td>
    <td>${["discovery","procurement"].includes(r.kind)?site(r):r.platform?.toUpperCase()||"—"}<p class="note">${r.label?site(r):""}</p></td><td>${r.kind==="discovery"&&r.imported?"Saved study":date(r.started)}</td>
    <td>${historyOutcome(r)}${runStatus(r)}</td><td>${coverage(r)}</td><td><div class="row"><a href="#${runPath(r)}">Inspect</a>
    ${active(r)?"":html`<a href="#new/${r.id}">Rerun</a>`}</div></td></tr>`)}
    </tbody></table>`:html`<p class="empty">${index.runs.length?"No runs match this filter.":html`<a href="#new">Start a portal check →</a>`}</p>`);
}
function datasetPicker(source, update){
  const selected=new Map();
  const panel=$("#catalogue-pick");
  const inventory=source?.selection, entries=new Map((inventory?.items||[]).map(x=>[x.handle,x]));
  const specs=()=>[...selected].map(([handle,ids])=>handle+(ids.length?":"+ids.join(","):""));
  put(panel,html`<div class="row"><b>Choose datasets</b><span class="right tag on" id="pick-count" aria-live="polite"></span></div>
    <p class="note">${inventory?"Catalogue from "+short(source.id)+" · "+inventory.handles.length+" handles"+(inventory.limited?" · Partial listing.":"."):"Run a portal check to browse its catalogue, or enter a handle below."}
    ${inventory?.limited?"Only visible handles can be selected.":""} Membership is checked again at launch.</p>
    ${inventory?html`<label class="sub"><input type="search" id="catalogue-filter" aria-label="Filter catalogue" placeholder="Find a title or handle"></label>
      <div class="pick-list" id="catalogue-options"></div><p class="note" hidden id="pick-empty">No matching datasets.</p>`:""}
    <div class="row sub"><input class="grow" id="add-handle" maxlength="100" aria-label="Dataset handle" placeholder="DKAN identifier or CKAN package name">
      <button type="button" id="add-dataset">Add handle</button></div>
    <div id="chosen"></div><p class="note">Leave resource IDs empty to check the first three, or select up to three per dataset.</p>`);
  function draw(){
    $("#pick-count").textContent=selected.size+" / 20 selected";
    for(const box of panel.querySelectorAll("[data-pick]")){
      box.checked=selected.has(box.value);
      box.disabled=!box.checked&&selected.size>=20;
    }
    put($("#chosen"),html`${[...selected].map(([handle,ids],n)=>{
      const item=entries.get(handle);
      return html`<div class="chosen-item"><div class="row"><b class="wrap">${n+1}. ${handle}</b>
        <button type="button" class="link right" data-remove-pick="${handle}">Remove</button></div>
        ${item?.resources.length?html`<details><summary>Resource IDs · ${ids.length?ids.length+" selected":"Default order"} · ${item.resources.length} available</summary>
          ${item.resources.map((id,i)=>html`<label class="pick-option"><input type="checkbox" data-resource="${handle}" value="${id}" ${ids.includes(id)?"checked":""} ${ids.length>=3&&!ids.includes(id)?"disabled":""}>
            <span class="wrap">${item.labels?.[i]||"Resource "+(i+1)}<small class="mono">${id}</small></span></label>`)}
          </details>`:html`<label class="note">Optional resource IDs, comma-separated<input data-ids="${handle}" value="${ids.join(",")}" maxlength="302"></label>`}
        </div>`;
    })}`);
    for(const b of panel.querySelectorAll("[data-remove-pick]"))on(b,()=>{selected.delete(b.dataset.removePick);draw()});
    update();
  }
  function add(value){
    const handle=value.trim();
    if(!/^[a-zA-Z0-9][a-zA-Z0-9._-]{0,99}$/.test(handle)||handle.includes(".."))throw Error("Enter one catalogue handle.");
    if(!selected.has(handle)&&selected.size===20)throw Error("Select up to 20 datasets.");
    if(!selected.has(handle))selected.set(handle,[]);
    draw();
  }
  on($("#add-dataset"),()=>{add($("#add-handle").value);$("#add-handle").value=""});
  $("#add-handle").onkeydown=e=>{if(e.key==="Enter"){e.preventDefault();$("#add-dataset").click()}};
  if(inventory){
    put($("#catalogue-options"),html`${inventory.handles.map(h=>html`<label class="pick-option"><input type="checkbox" value="${h}" data-pick>
      <span class="wrap">${(Object.hasOwn(inventory.titles,h)?inventory.titles[h]:"")||h}${(Object.hasOwn(inventory.titles,h)?inventory.titles[h]:"")?html`<small class="mono">${h}</small>`:""}</span></label>`)}`);
    $("#catalogue-filter").oninput=e=>{
      const term=e.target.value.trim().toLowerCase();
      let count=0;
      for(const row of panel.querySelectorAll(".pick-list label")){
        row.hidden=!row.textContent.toLowerCase().includes(term);
        if(!row.hidden)count++;
      }
      $("#pick-empty").hidden=count>0;
    };
    $("#catalogue-filter").onkeydown=e=>{if(e.key==="Enter")e.preventDefault()};
    if(inventory.targeted)for(const item of inventory.items)selected.set(item.handle,item.selected.slice());
  }
  panel.onchange=e=>{
    const box=e.target;
    if(box.hasAttribute("data-pick")){
      if(box.checked)selected.set(box.value,[]);else selected.delete(box.value);
      draw();
    }else if(box.dataset.resource){
      const name=box.dataset.resource, keys=selected.get(name), parent=box.closest("details");
      selected.set(name,box.checked?[...keys,box.value]:keys.filter(k=>k!==box.value));
      parent.querySelector("summary").textContent="Resource IDs · "+(selected.get(name).length||"Default")+" selected";
      for(const b of parent.querySelectorAll("input"))b.disabled=!b.checked&&selected.get(name).length>=3;
      update();
    }
  };
  $("#chosen").oninput=e=>{
    const box=e.target;
    if(box.dataset.ids){
      const ids=box.value.trim();
      selected.set(box.dataset.ids,ids?ids.split(",").map(x=>x.trim()):[]);
    }
  };
  draw();
  return specs;
}

function setup(copy,selecting=false,retest=false){
  const draft=retest&&fitDraft?.id===copy?.id?fitDraft:null;
  if(draft)fitDraft=null;
  const s=copy?.settings || {url:index.sites.length===1?index.sites[0]:"",sample:5,budget:60,interval:1};
  let launch=nonce();
  put(page,html`${heading(copy?"Rerun "+short(copy.id):"New run")}
    <section class="skyline compact panel">${orbit()}<div class="hero-copy"><h1>Check a portal</h1>
      <p>Find out what agents can reach before testing how they answer.</p>
      <div class="row sub"><a id="agent-setup" class="btn" href="#agent">Set up an agent test →</a>
      <a href="#starter">Try the example</a></div></div></section>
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
        <label class="sub"><input type="checkbox" id="targeted">Choose specific datasets</label>
        <div id="catalogue-pick" hidden></div>
        <div class="options">
          <label>Datasets<input type="number" required id="sample" min="1" max="20" value="${s.sample}"></label>
          <label>Request limit<input type="number" required id="budget" min="1" max="200" value="${s.budget}"></label>
          <label>Interval (seconds)<input type="number" required id="interval" min="0" max="30" value="${s.interval}"></label>
        </div>
      </section>
      <section class="panel pad preview"><h2>Run preview</h2><div class="line"></div><div id="preview"></div>
      <div class="row space"><a href="#runs">History</a><button class="primary right" id="start">Start portal checks →</button></div></section>
    </form>
    ${index.runs.length?html`<div class="row space"><h2>Recent runs</h2><a class="right" href="#runs">All runs →</a></div><div class="panel scroll sub" id="run-history"></div>`:""}`);
  const target=$("#target"), baseline=$("#baseline"), reuse=$("#reuse"), sample=$("#sample");
  const targeted=$("#targeted");
  let specs=()=>[];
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
    const size=targeted.checked?specs().length:reuse.checked?base?.sample?.size:+sample.value;
    if(targeted.checked)sample.value=size||1;
    sample.disabled=reuse.checked||targeted.checked;
    $("#catalogue-pick").hidden=!targeted.checked;
    target.readOnly=targeted.checked&&!!copy?.selection;
    for(const button of page.querySelectorAll("[data-site]"))button.disabled=target.readOnly;
    const pace=+$("#interval").value, budget=+$("#budget").value;
    $("#start").textContent=base?"Start portal retest →":"Start portal checks →";
    put($("#preview"),html`${kv("Platform","Auto-detect")}${kv("Requests per origin","Up to "+budget)}
      ${kv("Minimum interval",pace+" s")}${kv("Sample",reuse.checked?size+" from "+short(base.id):(targeted.checked?"":"Up to ")+size+(size===1?" dataset":" datasets"))}
      ${targeted.checked?html`<div class="pick-summary"><span class="cap">Targeted scan · ${size}</span>
        ${size?specs().map(x=>html`<p class="mono">${x}</p>`):html`<p class="warn">Choose at least one dataset.</p>`}</div>`:""}
      ${kv("External providers","None")}
      ${base?html`<div class="callout" id="scan-match"><b>Retest against ${short(base.id)}</b>
        <p>${reuse.checked?(base.targeted?"Reuse the selected datasets and resource IDs.":"Reuse the saved sample and distribution selection."):
          "The selection can change. Check coverage before interpreting differences."}</p>
        ${reuse.checked&&base.id===copy?.id&&copy.selection?.targeted?html`<details><summary>Review resource IDs</summary>
          ${copy.selection.items.map(x=>html`<p class="mono">${x.handle} · ${x.selected.join(", ")||"None"}</p>`)}</details>`:""}
        </div>`:""}
      ${copy?html`<p class="note">${[["url",target.value],["budget",budget],["sample",size],["interval",pace]].filter(([k,v])=>s[k]!==v).map(([k])=>label(k)+" changed. ")}</p>`:""}
      ${budget<20+4*size?html`<p class="warn">Some checks may exceed this request limit.</p>`:""}
      <div class="callout"><b>${policy}</b><p>${local?"Only this origin is approved for this run.":"Private addresses require an exact --local registration at startup."} Robots rules apply. Non-loopback requests are at least one second apart.</p></div>
      `);
  }
  function choose(){
    const base=byId(baseline.value);
    reuse.disabled=!base?.sample?.size;
    reuse.checked=!reuse.disabled&&!targeted.checked; update();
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
  targeted.checked=selecting;
  if(selecting&&!copy?.selection)throw Error("Run a new scan to browse the catalogue.");
  specs=datasetPicker(copy,update);
  reuse.onchange=()=>{if(reuse.checked)targeted.checked=false;update()};
  targeted.onchange=()=>{if(targeted.checked)reuse.checked=false;update()};
  targets(); if($("#run-history"))historyRows();
  function scanOptions(){
    if(targeted.checked&&$("#add-handle").value.trim())throw Error("Add or clear the pending handle before starting.");
    if(targeted.checked&&!specs().length)throw Error("Select at least one dataset.");
    if(targeted.checked&&copy?.selection&&normalize(target.value)!==normalize(copy.settings.url))throw Error("Use the original portal for these selections.");
    return {baseline:baseline.value,reuse:reuse.checked,
      ...(targeted.checked?{datasets:specs()}:{sample:reuse.checked?byId(baseline.value).sample.size:+sample.value}),
      budget:+$("#budget").value,interval:+$("#interval").value};
  }
  planButton($("#start"),()=>({target:target.value.trim(),step:{op:"scan",...scanOptions()}}));
  form($("#setup"),async()=>{
    $("#start").disabled=true; say();
    try{
      const result=await api("start",{nonce:launch,url:target.value.trim(),...scanOptions()});
      if(draft&&reuse.checked&&baseline.value===draft.id)fitDraft={...draft,repeat:result.id};
      go("run/"+result.id+"/"+baseline.value);
    }catch(e){if(!(e instanceof TypeError))launch=nonce();throw e}
    finally{if($("#start"))$("#start").disabled=false}
  });
}
function compareForm(){
  const rows=sorted().filter(r=>r.kind!=="questions"), ready=rows.filter(r=>r.state==="finished"&&rows.some(other=>other.id!==r.id&&other.kind===r.kind));
  put(page,html`<div class="row"><h1>Compare runs</h1><a class="btn right" href="#tools">Specialist comparisons →</a></div><p>Choose a saved baseline and a second run. Different sites can be inspected side by side.</p>
    ${ready.length && rows.length>1?html`<form id="pair" class="panel pad space">
      <label>Baseline<select id="left">${options(ready)}</select></label>
      <label class="space">Compare with<select id="right">${options(rows)}</select></label>
      <button class="primary space">Compare findings →</button>
      <button type="button" class="space" id="compare-models" hidden>Compare models →</button>
      <p id="model-note" class="note" hidden>Compare different local models on the same portal. Only shared graded attempts count.</p></form>`:html`<p class="empty">You need two runs, including a finished baseline. <a href="#new">Start a check →</a></p>`}`);
  if(!$("#pair"))return;
  $("#left").value=(ready.find(r=>r.pinned)||ready.at(-1)).id;
  function modelChoice(){
    const enabled=canCompareModels(byId($("#left").value),byId($("#right").value));
    $("#compare-models").hidden=$("#model-note").hidden=!enabled;
  }
  $("#right").onchange=modelChoice;
  $("#compare-models").onclick=()=>go("run/"+$("#right").value+"/"+$("#left").value+"/models");
  function peers(){
    const base=byId($("#left").value);
    put($("#right"),options(rows.filter(r=>r.id!==base.id&&r.kind===base.kind)));
    modelChoice();
    $("#pair button").textContent=["discovery","procurement"].includes(base.kind)?"Compare discovery trials →":base.kind==="agent"?"Compare agent trials →":"Compare findings →";
  }
  $("#left").onchange=peers;peers();
  form($("#pair"),()=>{
    if($("#right").value===$("#left").value)throw Error("Choose two different runs.");
    go("run/"+$("#right").value+"/"+$("#left").value);
  });
}
async function detail(id,baseline,my,failures=false){
  const row=byId(id);
  const state=current={id,baseline,tab:"Findings",filter:"All",layer:0,query:"",key:null,seq:0,follow:true};
  put(page,html`<div class="row">${heading(short(id)+" / Portal checks")}<span id="state"></span></div>
    <div class="row scan-heading"><h1 class="wrap">${display(row)}</h1><div class="row right" id="actions"></div></div>
    <div class="row"><span class="mono mut wrap">${row.label?site(row):date(row.started)}</span>
      <select class="right short" id="base" aria-label="Baseline"><option value="">No baseline</option>${options(sorted().filter(r=>r.kind==="check"&&r.state==="finished"&&r.id!==id))}</select><span class="mut" id="context"></span>${row.imported?html`<span class="tag">Read-only CLI import</span>`:html`<button id="edit" class="link">Name or pin run</button>`}</div>
    ${relatedWork(row)}
    <section class="panel space readiness" aria-label="Portal readiness">
      <div class="status" id="stats"></div>
      <div id="layer-map" role="group" aria-label="Show findings by layer">
        ${layers.map((_,i)=>html`<button type="button" data-layer="${i}" aria-controls="work"></button>`)}
      </div>
    </section><div id="warning"></div>
    <div id="fit-entry"></div>
    <div class="scan-actions"><div id="publisher-scan"></div><div id="selection"></div></div>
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
  for(const button of $("#layer-map").querySelectorAll("button"))on(button,()=>{
    state.layer=Number(button.dataset.layer);
    state.query=$("#filter").value="";
    state.filter="All";
    $("#layer").value=button.dataset.layer;
    switchTab("Findings");
    const target=$("#rows tr.active button")||$("#layer");
    target.focus({preventScroll:true});
    $("#work").scrollIntoView({block:"nearest"});
    target.scrollIntoView({block:"nearest"});
  });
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
          if(last)$("#announce").textContent=data.run.diagnostic?"Scan blocked":"Run "+data.run.state;
          setActions(data.run);
          const sel=data.run.selection, meta=data.delta?.metadata;
          if(data.run.state==="finished"&&!data.run.diagnostic)put($("#fit-entry"),html`
            <div class="row panel pad space"><div><h3>Dataset suitability</h3>
            <p>${sel?.suitability?"Check format, access and freshness against a user’s needs.":"Run a fresh check to capture resource evidence."}</p></div>
            <a class="btn right" id="open-fit" href="#suitability/${id}/${baseline||""}">Check suitability →</a></div>
            ${sel?.targeted?html`<div id="search-history"></div><div class="row panel pad space"><div><h3>Search terminology</h3>
              <p>Compare a search with the dataset description and plan one reversible edit.</p></div>
              <a class="btn right" id="open-metadata" href="#metadata/${id}">Review wording →</a></div>
              <div class="row panel pad space"><div><h3>Annual counts</h3>
              <p>Check public monthly counts and review a one-row summary proposal.</p></div>
              <a class="btn right" id="open-annual" href="#annual/${id}">Review counts →</a></div>`:""}`);
          if(sel?.targeted&&$("#search-history"))searchHistory($("#search-history"),id);
          if(sel)put($("#selection"),html`<details class="panel pad space selection" ${meta?"open":""}>
            <summary>Choose datasets${sel.targeted?" & review selection":""} · ${amount(sel.handles.length,"handle")}${sel.limited?" · Partial":""}</summary>
            <div class="row sub">
            <a class="btn right" id="select-datasets" href="#new/${id}/select">Choose datasets →</a>
            ${sel.targeted?html`<a class="btn" id="use-datasets" href="#agent/${id}">Generate targeted questions →</a>
              <a class="btn" id="find-source" href="#find-source/${id}">Test source choice →</a>`:""}</div>
            ${meta?html`<p class="sub">Bounded metadata differed for ${meta.changed} of ${meta.datasets} datasets. Modification time differed for ${meta.modified}. Rows, schema and URLs were not compared.</p>
            <p class="note">${Object.entries(meta.fields).map(([key,n])=>label(key)+" "+n).join(" · ")}</p>`:""}
            ${sel.targeted?html`<details><summary>Selection receipt · ${amount(sel.items.length,"dataset")}</summary>
            <p class="note">Bounded metadata only · ${sel.version}. Name or pin this run to reuse the selection.</p>
            ${sel.items.map(x=>html`<div class="chosen-item"><b class="wrap">${x.handle}</b>
            <p class="mono">ID ${x.key}</p><p>Selected resources · ${x.selected.join(", ")||"None"}</p>
            <p class="mono">Metadata · ${x.metadata}</p></div>`)}</details>`:""}</details>`);
          const advice=data.run.publisher;
          if(advice){
            put($("#publisher-scan"),html`<details class="panel pad space publisher"><summary>Publisher fixes · ${amount(advice.actions.length,"change")} · ${amount(advice.review?.length||0,"review flag")}</summary>
              <p>${advice.message}</p>
              ${advice.suitability?html`<a id="publisher-fit" href="#suitability/${id}/${baseline||""}">Verify a fix against resource requirements →</a>`:""}
              <p class="note">Test discovery separately. <a href="#impact">Review matched title tests →</a></p>
              ${[...advice.actions,...(advice.review||[])].map((x,i)=>html`<div class="pub-action"><div><span class="k">${i+1} / ${x.items?"Review":"Fix"} · ${x.check} · ${x.proof}</span>
                <h3>${x.title}</h3><p>${x.action}</p>
                ${x.items?html`<p class="mono">Affected records · ${x.items.map(n=>data.run.view.rows.find(f=>f.id===x.check).items[n-1].key).join(", ")}</p>`:""}
              </div><button data-proof="${x.check}">Inspect finding →</button></div>`)}
              </details>`);
            for(const button of document.querySelectorAll("[data-proof]"))on(button,()=>{
              $("#filter").value="";$("#layer").value="0";
              Object.assign(state,{query:"",filter:"All",layer:0});
              switchTab("Findings",button.dataset.proof);
              $("#inspector").focus();
            });
          }
        }
        if(failures&&!last&&data.run.failedChecks){
          state.filter="Failed";
          choose(data.run.view.rows.find(x=>x.status==="fail").id);
          $("#inspector").focus();
        }else redraw();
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
    <a class="btn" href="#new/${r.id}">${r.state==="finished"?"Retest portal":"Rerun"}</a>
    ${r.state==="finished"&&!r.diagnostic?html`<a class="btn primary" href="#agent/${r.id}">Test with an agent →</a>`:""}<button id="report">Generate report</button>`);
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
// Each bar represents recorded top-level findings. Item gaps remain separate.
function showLayers(rows,blocked){
  const map=$("#layer-map");
  for(const button of map.querySelectorAll("button")){
    const layer=Number(button.dataset.layer);
    const group=blocked?[]:rows.filter(f=>!layer||f.layer===layer);
    const passed=group.filter(f=>f.status==="pass").length;
    const failed=group.filter(f=>f.status==="fail").length;
    const other=[...new Set(group.map(f=>f.status||"pending").filter(s=>!["pass","fail"].includes(s)))];
    const gaps=group.some(f=>f.items?.some(i=>["refused","not-tested"].includes(i.status)));
    button.setAttribute("aria-pressed",current.tab==="Findings"&&current.layer===layer);
    const contents=html`<span class="layer-label">${layers[layer]}<span>${group.length||"—"}</span></span>
      <span class="segments" aria-hidden="true">${group.map(f=>html`<span class="${f.status}"></span>`)}</span>
      <span class="layer-values">${group.length?html`<i>${passed} passed</i> <span class="${failed?'warn':''}">${failed} failed</span>
        ${other.map(s=>html`<span>${group.filter(f=>(f.status||"pending")===s).length} ${label(s).toLowerCase()}</span>`)}
        ${gaps?html`<span>Item coverage gaps</span>`:""}`:blocked?"Unknown":active(current.data.run)?"Waiting…":"No findings"}</span>`;
    if(button.cached!==contents.value){
      put(button,contents);
      button.cached=contents.value;
    }
  }
}

function recordedFindings(run,rows){
  const failed=rows.filter(f=>f.status==="fail").length;
  const partial=run.state!=="finished"||!run.complete;
  if(run.diagnostic||!rows.length||(partial&&!failed))return "Readiness unknown";
  return html`<span class="${failed?'warn':''}">${failed} of ${rows.length} checks failed${partial?" · Partial coverage":""}</span>`;
}

function redraw(){
  const s=current;
  if(!s?.data)return;
  const {run:r,before,delta}=s.data, v=r.view||{}, sample=v.sample, live=active(r);
  const rows=v.rows||[], prior=before?.view?.rows||[], old=new Map(prior.map(f=>[f.id,f]));
  const changes=delta?.changes||{}, changed=Object.values(changes).filter(x=>x.kind==="changed").length;
  showLayers(rows,!!r.diagnostic);
  const age=live?Math.max(0,Math.floor((Date.now()-Date.parse(r.started))/1000)):r.elapsed;
  put($("#state"),html`<span class="tag">${runStatus(r)}</span>`);
  put($("#context"),html`${v.platform?.toUpperCase()||"Portal checks"} · <span id="elapsed">${age===null?date(r.started):age+" s"}</span> · ${coverageLabel(r)}`);
  const events=r.events, latest=events.at(-1);
  const outcome=recordedFindings(r,rows);
  put($("#stats"),html`${metric(live?"Current activity":"Recorded findings",live?(r.activity||latest?.text||"Starting…"):outcome)}
    ${metric("Requests sent",v.requests==null?"Not recorded":v.requests+" of "+r.settings.budget+" allowed")}
    ${before?metric("Versus baseline",delta?.paired?changed+" changed · "+delta.unchanged+" same":live?"Awaiting match":"Side by side"):""}
    ${metric("Sample coverage",sample?sample.found+" of "+sample.size+" located":"No sample")}`);
  const notes=[r.error,r.diagnostic?.message,before?.diagnostic?"Baseline · "+before.diagnostic.message:"",...(delta?.notes||[])].filter(Boolean);
  if(v.waived || before?.view?.waived)notes.push("Includes API requests made despite robots rules.");
  if(before?.view?.complete===false&&v.complete===false&&!live){
    for(const phrase of ["the first run is incomplete","the second run is incomplete"]){
      const pos=notes.indexOf(phrase); if(pos!==-1)notes.splice(pos,1);
    }
    notes.push("Both runs have incomplete coverage");
  }
  if(!live&&!r.diagnostic&&v.complete===false&&!before)notes.push("Some items were refused or untested. Inspect coverage below.");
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
    const linkCount=record=>typeof record?.evidence?.links==="number"?countLabel(record.evidence.links,"link"):status(record?.status||"absent");
    const matched=x.diff?.kind==="changed"?x.diff.items:[];
    const seen=new Map((prev?.items||[]).filter(i=>matched.includes(i.key)).map(i=>[i.key,i]));
    const fix=r.publisher?.actions?.find(action=>action.check===f.id);
    detail=html`<div class="row">${section("Evidence / "+layers[f.layer])}<span class="tag right">${status(f.status||(active(r)?"pending":"not run"))}</span></div><h2 class="sub">${x.name}</h2><code class="mut">${x.key}</code>
      ${before?html`<div class="metrics"><section>${section("Baseline")}<h2>${linkCheck?linkCount(prev):status(prev?.status||"absent")}</h2></section>
        <section>${section(active(r)?"Now":"After")}<h2>${linkCheck?linkCount(f):status(f.status||(active(r)?"pending":"not run"))}</h2></section></div>
        <p class="note warn">${x.diff?.why}</p><details><summary>Baseline evidence</summary>
        <p>${prev?.summary||"Check absent from baseline."}</p>
        ${Object.entries(prev?.evidence||{}).map(([k,v])=>kv(label(k.replaceAll("_"," ")),String(v)))}
        ${(prev?.items||[]).map(i=>html`<p class="note">${label(i.status)} · ${i.key} · ${i.detail}</p>`)}
        ${(prev?.requests||[]).map(n=>requestBox(before,n))}</details>`:""}
      <p class="space">${f.summary||"No result available yet."}</p>
      ${f.reason?html`<p class="note warn">${label(f.reason)}</p>`:""}
      ${fix?html`<div class="callout"><b>${fix.title}</b><p>${fix.action}</p></div>`:""}
      ${linkCheck&&f.evidence.first_target?kv("First link",f.evidence.first_target):""}
      ${evidence.length?html`<details><summary>Check metadata</summary>
        ${evidence.map(([k,v])=>kv(label(k.replaceAll("_"," ")),String(v)))}</details>`:""}
      ${links.length?html`<div class="space">${section("Related requests")}</div>
        ${links.map(n=>requestBox(r,n,true))}`:""}
      ${items.length?html`<div class="line"></div>${section("Affected items")}
        ${items.map(i=>html`<details><summary class="wrap">${seen.has(i.key)&&seen.get(i.key).status!==i.status?label(seen.get(i.key).status)+" → ":""}${label(i.status)} · ${i.key}</summary>
        <p>${i.detail||i.reason||i.status}</p>${seen.has(i.key)?html`<p>Before · ${seen.get(i.key).detail||seen.get(i.key).status}</p>`:""}</details>`)}
        ${f.omitted?html`<p>${f.omitted} items omitted.</p>`:""}`:""}
      ${f.id==="access.api-link"?html`<p class="callout">This check measures whether clients can discover the API from the checked page. A separate agent test can measure whether a model follows the link.</p>`:""}
      ${r.state==="finished"&&!r.diagnostic&&f.id?html`<a class="btn space" href="#agent/${r.id}/${f.id}">Test with an agent →</a>`:""}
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
const decisionTitles={"within-limits":"Within limits",regression:"Regression",insufficient:"Insufficient coverage",incompatible:"Incompatible results"};
function countLabel(n,one,many=one+"s"){return n+" "+(n===1?one:many)}
const limitsText=c=>"Min. "+c.min_coverage+"% coverage · "+countLabel(c.max_losses,"loss","losses")+" allowed";
const savedDecisions=id=>index.reports.filter(r=>r.check?.repeat===id);
function evaluationLabel(r){
  const named=index.evaluations?.find(e=>e.id===r.evaluationRun);
  const baseline=index.evaluations?.find(e=>e.baseline===r.id);
  return [named?repeatName(r)+" · "+named.name:r.evaluationRun?"Retired evaluation · Repeat":"",
    baseline?"Baseline · "+baseline.name:""].filter(Boolean).join(" · ");
}
function decisionLinks(id){
  return savedDecisions(id).map(r=>html`<a class="decision-link" href="#reports/${r.id}">
    <b class="${r.check.decision==="within-limits"?"good":"warn"}">${decisionTitles[r.check.decision]}</b>
    <span>${limitsText(r.check)}${r.check.retired?" · Retired":""} ↗</span></a>`);
}
function reportLabel(r){
  const c=r.check;
  if(!c)return [r.title,reportEvaluation(r)?.name].filter(Boolean).join(" · ");
  const evaluation=index.evaluations.find(e=>e.id===c.evaluation);
  return [c.platform,c.runner,c.retired?"Retired evaluation":evaluation?.name||"Evaluation"].join(" · ");
}
function reportCard(r){
  const evaluation=reportEvaluation(r), c=r.check, archived=!c&&r.title==="Regression check";
  const pair=c&&byId(c.baseline)?.state==="finished"&&byId(c.repeat)?.state==="finished";
  return html`<article class="report-card">
    <div><div class="row"><h3>${r.title}</h3>
      ${c?html`<span class="tag ${c.decision==="within-limits"?"on":"warn"}">${decisionTitles[c.decision]}</span>`:""}</div>
      ${c?html`<p class="sub">${reportLabel(r)}</p><p class="limits">${limitsText(c)}</p>`:""}
      ${evaluation?html`<p class="wrap"><a href="#evaluations/${evaluation.id}">${evaluation.name} →</a></p>`:""}
      ${archived?html`<p>Decision details unavailable in this listing. Open the saved report.</p>`:""}
      <p class="note mono">${r.created} · ${r.id}</p></div>
    <div class="report-sources">${r.sources.length>4?html`<p>${r.sources.length} source tests</p>`:r.sources.map((id,i)=>html`
      <p>${evaluation?sourceName(r,i):c?(i?"Repeat":"Baseline"):"Source"} ${byId(id)?html`<a href="#run/${id}">${short(id)}</a>`:short(id)+" unavailable"}</p>`)}
      ${r.sources.length>4&&r.missingSources?.length?html`<p class="warn">Source unavailable</p>`:""}
      ${pair?html`<a href="#run/${c.repeat}/${c.baseline}">Inspect attempts →</a>`:""}</div>
    <div class="row"><button aria-label="Open report ${r.id}" data-report="${r.id}">Open report</button>
      <button class="link" aria-label="Delete report ${r.id}" data-delete="${r.id}">Delete</button></div>
  </article>`;
}
function reportLibrary(rows){
  const search=$("#report-filter"),decision=$("#report-decision");
  function displayRows(){
    const query=search.value.trim().toLowerCase();
    const filtered=rows.filter(r=>(!decision.value||r.check?.decision===decision.value||
      (decision.value==="decision-report"&&r.title==="Decision report"))&&
      [r.title,reportLabel(r),r.id,...r.sources,r.created,r.check&&limitsText(r.check)].join(" ").toLowerCase().includes(query));
    $("#report-count").textContent=filtered.length+" of "+rows.length;
    put($("#report-library"),filtered.length?filtered.map(reportCard):html`<p class="empty">${rows.length?"No matching reports.":"No reports saved yet."}</p>`);
    page.querySelectorAll("[data-report]").forEach(b=>on(b,()=>preview({id:b.dataset.report},true)));
    page.querySelectorAll("[data-delete]").forEach(b=>on(b,async()=>{
      if(confirm("Delete this report? Source runs will remain.")){await api("deleteReport",{id:b.dataset.delete});go("reports")}
    }));
  }
  search.oninput=decision.onchange=displayRows;
  displayRows();
}
function reportRows(){return [...index.reports].sort((a,b)=>b.created.localeCompare(a.created))}
function reports(){
  const rows=reportRows();
  const ready=sorted().filter(r=>r.state==="finished"&&r.kind!=="questions");
  put(page,html`<div class="row"><h1>Reports</h1><a class="btn right" href="#evaluations">Decision reports in Evaluations →</a><a class="btn" href="#impact">Review title tests →</a></div><p>Generate a report from a finished run or comparison. Reports omit site addresses, raw evidence and run labels.</p>
    ${ready.length?html`<details class="panel pad" ${rows.length?"":"open"}><summary>New report from a finished run</summary><form id="report-form" class="space"><label>Finished run<select id="report-run">${options(ready)}</select></label>
      <label>Baseline<select id="report-base"></select></label>
      <button class="primary">Preview report →</button></form></details>`:html`<a href="#new">Start a portal check →</a>`}
    <div class="row space report-controls"><h2>Saved reports</h2><span class="tag" id="report-count" role="status"></span>
      <input type="search" class="right" id="report-filter" placeholder="Find a report or run" aria-label="Find reports by evaluation, platform, limits or ID">
      <select id="report-decision" aria-label="Filter by report type or regression result"><option value="">All reports</option>
        <option value="decision-report">Decision reports</option>
        <optgroup label="Standalone regression checks only">
        ${Object.entries(decisionTitles).map(([key,text])=>html`<option value="${key}">${text}</option>`)}</optgroup></select></div>
    <div class="panel sub" id="report-library"></div>`);
  if(ready.length){
    const run=$("#report-run"), base=$("#report-base");
    run.onchange=()=>{
      const picked=byId(run.value);
      const choices=ready.filter(r=>r.kind===picked.kind&&r.id!==picked.id);
      put(base,html`<option value="">Single run</option>${options(choices)}`);
      base.value=choices.find(r=>r.id===picked.settings.baseline)?.id||"";
      base.disabled=!choices.length;
      base.onchange();
    };
    base.onchange=()=>{
      $("#report-form button").textContent=base.value&&canCompareModels(byId(base.value),byId(run.value))?
        "Preview model comparison →":"Preview report →";
    };
    run.onchange();
    form($("#report-form"),()=>preview({id:run.value,baseline:base.value,
      models:!!base.value&&canCompareModels(byId(base.value),byId(run.value))}));
  }
  reportLibrary(rows);
}
// Match the blocks emitted by reports.py. All report text stays escaped.
function reportBody(markdown){
  const blocks=[];
  let items=[], next=false;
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
    else if(line==="## Next test"&&!next){
      next=true;
      blocks.push(html`<h4 tabindex="-1" id="next-test">Next test</h4>`);
    }else if(line.startsWith("## ")) blocks.push(html`<h4>${line.slice(3)}</h4>`);
    else if(line.startsWith("### ")) blocks.push(html`<h5>${line.slice(4)}</h5>`);
    else blocks.push(html`<p>${line}</p>`);
  }
  endList();
  return html`${next?html`<button type="button" class="link sub" id="jump-next">Jump to next test ↓</button>`:""}<article class="report-body">${blocks}</article>`;
}
async function preview(params,saved=false){
  const my=epoch, result=await api(saved?"report":"preview",params);
  if(my!==epoch)return;
  show(html`<h2 id="dialog-title">${saved?"Saved report":"Report preview"}</h2><p class="sub">Download HTML and use Print to save a PDF. No site addresses or raw responses are included.</p>
    <div class="row space">${saved?"":html`<button class="primary" id="save">Save report</button>`}
      <button id="html">Printable HTML ↓</button><button id="md">Markdown ↓</button></div>
    ${saved?reportPath(params.id,result.markdown):""}
    ${reportBody(result.markdown)}`);
  if($("#jump-next",modal))on($("#jump-next",modal),()=>{
    $("#next-test",modal).focus();
    $("#next-test",modal).scrollIntoView({block:"center"});
  });
  if(saved)$("#dialog-title",modal).dataset.snapshot=params.id;
  if(!saved)on($("#save"),async()=>{
    const button=$("#save");
    if(button.disabled)return;
    button.disabled=true;
    try{
      await api("preview",{...params,persist:true});
      go("reports");
    }finally{button.disabled=false}
  });
  function download(text,type,ext){
    const a=document.createElement("a");
    a.href=URL.createObjectURL(new Blob([text],{type}));a.download="portalscope-"+params.id+"."+ext;
    a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000);
  }
  on($("#html"),()=>download(result.html,"text/html","html"));
  on($("#md"),()=>download(result.markdown,"text/markdown","md"));
}

// Study recipes can contain operator text and target IDs. Grants and consent stay local.
function planButton(anchor,request){
  const button=document.createElement("button");
  button.type="button";button.textContent="Study plan";button.className="study-open";
  anchor.after(button);
  on(button,async()=>{
    const data=request();
    if(data)renderPlan(await api("studyPlan",data));
  });
  return button;
}
function renderPlan({plan,preview}){
  const target=plan.steps.some(x=>["scan","questions"].includes(x.op));
  const command='portalscope workspace plan study.json'+(target?' --target "$SITE"':'')+' --workspace "$WORKSPACE"'+(index.attachCLI?' --attach':'');
  show(html`<h2 id="dialog-title">Study plan</h2>
    <p class="note">Preview only. No requests were sent. This file excludes site grants, keys and consent.</p>
    ${preview?html`<div class="callout">${preview.bounds.map(b=>html`<p>Step ${b.step} · ${b.maximum?"up to ":""}${b.trials} trials</p>
      ${b.mcp?html`<p>Local MCP · ${b.mcp.profile} · ${b.mcp.transport} · up to ${b.mcp.calls} tool calls and ${b.mcp.requests} protocol requests</p>
        <p class="note">Permitted · ${b.mcp.operations.join(" · ")}</p>`:""}
      ${plan.steps[b.step-1]?.op==="find-source"?kv("Source method",(plan.steps[b.step-1].method||"text")+" · "+b.protocol):""}
      <p class="note">Up to ${b.max_model_requests} model requests · ${b.reply_tokens} tokens per reply ·
      ${b.model_seconds?b.model_seconds+" s model deadline":b.synthetic?b.trial_seconds+" s per trial · "+b.call_seconds+" s per call":b.run_seconds+" s per run"}</p>`)}
    ${kv("Model recipients",preview.recipients.join(", ")||"None")}
    ${kv("Targets",Object.keys(preview.targets).join(", "))}
    ${preview.changes.map(c=>html`<p>Step ${c.step} · Changes from ${short(c.baseline)}</p>
      ${Object.entries(c.fields).length?Object.entries(c.fields).map(([k,v])=>kv(label(k),String(v.before)+" → "+String(v.after))):"Same settings"}`)}
    </div>`:""}
    ${plan.steps.some(x=>x.op==="find-source")?html`<p class="warn">Private plan · includes question and target resource ID. Share the report instead.</p>`:""}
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
function previewStudy(){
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
}

// A route names a screen. Keep the scroll position for changes to its
// baseline and let the evidence inspector focus deep-linked failures.
addEventListener("hashchange",event=>{
  const screen=url=>new URL(url).hash.split("/").slice(0,2).join("/");
  if(screen(event.oldURL)!==screen(event.newURL))window.scrollTo(0,0);
  route();
});
route();

// Both review panels use the same server decision and fixed-language HTML export.
function decisionCard(d){
  return html`<section class="decision-card" data-verdict="${d.hold?"hold":d.action}" aria-label="Publisher decision">
    <div class="row space"><div class="cap">Publisher decision</div><span class="tag">${d.responsible}</span></div>
    <h2>${d.heading}</h2><p>${d.finding}</p>
    <div class="decision-check"><div class="cap">Next check</div><p>${d.next}</p></div>
    <p class="note">${d.detail}</p><p class="note">${d.limit}</p>
    <button type="button" data-brief>Download decision · HTML</button>
    <details><summary>Private evidence reference</summary>
      <p class="note wrap">${d.source} · ${d.code}</p><p class="note wrap">${d.reference}</p>
      <p class="note">For matching this review only. The brief omits identifiers and exact wording.</p>
    </details></section>`;
}

async function searchHistory(host,scan){
  const current=()=>host.isConnected;
  try{
    const {checks,unavailable}=await api("searchCheck");
    if(!current())return;
    const rows=checks.filter(r=>r.scan===scan);
    if(!rows.length){
      if(unavailable)put(host,html`<p role="status">Some saved search checks could not be verified.</p>`);
      return;
    }
    put(host,html`<section class="panel pad space search-review">
      ${unavailable?html`<p role="status">Some saved search checks could not be verified.</p>`:""}
      <div class="row"><h3>Native search visibility</h3><span class="note right">Read only · First eight results</span></div>
      <label>Saved check <select id="search-saved">${rows.map(r=>html`<option value="${r.id}">${r.id} · ${r.outcome.replaceAll("_"," ")}</option>`)}</select></label>
      <div id="search-decision" aria-live="polite"></div></section>`);
    const picker=host.querySelector("select"),card=host.querySelector("#search-decision");
    let version=0;
    async function load(){
      const v=++version;
      put(card,html`<p>Reading saved evidence…</p>`);
      try{
        const r=await api("searchCheck",{id:picker.value});
        if(!current()||v!==version)return;
        const slot=(p,key)=>{
          const x=p.calls.find(c=>c.slot===key);
          if(x.dispatch==="not_started")return "Not started";
          return x.inspected==null?"Unknown":label(x.result)+" · "+x.inspected+" of "+x.total+" inspected";
        };
        put(card,html`<div class="search-result" data-state="${r.outcome}">
          <h3>${r.title}</h3><p>${r.next}</p>
          <p>${r.metadataNote}</p>
          <p>Visibility after restoration · ${r.recovery.replaceAll("_"," ")}</p></div>
          ${r.stages.map(s=>html`<section><h4>${label(s.name)} ${s.reason==="none"?"":"· Stopped · "+s.reason}</h4>
            <div class="search-grid">${s.passes.map((p,i)=>html`<div>
              <strong>Pass ${i+1}</strong> · ${p.requests} requests
              <p><b>A</b> ${slot(p,"a")}</p><p><b>B</b> ${slot(p,"b")}</p></div>`)}</div>
            <details><summary>Request evidence</summary>
            <p>Robots check · ${s.setup.result} · ${s.setup.dispatch}</p>
            ${s.passes.map((p,i)=>html`<p>Pass ${i+1} · ${p.start?new Date(p.start*1000).toISOString():"No start"}</p>
              ${p.calls.map(c=>html`<p class="note">${label(c.slot)} · ${c.dispatch.replaceAll("_"," ")} · ${c.result} · HTTP ${c.status??"—"} · ${c.bytes??"—"} bytes · ${c.elapsed_ms??"—"} ms</p>`)}`)}</details>
            </section>`)}
          <p class="note">A miss places the target outside the inspected results. Empty means no records returned. ${r.limit}</p>
          <button type="button" data-brief>Download search brief · HTML</button>`);
        wireDecision(card,r);
      }catch(e){if(current()&&v===version)put(card,html`<p role="alert">Cannot verify the saved search record.</p>`)}
    }
    picker.onchange=load;
    await load();
  }catch(e){if(current())put(host,html`<p role="status">Saved search history unavailable.</p>`)}
}

function wireDecision(container,d){
  on(container.querySelector("[data-brief]"),()=>{
    const a=document.createElement("a");
    a.href=URL.createObjectURL(new Blob([d.html],{type:"text/html;charset=utf-8"}));
    a.download="publisher-decision.html";a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),1500);
  });
}

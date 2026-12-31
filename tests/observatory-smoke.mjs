// Run with node tests/observatory-smoke.mjs /path/to/chrome
// The browser uses a temporary profile, local assets and invented inputs.
import {execFileSync} from "node:child_process";
import {copyFileSync, mkdtempSync, readFileSync, rmSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {pathToFileURL} from "node:url";

async function smoke(){
  const check=(ok,message)=>{if(!ok)throw Error(message)};
  showSession(true);
  const bar=$("#activity");
  put(bar,html`<a href="#runs">Current run</a><button id="stop-active" data-run="one">Stop run</button>`);
  bar.hidden=false;
  const stop=$("#stop-active");
  stop.focus();
  finishActiveBanner("two","Stopped");
  check(!stop.disabled&&document.activeElement===stop,"Never disable a different run");
  finishActiveBanner("one","Finished");
  check(stop.disabled&&stop.dataset.finished&&document.activeElement===$("a",bar),"Stop focus on completion");
  bar.hidden=true;bar.replaceChildren();
  const url="https://example.invalid/";
  const scan={id:"a1234567",kind:"check",settings:{url},state:"finished",complete:true,
    pinned:true,started:"2026-02-01",failedChecks:1,label:"<sample>"};
  index={sites:[],models:["scripted","example"],mcp:[],reports:[],evaluations:[],runs:[scan,
    {...scan,started:"2026-03-01",id:"b1234567",failedChecks:0,state:"stopped",pinned:false}]};
  check([...document.querySelectorAll("nav a")].map(a=>a.hash).join(" ")==="#runs #journey #compare","Workspace navigation");
  await journeyPage("",null,epoch);
  check($('a[href="#agent"]')&&!$("#journey-run"),"No attempts on an empty workspace");
  historyPage();
  check($("#latest-check").textContent.includes("Readiness unknown"),"Latest stopped scan");
  check(!$("#runs")&&$("#run-history"),"History table must not capture the Runs route");
  check(!$("#run-history sample"),"Escaped title");
  index.runs.pop();
  check(latestCheck().value.includes("a1234567//failures"),"Failed check shortcut");
  put(page,html`<div id="layer-map"><button data-layer="0"></button></div>`);
  current={tab:"Findings",layer:0,data:{run:scan}};
  const band=$("#layer-map button");
  band.focus();
  const rows=["fail","pass","not-tested","refused","not-applicable"].map(status=>({status,items:[]}));
  const stopped={...scan,state:"stopped"};
  check(recordedFindings(stopped,rows).value.includes("1 of 5 checks failed · Partial coverage"),"Partial failure");
  check(recordedFindings(stopped,rows.slice(1))==="Readiness unknown","Incomplete clean scan");
  showLayers(rows,false);
  check(document.activeElement===band&&$(".segments").childElementCount===5,"Live focus and segment count");
  for(const label of ["1 failed","1 passed","1 not tested","1 refused","1 not applicable"]){
    check(band.textContent.includes(label),label);
  }
  showLayers(rows,true);
  check(!$(".segments").childElementCount&&band.textContent.includes("Unknown"),"Blocked scan");
  check(!reportBody("# Example").value.includes("jump-next"),"Report without next test");
  check(reportBody("## Next test\nTry again").value.includes("jump-next"),"Report with next test");

  const questions=Array.from({length:16},(_,i)=>({id:"q"+i,fields:{table:"awards"},
    sentence:"Find row "+i,template:"row-count"}));
  put(page,html`<div id="schedule"></div>`);
  setupTrials({settings:{url,interval:1},view:{questions,datasets:[],skipped:[]}});
  check($("#page-guidance")&&$("#count-guidance")&&!$("#aggregates,#scope-guide,#proof-mode,#fixed-pages,#retain-extrema,#minimal-count"),"General trial guidance only");
  const input=(selector,value)=>{
    const el=$(selector);
    el.value=value;
    el.dispatchEvent(new Event("input",{bubbles:true}));
  };
  input("#agent-model","example");
  $("#consent").click();
  input("#find-question","no match");
  check($("#picked").textContent.includes("0 shown")&&$("#consent").checked,"Search preserves consent");
  check($("#estimate").textContent.includes("1 selected outside"),"Hidden selection");
  input("#budget","110");
  check(!$("#consent").checked&&$("#test-agent").disabled,"Limit change invalidates consent");
  $("#consent").click();
  input("#find-question","Q4");
  $(".pick:not([hidden]) input").click();
  check(!$("#consent").checked&&$("#test-agent").disabled,"Selection invalidates consent");
  check($("#trial-total").textContent.includes("4 planned trials"),"Trial estimate");
  $("#selection").click();
  await Promise.resolve();
  const boxes=[...document.querySelectorAll(".pick input")];
  boxes.slice(0,15).filter(b=>!b.checked).forEach(b=>b.click());
  check(boxes[15].disabled&&$("#picked").textContent.includes("Limit reached"),"Selection cap");
  check(document.documentElement.scrollWidth<=innerWidth,"Trial layout overflow");

  const q={template:"distinct-values",sentence:promptTemplates.get("distinct-values"),
    fields:{dataset:'Example "table"',table:"Budget <lines>",column:"amount"}};
  const summary=readableQuestion(q);
  check(summary.includes('“Budget <lines>”')&&summary.includes('“amount”')&&summary.includes('Example "table"'),"Single pass");
  check(readableQuestion({...q,custom:true})===q.sentence,"Custom wording is literal");
  check(readableQuestion({...q,fields:{...q.fields,table:""}})===q.sentence,"Missing field fallback");
  check(readableQuestion({...q,sentence:q.sentence+"!"})===q.sentence+"!","Unknown wording");
  for(const [template,sentence] of promptTemplates){
    const rendered=readableQuestion({template,sentence,fields:{...q.fields,key_column:"id",key_value:"0","category 1":"A"}});
    check(rendered.includes("Budget <lines>")&&!rendered.includes('"column"'),"Expanded "+template);
    if(template==="grouped-counts")check(rendered.includes("“A”"),"Grouped category");
    if(template==="average")check(rendered.includes("ties rounded away"),"Rounding instruction");
  }
  put(page,questionText(q));
  check(!page.querySelector("lines")&&$(".prompt-detail p").textContent===q.sentence,"Original prompt preserved");
  const set={...scan,id:"questions",kind:"questions",settings:{url,originRun:scan.id}};
  const base={...scan,id:"base",kind:"agent",settings:{url,source:set.id,model:"scripted"}};
  const e={id:"example",name:"Budget",source:set.id,baseline:base.id};
  const repeat=id=>({...base,id,evaluationRun:e.id,settings:{...base.settings,baseline:base.id},label:"Name <tag>"});
  const first=repeat("111111"),edited=repeat("222222"),last=repeat("333333");
  last.started="2026-02-03";
  const report={title:"Decision report",id:"snap",sources:[base.id,first.id,edited.id,last.id]};
  index={...index,changes:{title:"Dataset title"},runs:[last,edited,first,base,set,scan],evaluations:[e],reports:[report]};
  const originalApi=api, savedIndex=index;
  const subset=[questions[1],questions[8]];
  const source={...set,view:{questions}};
  try{
    welcomePage();
    check($('.welcome a[href="#new"]')&&$('.welcome-options a[href="#agent"]'),"Start a check or agent test");
    check(document.documentElement.scrollWidth<=innerWidth,"Welcome layout overflow");
    index={...savedIndex,runs:[{...scan,targeted:true},{...base,manualCount:1}]};
    historyPage();
    for(const href of ["questions","evaluations","reports","journey/base","journey/base/review","find-source/"+scan.id]){
      check($('a[href="#'+href+'"]'),"Runs shortcut "+href);
    }
    $("#study-import").click();
    await Promise.resolve();
    check(modal.open&&$("#plan-preview"),"Study plan preview");
    modal.close();
    check(document.documentElement.scrollWidth<=innerWidth,"Runs layout overflow");
    reports();
    check($("[data-report]")&&!$("#report-form"),"Open saved copies without a second report builder");
    compareForm();
    check($('a[href="#evaluations"]'),"Repeat evaluations from Compare");
    for(const kind of ["discovery","procurement"]){
      const run={...scan,kind,id:"imported",settings:{sites:["ckan"]},imported:true};
      const before={...run,id:"previous"};
      index.runs=[run,before];
      historyPage();
      check($("#run-history a").hash==="#run/imported/"&&!$('#run-history a[href^="#new/"]'),"Inspect archived "+kind);
      let reads=0;
      api=async(action,{id,baseline})=>{
        check(action==="preview"&&id===run.id&&baseline===before.id,"Offline comparison");
        reads++;
        return {markdown:"# Saved summary\n- <sample>\n## Next test"};
      };
      await archivedDetail(run,before.id,epoch);
      check(reads===1&&$("#archive-base").value===before.id&&$("#archive-result").textContent.includes("<sample>")&&
        !$("#archive-result sample")&&!$("#archive-edit")&&!$("#jump-next"),"Read-only escaped "+kind+" comparison");
      check(document.documentElement.scrollWidth<=innerWidth,"Archive layout overflow");
    }

    let reads=0;
    api=async(action,{id})=>{
      check(action==="read","Read only");
      if(id===base.id)return {run:agent};
      check(id===set.id,"Exact source revision");
      reads++;
      return {run:source};
    };
    const agent={...base,settings:{...base.settings,conditions:["fetch"],selected:subset.map(q=>q.id),attempts:1},
      view:{questions:subset,journeys:[]},requestsSent:{portal:0},events:[],requests:[]};
    index={...index,evaluations:[{...e,needsNewBaseline:true}],runs:[agent,set,scan]};
    await evaluationPage(e.id,epoch);
    const labels=[...page.querySelectorAll(".eval-questions > details > summary")].map(x=>x.textContent);
    check(reads===1&&labels[0].startsWith("Q1 · Source Q2 ·")&&labels[1].startsWith("Q2 · Source Q9 ·"),"Original positions for subset on a saved evaluation");
    await agentDetail(agent,"",epoch);
    const button=$('#trial-list button[data-idx="1"]');
    check(reads===2&&button.closest("tr").textContent.includes("Q2 · Source Q9 · Attempt 1"),"Source next to trial question");
    check(button.getAttribute("aria-label").startsWith("Question 2, source question 9,"),"Spoken source");
    button.click();
    await Promise.resolve();
    check($("#case").textContent.includes("Journey & evidence / Q2 · Source Q9")&&reads===2,"Pinned journey reuses positions");
    const positions=await sourcePositions(set.id);
    check(!sourceSuffix(positions,questions[0],0)&&!sourceSuffix(positions,{id:"unknown"},1),"No redundant or guessed source number");
    check(sourceSuffix(positions,questions[8],0)===" · Source Q9","Match by identity, not selection order");
    source.view.questions=[questions[8],questions[8]];
    check(!await sourcePositions(set.id),"Reject ambiguous IDs");
    source.id="unrelated";
    source.view.questions=questions;
    check(!await sourcePositions(set.id),"Reject different revision");
    source.id=set.id;
    await journeyPage(agent.id,null,epoch);
    check(!$(".journey-steps")&&$("#recording").textContent.includes("No recorded attempts"),"Do not invent a journey from a schedule");
    const path={number:2,trial:7,attempt:1,condition:"fetch",turns:2,sent:true,calls:[
      {call:1,turn:1,tool:"fetch",state:"refused",requests:[],shown:false},
      {call:3,turn:2,tool:"fetch",state:"returned",requests:[12],shown:true,coverage:{state:"measured",rows:10,rows_kept:7,total:137}}]};
    agent.view.journeys=[path,{...path,number:1,trial:8,calls:[]}];
    agent.requests=[{seq:12,method:"GET",status:200,url:"<private>"}];
    agent.view.tasks={conditions:{},admission:[],skipped:[],trials:[{question:questions[8].id,
      attempt:1,condition:"fetch",outcome:"wrong"}]};
    await journeyPage(agent.id,"7",epoch);
    check($("#journey-count").textContent.includes("2 of 2 planned attempts recorded")&&
      $("#journey-count a").hash==="#run/base","Recorded attempts use the full schedule");
    const steps=[...page.querySelectorAll(".journey-steps button")];
    check(steps.map(b=>b.textContent).join("/")=="Question/Call 1/Call 3/Result"&&
      $("#journey-attempt").selectedOptions[0].textContent.includes("Source Q9")&&
      $("#recording").textContent.includes("No AI model"),"Recorded order, source and actor");
    const step=async i=>{
      steps[i].focus();steps[i].click();await Promise.resolve();
      check(document.activeElement===steps[i]&&steps[i].getAttribute("aria-pressed")==="true","Retain step focus");
      check(document.documentElement.scrollWidth<=innerWidth,"Journey layout overflow");
      return $("#journey-detail").textContent;
    };
    check((await step(1)).includes("Refused")&&!$("#journey-detail code"),"Refusal without a request");
    const call=await step(2);
    check(call.includes("10 rows returned")&&call.includes("7 complete rows")&&call.includes("137 reported total")&&
      call.includes("No later reply recorded")&&call.includes("<private>")&&!$("#journey-detail private"),"Returned, retained, total and reply");
    check((await step(3)).includes("Wrong")&&!$("#journey-detail .step"),"Separate recorded result");
    await journeyPage(agent.id,"8",epoch);
    check($(".journey-steps").childElementCount===1&&$("#recording").textContent.includes("No result recorded"),"Incomplete attempt");
    await journeyPage(agent.id,"9",epoch);
    check(!$(".journey-steps")&&$("#journey-attempt").selectedIndex===-1,"Unavailable attempt cannot silently change identity");
    agent.settings.attempts=2;
    agent.view.journeys.push({...path,number:99,trial:9});
    await journeyPage(agent.id,"review",epoch);
    check($("#journey-count").textContent.includes("3 of 4 planned attempts recorded")&&
      $("#journey-count").textContent.includes("1 unavailable")&&
      $("#recording").textContent.includes("No manual review"),"Skipped, missing and incomplete attempts remain distinct");
    agent.view.journeys.pop();
    agent.settings.attempts=1;
    // Isolate the display loop. No requests, model or real timing.
    {
      const savedApi=api, realTimeout=window.setTimeout, realClear=window.clearTimeout;
      const fresh=(seq,state="running",paths=[path])=>({...agent,seq,state,
        view:{...agent.view,journeys:paths,tasks:{...agent.view.tasks,trials:[]}},
        agentProgress:{attempts:paths.length,calls:seq,returned:1,handedOff:1,followedByReply:0,results:0}});
      let tick=null, output, reads=0, resolve, cursor;
      const flush=async()=>{for(let i=0;i<12;i++)await Promise.resolve()};
      window.setTimeout=(f,ms)=>{check(!tick,"Only one pending read");tick=f;return 99};
      window.clearTimeout=id=>{if(id===99)tick=null;else realClear(id)};
      async function advance(){
        const f=tick;
        check(f,"No scheduled read");
        tick=null;
        await f();
      }
      try{
        api=async(action,args)=>{
          check(action==="read","Polling must not control execution");
          if(args.id===set.id)return {run:source};
          check(args.id===agent.id,"Wrong attempt target");
          reads++;
          cursor=args.cursor;
          if(output==="defer")return new Promise(r=>resolve=r);
          if(output==="fail")throw Error("offline");
          return output;
        };
        output={run:fresh(1,"running",[])};
        await journeyPage(agent.id,null,epoch);
        const toggle=$("#journey-toggle"), count=()=>$('[data-count="calls"]').textContent;
        check(!toggle.hidden&&count()==="1"&&!$(".journey-steps"),"Initial waiting state");
        toggle.click();await flush();
        check(!tick&&toggle.textContent==="Resume display","Pause before attempts");
        output={run:fresh(2)};
        toggle.click();await flush();
        check(cursor===undefined&&count()==="2"&&tick,"Resume unconditionally");
        const call=$(".journey-steps button:nth-child(3)");
        call.focus();call.click();await flush();
        output={run:fresh(3,"running",[...agent.view.journeys.slice().reverse()])};
        await advance();
        check(cursor===2&&document.activeElement.textContent==="Call 3"&&document.activeElement.getAttribute("aria-pressed")==="true"&&$("#journey-attempt").value==="7","Stable identity and keyboard focus");
        output="defer";const waiting=advance();await flush();
        toggle.click();await flush();
        toggle.click();await flush();
        check(reads===4&&!tick,"One outstanding read");
        resolve({run:fresh(4,"finished")});await waiting;
        check(count()==="3"&&tick,"Ignore pre-pause read");
        output="fail";await advance();
        check(count()==="3"&&!tick&&toggle.textContent==="Retry update","Preserve stale data");
        output={run:fresh(5,"running",[{...path,calls:[path.calls[0]]}])};
        toggle.click();await flush();
        check(cursor===undefined&&$("#journey-detail").textContent.includes("no longer available"),"Removed step is not replaced");
        output={seq:5,state:"finished"};await advance();
        output={run:fresh(6,"stopped",[])};await advance();
        check(cursor===undefined&&count()==="6"&&toggle.hidden&&$("#journey-state").textContent.includes("Stopped")&&!tick,"Authoritative terminal replay");
        output={run:fresh(7)};
        await journeyPage(agent.id,null,epoch);
        const picker=$("#journey-attempt"), option=picker.options[0];
        picker.focus();
        output={run:fresh(8,"running",[path,{...path,trial:99}])};
        await advance();
        check(document.activeElement===picker&&picker.options[0]===option&&picker.length===2&&count()==="8",
          "Picker focus must not stop updates");
        $("#journey-count a").focus();
        output={run:fresh(9,"running",[path])};
        await advance();
        check(document.activeElement===$("#journey-count a"),"Keep keyboard focus on matrix link");
        output="defer";const hanging=advance();await flush();
        epoch++;
        resolve({run:fresh(8)});await hanging;
        check(count()==="9"&&!tick,"Invalidate on navigation");
      }finally{api=savedApi;window.setTimeout=realTimeout;window.clearTimeout=realClear}
    }

    agent.view.tasks.trials[0].reason="manual-review";
    await journeyPage(agent.id,"review",epoch);
    check($(".reveal-review")&&$(".reply").hidden,"Manual review stays private until requested");
    delete agent.view.tasks;
    agent.view.journeys=[];
    agent.readOnlyStudy=true;
    index.evaluations[0].readOnlyStudy=true;
    historyPage();
    check(!$('a[href="#new/base"]'),"No rerun for retired settings");
    await agentDetail(agent,"",epoch);
    check($("#report")&&!$("#save-config,.study-open")&&!$('a[href="#new/base"]'),"Archived record keeps reporting only");
    await evaluationPage(e.id,epoch,"new-restored");
    check(!$("#run-eval,#plan-form,#baseline-form")&&$("#eval-preview").textContent.includes("Archived settings"),"No relaunch via retired evaluation");
    let started=false;
    api=async(action,{id})=>{
      if(id===set.id){
        await Promise.resolve();
        ++epoch;
        return {run:source};
      }
      started=true;
      return {run:agent};
    };
    await agentDetail(agent,"",epoch);
    check(started&&!$("#trial-list").children.length,"Stale source read cannot paint a trial");
    api=async()=>{throw Error("Deleted")};
    check(!await sourcePositions(set.id),"Unavailable set leaves local numbers intact");
  }finally{
    api=originalApi;
    index=savedIndex;
  }
  check(repeatName(edited).startsWith("Repeat 2"),"Stable ordering on ties");
  const grouped={template:"grouped-counts",sentence:promptTemplates.get("grouped-counts"),
    fields:{...q.fields,"category 2":"Two","category 1":"One"}};
  check(readableQuestion(grouped).endsWith("“One”, “Two”"),"Numeric order of category fields");
  delete grouped.fields["category 1"];
  check(readableQuestion(grouped)===grouped.sentence,"Missing category fallback");
  const rescan={...scan,id:"rescan",settings:{baseline:scan.id,reuse:true}};
  index.runs.push(rescan);
  check(relatedWork({...rescan,id:"third",settings:{baseline:rescan.id,reuse:true}}).value.includes("#evaluations/example"),"Repeated sample reuse");
  const legacyCycle={...scan,id:"cycle",settings:{baseline:"cycle",reuse:true}};
  check(!relatedWork(legacyCycle),"Stop a sample reuse cycle");
  check(relatedWork(scan).value.includes("#evaluations/example"),"Scan to evaluation");
  check(!relatedWork({...scan,id:"same-site"}),"No link just because site matches");
  check(relatedWork({...scan,id:"retest",settings:{baseline:scan.id,reuse:true}}).value.includes("#evaluations/example"),"Rescan to evaluation");
  const order="Run order · Baseline → Control 1 → Edited → Restored 1";
  check(snapshotRoles(report,order)[2]==="Edited"&&!snapshotRoles(report,order+"?").length,"Exact recorded roles only");
  put(page,reportPath("snap",order));
  check($('a[href="#run/222222/base"]').textContent.includes("Edited")&&!page.querySelector("tag"),"Linked role");
  check($('a[href="#run/questions"]')&&$('a[href="#run/a1234567"]'),"Linked sources");
  variationPage(e.id,epoch,"decision",edited.id);
  const picks=[...page.querySelectorAll("[data-run]")];
  check(picks[1].value==="edited"&&!picks[0].value&&!picks[2].value,"Only the explicit target");
  $("#change-kind").value="title";
  const update=()=>$("#variation-form").dispatchEvent(new Event("change"));
  update();
  check(!$("#variation-compare").disabled,"Control-free preview");
  picks[0].value="control";update();
  check($("#variation-compare").disabled&&$("#variation-count").textContent.includes("same second"),"A tie is not order");
  first.started="2026-01-31";
  picks[0].value="restored";update();
  check($("#variation-compare").disabled&&$("#variation-count").textContent.includes("before"),"Restoration too early");
  picks[0].value="control";picks[2].value="control";update();
  check($("#variation-compare").disabled,"Control too late");
  picks[2].value="restored";update();
  check(!$("#variation-compare").disabled&&$("#role-sequence").textContent.includes("Restored"),"Valid sequence");
  picks[0].value="edited";update();
  check($("#variation-compare").disabled,"Multiple edited roles");
  check(document.documentElement.scrollWidth<=innerWidth,"Role layout overflow");
  variationPage(e.id,epoch,"decision","unrelated");
  check([...page.querySelectorAll("[data-run]")].every(el=>!el.value),"Foreign repeat ignored");
  index.runs=[base,set,edited];
  check(reportEvaluation(report)===e,"Surviving repeat proves evaluation");
  check(publisherPath(set.id,e).value.includes("Unavailable"),"Deleted scan");
  index.runs=[base,set];
  variationPage(e.id,epoch,"decision");
  check(!$("#variation-compare")&&!reportEvaluation(report),"No repeats or guessed links");
  index.evaluations=[];
  check(!reportEvaluation(report)&&!evaluationReports(undefined),"Retired evaluation");
  put(page,html`<div id="repeat-history" data-evaluation="example">Old repeat</div>
    <div id="evaluation-reports">Old report</div><div id="eval-preview">Preview</div>
    <div id="check-repeat">Run</div><button id="retire-eval"></button>`);
  refreshRepeats(epoch);
  check($("#retire-eval").disabled&&!page.textContent.trim(),"Live retirement clears active controls");
  delete index.evaluations;
  check(!reportEvaluation(report)&&!relatedWork(scan).value.includes("#evaluations/"),"Legacy inventory");
}

const chrome=process.argv[2];
if(!chrome)throw Error("Supply the path to Chrome or Chromium");
const src=new URL("../src/opendata_agent_check/workspace/",import.meta.url);
const tmp=mkdtempSync(join(tmpdir(),"portalscope-ui-"));
try{
  const page=join(tmp,"index.html");
  const html=readFileSync(new URL("index.html",src),"utf8").replaceAll(/(src|href)="\/([\w.-]+)"/g,(_,attr,name)=>{
    copyFileSync(new URL(name,src),join(tmp,name));
    return attr+'="'+name+'"';
  });
  writeFileSync(page,html.replace("</head>",`<script>
    window.fetch=()=>{throw Error("Unexpected API call")};
    addEventListener("DOMContentLoaded",()=>{(${smoke})()
      .then(()=>document.body.textContent="Checks passed")
      .catch(e=>document.body.textContent=e.stack)});
  </script></head>`));
  for(const width of [320,1280]){
    const result=execFileSync(chrome,["--headless","--no-first-run","--disable-background-networking",
      ...(width===320?["--force-prefers-reduced-motion"]:[]),
      "--user-data-dir="+join(tmp,"profile"),"--window-size="+width+",720","--dump-dom",pathToFileURL(page).href],
      {encoding:"utf8",timeout:30000});
    if(!result.includes("<body>Checks passed</body>"))throw Error(result.split("<body>").pop().slice(0,500));
    console.log("Observatory smoke checks passed at requested width",width);
  }
}finally{
  rmSync(tmp,{recursive:true,force:true,maxRetries:3});
}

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
  const url="https://example.invalid/";
  const scan={id:"a1234567",kind:"check",settings:{url},state:"finished",complete:true,
    pinned:true,started:"2026-02-01",failedChecks:1,label:"<sample>"};
  index={sites:[],models:["scripted","example"],mcp:[],reports:[],evaluations:[],runs:[scan,
    {...scan,started:"2026-03-01",id:"b1234567",failedChecks:0,state:"stopped",pinned:false}]};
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
      "--user-data-dir="+join(tmp,"profile"),"--window-size="+width+",720","--dump-dom",pathToFileURL(page).href],
      {encoding:"utf8",timeout:30000});
    if(!result.includes("<body>Checks passed</body>"))throw Error(result.split("<body>").pop().slice(0,500));
    console.log("Observatory smoke checks passed at requested width",width);
  }
}finally{
  rmSync(tmp,{recursive:true,force:true,maxRetries:3});
}

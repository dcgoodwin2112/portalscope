"use strict";

// The synthetic exercise never creates a workspace run. Both views can be reopened by URL.
function starterCommand(){
  return html`<details class="starter-cli"><summary>Export from the command line</summary>
    <p>Use a new filename each time. Existing files are protected.</p>
    <code>portalscope workspace starter --format html --out synthetic.html</code>
  </details>`;
}

function welcomePage(){
  put(page,html`<section class="skyline panel welcome">
    ${orbit()}<div class="hero-copy">
      <div class="k">AI Agent Observatory</div>
      <h1>How do agents find<br>your open data?</h1>
      <p>Start with a sample grant portal. Find a missing link, simulate a fix and see what changes when you check again.</p>
      <a class="btn primary sub" id="try-starter" href="#starter">Try the example →</a>
      <p class="welcome-note">Synthetic DKAN site · No setup or model needed</p>
    </div></section>
    <div class="welcome-options">
      <a class="panel pad" href="#new">${runIcon("check")}<div><h2>Check my portal →</h2>
        <p>Review the target and request limits before scanning a DKAN or CKAN site.</p></div></a>
      <a class="panel pad" href="#runs">${runIcon("questions")}<div><h2>Open existing work →</h2>
        <p>Find earlier runs, evaluations and reports in this workspace.</p></div></a>
    </div>
    ${starterCommand()}`);
}

async function starterPage(step,my){
  const done=step==="after";
  const data=await api("starter",{stage:done?"after":"before"});
  if(my!==epoch)return;
  const {before,after}=data;
  function finding(row){
    return html`<div class="starter-value">${status(row.status)}
      <small>${row.evidence.links} ${row.evidence.links===1?"link":"links"} found</small></div>`;
  }
  function answer(row){
    return html`<div class="starter-value">${row.count} grants
      <small>${row.correct?"Correct":"Incorrect"}</small></div>`;
  }
  put(page,html`<div class="starter">
    <div class="row"><a href="#welcome">← Getting started</a><span class="tag right">Synthetic example · DKAN</span></div>
    <div class="starter-head">
      <div class="k">Community grants &nbsp; / &nbsp; ${done?"02 · Retest":"01 · First check"}</div>
      <h1 tabindex="-1">${done?"The link is visible. The count stayed the same.":"Does the homepage link to the API description?"}</h1>
      <p>${done?"Only the homepage changed. We repeated the same check and scripted question on the same table.":
        "This sample homepage has no link to its API description. The grant data is available if you already know where to look."}</p>
    </div>
    <div class="starter-grid">
      <section class="panel pad"><h2>${done?"Before and after":"Baseline evidence"}</h2>
        <table class="starter-results"><thead><tr><th>Test</th><th>Before</th>${done?html`<th>After</th>`:""}</tr></thead>
        <tbody>
          <tr><th scope="row">API discovery link<small>Readiness check</small></th>
            <td>${finding(before)}</td>${done?html`<td>${finding(after)}</td>`:""}</tr>
          <tr><th scope="row">${data.question}<small>Scripted · ${before.expected} listed awards</small></th>
            <td>${answer(before)}</td>${done?html`<td>${answer(after)}</td>`:""}</tr>
        </tbody></table>
        <details class="starter-detail"><summary>Inspect the homepage evidence</summary>
          <p><b>Before</b> · ${before.summary}</p>
          ${done?html`<p><b>After</b> · ${after.summary}</p><code>${data.change}</code>`:""}
        </details>
        <p class="starter-caution">${data.caution}</p>
      </section>
      <section class="panel pad starter-action"><div class="k">${done?"Report":"Proposed change"}</div>
        <h2>${done?"Keep the comparison":"Add one line to the homepage"}</h2>
        <p>${done?"Download a standalone HTML report. Open it offline or print it to share the example.":
          "Add a link in the page head so automated clients can find the API description without running JavaScript."}</p>
        ${done?"":html`<code class="starter-change">${data.change}</code>`}
        ${done?html`<button id="download-starter" class="primary">Download example report ↓</button>
          <a href="#starter">Repeat the example</a>${starterCommand()}`:
          html`<a class="btn primary" id="retest-starter" href="#starter/after">Simulate change and retest →</a>
          <p class="note">Only this example changes. No live portal is contacted or edited.</p>`}
      </section>
    </div>
    <section class="panel pad starter-next">
      <div><h2>Try it on your portal</h2><p>Check the API link, verify its destination and make any edits in your CMS.
      Reuse the same sample for the retest. Evaluate agent answers separately.</p>
      ${done?html`<details class="starter-detail" id="starter-path">
        <summary>How to test whether answers improve</summary>
        <ol>
          <li>Before making an edit, open a finished check and choose <b>Test with an agent</b>. Verify the questions and review the test settings.</li>
          <li>Finish a test, choose <b>Save evaluation</b> and repeat without changes to get a control.</li>
          <li>Make one edit in your CMS and repeat. For another control, restore the original state, verify it and repeat again.</li>
          <li>In <b>Evaluations</b>, choose <b>Review → Create decision report</b>. Check lost answers separately from the control range.</li>
        </ol>
        <p>Choose runs and limits before inspecting scores. Scripted answers only test the workflow.</p>
      </details>`:""}</div>
      <a class="btn" href="#new">Check my portal →</a>
    </section>
    <p class="note">Example results stay out of Runs and Reports. ${done?"Download to keep a copy.":""}</p>
  </div>`);
  if(done)on($("#download-starter"),()=>{
    const a=document.createElement("a");
    a.href=URL.createObjectURL(new Blob([data.html],{type:"text/html;charset=utf-8"}));
    a.download="portalscope-synthetic-example.html";
    a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),30000);
  });
  $(".starter h1").focus({preventScroll:true});
  window.scrollTo(0,0);
}

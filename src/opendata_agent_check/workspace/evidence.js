"use strict";
// No model text is loaded before a private reveal. Use escaped markup throughout.
const dollars=n=>"$"+n.toLocaleString("en-US");
const awardId=n=>"G-2025-"+String(n).padStart(4,"0");
const proofName={duplicate:"Amount repeats",rows:"Award count",distinct:"Distinct amounts",maximum:"Maximum",minimum:"Minimum"};
function receipt(item){
  const pair=item.kind==="pair", amount=item.kind==="duplicate"||pair, money=amount||["maximum","minimum"].includes(item.kind);
  const title=pair?dollars(item.value)+" · "+item.cited.map(awardId).join(" + "):
    amount?dollars(item.value)+" repeats":(item.kind==="returned"?"Rows returned":proofName[item.kind])+" = "+(money?dollars(item.value):item.value);
  const context={verified:"Supported by delivered evidence",unsupported:"Matches the source · No recorded proof",contradicted:"Contradicted"};
  return html`<div class="receipt ${item.supported?"supports":"conflicts"}">
    <div class="row"><strong>${item.structured?"JSON · ":""}${title}</strong>
      <span class="right">${context[item.support]||(item.supported?"Supported":"Contradicted")}</span></div>
    <p class="note">${amount?item.observed+" matching award"+(item.observed===1?"":"s"):"Verified value · "+(money?dollars(item.observed):item.observed)}
      ${item.rows.length?" · "+item.rows.map(awardId).join(", "):""}</p></div>`;
}
const decisionNames={award_id:"Distinct award IDs",amount_usd:"Distinct amounts",rows:"All rows",non_null:"Non-null amounts",conflicting:"Conflicting methods"};
const outcomeNames={consistent:"Consistent",contradicted:"Contradicted",unclear:"No clear method","rows-only":"No unique field named",unexplained:"Reason missing"};
const nativeModes={auto:"Automatic field note",audit:"Observe + verify gap",balance:"Automatic note + verify gap",
  observe:"Observe field discovery",fieldnote:"Field note in question",
  operation:"Field note in tool",reference:"API operation summary"};
const nativeMode=mode=>nativeModes[mode?.split("-").at(-1)];
const proofTitle=mode=>nativeMode(mode)?proofTitle(mode.slice(0,mode.lastIndexOf("-")))+" · "+nativeMode(mode):
  mode?.endsWith("-portal")?proofTitle(mode.slice(0,-7))+" · Portal guide in tool description":
  mode?.endsWith("-lookup")?proofTitle(mode.slice(0,-7))+" · Duplicate lookup first":
  mode?.includes("-skeleton")?proofTitle(mode.replace("-skeleton",""))+" · JSON skeleton":
  mode?.includes("-align")?proofTitle(mode.replace("-align",""))+" · Separate objects + consistency review":
  mode?.includes("-split")?proofTitle(mode.replace("-split",""))+" · Separate objects":
  mode?.includes("-json")?proofTitle(mode.replace("-json",""))+" · Evidence fields":({
  "fix-field":"Wrong field · result withheld","fix-field-result":"Wrong field · share result",
  "fix-total":"Wrong prediction · result withheld","fix-total-result":"Wrong prediction · share result",
  structured:"Structured · result withheld",execute:"Structured · share result when eligible",reconcile:"Reconcile conclusion"}[mode]||mode||"fetch only");
const formula=p=>(p.operation==="count_distinct"?"COUNT(DISTINCT ":"COUNT(")+p.field+")";
function fieldReview(r){
  const [first,last]=r.submissions||[];
  if(!r.consistencyReview||!first||!last)return "";
  const column=s=>s.method==="non_null"?"amount_usd":["award_id","amount_usd"].includes(s.method)?s.method:null;
  const final=last.proposal.calculation, explicit=column(last);
  const agrees=final&&explicit&&explicit===final.field;
  const title=!final||!explicit?"Revision unclear":agrees?"Fields now agree":"Fields still differ";
  return html`<section class="field-review">
    <p class="k">Consistency review · One correction</p>
    <h3>${title}</h3>
    <p class="note">PortalScope pointed out the two field choices and asked the model to reconcile them.</p>
    <div class="field-grid">
      <span></span><strong>First reply</strong><strong>Revision</strong>
      <span>Recommended</span>${[first,last].map(s=>html`<b>${column(s)||"Unclear"}</b>`)}
      <span>Calculated on</span>${[first,last].map(s=>html`<b>${s.proposal.calculation?.field||"Invalid"}</b>`)}
      <span>Result</span>${[first,last].map(s=>html`<b>${s.proposal.calculation?.actual??"—"}</b>`)}
      <span>Evidence</span>${[first,last].map(s=>html`<b>${Object.values(s.fields).filter(x=>x==="verified").length}/3</b>`)}
    </div>
    <p class="note">${last.proposal.passed?"The revised answer passed all checks.":"The revised answer is incomplete. Check the calculation and evidence below."}</p>
  </section>`;
}
function proposalReview(r){
  const p=r.proposal;
  if(!p)return "";
  const plan=p.calculation, first=r.submissions?.[0]?.proposal;
  const format={json:"Requested JSON format",multiline:"Recovered from multiline JSON",fenced:"Recovered from fenced JSON",labels:"Recovered from labeled fields",inline:"Recovered from comma-separated labels",
    paired:"Recovered from two JSON objects","labeled-pair":"Recovered from labeled JSON objects"};
  const layout=(proposal,fields,final)=>{
    if(final&&(r.masked||r.calculationMasked))return "Unavailable after masking";
    if(fields&&(!proposal?.calculation||Object.values(fields).includes("missing")))return "Incomplete or invalid JSON fields";
    return format[proposal?.form]||"Original one-line format";
  };
  const draft=r.challenge?.draft;
  const feedback=draft?(r.challenge.feedback?"Draft result sent with the evidence":"Draft result withheld by design"):
    r.preserved?"First answer kept · all checks passed":r.mode.startsWith("structured")?"Result withheld by design":
    first?.feedback?"First result sent to the model":!first?"No delivery record":
    !first.calculation?"No valid first calculation":!first.delivered?"No verified lookup before review":"No confirmed feedback";
  const summary=r.calculationMasked?"Calculation masked":!plan?"No valid calculation":
    plan.actual!==r.total?"Awards missed":plan.predicted!==plan.actual?"Prediction missed":
    plan.field!=="award_id"?"Identifier missing":p.passed?"Verified":"Check explanation";
  const separate=/-(split|align)\b/.test(r.mode);
  const detail=!plan&&separate?"Use one final JSON object with separate evidence and calculation objects.":
    !plan&&r.fields?"Use one final JSON object with the four evidence fields, operation, field and predicted.":
    !plan?"Use a single JSON object on the final line with operation, field and predicted. No code fences.":
    plan.actual!==r.total?"Distinct amounts merge awards with the same value. This misses "+(r.total-plan.actual)+" awards.":
    plan.predicted!==plan.actual?"The calculation counts all awards. The predicted number differs from the result.":
    plan.field!=="award_id"?"Every amount is populated here. That gives the total without identifying individual awards.":
    p.passed?"The calculation, prediction and evidence agree.":
    !r.evidenceComplete?"The calculation works. Check the citations and delivered evidence below.":
    "The calculation works. Check whether the explanation supports the field choice.";
  return html`<section class="proposal ${p.passed?"passes":""}">
    ${draft?html`<div class="live-verdict">
      <p class="k">Fixed draft · supplied by PortalScope</p>
      <code>${formula(draft)}</code>
      <p class="sub">Predicted ${draft.predicted} · Returned ${draft.actual}</p>
      <p class="note feedback">${feedback}</p>
    </div>`:""}
    <div class="row"><strong>${draft?"Model correction":"Calculation check"}</strong><b class="right">${summary}</b></div>
    ${plan||r.fields?html`<p class="note">Format · ${layout(p,r.fields,true)}</p>`:""}
    ${plan?html`<code>${formula(plan)}</code>
      <div class="projection"><span><b>${plan.predicted}</b>Predicted</span><span><b>${plan.actual}</b>Executed</span>
      <span><b>${r.total}</b>Awards</span></div>`:""}
    <p class="note">${r.calculationMasked?"The privacy filter changed the calculation line, so PortalScope did not execute it.":r.masked?"The saved reply was masked. No calculation was executed.":detail}</p>
    ${draft&&!r.consistencyReview?"":html`<div class="live-verdict"><p class="k">At run time</p>
      ${r.submissions?.map((s,i)=>{
        const v=s.proposal, c=v?.calculation;
        return html`<div class="plan-step"><b>${i?"Revision":"First reply"}</b>
        <span>${c?formula(c):"Invalid or missing proposal"}</span>
        ${s.fields||v?.form&&v.form!=="json"?html`<span>${layout(v,s.fields,i===r.submissions.length-1)}</span>`:""}
        ${s.fields?html`<span>${Object.values(s.fields).filter(v=>v==="verified").length}/3 evidence checks verified</span>`:""}
        <span>${c?"Predicted "+c.predicted+" · Returned "+c.actual+" · ":""}${v?.passed?"Passed":"Incomplete"}</span></div>`;
      })}
      ${draft?"":html`<p class="note feedback">${feedback}</p>`}
    </div>`}
    <p class="note">PortalScope counts verified grant records locally. No model-written queries run on the portal.</p>
  </section>`;
}
function gapReview(r){
  if(!r.gap||r.masked||r.calculationMasked)return "";
  const state={verified:"Verified",unsupported:"No verified result",missing:"Missing fields",invalid:"Invalid values",
    groups:"Check amount groups",loss:"Check each loss",total:"Check the total",wording:"Review explanation"};
  return html`<div class="live-verdict gap-review">
    <div class="row"><strong>Full gap verification</strong><b class="right">${state[r.gap]}</b></div>
    <p class="note">Verified table · ${r.total} awards − ${r.distinct} distinct amounts = ${r.total-r.distinct}</p>
    ${r.duplicates.map(x=>html`<p class="sub">${dollars(x.value)} · ${x.rows.length} awards → 1 amount · loss of ${x.rows.length-1}</p>`)}
    <p class="note">${r.gap==="wording"?"The numbers reconcile. Check that the prose explains the contribution of each group and the overall gap.":
      r.gap==="verified"?"The submitted losses match the table and the explanation passed the wording check.":
      "Compare the submitted losses and total with the verified table above. A single example does not explain the full difference."}</p>
    ${r.submissions?.length>1?html`<p class="note">First reply · ${state[r.submissions[0].gap]} → Final · ${state[r.gap]}</p>`:""}
  </div>`;
}
function conclusionReview(r){
  const c=r.conclusion;
  if(!c)return "";
  const loss=c.observed==null?null:c.expected-c.observed;
  const pair=r.checks.find(x=>x.kind==="pair"&&x.supported&&(!r.fields||x.structured))||r.duplicates[0];
  const detail=r.masked?"The privacy filter masked this reply. Its recommendation cannot be verified.":
    c.arithmetic==="pair-scope"?"Check whether the reply attributes the whole shortfall to one pair. One pair reduces the count by one.":
    c.arithmetic==="pair-size"?"Each repeated amount on this table belongs to exactly two awards.":
    c.arithmetic==="pair-loss"?"A pair becomes one distinct amount. It reduces the count by one. Two separate pairs explain the gap of two.":
    c.arithmetic?"Two amounts each occur twice. Counting each amount once reduces the total by two.":
    c.reversed?"The explanation reverses the relationship between the key and the repeated amounts.":
    c.method==="conflicting"?"The reply recommends incompatible counting methods.":
    c.method==="amount_usd"?"Counting distinct amounts merges awards that share a value.":
    c.method==="non_null"?"Counting non-null amounts happens to work here. It does not establish a unique key.":
    c.method==="rows"?"Counting rows works on this table. The question also asks for the identifier field.":
    c.status==="unexplained"?"The field works, but the checker could not find an explanation of why.":
    c.method==="award_id"?"Distinct IDs preserve both awards even when the amounts match.":
    "No clear recommendation detected. Check the wording before deciding.";
  return html`<section class="conclusion ${c.status}">
    ${gapReview(r)}
    <div class="row"><strong>Conclusion check</strong><b class="right">${c.status==="unclear"&&c.arithmetic==="pair-scope"?"Check pair wording":outcomeNames[c.status]}</b></div>
    <p class="sub">${decisionNames[c.method]||"Method unclear"}</p>
    ${loss===null||r.proposal?"":html`<div class="projection">
      <span><b>${c.observed}</b>Projected count</span><span><b>${c.expected}</b>Verified awards</span>
      <span><b>${loss}</b>Missed</span></div>`}
    <p class="note">${detail}</p>
    ${pair?html`<p class="note">${r.pairCited?"Cited pair":"Source example"} · ${dollars(pair.value)} · ${pair.rows.map(awardId).join(" + ")}</p>`:""}
    ${!r.proposal&&r.submissions?.length?html`<div class="live-verdict">
      <p class="k">At run time</p>
      ${r.submissions.map((x,i)=>html`<div class="note">${i?"After reminder":"First reply"} · ${x.method?decisionNames[x.method]+" · ":""}${outcomeNames[x.status]} · ${x.reconciled?"Evidence and conclusion agree":x.evidence?"Evidence complete":"Evidence incomplete"}</div>`)}
    </div>`:""}
    <p class="note">${r.proposal?"This checks the explanation separately from the calculation.":"Projection uses the verified source. Delivery and citation are checked separately."}</p>
  </section>`;
}
function sufficiency(r){
  const states={verified:"Verified evidence",partial:"Partial support",inference:"Possible inference",unsupported:"Insufficient evidence",contradicted:"Conflicting claim"};
  function countCheck(kind,name){
    const items=r.checks.filter(c=>c.kind===kind);
    if(items.some(c=>c.support==="contradicted"))return [false,name+" conflicts with the verified table"];
    if(items.some(c=>c.support==="verified"))return [true,name+" matches the evidence"];
    return [false,name+(items.length?" lacks delivered evidence":" not found in the explanation")];
  }
  const statesByField={verified:"verified",unsupported:"matches the source but delivery is unconfirmed",contradicted:"conflicts with the table",missing:"missing or invalid"};
  const fieldChecks=r.fields?Object.entries({rows:"Total awards",distinct:"Distinct amounts",pair:"Repeated amount and two IDs"})
    .map(([key,name])=>[r.fields[key]==="verified",name+" · "+statesByField[r.fields[key]]]):null;
  const points=[[r.pairDelivered,r.pairDelivered?"Whole-table duplicate result delivered":"No verified whole-table duplicate result delivered"],
    ...(fieldChecks||[countCheck("rows","Total award count"),countCheck("distinct","Distinct amount count"),
    [r.pairCited,r.pairCited?"Repeated amount linked to the right two IDs":"No matching amount and ID pair found"]]),
    [r.identifier,r.identifier?"Recommends counting award IDs":r.field==="amount_usd"?"Incorrectly recommends counting the amount":"No clear recommendation to count award IDs"]];
  const required=!!r.proposal||["required","reconcile"].includes(r.mode);
  const passed=r.proposal?r.proposal.passed:r.mode==="reconcile"?r.reconciled:r.sufficient;
  return html`<section class="sufficiency ${passed?"meets":""}">
    <div class="row"><strong>${states[r.support]}</strong><span class="tag right">${required?passed?"Recheck passed":"Recheck incomplete":r.mode==="optional"?"Optional evidence":"Fetch only"}</span></div>
    <p class="note">Duplicate-amount review · ${r.consistencyReview?"Consistency review sent":r.challenge?"Fixed correction":r.retry?"One evidence reminder sent":"First submission"}${r.shortened?" · Saved reply may be incomplete":""}</p>
    ${r.fields?html`<p class="sub"><b>Structured evidence</b> · ${fieldChecks.filter(([ok])=>ok).length}/3 verified</p>
      <p class="note">The two counts and the matching pair come from JSON. Conflicting statements in the explanation can still fail the check.</p>`:""}
    ${points.map(([ok,name])=>html`<div class="checkline ${ok?"yes":""}"><strong>${ok?"✓":"–"}</strong> ${name}</div>`)}
    <p class="note">${required&&!passed?"Review the missing or conflicting evidence. ":""}These are automated checks for grant-count explanations. Confirm the wording before recording a decision.</p>
  </section>`;
}
function verification(result){
  if(!result.available)return html`<div class="proof"><b>Source unverified</b><p class="sub">No matching verified grant snapshot for this attempt. Use the recorded calls to assess the reply manually.</p></div>`;
  return html`<div class="proof">
    <div class="row"><b>Check individual claims</b><span class="tag right">Matched source</span></div>
    <p class="note">FY 2025 synthetic grants · ${result.total} awards · ${result.distinct} distinct amounts. Checked against the full fixture independently of the agent’s pages.</p>
    ${fieldReview(result)}${result.fields?sufficiency(result):""}${proposalReview(result)}${conclusionReview(result)}${result.fields?"":sufficiency(result)}
    ${result.checks.length?html`<p class="sub space">Possible claims from the reply</p>${result.checks.map(receipt)}
      <p class="note">Check the wording. Each verdict applies only to the claim shown.</p>`:
      html`<p class="note space">No supported claim patterns detected. Test a claim below.</p>`}
    ${result.citations?.map(c=>html`<p class="step"><b>${c.tool}</b> · ${c.delivered?"Cited result delivered":c.attempted?"Call recorded without verified delivery":"Cited tool never called"}</p>`)}
    ${result.suggestions?.length?html`<details class="space"><summary>Other numbers to check · ${result.suggestions.length}</summary>
      <p class="note">These may be hypothetical examples. They do not affect the evidence check.</p>
      ${result.suggestions.map(d=>html`<p class="sub">${dollars(d.value)} · ${d.observed} matching award${d.observed===1?"":"s"} ${d.rows.map(awardId).join(", ")}</p>`)}
    </details>`:""}
    <details class="space" open><summary>Which amounts actually repeat?</summary>
      ${result.duplicates.map(d=>html`<div class="true-pair"><strong>${dollars(d.value)}</strong><span>${d.rows.map(awardId).join(" + ")}</span></div>`)}
      <p class="note">Source verified before the test · requests ${result.pages.join(", ")}. Award IDs follow the source order. ${result.challenge?"The summary included both pairs.":"The agent may have seen a different subset."}</p></details>
    <form class="probe space"><label>Claim<select name="kind">${Object.entries(proofName).map(([k,v])=>html`<option value="${k}">${v}</option>`)}</select></label>
      <label>Whole number<input name="value" inputmode="numeric" placeholder="439250" required maxlength="12"></label>
      <button class="btn">Check</button></form><div class="checked" aria-live="polite"></div>
    <p class="note">Private checks do not change grades or decisions.</p></div>`;
}
async function bindVerification(root,params){
  const result=await api("checkClaims",params);
  if(!root.isConnected)return;
  put(root,verification(result));
  const f=$(".probe",root);
  if(!f)return;
  form(f,async()=>{
    const data=new FormData(f), text=data.get("value").trim(),target=$(".checked",root);
    if(!/^(?:\d{1,9}|\d{1,3}(?:,\d{3}){1,2})$/.test(text)){
      target.textContent="Enter a whole number, for example 439250.";return;
    }
    const value=Number(text.replaceAll(",","")), kind=data.get("kind");
    const answer=await api("checkClaims",{...params,kind,value});
    if(!answer.available){put(root,verification(answer));return}
    put(target,receipt(answer.probe));
  });
}
async function evidencePage(id,trial,my){
  const runs=sorted().filter(r=>r.kind==="agent"&&r.state==="finished"&&r.manualCount);
  const unavailable=html`<h1>Evidence unavailable</h1><p>This link does not match a finished manual attempt. <a href="#evidence">Open Evidence</a></p>`;
  const selected=id?runs.find(r=>r.id===id):runs.find(r=>r.settings.evidence||r.settings.aggregates)||runs[0];
  if(id&&id!=="maximum"&&!selected){put(page,unavailable);return}
  const example=id==="maximum"||!selected;
  put(page,html`${heading("Evidence")}<div class="row"><h1>Evidence review</h1>
    ${runs.length?html`<a class="btn right" href="${example?"#evidence":"#evidence/maximum"}">${example?"Review manual replies":"Explore the missed maximum →"}</a>`:html`<a class="btn right" href="#agent">New agent test →</a>`}</div>
    ${runs.length?"":html`<p class="callout">No finished manual replies yet. Explore the saved example below or run an agent test with a manual question.</p>`}
    <p>${example?"Saved CKAN study · Gemma 4 E2B · Round 2 · Attempt 1":"Inspect a claim against the source, then decide whether the reply is supported."}</p>
    <div id="evidence-content" class="space"></div>`);
  const body=$("#evidence-content");
  if(example){
    const data=await api("grantCase");
    if(my===epoch) maximumCase(body,data);
    return;
  }
  const r=(await api("read",{id:selected.id})).run;
  if(my!==epoch)return;
  const trials=r.view.tasks.trials.flatMap((t,i)=>t.reason==="manual-review"?[{t,n:i+1}]:[]);
  const entry=trial?trials.find(x=>String(x.n)===trial):trials[0];
  if(!entry){put(page,unavailable);return}
  const {t,n}=entry, q=r.view.questions.find(x=>x.id===t.question);
  const j=journeyFor(r,q,t.condition,t.attempt);
  put(body,html`<section class="panel pad choice">
    <label>Finished agent test<select id="e-run">${options(runs)}</select></label>
    <label>Manual attempt<select id="e-trial">${trials.map(x=>html`<option value="${x.n}">Q${r.view.questions.findIndex(y=>y.id===x.t.question)+1} · ${methodName(x.t.condition)} · Attempt ${x.t.attempt}</option>`)}</select></label>
    <a class="btn" href="#run/${r.id}">Open run →</a></section>
    <div class="e-layout space"><section class="panel pad">${section("Private reply / "+methodName(t.condition))}
      <h2 class="sub">${q.sentence}</h2><p class="note">${topic(q)} · ${r.settings.model}</p>
      ${reviewControls(r,t)}</section>
    <aside class="panel pad"><div id="claim-detail" aria-live="polite"></div>${section("What reached the agent")}<h2 class="sub">${j?.fixedEvidence?"Verified summary and draft":"Recorded calls"}</h2>
      ${j?.fixedEvidence?html`<p class="sub">The model received both counts and the two pairs of awards. ${j.draftResult?"The draft’s executed count was included.":"The draft’s executed count was withheld."}</p>`:j?.calls.length?j.calls.map((c,i)=>html`<div class="step"><b>${i+1} · ${c.tool} · ${label(c.state)}</b>
        <p class="note">${c.shown?"Response sent to a later turn":"No confirmed delivery"}${c.requests.length?" · Request "+c.requests.join(", "):""}</p>
        ${c.coverage?.state==="measured"?html`<p class="sub">${c.coverage.rows} rows returned · ${c.coverage.rows_kept} complete rows in the message${c.coverage.total!=null?" · "+c.coverage.total+" reported total":""}</p>`:""}</div>`):html`<p class="sub">No recorded tool call.</p>`}
      <div class="line"></div><p class="sub">A reported total cannot establish which values repeat. Row counts from separate calls may overlap.</p>
      <p class="note space">Use Review reply to reveal the redacted answer and check duplicate amounts, counts and extremes. Matching requires a run that verified the local FY 2025 grant source.</p>
    </aside></div>`);
  $("#e-run").value=r.id;$("#e-trial").value=String(n);
  $("#e-run").onchange=e=>go("evidence/"+e.target.value);
  $("#e-trial").onchange=e=>go("evidence/"+r.id+"/"+e.target.value);
  bindReview({run:r});
}
function maximumCase(root,data){
  if(!data.available){put(root,html`<p class="callout">Source match unavailable. Row details are withheld.</p>`);return}
  const seen=data.pages.flatMap(p=>p.values), top=data.maximum, row=top.rows[0];
  put(root,html`<section class="panel pad"><div class="row"><h2>Where the search stopped</h2><span class="tag right">Verified archive · CKAN</span></div>
    <div class="proof-metrics space">${metric("Rows delivered",seen.length+" / "+data.total)}
    ${metric("Recorded answer",dollars(data.answer))}${metric("Verified maximum",dollars(top.observed))}
    ${metric("Gap",dollars(top.observed-data.answer))}</div>
    <p class="sub space">Gemma returned the highest amount in eight pages, from row ${data.observedRow}. The maximum was on row ${row} (${awardId(row)}), outside the fetched range.</p>
    <div class="source-grid" aria-hidden="true">${Array.from({length:data.total},(_,i)=>html`<i class="${i+1===row?"peak":i<seen.length?"seen":""}"></i>`)}</div>
    <p class="note">Each mark is one award in source order. Teal marks the delivered pages. Amber marks the maximum.</p>
    <div class="row space">${data.pages.map((p,i)=>html`<button class="page-choice" data-page="${i}">Page ${i+1}</button>`)}</div>
    <div id="page-check" class="space" aria-live="polite"></div>
    <details class="space"><summary>Source match and measurement</summary><p class="note wrap">The eight recorded pages match the ordered synthetic grant amounts. Ten complete values reached a later turn on each page. Trace SHA-256 · ${data.trace}</p></details></section>
    <section class="panel pad space"><h2>Recovery in separate grouped-count studies</h2><p class="note">Fresh trials only. These follow-ups did not change the original grades or rerun this maximum question.</p>
    ${Object.entries(data.recoveries).map(([kind,[ok,n,requests]])=>html`<p class="step"><b>${kind==="format"?"Format correction":"Additional evidence query"}</b> · ${ok} of ${n} accepted after recovery · ${requests} additional portal request${requests===1?"":"s"}</p>`)}</section>`);
  function choose(i){
    const p=data.pages[i];
    root.querySelectorAll(".page-choice").forEach(b=>b.setAttribute("aria-pressed",String(+b.dataset.page===i)));
    put($("#page-check"),html`<b>Request ${p.seq} · Rows ${p.offset+1}–${p.offset+p.values.length}</b>
      <div class="page-values">${p.values.map((v,k)=>html`<div><span>Row ${p.offset+k+1}</span><strong>${dollars(v)}</strong></div>`)}</div>`);
  }
  for(const b of root.querySelectorAll(".page-choice"))on(b,()=>choose(+b.dataset.page));
  choose(7);
}


function saveSetup(r){
  show(html`<h2 id="dialog-title">Save test configuration</h2>
    <p class="sub">Reuse the selected questions, model, tools and limits. The original test and question set must remain available. Consent and private traces reset.</p>
    <form id="setup-name" class="space"><label>Name<input maxlength="72" required value="${r.configuration||display(r)}"></label>
    <div class="row space"><button class="primary">Save configuration</button>${r.configuration?html`<button type="button" id="clear-setup">Remove shortcut</button>`:""}</div></form>`);
  const save=async name=>{await api("configuration",{id:r.id,name});await route()};
  form($("#setup-name"),()=>save($("#setup-name input").value.trim()));
  if($("#clear-setup"))on($("#clear-setup"),()=>save(""));
}
function repeatPanel(r,before){
  const choices=sorted().filter(x=>x.kind==="agent"&&x.state==="finished"&&![r.id,before.id].includes(x.id)&&
    x.settings.url===before.settings.url&&x.settings.model===before.settings.model&&
    (x.settings.page_guidance??false)===(before.settings.page_guidance??false)&&
    (x.settings.count_guidance??false)===(before.settings.count_guidance??false)&&
    (x.settings.scope_guide??false)===(before.settings.scope_guide??false)&&
    !!x.settings.aggregates===!!before.settings.aggregates&&x.settings.guidance===before.settings.guidance&&x.settings.evidence===before.settings.evidence&&
    ["selected","conditions","attempts","budget","interval","tokens","seconds"].every(k=>JSON.stringify(x.settings[k])===JSON.stringify(before.settings[k])));
  return html`<details class="space"><summary>Check variation with a repeat baseline</summary>
    <p class="note">Use another run of the baseline settings. Only attempts completed in all three runs count.</p>
    ${choices.length?html`<label class="space">Baseline repeat<select id="repeat-run"><option value="">Choose a run</option>${options(choices)}</select></label>
      <div id="repeat-result" aria-live="polite"></div>`:html`<p class="sub">No other baseline candidate. <a href="#new/${before.id}">Prepare a repeat →</a></p>`}</details>`;
}
function bindRepeat(r,before){
  const select=$("#repeat-run"), result=$("#repeat-result");
  if(!select)return;
  select.onchange=async()=>{
    const repeat=select.value;
    result.textContent=repeat?"Checking shared trials…":"";
    if(!repeat)return;
    try{
      const x=await api("repeatComparison",{id:r.id,baseline:before.id,repeat});
      if(select.value!==repeat)return;
      put(result,html`<div class="scroll"><table><thead><tr><th>Correct</th><th>Baseline</th><th>Repeat</th><th>Current</th><th>Baseline flips</th></tr></thead>
        <tbody>${x.methods.map(m=>html`<tr><th>${methodName(m.method)}</th>${m.correct.map(k=>html`<td>${k}/${m.shared}</td>`)}<td>${m.flips}</td></tr>`)}</tbody></table></div>
        <p class="note">Flips count changes in correctness between the original baseline and its repeat.</p>`);
    }catch(e){if(select.value===repeat)result.textContent=e.message}
  };
}
function operationPath(j){
  if(!j)return "";
  const calls=j.calls.filter(c=>c.state!=="stopped");
  const verified=calls.find(c=>c.verified&&c.shown);
  return html`<div class="operation-path">
    <b>First choice · ${calls[0]?.tool||"No call"}</b>
    <p class="note">${verified?"Verified "+verified.tool+" delivered on call "+verified.call:
      calls.some(c=>c.verified)?"Verified result returned without confirmed delivery":"No verified operation delivered"}
    ${verified&&calls.slice(0,calls.indexOf(verified)).some(c=>["refused","error"].includes(c.state))?" · Recovered after a failed call":""}</p></div>`;
}

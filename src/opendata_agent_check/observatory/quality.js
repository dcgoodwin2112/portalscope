// All assessments and denominators come from the diagnostic reader.
function qualityLabels(row) {
    const q = row.quality;
    const stateFor = (v, yes, no) => v == null ? "Unknown" : v ? yes : no;
    return [
        [human(row.grade).replace(/^./, c => c.toUpperCase()), row.grade === "correct"],
        [stateFor(q.facts, "Match", "Mismatch"), q.facts],
        [stateFor(q.format, "Valid", "Invalid"), q.format],
        [stateFor(row.delivered, "Confirmed", "No"), row.delivered]
    ];
}

function qualityNote(row) {
    const q = row.quality;
    if (q.protocol === "category-counts/1" && q.format === false && q.facts != null)
        return q.facts ? "The counts match. The reply was not a standalone JSON object." :
            "The counts differ and the reply failed the JSON format check.";
    if (q.shape === "labeled" && q.facts) return "All four labels match their counts. The requested ordered answer line is missing.";
    if (q.shape === "invalid-object") return "Expected one JSON object with one count for each category. No complete submission could be checked.";
    if (q.shape === "declined") return "The agent explicitly declined. There is no factual answer to assess.";
    if (q.shape === "prose") return "The final line can be checked for format. Additional claims prevent a whole-reply fact check.";
    if (q.facts === true && !q.format) return "The values match the source. The reply missed the required answer format.";
    if (q.facts === false && q.format) return "The submission follows the format, but its values disagree with the source.";
    if (q.facts === false) return "The values differ from the source and the submission missed the format.";
    if (q.facts === true) return "The values match the source and the submission follows the format.";
    if (q.format === false) return "The reply failed the format check. A complete factual answer could not be identified.";
    return ({clipped:"The recording is incomplete.", stopped:"The trial stopped without a usable final reply.",
        inconsistent:"The reply and recorded decision disagree.", skipped:"The attempt was skipped.",
        unsupported:"The answer protocol is unsupported.", masked:"The reply contains masked text."})[q.shape] ||
        "There is no complete final reply to assess.";
}

function qualityScore(parent,row,summary,step=3) {
    const grid = add(parent,"div",null,"qa-scores");
    const labels = ["Strict grade","Facts","Format","Delivery"];
    const measures = [{passed:summary.strict},summary.facts,summary.format,summary.delivery];
    qualityLabels(row).forEach(([text,ok],i) => {
        const cell = add(grid,"div",null,"qa-score");
        add(cell,"span",labels[i],"cap");
        if (i > step) {
            add(cell,"strong","—","muted");
            return;
        }
        add(cell,"strong",text,ok == null ? "muted" : ok ? "good" : "warn");
        const metric = measures[i];
        add(cell,"small",i ? join(metric.passed+"/"+summary.scheduled+" passed", metric.unknown+" unknown") : summary.strict+"/"+summary.scheduled+" accepted","muted");
    });
}

function qualityCard(parent, title, row, summary, step, pilot = false) {
    const lane = add(parent,"article",null,"qa-card");
    const top = add(lane,"div",null,"flex");
    add(top,"b",title);
    add(top,"span",summary.protocol,"cap");
    qualityScore(lane,row,summary,step);
    if (step >= 2) add(lane,"p",qualityNote(row),"muted");
    if (pilot) lane.classList.add("qa-pilot");
}

function qualityCaption(step, back, next, notes) {
    const bar = $("caption");
    action(bar,"← Back","op-back",null,back,"outline").disabled = step === 0;
    describe(...notes[step]);
    action(bar,["Facts →","Format →","Delivery →","↺ Start over"][step],"op-next",null,next,"go");
}

function operationQuality(rows,sides,op) {
    const visible = state.present ? op.step : 3;
    $("summary").textContent = join("Attempt "+op.attempt+" of "+sides[0].scheduled, "Table ID "+rows[0].table_id,
        "Totals include every scheduled attempt", state.present && "← → Step through");
    rows.forEach((row,i) => qualityCard($("detail"),operationName(row.setup),row,sides[i].quality,visible));
    const notes = [
        ["What did the grader accept?", "The original result is preserved, including missing submissions and stopped trials."],
        ["Did the values match the source?", "Only complete, unambiguous replies can establish factual agreement."],
        ["Could the application read the answer?", rows[0].quality.protocol === "category-counts/1" ?
            "Every category needs one nonnegative integer. Key order is free. Extra text invalidates the submission." :
            "The format check looks for a final answer line with the requested kind of value."],
        ["Was the verified result delivered?", "A later turn confirms receipt. Neither delivery nor a valid format guarantees a correct answer."]
    ];
    qualityCaption(op.step, () => op.step--, () => op.step = (op.step+1)%4,notes);
    $("footer").textContent = join("Operator-declared client setups", "Diagnostics v1 · no regrading",
        bundle.replays && "Private excerpts included");
}

function setupQualityDemo() {
    document.body.classList.add("qa-demo");
    const tabs = $("trial").parentElement;
    tabs.replaceChildren();
    const view = state.quality = {pilot:false, step:2, index:0, sample:16};
    for (const [id,label,pilot] of [["replies","32 replies",false],["pilot","Format pilot",true]]) {
        action(tabs,label,id,!pilot,() => {view.pilot = pilot; view.step = state.present ? 0 : 3;});
    }
    document.addEventListener("keydown",event => {
        if (event.altKey || event.metaKey || event.ctrlKey || event.shiftKey || event.target.matches?.("select")) return;
        if (event.key === "Escape" && state.present) return $("present").click();
        const id = {ArrowRight:"op-next",ArrowLeft:"op-back"}[event.key];
        if (id) {event.preventDefault(); $(id).click();}
    });
}

function qualityMatrix(view, data) {
    const s = data.summary;
    const metrics = [
        ["Strict grade",s.strict,"answers accepted"],
        ["Facts",s.facts.passed,"matched the source"],
        ["Format",s.format.passed,"followed the format"],
        ["Delivery",s.delivery.passed,"results received"]
    ];
    const grid = add($("detail"),"div",null,"qa-metrics");
    const reveal = state.present ? view.step : 3;
    metrics.forEach(([label,value,caption],i) => {
        const cell = action(grid,null,"metric-"+i,view.step === i,() => view.step = i,"qa-metric");
        add(cell,"span","0"+(i+1)+" / "+label,"cap");
        const figure = add(cell,"strong",i <= reveal ? value : "—");
        add(figure,"small"," / "+s.scheduled);
        add(cell,"span",i <= reveal ? caption : "Reveal","muted");
    });
    const stage = add($("detail"),"div",null,"qa-stage");
    const map = add(stage,"section",null,"qa-map");
    const heading = add(map,"div",null,"flex");
    add(heading,"b",metrics[view.step][0]+" · one mark per reply","cap");
    const measure = ["strict","facts","format","delivery"][view.step];
    add(heading,"span", (s[measure].unknown ?? 0)+" unknown","muted");
    const dots = add(map,"div",null,"qa-dots");
    data.trials.forEach((row,i) => {
        const [word, ok] = qualityLabels(row)[view.step];
        const mark = action(dots,ok ? "✓" : ok === false ? "×" : "?", "reply-"+i,view.sample === i,
            () => view.sample = i,"qa-dot "+(ok ? "qa-yes" : "qa-no"));
        mark.setAttribute("aria-label","Reply "+(i+1)+" · "+word);
    });
    add(map,"p","Select a mark to inspect a reconstructed reply.","muted");
    const row = data.trials[view.sample];
    const aside = add(stage,"section",null,"qa-selected");
    add(aside,"span","Reply "+(view.sample+1)+" of "+s.scheduled,"cap");
    const label = row.quality.shape === "labeled" ? "Four labeled counts" : row.quality.format ? "Ordered answer line" : "Four numbers alone";
    add(aside,"h3",reveal >= 2 ? label : qualityLabels(row)[view.step][0]);
    add(aside,"p",reveal >= 2 ? qualityNote(row) : view.step === 0 ?
        "The original grade alone cannot tell us whether the values were right." :
        "Every category in this reply agrees with the source.","muted");
    const notes = [
        ["Half of the replies passed.", "Did the other half get the counts wrong? Check the facts next."],
        ["All 32 replies had the right counts.", "The factual check accepts a complete ordered list or four correct label and count pairs."],
        ["Sixteen replies missed the answer line.", "Fifteen used labels. One supplied the four numbers alone. All lacked the required marker."],
        ["Every attempt received the result.", "Try the format pilot to see how an application can accept category names and still reject wrong values."]
    ];
    qualityCaption(view.step,() => view.step--,() => view.step = (view.step+1)%4,notes);
}

function qualityPilot(view, data) {
    const cases = {
        "missing-marker":["Missing marker","The same counts appear in a bare list and in a keyed object."],
        swapped:["Swapped values","Two unequal counts trade places. Both submissions follow their formats."],
        reordered:["Reordered labels","The four categories arrive in reverse or mixed order. A keyed object can preserve the mapping."],
        "missing-group":["Missing group","One of the required categories is absent."],
        "extra-group":["Extra group","An additional category prevents an exact match to the required set."],
        duplicate:["Repeated category","One category appears twice. A duplicate key must never silently overwrite a prior value."],
        complete:["Complete response","Every category has its correct count in the expected format."]
    };
    select("Pilot scenario","scenario",data.cases.map((r,i) => [i,cases[r.case][0]]),view.index,i => {
        view.index = i; view.step = state.present ? 0 : 3;
    });
    const row = data.cases[view.index];
    const reveal = state.present ? view.step : 3;
    const board = add($("detail"),"div",null,"qa-pair");
    qualityCard(board,"Ordered answer line",row.line,data.line,reveal,true);
    qualityCard(board,"Keyed JSON object",row.keyed,data.keyed,reveal,true);
    const notes = [
        ["Would the submission pass?", "The two protocols have separate scores. Each sees the same seven designed cases."],
        ["Four different counts make swaps visible.", "Each protocol uses the same synthetic source. Missing or extra groups leave agreement unknown."],
        [cases[row.case][0],cases[row.case][1]],
        ["A contract test, without a model run.", "Delivery is unmeasured. These examples test the validators and cannot predict how often agents will comply."]
    ];
    qualityCaption(view.step,() => view.step--,() => view.step = (view.step+1)%4,notes);
}

function renderQualityDemo() {
    const view = state.quality, data = bundle.qualityDemo;
    press($("replies"),!view.pilot);
    press($("pilot"),view.pilot);
    $("identity").textContent = join("Answer quality",view.pilot ? "Matched fixtures" : "DKAN + CKAN","Grouped counts");
    $("context").textContent = "Synthetic demonstration · no model run";
    $("title").textContent = view.pilot ? "Can the format catch a wrong count?" : "Why did only 16 answers pass?";
    $("summary").textContent = view.pilot ? "Four unequal counts · Selected case above each protocol’s totals for all seven cases" :
        "A reconstruction of 32 replies from the grant study · Original grades preserved";
    if (view.pilot) qualityPilot(view,data); else qualityMatrix(view,data);
    $("footer").textContent = join("Offline Observatory","Diagnostics v1","← → Step through","Esc exits Present");
}

function acceptanceNote(d) {
    if (d.accepted) return "Accept · The submitted counts agree with the verified result from call "+d.call+".";
    const why = {
        "no-call":"The agent answered without making a tool call.",
        "source-unverified":"No recorded call establishes the requested table, field and grouping.",
        "source-mismatch":"The returned counts differ from the reference.",
        "incomplete-record":"The recording cannot establish the full sequence.",
        "result-unverified":"The complete result could not be verified.",
        "delivery-unconfirmed":"Receipt before the answer could not be confirmed.",
        "counts-disagree":"The submitted counts differ from the verified result.",
        "invalid-format":"The reply failed the requested format.",
        "submission-unknown":"A complete submission could not be verified.",
        "counts-unknown":"The submitted counts are ambiguous."
    };
    return "Hold for review · "+why[d.reason];
}

function acceptanceView(rows, sides, op) {
    const reveal = op.step;
    $("summary").textContent = join("Decision replay", rows[0].quality.protocol, "Attempt "+op.attempt,
        "All scheduled attempts included", state.present && "← → Step through");
    rows.forEach((row,i) => {
        const d = row.decision, totals = sides[i].decision, n = totals.scheduled;
        const lane = add($("detail"), "article", null, "qa-card");
        const head = add(lane, "div", null, "flex");
        add(head,"b",operationName(row.setup));
        add(head,"span",reveal === 3 ? "Original grade · "+human(row.grade) : "Step "+(reveal+1)+" of 4","cap");
        const grid = add(lane,"div",null,"qa-scores");
        const stage = (index,label,value,ok,note) => {
            const cell = add(grid,"div",null,"qa-score");
            add(cell,"span",label,"cap");
            if (reveal < index) return add(cell,"strong","—","muted");
            add(cell,"strong",value,ok == null ? "muted" : ok ? "good" : "warn");
            add(cell,"small",note,"muted");
        };
        const received = d.evidence === "confirmed";
        stage(0,"Format alone",d.format_only ? "Accept" : "Hold",d.format_only,totals.format_only+"/"+n+" accepted");
        stage(1,"Portal evidence",received ? "Turn "+d.received_turn : d.evidence === "no-call" ? "No call" : "Unverified",
            received,totals.confirmed+"/"+n+" confirmed");
        stage(2,"Facts",qualityLabels(row)[1][0],row.quality.facts,totals.unknown_facts+" unknown");
        stage(3,"With evidence",d.accepted ? "Accept" : "Hold",d.accepted,totals.accepted+"/"+n+" accepted");
        if (reveal === 3) add(lane,"p",acceptanceNote(d),"muted");
    });
    const notes = [
        ["Would the application accept the format?", "A readable answer can still be a guess."],
        ["Did the result reach the agent?", "Check the table, field and operation on the same call, then confirm a later turn."],
        ["Do all the counts match?", "A real zero is valid when the source confirms it."],
        ["Would we release the answer?", "Only a valid submission supported by the delivered result passes. The original grade stays unchanged."]
    ];
    const bar = $("caption");
    action(bar,"← Back","op-back",null,() => op.step--,"outline").disabled = op.step === 0;
    describe(...notes[op.step]);
    action(bar,["Evidence →","Facts →","Decision →","↺ Start over"][op.step],"op-next",null,() => op.step = (op.step+1)%4,"go");
    $("footer").textContent = join("Offline decision replay", "No automatic retry", bundle.replays && "Private excerpts included");
}

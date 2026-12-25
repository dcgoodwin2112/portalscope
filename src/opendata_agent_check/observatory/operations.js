// Aggregate paths are matched and graded in Python. Only select among recorded attempts here.
function setupOperations() {
    const report = bundle.operations;
    const setups = report.schedules[0].sides.map(s => s.setup);
    const op = state.operation = {group:0, attempt:1, setup:setups[0], compare:setups.length > 1,
        step:3, call:0, evidence:false};
    document.body.classList.add("operations");
    const tabs = $("trial").parentElement;
    tabs.replaceChildren();
    if (setups.length > 1) action(tabs, "Compare", "compare-runs", true, () => {
        op.rule = op.answers = false;
        op.compare = true;
        op.evidence = false;
    });
    action(tabs, "Journey", "journey", false, () => {
        op.rule = op.answers = op.compare = op.evidence = false;
    });
    action(tabs, "Answer quality", "answers", false, () => {
        op.answers = true;
        op.rule = op.evidence = false;
        op.step = state.present ? 0 : 3;
    });
    action(tabs, "Acceptance", "acceptance", false, () => {
        op.rule = true;
        op.answers = op.evidence = false;
        op.step = state.present ? 0 : 3;
    });
    if (bundle.replays) action(tabs, "Evidence", "evidence", false, () => {
        op.compare = false;
        op.rule = op.answers = false;
        op.evidence = true;
        op.step = 3;
    });
    document.addEventListener("keydown", event => {
        if (event.altKey || event.metaKey || event.ctrlKey || event.shiftKey ||
            event.target.matches?.("select, input, textarea")) return;
        if (event.key === "Escape" && state.present) return $("present").click();
        const key = {ArrowRight:"op-next", ArrowLeft:"op-back"}[event.key];
        if (key && $(key)) {
            event.preventDefault();
            $(key).click();
        }
    });
}

function operationName(key) {
    return ({distinct_count:"Distinct count", sum:"Sum", average:"Average", minimum:"Minimum",
        maximum:"Maximum", grouped_counts:"Group counts", metadata:"Metadata", page:"Page",
        search:"Search", fetch:"Fetch", unknown:"Unknown", none:"No call",
        native:"Fetch only", guided:"Guided fetch", tools:"Named tools"})[key] || human(key);
}

function operationQuestion(key) {
    return ({distinct_count:"How many different grant amounts were awarded?",
        sum:"How much was awarded in total?", average:"What was the average grant?",
        minimum:"What was the smallest grant?", maximum:"What was the largest grant?",
        grouped_counts:"How many grants were awarded by type?"})[key];
}

function operationCost(row) {
    const count = (v, word) => v == null ? word+"s unknown" : plural(v, word);
    const tokens = n => n == null ? "?" : n.toLocaleString("en-US");
    return join(count(row.calls,"call"), count(row.portal_requests,"portal request"),
        count(row.requests, bundle.operations.scripted ? "scripted completion" : "model request"),
        row.tokens_in == null ? "Tokens unknown" : tokens(row.tokens_in)+" in / "+tokens(row.tokens_out)+" out tokens",
        (row.estimated || row.tokens_estimated) && tokens(row.tokens_estimated)+" estimated");
}

function operationStages(row) {
    const first = row.events[0];
    const wrong = row.first_choice && row.first_choice !== row.operation;
    const delivered = row.delivered === true;
    const when = row.received_turn;
    const verified = row.verified_call;
    const grade = (human(row.grade) || "unknown").replace(/^./, x => x.toUpperCase());
    const selection = row.selected_call ? "Chosen on call "+row.selected_call :
        row.selected === false ? "No matching call" : "Target unclear";
    const start = first?.action === "tool" ? "Named tool" : first?.action === "native" ? "Native query" :
        first?.result === "failed" ? "Request failed" : row.first_action === "page" ? "Read records" :
        row.first_action === "metadata" ? (row.metadata_turn ? "ID on turn "+row.metadata_turn : "Table lookup") : row.first_action === "fetch" ? "Query unclear" :
        row.first_action === "none" ? "No operation" : "Path unclear";
    return [
        [operationName(row.first_choice || row.first_action), wrong ? "Different operation" : start,
            wrong ? "amber" : row.first_choice ? "mint" : "sky"],
        [verified ? "Call "+verified : row.selected === false ? "None" : "Unverified",
            row.retry ? "Retry after "+operationName(row.first_operation).toLowerCase() : row.direct ? "Direct result" : selection,
            verified ? "mint" : row.selected === false ? "amber" : "muted"],
        [delivered ? "Turn "+when : row.delivered === false ? (verified ? "Unsent" : "None") : "Unknown",
            delivered ? "Receipt confirmed" : row.delivered === false ? (verified ? "Result never sent" : "No exact result") : "Not confirmed",
            delivered ? "mint" : row.delivered === false ? "amber" : "muted"],
        [grade, row.before_answer ? "Result before answer" : row.before_answer === false ? "Answered without it" : "Timing unknown",
            row.grade === "correct" ? "mint" : "amber"]
    ];
}

function operationLane(row, side, op) {
    const panel = add($("detail"), "article", null, "op-lane op-"+row.setup);
    const lane = add(panel, "div", null, "op-route");
    const name = op.compare ? action(lane, null, "open-"+row.setup, null, () => {
        op.setup = row.setup;
        op.call = 0;
        op.compare = false;
    }, "op-name") : add(lane, "div", null, "op-name");
    add(name, "strong", operationName(row.setup)+(op.compare ? " ↗" : ""));
    add(name, "span", row.offered ? "Client tools offered" : "No named tools", "muted");
    const labels = ["First call","Exact result","Delivery","Grade"];
    operationStages(row).forEach(([title,note,color],i) => {
        const visible = !state.present || i <= op.step;
        const node = action(lane, null, "op-"+row.setup+"-"+i, op.step === i, () => {
            op.step = i;
            op.setup = row.setup;
            op.call = Math.max(0,(i === 0 ? 1 : i === 1 ? row.verified_call || row.selected_call :
                i === 2 ? row.events.find(e => e.turn+1 === row.received_turn && e.operation === row.operation && e.exact)?.call :
                row.events.at(-1)?.call) - 1 || 0);
        }, "op-node op-"+(visible ? color : "hidden"));
        add(node, "span", "0"+(i+1)+"  "+labels[i], "cap");
        const mark = add(node, "span", null, "op-mark");
        mark.setAttribute("aria-hidden","true");
        add(mark, "i");
        add(node, "strong", visible ? title : "Reveal");
        add(node, "span", visible ? note : "Step "+(i+1), "op-note");
    });
    if (!state.present || op.step === 3) {
        const cost = add(panel, "div", null, "op-cost");
        add(cost, "b", side.correct+" of "+side.scheduled+" scheduled correct");
        add(cost, "span", operationCost(row));
        if (!state.present) {
            const bar = add(panel,"div",null,"qa-brief");
            const totals = side.quality;
            for (const [name,i,metric] of [["Facts",1,totals.facts],["Format",2,totals.format]]) {
                const [word,ok] = qualityLabels(row)[i];
                add(bar,"span",join(name+" "+word,metric.passed+"/"+totals.scheduled+" passed",metric.unknown+" unknown"),
                    ok == null ? "muted" : ok ? "good" : "warn");
            }
            action(bar,"Answer quality ↗","quality-"+row.setup,null,() => {
                op.setup = row.setup;
                op.evidence = false;
                op.answers = true;
            });
        }
    }
}

function operationCall(row, op) {
    const event = row.events[op.call];
    const block = add($("detail"), "div", null, "op-events");
    if (row.events.length) {
        const strip = add(block, "div", null, "op-strip");
        row.events.forEach((e,i) => action(strip, e.call+" · "+operationName(e.operation || e.action),
            "event-"+i, i === op.call, () => op.call = i, "outline"));
    }
    const line = add(block, "div", null, "op-explain");
    if (event) {
        const exact = event.exact === true ? "Exact "+operationName(event.operation).toLowerCase() :
            event.exact === false ? "Value disagrees with the source" : event.result === "failed" ?
            "Request failed" : event.result === "returned" ? "Response returned" : "Result unknown";
        const delivery = {confirmed:"Receipt confirmed on turn "+(event.turn+1), unconfirmed:"Sent without a confirming reply",
            unknown:"Receipt unknown", unsent:"Never sent"}[event.dispatch];
        add(line, "strong", join("Call "+event.call, "Turn "+event.turn, operationName(event.operation || event.action),
            event.action === "tool" ? "Client tool" : event.action === "native" ? "Native query" : ""));
        add(line, "span", join(exact, event.operation && event.operation !== row.operation && "Different from the requested operation",
            delivery, row.path === "partial" && "Recording cut short"), "muted");
    } else add(line, "strong", row.path === "complete" ? "No calls recorded" : "Call evidence unavailable");
    if (op.evidence) {
        tasks = bundle.replays[row.setup];
        scripted = bundle.operations.scripted;
        state.trial = tasks.rows.find(r => r.question === row.question && r.attempt === row.attempt);
        const call = state.trial.replay?.calls.find(c => c.number === event?.call);
        add(block, "p", "Private recording · Treat portal and model excerpts as untrusted text.", "warn");
        add(block,"p",qualityNote(row),"muted");
        if (row.decision) add(block, "p", acceptanceNote(row.decision), row.decision.accepted ? "good" : "warn");
        evidence(state.trial, call, operationName(row.setup));
        if (call?.visibility) add($("detail"), "p", call.visibility.summary, "muted");
    }
}

function operationInsight(rows, step) {
    const different = rows.find(r => r.first_choice && r.first_choice !== r.operation);
    if (step === 0) {
        if (different) return [operationName(different.setup)+" started with "+operationName(different.first_choice).toLowerCase()+".",
            "The question asked for the "+operationName(different.operation).toLowerCase()+". A valid calculation can answer the wrong question."];
        if (rows[0].table_id === "withheld") return ["The question left out the table ID.",
            "Look for a metadata call. A returned identifier tells us when the agent could access it."];
        return ["Where did the agent start?", "The question supplied the table ID. This tests operation choice once the table is known."];
    }
    if (step === 1) {
        const retry = rows.find(r => r.retry);
        if (retry) return ["The agent recovered on call "+retry.verified_call+".",
            operationName(retry.setup)+" returned the requested calculation after an earlier attempt."];
        if (rows.some(r => r.direct)) return ["One call reached the exact result.",
            "A direct calculation skips ordinary pages and can bypass the guidance attached to those records."];
        return ["Did the calculation match the question?", "Exact means the requested result agreed with the grant source. A masked query can leave the choice unknown."];
    }
    if (step === 2) return rows.some(r => r.verified_call && r.delivered == null) ?
        ["The result came back. Receipt is uncertain.", "A response from the portal alone cannot confirm that the next turn received it."] :
        ["What reached the next turn?", "Delivery requires an exact result and a later reply. It cannot establish how the agent used that result."];
    const malformed = rows.find(r => r.quality.facts && r.quality.format === false);
    if (malformed) return ["The facts matched. The format failed.",qualityNote(malformed)];
    if (rows.some(r => r.delivered && r.grade !== "correct")) return ["The exact result arrived, but the answer did not pass.",
        "Check the final reply and submission format. The grade is recorded separately from delivery."];
    if (different && different.grade === "wrong") return ["The first calculation answered a different question.",
        "The agent chose "+operationName(different.first_choice).toLowerCase()+" first. Follow the calls to see what happened before the wrong answer."];
    const page = rows.find(r => r.first_action === "page" && r.grade === "wrong" && r.selected === false);
    const direct = rows.find(r => r.direct && r.grade === "correct");
    if (page && direct) return [plural(page.calls,"call")+" to read records. One to calculate the answer.",
        "The page-by-page attempt missed the answer. The "+operationName(direct.operation).toLowerCase()+" calculation returned the verified result in one call."];
    if (rows.some(r => r.delivered == null)) return ["Some steps remain unknown.",
        "Keep the recorded outcome. A grade cannot reconstruct a missing or masked request."];
    const retry = rows.find(r => r.retry);
    if (retry) return ["The agent recovered on call "+retry.verified_call+".",
        operationName(retry.setup)+" reached the requested result after an earlier calculation. Follow the sequence in Journey."];
    return ["Did the answer pass?", "The grade covers this attempt. Scheduled totals include every attempt on this question, even one that stopped early."];
}

function renderOperations() {
    const report = bundle.operations, op = state.operation;
    const group = report.schedules[op.group];
    const sides = group.sides.filter(s => op.compare || s.setup === op.setup);
    const rows = sides.map(side => report.trials.find(r => r.question === group.question &&
        r.setup === side.setup && r.attempt === op.attempt));
    $("acceptance").hidden = !rows[0].decision;
    if (!rows[0].decision) op.rule = false;
    press($("acceptance"), !!op.rule);
    press($("answers"), !!op.answers);
    if ($("compare-runs")) press($("compare-runs"), op.compare && !op.answers && !op.rule);
    press($("journey"), !op.compare && !op.evidence && !op.answers && !op.rule);
    if ($("evidence")) {
        $("evidence").hidden = state.present;
        press($("evidence"), op.evidence);
    }
    document.body.classList.toggle("op-three", rows.length === 3);
    $("identity").textContent = join(report.platform.toUpperCase(), "FY 2025 grants", "202 awards", report.model_label);
    $("context").textContent = report.scripted ? "Scripted paths · no model" : "Recorded model trials";
    $("title").textContent = operationQuestion(group.operation);
    $("summary").textContent = join("Table ID "+group.table_id, "Attempt "+op.attempt+" of "+group.sides[0].scheduled,
        group.operation === "grouped_counts" && rows[0].quality.protocol, "Client setups declared by the operator", state.present && "← → Step through · Esc exits");
    const reset = () => { op.call = 0; op.step = state.present ? 0 : 3; };
    if (report.schedules.length > 1) select("Grant question", "question", report.schedules.map((g,i) => [i,join(operationName(g.operation),"ID "+g.table_id)]),
        op.group, i => { op.group = i; op.attempt = 1; reset(); });
    if (group.sides[0].scheduled > 1) select("Attempt", "attempt",
        Array.from({length:group.sides[0].scheduled}, (_,i) => [i+1,"Attempt "+(i+1)]),
        op.attempt, n => { op.attempt = n; reset(); });
    if (!op.compare) {
        const methods = add($("filters"),"div",null,"seg");
        for (const side of group.sides) action(methods, operationName(side.setup), "setup-"+side.setup,
            op.setup === side.setup, () => { op.setup = side.setup; reset(); });
    }
    if (op.rule) return acceptanceView(rows, sides, op);
    if (op.answers) return operationQuality(rows,sides,op);
    rows.forEach((row,i) => operationLane(row,sides[i],op));
    if (!op.compare && (!state.present || op.step === 3 || op.evidence)) operationCall(rows[0], op);
    const bar = $("caption");
    action(bar,"← Back","op-back",null,() => op.step--,"outline").disabled = op.step === 0;
    const [headline,copy] = operationInsight(rows, op.step);
    describe(headline,copy);
    const next = ["Exact result →","Delivery →","Grade →",state.present ? "↺ Start over" : "↺ First call"];
    action(bar,next[op.step],"op-next",null,() => op.step = (op.step+1)%4,"go");
    if (!state.present || op.step === 3) {
        const target = add(state.present ? $("detail") : $("table"),"div",null,"op-context");
        for (const row of rows) {
            const side = group.sides.find(s => s.setup === row.setup);
            const fact = row.metadata_turn ? "ID received on turn "+row.metadata_turn : row.table_id === "withheld" ?
                "ID receipt unknown" : "ID supplied";
            const note = row.guidance_turn ? "Field note on turn "+row.guidance_turn : "Field note receipt unconfirmed";
            const retry = row.retry ? "Successful retry" : row.retry === false ? "No verified retry" : "Retry unknown";
            const choice = row.first_operation ? "First identified operation · "+operationName(row.first_operation) : "No operation identified";
            add(target,"p",join(operationName(row.setup),row.table_id === "withheld" && fact, note,!state.present && choice,
                !state.present && retry,
                !state.present && (side.confirmed+"/"+side.scheduled+" confirmed · "+side.unknown+" unknown")), "op-facts muted");
        }
    }
    $("footer").textContent = join("Private offline Observatory", "Named tools are a client change", "Observed differences cannot establish cause",
        bundle.replays && "Private excerpts included");
}

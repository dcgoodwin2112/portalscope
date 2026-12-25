// Journey, Evidence and Compare all use the call selected by replay.
function firstDataCall(row) {
    const calls = row?.replay?.calls || [];
    return calls.find(c => c.visibility)?.number ?? calls[0]?.number ?? null;
}

function noData(call) {
    if (!tasks.dataVisibility) return "This run has no data tracking. A saved excerpt cannot establish what fit.";
    if (!tasks.log) return "The request log is missing. Coverage and delivery cannot be verified.";
    if (!call) return "No recorded call is selected. Choose a trial with a table request.";
    return "No matching table measurement for this call. Missing evidence does not mean zero rows.";
}

function dataEvidence(call) {
    const panel = add($("detail"), "div", null, "data-proof");
    add(panel, "b", join("Data visibility", call && "Call "+call.number), "cap");
    if (!call?.visibility) return add(panel, "p", noData(call));
    for (const [i, label] of ["Request", "Response", "Preview", "Delivery"].entries()) {
        const stage = call.visibility.steps[i];
        const line = add(panel, "p");
        add(line, "b", label+" · "+stage.value+" · ");
        add(line, "span", join(stage.title, stage.detail));
    }
    if (call.data?.endsWith("[truncated]"))
        add(panel, "p", "The saved excerpt below was shortened separately.", "muted sub");
    action(panel, "Explore this call →", "explore-data", null, () => {
        state.guided = state.proof = false;
        state.visibility = true;
        choose(state.trial, call.number);
    }, "outline");
}

function dataMarks(parent, stage) {
    const [included, total, unit, outside] = stage.marks;
    add(parent, "span", stage.value, "dv-number");
    add(parent, "span", unit === "rows" && outside === "outside this page" ?
        "rows returned / reported" : "complete "+unit+" in the preview", "dv-unit");
    if (!total) return;
    const chart = add(parent, "div", null, "dv-chart");
    chart.setAttribute("aria-hidden", "true");
    // A mark is a counted unit, never an identified source row. Bound the DOM for large datasets.
    if (total <= 240) {
        const svg = document.createElementNS("http://www.w3.org/2000/svg","svg");
        const columns = Math.min(total, Math.ceil(Math.sqrt(total * 4)));
        const rows = Math.ceil(total / columns);
        svg.setAttribute("viewBox", [0,0,columns*16,rows*16].join(" "));
        for (let n=0; n<total; n++) {
            const dot = document.createElementNS(svg.namespaceURI,"circle");
            dot.setAttribute("cx", 8+16*(n%columns));
            dot.setAttribute("cy", 8+16*Math.floor(n/columns));
            dot.setAttribute("r", n < included ? 5.7 : 4.6);
            dot.setAttribute("class", n < included ? "dv-in" : "dv-out");
            svg.append(dot);
        }
        chart.append(svg);
    } else {
        const meter = add(chart, "progress");
        meter.max = total;
        meter.value = included;
    }
    const legend = add(parent, "div", null, "dv-legend");
    add(legend, "span", "● "+included.toLocaleString("en-US")+(outside === "outside this page" ? " returned" : " fit"), "good");
    if (included < total) add(legend, "span", "○ "+(total-included).toLocaleString("en-US")+" "+outside, "warn");
}

function dataJourney(row, calls) {
    document.body.classList.add("showing-data");
    const main = $("detail");
    const call = calls.find(c => c.number === state.frame);
    const choices = add(main, "div", null, "dv-choices flex");
    add(choices, "span", join(labels[row.condition], "Attempt "+row.attempt), "cap");
    const tabs = add(choices, "div", null, "seg");
    for (const c of calls) {
        const button = action(tabs, "Call "+c.number, "data-call-"+c.number, c === call, () => choose(row, c.number));
        if (c.visibility && !state.present) button.title = c.visibility.summary;
    }
    const tracked = calls.filter(c => c.visibility);
    if (!call?.visibility) {
        add(main, "p", noData(call), "data-proof");
        if (tracked.length) action(main, "Go to measured call "+tracked[0].number, "dv-next", null,
            () => choose(row, tracked[0].number), "go");
        describe("Data visibility unknown", "Select another call or inspect Evidence for the recorded events.");
        return;
    }
    const v = call.visibility;
    $("summary").textContent = join("Data visibility", "One call at a time", row.replay.cut && "Recording cut short",
        state.present && "← → Step through · Esc exits");
    const index = state.dataStep ?? 2;
    const names = ["Request", "Response", "Preview", "Delivery"];
    const steps = add(main, "div", null, "dv-steps");
    const selected = v.steps[index];
    names.forEach((name, i) => {
        const button = action(steps, null, "dv-stage-"+i, i === index, () => state.dataStep = i);
        add(button, "span", "0"+(i+1), "cap");
        add(button, "b", name);
        if (!state.present || i <= index) {
            const stage = v.steps[i];
            add(button, "small", stage.value+(stage.marks ? " "+stage.marks[2] : ""));
        }
    });
    const exhibit = add(main, "div", null, "dv-exhibit");
    const visual = add(exhibit, "div", null, "dv-visual");
    const copy = add(exhibit, "div", null, "dv-copy");
    const chart = selected.marks ? selected : index === 3 ? v.steps[2] : selected;
    if (chart.marks) dataMarks(visual, chart);
    else {
        add(visual, "span", index === 0 ? "Requested page size" : names[index], "cap");
        add(visual, "strong", selected.value, "dv-number");
        add(visual, "span", join("Call "+call.number, "Turn "+call.turn,
            call.requests[0] && "Request #"+call.requests[0].seq), "dv-unit");
    }
    add(copy, "div", join("0"+(index+1)+" / 04", names[index]), "cap");
    add(copy, "h3", selected.title);
    add(copy, "p", selected.detail);
    if (index === 3) add(copy, "b", selected.value, call.dispatch === "confirmed" ? "good" : "warn");
    if (index === 3) {
        add(copy, "p", join("Recorded outcome", human(row.outcome), row.reason), tone(row.outcome));
    } else if (index === 2) {
        add(copy, "p", selected.marks && selected.marks[0] < selected.marks[1] ?
            "Test a response with fewer fields so more records fit." :
            "Input limit per field · "+v.limit.toLocaleString("en-US")+" characters", "sub muted");
    } else if (index === 1) {
        add(copy, "p", selected.marks && selected.marks[0] < selected.marks[1] ?
            "Check whether the agent requests the remaining pages." :
            join(requestLine(call.requests[0]), "Counts apply to this query."), "sub muted");
    }
    const bar = $("caption");
    const previous = action(bar, "← Back", "dv-back", null, () => moveData(-1), "outline");
    previous.disabled = !index && call === tracked[0];
    const line = add(bar, "span", join("Call "+call.number+(row.replay.cut ? " · Recording cut" : " of "+calls.length),
        names[index], selected.value, selected.title), "dv-position");
    line.setAttribute("aria-atomic","true");
    const next = index < 3 ? names[index+1]+" →" : call !== tracked.at(-1) ? "Next call →" : "↺ Start again";
    action(bar, next, "dv-next", null, () => moveData(1), "go");
    if (!state.present) {
        const table = add($("table"), "div", null, "dv-list");
        add(table, "h3", "Data visibility · selected trial", "cap");
        for (const c of calls) {
            const button = action(table, null, "dv-row-"+c.number, c === call, () => choose(row,c.number), "line");
            add(button, "b", "Call "+c.number);
            add(button, "span", c.visibility?.summary || noData(c));
        }
    }
}

function moveData(direction) {
    const calls = state.trial.replay.calls.filter(c => c.visibility);
    const index = calls.findIndex(c => c.number === state.frame);
    const stage = (state.dataStep ?? 2) + direction;
    if (stage >= 0 && stage <= 3) state.dataStep = stage;
    else if (index + direction >= 0) {
        choose(state.trial, (calls[index + direction] || calls[0]).number);
        state.dataStep = direction > 0 ? 0 : 3;
    }
}

document.addEventListener("keydown", event => {
    if (!document.body.classList.contains("showing-data") || event.altKey || event.metaKey ||
        event.ctrlKey || event.shiftKey || event.target.matches?.("select, input, textarea")) return;
    if (event.key === "Escape" && state.present) return $("present").click();
    const key = {ArrowRight:"dv-next", ArrowLeft:"dv-back"}[event.key];
    if (key && $(key)) {
        event.preventDefault();
        $(key).click();
    }
});

function dataComparison(row, condition, match, runs, right) {
    const sides = [0,right].map((i,j) => {
        const trial = runs[i].rows.find(r => r.question === match.questions[j] &&
            r.attempt === match.attempt && r.condition === condition.condition);
        return {i, trial, calls:trial.replay?.calls || []};
    });
    const numbers = [...new Set(sides.flatMap(s => s.calls.filter(c => c.visibility).map(c => c.number)))].sort((a,b) => a-b);
    const selected = selection.focus?.match === match && numbers.includes(selection.focus.number) ?
        selection.focus.number : numbers[0];
    const tabs = add(row, "div", null, "seg");
    for (const number of numbers) {
        action(tabs, "Call "+number, "dv-pair-"+number, number === selected,
            () => selection.focus = {match, number, step:2});
    }
    const question = runs[0].questions[match.questions[0]];
    add(row, "span", question.sentence, "muted");
    const lane = add($("detail"), "div", null, "dv-compare");
    for (const {i,trial,calls} of sides) {
        const call = calls.find(c => c.number === selected);
        const part = add(lane, "div", null, "dv-snapshot");
        const heading = add(part, "div", null, "flex");
        add(heading, "b", join(roleName(i), call && "Call "+selected, trial.replay?.cut && "Recording cut"), "cap");
        add(heading, "span", join("Recorded outcome", human(trial.outcome)), tone(trial.outcome));
        if (!call?.visibility) {
            add(part, "p", runs[i].dataVisibility && !runs[i].log ? "Request log unavailable" :
                "No verified measurement at this position.", "muted");
        } else {
            const [request, response, preview, delivery] = call.visibility.steps;
            if (preview.marks) dataMarks(part, preview);
            else add(part, "h3", response.title);
            add(part, "p", join("Requested limit", request.value, response.title, response.value+" returned"));
            add(part, "p", join(preview.title, delivery.value), "muted");
        }
        const button = action(part, call ? "Explore "+roleName(i)+" · Call "+selected+" ↗" : "Open "+roleName(i)+" ↗",
            "dv-open-"+i, null, () => inspectRun(i,match,condition.condition,call?.number), "outline");
        if (call?.visibility) button.title = call.visibility.summary;
    }
    describe("Does each call ask for the same data?",
        "Check the requests on both sides. A larger preview alone cannot establish why an answer changed.");
}

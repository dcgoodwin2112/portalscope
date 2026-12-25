// The page never matches trials or computes grades. Switch only among Python's cohorts.
function roleName(i) {
    return ["Before", "After", "Repeat"][i];
}

function modelName(run) {
    return run.model.provider === "scripted" ? "Scripted demonstration" : join(run.model.provider, run.model.name);
}

// Python supplies the local question ordinals in display order, followed by the third run.
function roleIndex(i) {
    return i === 0 ? 0 : i === selection.pair+1 ? 1 : 2;
}

function rememberTrial() {
    if (selection.run === null) return true;
    if (!state.trial) return false;
    const pair = comparison.groups[selection.group].pairs[selection.pair];
    const method = pair.conditions?.find(c => c.condition === state.trial.condition);
    const index = method?.trials.findIndex(t => t.questions[roleIndex(selection.run)] === state.question &&
        t.attempt === state.attempt);
    if (index >= 0) {
        selection.method = method.condition;
        selection.trial = index;
        // A call number is local to its trial. Retain it only on this exact matched pair.
        selection.focus = state.visibility ? {match:method.trials[index], number:state.frame, step:state.dataStep} : null;
    }
    return index >= 0;
}

function setupComparison() {
    const tabs = $("check").parentElement;
    add(tabs, "button", "Compare", "compare-tab").id = "compare-runs";
    $("compare-runs").onclick = () => {
        pause();
        rememberTrial();
        selection.run = null;
        render();
    };
    for (let i=0; i<3; i++) {
        const tab = add(tabs, "button", roleName(i));
        tab.id = "run-"+i;
        tab.onclick = () => {
            const matched = rememberTrial();
            const pair = comparison.groups[selection.group].pairs[selection.pair];
            const method = pair.conditions?.find(c => c.condition === selection.method) || pair.conditions?.[0];
            const match = matched && method?.trials[selection.trial];
            const focus = selection.focus?.match === match ? selection.focus : null;
            inspectRun(i, match, method?.condition, focus?.number);
            if (focus && state.visibility && state.frame === focus.number) state.dataStep = focus.step;
            render();
        };
    }
}

function inspectRun(i, match, method, position = null) {
    pause();
    selection.run = i;
    const group = comparison.groups[selection.group];
    const run = group.runs[i];
    checks = group.portal ? run : null;
    tasks = group.portal ? null : run;
    scripted = tasks?.model.provider === "scripted";
    state = {portal:group.portal, present:state.present, guided:!!tasks?.tracking, stage:1,
        reveal:state.present ? 0 : 2, question:0, attempt:1, trial:null, finding:null};
    state.visibility = !!tasks?.dataVisibility;
    if (state.visibility) state.guided = false;
    if (match) {
        state.question = match.questions[roleIndex(i)];
        state.attempt = match.attempt;
        const row = tasks.rows.find(r => r.question === state.question && r.attempt === state.attempt && r.condition === method);
        choose(row, row.replay?.calls.some(c => c.number === position) ? position : null);
        state.reveal = 2;
    }
}

function comparisonHeader() {
    const {groups, change} = comparison;
    const group = groups[selection.group];
    const {runs, pairs, portal} = group;
    const active = selection.run === null;
    document.body.classList.toggle("comparing", active);
    press($("compare-runs"), active);
    for (let i=0; i<3; i++) {
        $("run-"+i).hidden = i >= runs.length;
        press($("run-"+i), selection.run === i);
    }
    if (!active) return false;
    const first = runs[0], right = selection.pair+1, pair = pairs[selection.pair];
    $("title").classList.remove("long");
    $("identity").textContent = join(first.platform?.toUpperCase(), first.origin + (first.path || ""), "Intended change", change);
    $("context").textContent = portal ? "Saved portal checks" : modelName(first);
    $("warning").textContent = "";
    $("footer").textContent = join("Private offline comparison", "The change is operator-declared. Counts alone cannot establish cause.",
        "Present only changes the view");
    if (groups.length > 1) select("Comparison set", "groups", groups.map((g,i) =>
        [i, g.portal ? "Portal checks" : join("Agent set "+(i+1), modelName(g.runs[0]))]),
        selection.group, i => { selection.group = i; selection.pair = selection.trial = 0; selection.method = "fetch-guided"; });
    const method = pair.conditions?.find(c => c.condition === selection.method) || pair.conditions?.[0];
    if (pair.conditions?.length) {
        const methods = add($("filters"), "div", null, "seg");
        for (const c of pair.conditions) action(methods, labels[c.condition], "method-"+c.condition,
            c === method, () => { selection.method = c.condition; selection.trial = 0; });
    }
    if (pairs.length > 1) {
        const toggle = add($("filters"), "div", null, "tabs");
        pairs.forEach((p,i) => action(toggle, i ? "Baseline repeat" : "Portal change", "pair-"+i,
            i === selection.pair, () => { selection.pair = i; selection.trial = 0; }));
    }
    if (portal) changedChecks(pair, right);
    else if (pair.problems.length) {
        $("title").textContent = "These runs cannot be compared";
        $("summary").textContent = "Check the setup · "+pair.problems.join(" · ");
        const cards = add($("detail"), "div", null, "cards");
        runs.forEach((run,i) => {
            const card = action(cards, null, "inspect-"+i, null, () => inspectRun(i), "card");
            add(card, "span", roleName(i)+" ↗", "cap");
            add(card, "strong", modelName(run));
            add(card, "span", join(run.origin, run.started), "muted");
        });
        describe("Inspect each recording separately", "Match the portal, model, settings and access method before measuring a difference.");
    } else {
        const other = pairs[1-selection.pair]?.conditions.find(c => c.condition === method.condition);
        const tracked = method.trials.length && (first.dataVisibility || runs[right].dataVisibility);
        if (tracked) {
            const mode = add($("filters"), "div", null, "seg");
            action(mode, "Answer quality", "scores", !!selection.scores, () => selection.scores = true);
            action(mode, "Data visibility", "compare-data", !selection.scores, () => selection.scores = false);
        }
        if (tracked && !selection.scores) {
            $("title").textContent = "How much fit in the preview?";
            $("summary").textContent = "Before → "+roleName(right)+" · Matched question and attempt · Calls shown in recorded order";
            trialComparison(method, runs, right, true);
        } else agentDifference(method, other, runs, right);
    }
    const limits = portal ? runs.map((r,i) => join(roleName(i), r.client, r.budget+" requests")).join(" / ") :
        join(first.limits.turns+" turns", first.limits.tool_calls+" calls", first.limits.reply_tokens.toLocaleString()+" tokens per reply",
            first.limits.run_tokens.toLocaleString()+" tokens per run");
    const date = r => r.started?.replace(/^(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)\+00:00$/, "$1 $2 UTC") || "Date unknown";
    const dates = runs.every(r => r.started === first.started) ? "All runs · "+date(first) :
        runs.map((r,i) => roleName(i)+" "+date(r)).join(" · ");
    add($("summary"), "div", join(dates, limits), "sub run-context");
    if (pair.notes.length) {
        const notes = add($("summary"), "details", null, "comparison-notes");
        add(notes, "summary", join("Coverage and exclusions", plural(pair.notes.length,"note"), pair.notes[0]), "warn");
        for (const note of pair.notes.slice(1)) add(notes, "p", note);
    }
    return true;
}

function changedChecks(p, right) {
    $("title").textContent = plural(p.changed.length, "changed finding");
    $("summary").textContent = join(p.unchanged+" unchanged", p.coverage.length+" with different coverage",
        "Before → "+roleName(right));
    for (const [rows,name] of [[p.changed,"Changed findings"],[p.coverage,"Coverage differences"]]) {
        if (!rows.length) continue;
        add($("detail"), "h3", name, "cap");
        for (const f of rows) {
            const line = add($("detail"), "div", null, "line");
            add(line, "b", f.id);
            add(line, "span", f.before);
            add(line, "span", f.after);
            add(line, "span", f.why || (f.items ? plural(f.items,"changed item")+" listed by the checker" : "Status changed"), "muted");
        }
    }
    describe("Checks describe the portal", "A change in coverage can come from a different sample or a check that could not run. Agent answers are measured separately.");
}

function scoreCard(parent, c, j, role) {
    const s = c.sides[j], key = j ? "after" : "before";
    const card = add(parent, "div", null, "scorecard");
    add(card, "div", role, "cap");
    const score = add(card, "div", null, "score");
    add(score, "strong", c.pairs ? c[key] : "—");
    add(score, "span", c.pairs ? "of "+c.pairs+" correct on common pairs" : "No common completed pairs");
    if (c.pairs) {
        const meter = add(card, "progress");
        meter.max = c.pairs;
        meter.value = c[key];
        meter.setAttribute("aria-label", role+" correct on common pairs");
    }
    const counts = add(card, "div", null, "denominators");
    for (const [name, n] of [["completed",s.completed],["scheduled",c.scheduled]]) {
        const col = add(counts, "div");
        add(col, "b", c[key+"_all"]+" / "+n);
        add(col, "span", "correct of "+name, "muted");
    }
    if (s.incomplete) add(card, "div", s.incomplete, "warn");
    const note = add(card, "div", null, "reach");
    add(note, "span", "Guidance", "muted");
    add(note, "b", s.delivery || "No shared schedule", s.timely ? "good" : "");
    if (s.requested) {
        const e = s.exposure;
        add(card, "div", e ? join("All trials · "+e.asked+"/"+e.trials+" requested the path", e.requests+" sent",
            e.ok+" HTTP 200", e.unsent+" unsent") : "Path requests unknown", "sub muted");
    }
}

function signed(n) {
    return n > 0 ? "+"+n : String(n);
}

function agentDifference(c, other, runs, right) {
    const rightName = roleName(right), after = c.sides[1];
    $("title").textContent = right === 2 ? "How much did the baseline vary?" : "How many answers were correct?";
    $("summary").textContent = join("Before → "+rightName, plural(c.pairs,"common completed pair"),
        c.scheduled+" scheduled per side", other?.pairs && (right === 2 ? "Portal change" : "Baseline repeat")+
        (other.delta ? " · "+signed(other.delta)+" in correct answers" : " · No change in correct answers"));
    const chart = add($("detail"), "div", null, "difference");
    scoreCard(chart, c, 0, "Before");
    const change = add(chart, "div", null, "movement");
    add(change, "b", c.pairs ? signed(c.delta) : "—", c.delta > 0 ? "good" : c.delta < 0 ? "warn" : "");
    add(change, "span", c.pairs ? (Math.abs(c.delta) === 1 ? "correct answer" : "correct answers") : "No comparison", "muted");
    scoreCard(chart, c, 1, rightName);
    const scriptedRun = runs[0].model.provider === "scripted";
    let insight = "A request alone cannot show that the agent saw the change.";
    if (right === 2) insight = "This repeat shows one observation of baseline variation.";
    else if (after.exposure?.asked === 0 && after.exposure.trials) insight = after.exposure.unsent ?
        "Requests for the path were attempted but never sent." : "No request for the path was sent in this condition.";
    else if (after.timely) insight = plural(after.timely,"trial")+" received the guidance in time.";
    else if (after.unknown === c.scheduled) insight = "Delivery of this change is unknown.";
    else if (!after.unknown) insight = "No trial received the guidance in time.";
    if (!c.pairs) insight = "No shared completions. Check coverage before interpreting the counts.";
    describe(insight, scriptedRun ? "Scripted demonstration only. These results do not measure an AI model." :
        "This difference cannot establish cause. Delivery does not prove use.");
    if (c.trials.length) trialComparison(c, runs, right);
    const moved = c.moved;
    add($("table"), "div", join("Questions on common pairs", moved.up+" correct more often",
        moved.down+" less often", moved.same+" unchanged"), "cap");
    for (const [i, match] of c.trials.entries()) {
        const line = action($("table"), null, "match-"+i, selection.trial === i, () => { selection.trial = i; }, "line");
        add(line, "b", "Q"+(match.questions[0]+1)+" · "+human(runs[0].questions[match.questions[0]].template));
        add(line, "span", "Attempt "+match.attempt, "muted");
        match.outcomes.forEach((outcome,j) => add(line, "span", join(j ? rightName : "Before", human(outcome)), tone(outcome)));
    }
}

function trialComparison(c, runs, right, visibility = false) {
    const row = add($("detail"), "div", null, "compare-trial flex");
    const picker = add(row, "select");
    picker.setAttribute("aria-label", "Matched question and attempt");
    picker.id = "matched";
    c.trials.forEach((m,i) => {
        const q = m.questions[0];
        add(picker, "option", join("Q"+(q+1), human(runs[0].questions[q].template), "Attempt "+m.attempt)).value = i;
    });
    picker.value = selection.trial;
    picker.onchange = () => { selection.trial = Number(picker.value); render(); $("matched").focus(); };
    const m = c.trials[selection.trial];
    if (visibility) return dataComparison(row, c, m, runs, right);
    for (const [j, i] of [0,right].entries()) {
        const trial = runs[i].rows.find(r => r.question === m.questions[j] && r.attempt === m.attempt && r.condition === c.condition);
        const button = action(row, null, "open-"+i, null, () => inspectRun(i,m,c.condition), "outline");
        add(button, "span", roleName(i));
        if (trial.answer_format) {
            const result = add(button, "span", null, "grouped-result");
            add(result, "strong", human(trial.outcome), tone(trial.outcome));
            add(result, "span", answerChecks(trial));
            if (trial.replay?.answer) add(result, "b", trial.replay.answer, "muted");
        } else add(button, "b", join(trial.replay?.answer, human(trial.outcome)), tone(trial.outcome));
        add(button, "span", "↗");
    }
}

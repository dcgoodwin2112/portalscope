"use strict";
const $ = id => document.getElementById(id);
const bundle = JSON.parse($("run").textContent);
const comparison = bundle.comparison;
let {checks, tasks} = bundle;
let state = {portal: !tasks, present: false, guided: !!tasks?.tracking, stage: 1, reveal: 0, question: 0, attempt: 1, trial: null, finding: null};
state.twin = !!tasks?.twin;
state.visibility = !!tasks?.dataVisibility && !state.twin;
if (state.visibility) state.guided = false;
state.sourceStep = 1;
state.pair = 0;
if (state.twin && !tasks.twin.reason) state.question = tasks.questions.findIndex(q => q.template === "distinct-values");
const labels = {alone:"No tools", fetch:"Direct fetch", "fetch-guided":"Guided fetch", mcp:"MCP"};
let scripted = tasks?.model.provider === "scripted";
const plural = (n, unit) => `${n} ${unit}${n === 1 ? "" : "s"}`;
const layers = ["", "Access", "Catalogue", "Dataset pages", "Data API", "MCP server"];
const join = (...parts) => parts.filter(Boolean).join("  ·  ");
const tone = status => ["pass","correct"].includes(status) ? "good" :
    ["fail","refused","wrong","no-answer","provider-error","limit"].includes(status) ? "warn" : "muted";
const human = word => word?.replaceAll("-", " ");

function add(parent, tag, text, cls = "") {
    const node = document.createElement(tag);
    if (text != null) node.textContent = text;
    node.className = cls;
    parent.append(node);
    return node;
}

function press(button, selected) {
    button.setAttribute("aria-pressed", String(selected));
}

function action(parent, label, key, selected, change, cls = "") {
    const button = add(parent, "button", label, cls);
    button.id = key;
    if (selected !== null) press(button, selected);
    button.onclick = () => {
        if (key !== "play") pause();
        change();
        render();
        ($(key) || $("compare-runs") || $("evidence") || $("journey"))?.focus({preventScroll:true});
    };
    return button;
}

function select(label, key, options, value, change) {
    const node = add($("filters"), "select");
    node.id = key;
    node.setAttribute("aria-label", label);
    for (const [id, text] of options) add(node, "option", text).value = id;
    node.value = value;
    node.onchange = () => {
        pause();
        change(Number(node.value));
        render();
        $(key)?.focus({preventScroll:true});
    };
}

function describe(title, explanation) {
    const copy = add($("caption"), "div", null, "copy");
    add(copy, "h3", title);
    add(copy, "p", explanation);
}

function showChecks() {
    const {rows, sample} = checks;
    const statuses = ["pass","fail","refused","not-tested","not-applicable"];
    const total = status => rows.filter(r => r.status === status).length;
    $("title").textContent = `${rows.length} checks across ${new Set(rows.map(r => r.layer)).size} layers`;
    $("summary").textContent = join(...statuses.map(s => total(s) && `${total(s)} ${human(s)}`),
        sample ? `${sample.found} of ${sample.size} sampled datasets found · ${sample.enumerated == null ? "catalogue size unknown" : sample.enumerated + " enumerated"}${sample.truncated ? " (truncated)" : ""}` : "No dataset sample",
        checks.waived && "API requests made despite robots.txt");
    if (!rows.length) return;
    state.finding ??= rows.find(row => tone(row.status) === "warn") || rows[0];
    const chosen = state.finding;
    const cards = add($("detail"), "div", null, "cards");
    for (const layer of [...new Set(rows.map(r => r.layer))].sort((a,b) => a-b)) {
        const group = rows.filter(r => r.layer === layer);
        const card = action(cards, null, "layer"+layer, chosen.layer === layer, () => {
            state.finding = group.find(r => tone(r.status) === "warn") || group[0];
        }, "card");
        add(card, "span", `0${layer}  /  ${layers[layer] || "Checks"}`, "cap");
        add(card, "strong", `${group.filter(r => r.status === "pass").length} passed`);
        const marks = add(card, "div", null, "marks");
        for (const row of group) add(marks, "i", null, tone(row.status));
        add(card, "span", join(...statuses.slice(1).map(s => {
            const n = group.filter(r => r.status === s).length;
            return n && `${n} ${human(s)}`;
        })) || "All passed", "muted sub");
    }
    if (!chosen.items.includes(state.item)) state.item = null;
    if (state.item) describe(join(chosen.id, state.item.key, human(state.item.status)),
        join(state.item.reason, state.item.detail || chosen.summary));
    else describe(join(chosen.id, human(chosen.status), chosen.reason), chosen.summary);
    const group = rows.filter(r => r.layer === chosen.layer);
    select("Finding", "finding", group.map((r,i) => [i, join(r.id, human(r.status))]),
           group.indexOf(chosen), i => state.finding = group[i]);
    if (chosen.items.length) select("Affected item", "item",
        [[-1, "Finding overview"], ...chosen.items.map((item,i) => [i, join(item.key, human(item.status))])],
        chosen.items.indexOf(state.item), i => state.item = chosen.items[i]);
    add($("table"), "div", join(layers[chosen.layer], "Select a finding"), "cap");
    group.forEach((row, i) => {
        const line = action($("table"), null, "check"+i, row === chosen, () => state.finding = row, "line finding");
        add(line, "b", row.id);
        add(line, "span", human(row.status), tone(row.status));
        add(line, "span", join(row.reason, row.summary), "muted");
        if (row !== chosen) return;
        for (const [index, item] of row.items.entries()) {
            const detail = action($("table"), null, "item-"+index, item === state.item,
                () => state.item = item, "line finding");
            add(detail, "span", item.key);
            add(detail, "span", human(item.status), tone(item.status));
            add(detail, "span", join(item.reason, item.detail), "muted");
        }
        if (row.omitted) add($("table"), "p", `${row.omitted} items omitted in this run`);
    });
}

function usage(row) {
    if (row.outcome === "skipped") return "No trial";
    return join(`${row.tokens_in.toLocaleString()} in / ${row.tokens_out.toLocaleString()} out`,
        (row.estimated || row.tokens_estimated) && `${row.tokens_estimated.toLocaleString()} estimated`);
}

let timer = null;

function pause() {
    clearTimeout(timer);
    timer = null;
}

function jump(position) {
    pause();
    state.frame = position;
}

function choose(row, position = null) {
    state.trial = row;
    if (state.visibility) {
        position ??= firstDataCall(row);
        const response = row?.replay?.calls.find(c => c.number === position)?.visibility?.steps[1];
        state.dataStep = state.present ? 0 : response?.marks && response.marks[0] === response.marks[1] ? 2 : 1;
    }
    jump(position);
}

function requestLine(r) {
    return join("#"+r.seq, r.sent ? r.method : "Not sent", r.status ? "HTTP "+r.status : r.outcome);
}

function deliveryText(call) {
    if (call.dispatch === "unknown") return "Dispatch unverified";
    if (call.dispatch === "unconfirmed") return "Request written · next reply unconfirmed";
    if (scripted) return call.shown ? "Included in a later scripted turn" : "Never passed to the script";
    return call.shown ? "Sent to model" : "Result never sent to model";
}

function decision(call) {
    if (call.state === "refused") return "Client refused the call";
    if (call.state === "stopped") return "Trial stopped here";
    return join(call.name, call.error && "Tool error", deliveryText(call));
}

function alertCall(c) {
    return c.state !== "ran" || !c.shown || c.error || c.requests.some(r => r.status >= 400);
}

function map(trials, active) {
    const chart = add($("detail"), "div", null, "chart");
    chart.classList.toggle("playing", !!timer);
    const fan = add(chart, "div", null, "fan");
    const svg = document.createElementNS("http://www.w3.org/2000/svg","svg");
    svg.setAttribute("viewBox","0 0 100 100");
    svg.setAttribute("preserveAspectRatio","none");
    svg.setAttribute("aria-hidden","true");
    fan.append(svg);
    add(fan, "span", "✦", "star");
    const lanes = add(chart, "div", null, "lanes");
    trials.forEach((row,i) => {
        const selected = row === state.trial;
        const calls = row.replay?.calls || [];
        const path = document.createElementNS(svg.namespaceURI,"path");
        const y = 100 * (i + .5) / trials.length;
        path.setAttribute("d", `M 10 50 C 52 50 44 ${y} 100 ${y}`);
        path.setAttribute("class", selected ? "lit" : "dim");
        if (calls.length) svg.append(path);
        const lane = add(lanes, "div", null, "lane"+(selected ? " active" : ""));
        action(lane, labels[row.condition], "lane"+i, selected, () => choose(row), "route");
        const track = add(lane, "div", null, "track");
        if (!calls.length) {
            track.classList.add("empty");
            add(track, "span", !row.replay ? row.outcome === "skipped" ? "Skipped" : "Trace unavailable" :
                row.replay.cut ? "Trace cut" : row.condition === "alone" ? "No tools available" : "No calls recorded", "muted");
        }
        let turn, group;
        for (const call of calls) {
            if (turn !== call.turn) {
                turn = call.turn;
                group = add(track, "div", null, "turn");
                add(group, "span", "Reply "+turn, "turnLabel");
            }
            const reached = state.frame === null || call.number <= state.frame;
            const pin = action(group, String(call.number), `pin-${i}-${call.number}`, selected && call === active,
                () => choose(row, call.number), "pin"+(reached ? alertCall(call) ? " issue" : "" : " future"));
            const label = join(labels[row.condition], "Reply "+turn, "Call "+call.number, decision(call));
            pin.setAttribute("aria-label", label);
            pin.title = label;
        }
        if (row.replay?.cut && calls.length) add(track, "b", "Cut", "warn");
        const outcome = action(lane, null, "result"+i, selected && state.frame === null, () => choose(row), "outcome");
        add(outcome, "b", human(row.outcome), tone(row.outcome));
        add(outcome, "small", row.tool_calls == null ? row.reason : plural(row.tool_calls, "tool call"), "muted");
    });
}

function answerChecks(row) {
    if (!row?.answer_format) return "";
    const status = value => value == null ? "unknown" : value ? "pass" : "fail";
    return join(row.answer_format === "category-counts/1" ? "Keyed JSON" : "Ordered line",
        "Facts "+status(row.answer_quality.facts), "Format "+status(row.answer_quality.format));
}

function evidence(row, call, setup = labels[row.condition]) {
    const grid = add($("detail"), "div", null, "proof");
    const card = (title, body, extra = "") => {
        const box = add(grid, "article", null, "card");
        add(box, "span", title, "cap");
        const excerpt = add(box, "div", body, "excerpt");
        if (body.length > 100) excerpt.tabIndex = 0;
        if (extra) add(box, "p", extra, "muted sub");
    };
    if (call) {
        card(join("01 / Requested", "Reply "+call.turn, "Call "+call.number),
            call.state === "ran" ? join(call.name, call.arguments) : "Name and arguments withheld",
            !tasks.log ? "Request log unavailable" : call.requests.map(requestLine).join("  •  ") || "No linked HTTP request");
        card("02 / Client and portal", call.state !== "ran" ? decision(call) :
            call.data || "No returned excerpt", join(call.note, call.error && "Tool reported an error"));
        card("03 / Delivery", call.state !== "ran" ? "No tool result" : deliveryText(call),
            scripted ? "The answers were scripted in advance." : call.shown ? "Delivery does not establish that the model used it." : "");
    } else {
        card("01 / Recording", row.replay?.cut ? "Trace cut" :
            !row.replay ? "No replay available" : state.frame === null ? "Outcome" : "No call selected",
            state.frame === null ? stagesFor(row)[2].detail : "Only recorded calls appear here.");
    }
    card("Recorded outcome", join(setup, human(row.outcome), row.reason, answerChecks(row)),
        row.replay?.answer ? (scripted ? "Scripted answer · " : "Model answer · ")+row.replay.answer : "No recorded answer text");
}

function playback(max, selectedCount) {
    const bar = add($("caption"), "div", null, "controls");
    const frame = state.frame ?? max + 1;
    const play = action(bar, timer ? "Pause" : frame > max ? "Replay" : "Play", "play", null, () => {
        if (timer) return pause();
        if (frame > max) jump(0);
        function advance() {
            const focus = document.activeElement.id;
            if (state.frame >= max) jump(null);
            else {
                state.frame++;
                timer = setTimeout(advance, 1700);
            }
            render();
            $(focus)?.focus({preventScroll:true});
        }
        timer = setTimeout(advance, 1150);
    }, "go");
    play.setAttribute("aria-label", play.textContent+" recorded calls");
    const back = action(bar, "‹", "previous", null, () => jump(state.frame === null && selectedCount ? selectedCount : frame-1), "outline");
    back.setAttribute("aria-label", "Previous call");
    back.disabled = !frame;
    const slider = add(bar, "input");
    slider.type = "range";
    slider.id = "scrub";
    slider.setAttribute("aria-label", "Replay by call number");
    slider.min = 0;
    slider.max = max+1;
    slider.value = frame;
    slider.setAttribute("aria-valuetext", frame > max ? "Outcome" : frame ? "Call "+frame : "Start");
    slider.oninput = () => {
        pause();
        play.textContent = "Play";
        slider.setAttribute("aria-valuetext", Number(slider.value) > max ? "Outcome" : "Call "+slider.value);
    };
    slider.onchange = () => {
        jump(Number(slider.value) > max ? null : Number(slider.value));
        render();
        $("scrub").focus({preventScroll:true});
    };
    const next = action(bar, "›", "next", null, () => jump(frame === max ? null : frame+1), "outline");
    next.setAttribute("aria-label", "Next call");
    next.disabled = frame > max;
    action(bar, "Outcome", "end", state.frame === null, () => jump(null), "outline");
}

const stageNames = ["discovery", "delivery", "interpretation"];
const titles = ["Discovery", "Delivery", "Interpretation"];
const prompts = ["How did the agent reach the data?", "Did the example reach the agent in time?", "What happened next?"];

function stagesFor(row) {
    if (row.stages) return stageNames.map(name => row.stages[name]);
    const detail = row.outcome === "skipped" ? "This trial was skipped." : "The recording ended before this trial.";
    return [{label:"Route unknown", detail}, {label:"Guidance visibility unknown", status:"unknown", detail},
            {label:row.outcome, detail}];
}

function headline(row, index) {
    const stage = stagesFor(row)[index];
    return index === 2 ? join(human(stage.label), human(row.reason), row.judged && "Judged") : stage.label;
}

function openStage(row, index) {
    if (state.pin === row) {
        state.pin = state.trial;
        state.attempt = row.attempt;
    }
    state.stage = index;
    choose(row, stagesFor(row)[index].call ?? null);
    state.proof = true;
}

function atStage(row, index) {
    return state.stage === index && row === state.trial &&
        (!state.proof || (stagesFor(row)[index].call ?? null) === state.frame);
}

function stageRow(parent, row, prefix, compact = false) {
    const lane = add(parent, "div", null, "pathway"+(compact ? " compact" : ""));
    const stages = stagesFor(row);
    const id = prefix+"-"+row.condition+"-"+row.attempt;
    const name = join(labels[row.condition], "Attempt "+row.attempt);
    if (!compact) {
        const marker = add(lane, "div", null, "pathName");
        add(marker, "b", labels[row.condition]);
        add(marker, "span", "Attempt "+row.attempt, "muted");
    }
    stages.forEach((stage, i) => {
        const hidden = state.present && !state.proof && i > state.reveal;
        const gap = !hidden && (stage.status === "unknown" || stage.label === "Route unknown");
        const selected = atStage(row, i);
        const color = hidden || gap ? "muted" : i === 2 ? tone(row.outcome) :
            i === 1 && stage.status !== "in-time" ? stage.status === "control" ? "muted" : "warn" :
            stage.label === "Call blocked" ? "warn" : "good";
        const node = action(lane, null, id+"-"+i, selected, () => {
            if (hidden) {
                state.reveal = i;
                state.stage = i;
                return;
            }
            openStage(row, i);
        }, "station "+color+(gap ? " gap" : "")+(hidden ? " concealed" : ""));
        const value = hidden ? "Reveal" : headline(row, i);
        node.setAttribute("aria-label", join(name, titles[i], value, !hidden && "Open evidence"));
        add(node, "span", gap ? "?" : hidden ? "+" : String(i+1), "symbol");
        const copy = add(node, "span");
        add(copy, "span", titles[i], "cap");
        add(copy, "strong", value);
        if (!compact && !hidden && i === 2) add(copy, "span", stage.detail, "sub muted");
    });
}

function measure(parent, call) {
    const o = call?.observation;
    if (o?.match !== "located") return;
    const figure = add(parent, "figure", null, "measure");
    const label = join(labels[state.trial.condition], "Call "+call.number, o.route+" result", "Example at "+(o.start+1).toLocaleString()+"–"+o.end.toLocaleString(),
        o.kept.toLocaleString()+" of "+o.length.toLocaleString()+" characters kept",
        o.end > o.kept ? "Example cut" : "Example included in field");
    add(figure, "figcaption", label);
    const svg = document.createElementNS("http://www.w3.org/2000/svg","svg");
    svg.setAttribute("viewBox","0 0 1000 20");
    svg.setAttribute("preserveAspectRatio","none");
    svg.setAttribute("aria-hidden","true");
    figure.append(svg);
    const x = n => 1000*n/o.length;
    for (const [start,width,fill] of [[0,1000,"#42586c"],[0,x(o.kept),"#319b91"],
        [x(o.start),x(o.end-o.start),"#ffbc90"],[Math.min(997,x(o.kept)),3,"#ffffff"]]) {
        const rect = document.createElementNS(svg.namespaceURI,"rect");
        for (const [key,value] of Object.entries({x:start,y:4,width,height:12,fill})) rect.setAttribute(key,value);
        svg.append(rect);
    }
    add(figure, "span", join("Teal · bounded input field", "Peach · example", "White · end of field",
        call.data?.endsWith("[truncated]") && "Saved excerpt shortened separately"), "muted sub");
}

function totalLine(t) {
    return join(labels[t.condition], t.timely+" in time", t.unknown+" unknown",
        t.correct+"/"+t.completed+" correct of completed", t.correct+"/"+t.scheduled+" correct of scheduled");
}

function guidance(trials, row) {
    const index = state.present ? Math.min(state.stage, state.reveal) : state.stage;
    const stage = stagesFor(row)[index];
    const panel = add($("detail"), "div", null, "pathways");
    const header = add(panel, "div", null, "flex guideHead");
    add(header, "span", join("Guidance visibility", tasks.tracking ? tasks.tracking.source+" results" : "Note untracked"), "cap");
    if (state.present) {
        const options = tasks.rows.filter(r => r.question === row.question && r !== row);
        if (options.length) {
            const selector = add(header, "select");
            selector.setAttribute("aria-label", "Pin a comparison for this question");
            selector.id = "compare";
            add(selector, "option", "Pin comparison…").value = "";
            options.forEach((r,i) => add(selector, "option", join(labels[r.condition], "Attempt "+r.attempt)).value = i);
            selector.value = state.pin ? String(options.indexOf(state.pin)) : "";
            selector.onchange = () => {
                state.pin = options[selector.value];
                render();
                $("compare").focus();
            };
        }
    }
    for (const r of state.present ? [row, state.pin].filter(Boolean) : trials) {
        stageRow(panel, r, "path");
        if (state.present) {
            const total = tasks.totals.find(t => t.question === r.question && t.condition === r.condition);
            if (state.reveal === 2) add(panel, "p", "All attempts · "+totalLine(total), "muted sub");
        }
    }
    if (index === 1) {
        const measured = row.replay?.calls.filter(c => c.observation?.match === "located") || [];
        const selected = measured.find(c => c.number === stage.call);
        if (selected) {
            const group = add(panel, "div", null, "measurements");
            if (measured[0] !== selected) measure(group, measured[0]);
            measure(group, selected);
        }
    }
    describe(join(prompts[index], headline(row, index)), join(stage.detail,
        index === 2 && answerChecks(row),
        index === 2 && row.replay?.answer && "Submitted answer · "+row.replay.answer,
        index === 2 && "The grade is separate from delivery."));
    const controls = add($("caption"), "div", null, "controls");
    if (state.present) action(controls, state.reveal === 2 ? "Start over" : "Reveal "+titles[state.reveal+1],
        "reveal", null, () => state.stage = state.reveal = (state.reveal + 1) % 3, "go");
    action(controls, "View evidence", "open-event", null, () => openStage(row, index), "outline");
}

function guidanceTable() {
    const table = add($("table"), "table", null, "totals");
    add(table, "caption", "Selected question  /  all scheduled attempts", "cap");
    const head = add(add(table, "thead"), "tr");
    for (const title of ["Access", "In time", "Unknown", "Correct / completed", "Correct / scheduled"])
        add(head, "th", title).scope = "col";
    const body = add(table, "tbody");
    for (const t of tasks.totals.filter(t => t.question === state.question)) {
        const tr = add(body, "tr");
        add(tr, "th", labels[t.condition]).scope = "row";
        for (const n of [t.timely,t.unknown,t.correct+"/"+t.completed,t.correct+"/"+t.scheduled]) add(tr, "td", n);
    }
}

function journey(trials, row, q) {
    if (state.proof || state.twin || state.visibility) select("Condition", "condition", trials.map((t,i) => [i, labels[t.condition]]),
        trials.indexOf(row), i => state.guided && !state.twin ? openStage(trials[i], state.stage) : choose(trials[i]));
    const tabs = add($("filters"), "div", null, "tabs");
    action(tabs, "Journey", "journey", !state.proof && !state.twin, () => {
        state.twin = false;
        state.proof = false;
        if (state.visibility && !row.replay?.calls.some(c => c.number === state.frame))
            choose(row, state.frame === null ? row.replay?.calls.at(-1)?.number : firstDataCall(row));
        if (state.present) state.reveal = Math.max(state.reveal, state.stage);
    });
    if (!state.proof && !state.twin) {
        const mode = add($("filters"), "div", null, "seg");
        action(mode, "Calls", "calls", !state.guided && !state.visibility, () => {
            state.guided = state.visibility = false;
        });
        action(mode, "Guidance", "guidance", state.guided, () => { state.visibility = false; state.guided = true; if (state.present) state.stage = state.reveal = 0; });
        action(mode, "Data visibility", "visibility", !!state.visibility, () => {
            state.guided = false;
            state.visibility = true;
            choose(row, state.frame || firstDataCall(row));
        });
    }
    action(tabs, "Evidence", "evidence", !!state.proof && !state.twin, () => {
        state.twin = false;
        if (state.guided && !state.proof) openStage(row, state.stage);
        else state.proof = true;
    });
    if (tasks.twin) action(tabs, "Digital Twin", "twin", state.twin, () => {
        state.visibility = false;
        state.twin = true;
        state.proof = false;
    });
    if (q.sentence) {
        // Expand only exact field references in the recorded template, once. Keep the original below.
        const fields = new Map(q.fields);
        const title = q.sentence.replace(/"([a-z_]+)"/g, (token, key) =>
            fields.has(key) ? "“"+fields.get(key)+"”" : token);
        $("title").textContent = title;
        $("title").classList.toggle("long", title.length > 112);
    }
    if (q.fields?.length) {
        const record = add($("summary"), "details", null, "record");
        add(record, "summary", "Recorded wording and fields");
        add(record, "p", q.sentence);
        const fields = add(record, "div", null, "fields");
        for (const [key, value] of q.fields) {
            const field = add(fields, "span");
            add(field, "span", key+"  ", "muted");
            add(field, "b", value);
        }
    }
    if (state.twin) return digitalTwin(row, q);
    const calls = row.replay?.calls || [];
    const max = Math.max(...trials.map(t => t.replay?.calls.length || 0));
    if (state.visibility && !state.proof) return dataJourney(row, calls);
    const outcomeOnly = !state.visibility && state.proof && state.stage === 2 && state.frame === null && atStage(row, 2);
    const call = outcomeOnly ? null : state.frame === null ? calls.at(-1) : calls[state.frame-1];
    if (state.guided && !state.proof) return guidance(trials, row);
    if (state.proof) {
        if (!state.visibility) stageRow($("detail"), row, "proof", true);
        if (state.visibility || call?.visibility) dataEvidence(call);
        evidence(row, call);
        if (!state.visibility) measure($("detail"), call);
    }
    else map(trials, call);
    const cut = row.replay?.cut ? "Trace cut · remaining calls unknown" :
        !row.replay && row.outcome !== "skipped" ? "Trace unavailable for this trial" : null;
    const at = state.frame === null ? "Outcome" : state.frame === 0 ? "Start" :
        call ? "Call "+state.frame : "No recorded call "+state.frame;
    const details = outcomeOnly ? "Recorded outcome" : call ? join(decision(call), call.requests.length && call.state === "ran" ? null : call.note,
        call.requests.map(requestLine).join(" • ")) :
        !state.frame && state.frame !== null ? "Replay aligns recorded calls by number." :
        row.outcome === "skipped" ? row.reason : "No tool event at this step.";
    describe(join(labels[row.condition], at, state.frame === null && human(row.outcome), row.reason,
        state.frame === null && row.replay?.answer && "Answer · "+row.replay.answer),
        join(cut, state.frame === null && !state.proof && answerChecks(row), state.frame === null && call && "Last recorded call", details,
            !state.visibility && state.proof && atStage(row, state.stage) && stagesFor(row)[state.stage].detail));
    if (max) playback(max, calls.length);
    add($("detail"), "p", join("Separate trials aligned by call number, independent of timing.",
        !state.proof && trials.some(t => t.replay?.calls.some(alertCall)) && "Double ring · refusal, stop, error or undelivered result",
        tasks.cut && "Recording cut short", !tasks.log && "Request log unavailable",
        state.proof && "Excerpts are untrusted · REDACTED marks masked text"), "sub muted legend");
}

function accessCards(a){
    const box = $("table");
    add(box, "h3", "Access methods · "+a.matched+" of "+a.planned+" planned attempts matched");
    add(box, "p", a.scripted ? "Scripted exercise" : "Single model run", "cap");
    add(box, "p", a.matched ? "Same question and attempt across all requested methods. A no-answer outcome counts as completed." :
        "No shared completions. Scores withheld.", "sub muted");
    const group = add(box, "div", null, "cards");
    for (const m of a.methods) {
        const card = add(group, "div", null, "card");
        add(card, "span", labels[m.method], "cap");
        if (!m.available) {
            add(card, "b", "Unavailable or never reached");
            continue;
        }
        if (a.matched) {
            add(card, "strong", m.correct+" of "+a.matched);
            add(card, "span", "correct · "+m.wrong+" wrong · "+m.no_answer+" no answer");
            if (m.gained !== undefined) add(card, "span", m.gained+" gained · "+m.lost+" lost · "+m.tied+" tied vs Direct");
            const d = m.delivery;
            add(card, "span", d.unknown === a.matched ? "Tool delivery unknown" : "Tool data · "+d.sent+" sent · "+d.returned_only+" returned only · "+d.none+" without data · "+d.unknown+" unknown", "muted");
        }
        if (m.outside_correct) add(card, "span", m.outside_correct+" correct outside the match", "muted");
    }
    for (const m of a.methods) {
        if (Object.keys(m.stops || {}).length) add(box, "p", labels[m.method]+" cut short · "+
            Object.entries(m.stops || {}).map(([k,v])=>human(k)+" "+v).join(" · "), "sub muted");
    }
    if (a.changes?.length) {
        add(box, "h3", "Changed outcomes vs Direct");
        for (const c of a.changes) {
            const desc = "Q"+c.question+" · Attempt "+c.attempt+" · Direct "+human(c.direct.outcome)+
                " → "+labels[c.method]+" "+human(c.alternative.outcome)+" · "+human(c.movement);
            const inspect = add(box, "button", desc);
            inspect.type = "button";
            inspect.onclick = () => {
                const row = tasks.rows.find(r => r.question===c.question-1 && r.attempt===c.attempt && r.condition===c.method);
                if (!row) return;
                pause();
                state.question = c.question-1;
                state.attempt = c.attempt;
                state.pin = null;
                choose(row);
                render();
                $("title").tabIndex = -1;
                $("title").focus();
                $("title").scrollIntoView({block:"center"});
            };
        }
    }
    if (a.matched) add(box, "p", "Sent counts matched attempts with a successful tool preview delivered to a later turn. Previews can be partial. Delivery cannot establish use.", "sub muted");
}
function showTasks() {
    const {questions, rows, conditions, limits} = tasks;
    const q = questions[state.question];
    const attempts = rows.filter(r => r.question === state.question);
    const choices = [...new Set(attempts.map(r => r.attempt))].sort((a,b) => a-b);
    if (!choices.includes(state.attempt)) state.attempt = choices[0];
    const order = Object.keys(labels);
    const trials = attempts.filter(r => r.attempt === state.attempt)
        .sort((a,b) => order.indexOf(a.condition) - order.indexOf(b.condition));
    if (!trials.includes(state.trial)) {
        choose(trials.find(t => t.condition === state.trial?.condition) ||
            (state.visibility && trials.find(t => t.replay?.calls.some(c => c.visibility))) || trials.find(t => t.condition === (state.twin ? "fetch-guided" : "fetch")) || trials[0]);
        state.pin = null;
        state.stage = state.present ? 0 : 1;
        state.reveal = 0;
    }
    if (state.pin === state.trial) state.pin = null;
    const trial = state.trial;
    if (q) select("Question", "question", questions.map((item,i) => [i, `Question ${i+1} · ${item.template}`]),
        state.question, i => { state.question = i; state.attempt = 1; });
    if (choices.length) select("Attempt", "attempt", choices.map(n => [n, "Attempt "+n]), state.attempt,
        n => state.attempt = n);
    $("title").textContent = q ? `Question ${state.question+1} · ${human(q.template)}` : "No questions recorded";
    $("summary").textContent = join(q?.reason, q?.answer_format, q?.prompt_version && "Prompt "+q.prompt_version, tasks.ended && "Ended early · "+tasks.ended,
        `Limits per trial · ${limits.tool_calls} tool calls / ${limits.turns} turns`,
        `${limits.reply_tokens.toLocaleString()} tokens per reply`,
        `${limits.run_tokens.toLocaleString()} tokens per run`,
        limits.mcp_calls && plural(limits.mcp_calls, "MCP call")+" per run",
        tasks.guidance && "Guidance · "+tasks.guidance);
    if (tasks.trace && trial) {
        journey(trials, trial, q);
    } else {
        const cards = add($("detail"), "div", null, "cards");
        for (const c of conditions) {
            const row = trials.find(r => r.condition === c.name);
            const card = row ? action(cards, null, "condition-"+c.name, row === trial, () => choose(row), "card")
                             : add(cards, "div", null, "card");
            add(card, "span", labels[c.name], "cap");
            add(card, "strong", row ? human(row.outcome) : c.available ? "No trial" : c.reason ? "Unavailable" : "Not reached",
                tone(row?.outcome));
            add(card, "span", row && row.outcome !== "skipped" ? join(plural(row.tool_calls, "tool call"), plural(row.turns, "turn")) :
                row?.reason || c.reason || "—", "muted");
            if (row?.answer_format) add(card, "span", answerChecks(row), "muted");
        }
        describe(trial ? join(labels[trial.condition], human(trial.outcome), trial.reason, trial.judged && "Judged") :
            join("No matching trial", q?.status, q?.reason), tasks.trace ? "No trial to replay." : "Guidance visibility unknown. Exact wording and replay require an included trace.");
    }
    if (state.present && trial && !tasks.trace) {
        const total = tasks.totals.find(t => t.question === trial.question && t.condition === trial.condition);
        add($("detail"), "p", "All attempts · "+totalLine(total), "muted");
    }
    if (tasks.access) accessCards(tasks.access);
    if (tasks.accessUnavailable) add($("table"), "p", "Access comparison unavailable. Check the schedule or open manual grading in its workspace.", "muted");
    if (attempts.length) guidanceTable();
    add($("table"), "div", "Selected question  /  tool calls and model usage including the judge", "cap");
    trials.forEach(row => {
        const line = action($("table"), null, "row-"+row.condition, row === trial, () => choose(row), "line");
        add(line, "b", labels[row.condition]);
        add(line, "span", join(human(row.outcome), row.reason), tone(row.outcome));
        add(line, "span", row.tool_calls == null ? "—" : join(plural(row.tool_calls, "call"), plural(row.requests, scripted ? "completion" : "request")));
        add(line, "span", usage(row), "muted");
    });
    const totals = add($("table"), "div", null, "cards");
    for (const c of conditions) {
        const card = add(totals, "div", null, "card");
        add(card, "span", "All trials  /  "+labels[c.name], "cap");
        if (!c.available) {
            add(card, "b", c.reason ? "Unavailable · "+c.reason : "Not reached");
            continue;
        }
        add(card, "strong", `${c.correct} of ${c.completed}`);
        add(card, "span", "correct of completed", "good");
        add(card, "span", join(`${c.wrong} wrong · ${c.no_answer} no answer`,
            `${c.cut} cut short · ${c.skipped} skipped · ${c.ungraded} ungraded`, c.closed && "Closed · "+c.closed), "muted");
    }
}

function render() {
    for (const id of ["filters","summary","detail","caption","table"]) $(id).replaceChildren();
    const run = state.portal ? checks : tasks;
    document.body.classList.toggle("present", state.present);
    press($("present"), state.present);
    $("present-label").textContent = state.present ? "Exit Present" : "Present";
    document.body.classList.remove("showing-data");
    if (bundle.qualityDemo) return renderQualityDemo();
    if (bundle.operations) return renderOperations();
    if (comparison && comparisonHeader()) return;
    press($("check"), state.portal);
    press($("trial"), !state.portal);
    $("title").classList.remove("long");
    $("identity").textContent = join(run.platform?.toUpperCase() || "Platform unidentified", run.origin + (run.path || ""),
        run.started, !run.complete && "Incomplete");
    $("context").textContent = state.portal ? join("Checker "+run.version, run.client, `${run.budget} requests per origin`) :
        tasks.model.provider === "scripted" ? "Scripted demonstration · no model" : join(tasks.model.provider, tasks.model.name);
    $("warning").textContent = checks && tasks ?
        join("Separate recordings", checks.origin !== tasks.origin && "Different origins",
            checks.path !== tasks.path && "Different portal paths", (!checks.platform || !tasks.platform) && "Platform uncertain",
            checks.platform && tasks.platform && checks.platform !== tasks.platform && "Different platforms",
            checks.started !== tasks.started && "Different start times") : "";
    $("footer").textContent = join("Offline Observatory", `${run.requests} requests sent`, "Private file · Present only changes the view");
    if (comparison) $("identity").textContent = join(roleName(selection.run), $("identity").textContent);
    if (state.portal) showChecks(); else showTasks();
}
$("check").hidden = !checks;
$("trial").hidden = !tasks;
$("check").onclick = () => { pause(); state.portal = true; render(); };
$("trial").onclick = () => { pause(); state.portal = false; render(); };
$("present").onclick = () => {
    pause();
    state.present = !state.present;
    if (bundle.qualityDemo) {
        state.quality.step = state.present ? 0 : 3;
    } else if (bundle.operations) {
        state.operation.step = state.present ? 0 : 3;
        state.operation.evidence = false;
    } else if (state.present && !state.portal && state.visibility && !state.proof) {
        state.dataStep = 0;
    } else if (state.present && !state.portal && state.twin) {
        state.sourceStep = state.pair = 0;
    } else if (state.present && !state.portal && tasks.trace && !state.proof && state.guided) {
        state.pin = null;
        state.reveal = state.stage = 0;
    }
    render();
};
const selection = {group:0, pair:0, method:"fetch-guided", run:null, trial:0};
if (bundle.qualityDemo) setupQualityDemo();
if (bundle.operations) setupOperations();
if (comparison) setupComparison();
render();

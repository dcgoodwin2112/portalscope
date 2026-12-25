"use strict";
(() => {
  const el = id => document.getElementById(id);
  const {labels, types, counts, trials, featured, comparison} = JSON.parse(el("run").textContent);
  const total = values => values.reduce((sum, n) => sum + n, 0);
  const name = row => "Round " + row.round + " · Attempt " + row.attempt;
  const press = (button, on) => button.setAttribute("aria-pressed", String(on));
  function add(parent, tag, text, cls) {
    const node = document.createElement(tag);
    if (text != null) node.textContent = text;
    if (cls) node.className = cls;
    parent.append(node);
    return node;
  }
  function describe(kind, number, subtitle, explain, note) {
    for (const [id, text] of Object.entries({kind, number, subtitle, explain, note})) el(id).textContent = text;
  }

  const zero = trials[featured];
  add(el("object"), "span", "{");
  labels.forEach((label, i) => {
    const line = add(el("object"), "div");
    add(line, "span", '"' + label + '": ');
    add(line, "b", zero.answer[i]);
    if (i < labels.length - 1) add(line, "span", ",");
  });
  add(el("object"), "span", "}");

  const routes = [featured, comparison].map((index, i) => {
    const row = trials[index];
    const button = add(el("routes"), "button", null, row.received ? "linked" : "skipped");
    add(button, "span", name(row), "cap");
    add(button, "span", "Question + table ID");
    add(button, "strong", row.calls ? "1 grouped count call" : "No tool call");
    add(button, "span", row.received ? "4 counts received" : "No counts received");
    add(button, "b", total(row.answer) + " reported");
    button.addEventListener("click", () => trace(i));
    return button;
  });
  function trace(i) {
    routes.forEach((button, j) => press(button, i === j));
    if (i === 0) {
      describe("First turn · Final answer", "0 calls", "Gemma never queried DKAN.",
        "The question named the table. Gemma had a tool for counting awards by type, but submitted four zeroes without using it.",
        "The recording shows the missing request. It cannot tell us why Gemma chose zero.");
    } else {
      describe("Separate trial · Two turns", "1 call", "The grouped result reached Gemma.",
        "DKAN counted awards by type across the whole table. On its next turn, Gemma returned all four counts correctly.",
        "The portal and instructions stayed the same. This was a separate attempt, with no correction or retry.");
    }
    el("number").classList.toggle("warn", i === 0);
  }

  const dots = Array.from(types, code => add(el("awards"), "i", null, "type" + code));
  const filters = labels.map((label, i) => {
    const button = add(el("types"), "button", null, "type" + i);
    add(button, "span", label);
    add(button, "strong", counts[i]);
    button.addEventListener("click", () => source(i));
    return button;
  });
  el("all").onclick = () => source(-1);
  function source(i) {
    const all = i === -1;
    press(el("all"), all);
    filters.forEach((button, j) => press(button, i === j));
    dots.forEach((dot, j) => dot.classList.toggle("dim", !all && Number(types[j]) !== i));
    const n = all ? total(counts) : counts[i];
    const claimed = all ? total(zero.answer) : zero.answer[i];
    el("mapkey").textContent = "One mark per award · " + n + " of " + types.length + " highlighted";
    el("awards").setAttribute("aria-label", (all ? "All types" : labels[i]) + ", " + el("mapkey").textContent);
    describe("Verified source · " + (all ? "All types" : labels[i]), n + " vs " + claimed,
      "Source count vs Gemma’s answer",
      all ? "All 202 grants were in the table. Select an award type to see which records contributed to its count." :
        "The highlighted grants belong to this category. The submitted JSON had the right key and a zero in its place.",
      "The source check is independent. These records never reached Gemma in the zero-awards attempt.");
  }

  let selected = featured, requireEvidence = false;
  const trialsUI = trials.map((row, i) => {
    const button = add(el("attempts"), "button");
    add(button, "span", "R" + row.round + "·" + row.attempt);
    add(button, "b");
    add(button, "span", total(row.answer));
    button.onclick = () => { selected = i; decide(); };
    return button;
  });
  el("format").onclick = () => { requireEvidence = false; decide(); };
  el("verified").onclick = () => { requireEvidence = true; decide(); };
  function decide() {
    press(el("format"), !requireEvidence);
    press(el("verified"), requireEvidence);
    // Every recorded reply in this one cohort passed the JSON format check.
    const accepts = row => !requireEvidence || row.supported;
    trialsUI.forEach((button, i) => {
      const row = trials[i], pass = accepts(row);
      press(button, i === selected);
      button.classList.toggle("held", !pass);
      button.querySelector("b").textContent = pass ? "✓" : "×";
      button.setAttribute("aria-label", name(row) + ", " + total(row.answer) + " reported, " + (pass ? "accept" : "hold"));
    });
    const row = trials[selected];
    const detail = el("inspection");
    detail.replaceChildren();
    add(detail, "b", name(row) + (accepts(row) ? " · Accept" : " · Hold"));
    add(detail, "span", row.answer.map((n, i) => labels[i] + " " + n).join(" · "));
    add(detail, "span", total(row.answer) + " awards · " + (row.received ? "Result received" : "No tool call") + (row.matches ? " · Counts match" : " · Wrong counts"),
        row.matches ? "good" : "warn");
    const passed = trials.filter(accepts).length;
    const wrong = trials.filter(r => accepts(r) && !r.matches).length;
    describe("What if? · DKAN JSON only", passed + " of " + trials.length, "would pass this rule",
      requireEvidence ? "Require a confirmed result and matching counts. This would hold all three unsupported replies for review." :
        "Every reply had four named integer counts. A format check alone would accept " + wrong + " wrong answers, including the zeroes.",
      "These are the same eight attempts. Changing the rule simulates acceptance only.");
    el("number").classList.toggle("warn", wrong > 0);
  }

  startGrantStory(
    ["Why did Gemma report zero awards?", "Did Gemma ask DKAN?", "What was in the table?", "Would a format check catch this?"],
    ["Follow the trace →", "Reveal the source →", "Test a rule →", "↺ Start again"],
    step => {
      ["answer", "trace", "source"].forEach((id, i) => { el(id).hidden = step !== i; });
      el("number").classList.toggle("warn", step === 0);
      if (step === 0) describe("Gemma’s submission", total(zero.answer) + " awards", "Gemma put zero in every category.",
        "The application could read this reply. It had every required label and four integer counts.",
        "Before accepting it, what evidence would you want to see?");
      if (step === 1) trace(0);
      if (step === 2) source(-1);
      if (step === 3) { selected = featured; requireEvidence = false; decide(); }
    });
})();

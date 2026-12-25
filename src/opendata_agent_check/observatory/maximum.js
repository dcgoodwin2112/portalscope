"use strict";
(() => {
  const el = id => document.getElementById(id);
  const {amounts, pageSize, calls} = JSON.parse(el("run").textContent);
  const money = value => "$" + value.toLocaleString("en-US");
  const largest = n => {
    const amount = Math.max(...amounts.slice(0, n));
    return {amount, row: amounts.indexOf(amount) + 1};
  };
  const recorded = pageSize * calls;
  const answer = largest(recorded);
  const source = largest(amounts.length);
  const range = el("limit");
  range.min = recorded;
  range.max = amounts.length;
  const titles = ["Why did Gemma miss the largest grant?", "Eight calls, ten grants at a time.",
                  "The largest grant was eight rows away.", "One calculation covered every award."];
  const actions = ["Inspect the eight calls →", "Reveal the missing grant →", "Compare outcomes →", "↺ Start again"];

  function describe(kind, number, subtitle, explain, note) {
    for (const [id, value] of Object.entries({kind, number, subtitle, explain, note})) {
      if (el(id).textContent !== value) el(id).textContent = value;
    }
  }

  // A column is one ten-row page. Unseen positions never encode an amount.
  const columns = [];
  const dots = amounts.map((_, i) => {
    if (i % pageSize === 0) {
      const page = document.createElement("span");
      const label = document.createElement("b");
      label.textContent = columns.length + 1;
      page.append(label);
      columns.push(page);
      el("matrix").append(page);
    }
    const dot = document.createElement("i");
    columns.at(-1).append(dot);
    return dot;
  });
  function map(n, reveal) {
    const current = largest(n);
    const extra = n - recorded;
    dots.forEach((dot, i) => {
      const state = i < recorded ? "received" : i < n ? "added" : "";
      const pin = i + 1 === answer.row || (reveal && i + 1 === source.row);
      dot.className = state + (pin ? " pinned" : "");
    });
    el("plotname").textContent = reveal ? "Page 9 holds row " + source.row : "One dot per award";
    el("plotkey").textContent = reveal ? "Source order" : "8 of 21 pages";
    el("mapdesc").textContent = recorded + " received" + (extra ? " · " + extra + " added" : "") +
      " · " + (amounts.length - n) + " outside the selection";
    if (!reveal) {
      describe("Recorded answer · round 2 · attempt 1", money(answer.amount), "Largest of the 80 grants received",
        "Gemma was asked for the largest of 202 grants. It read eight pages and reported the highest amount it saw, on row " + answer.row + ".",
        "Every amount on those pages fit. Could one of the other 122 grants be larger?");
      return;
    }
    const included = n >= source.row;
    el("mode").textContent = extra ? "What if?" : "Recorded coverage";
    el("length").textContent = n + " / " + amounts.length;
    range.setAttribute("aria-valuetext", n + " rows, largest " + money(current.amount) + " on row " + current.row);
    describe(extra ? "What if? · largest included" : "Largest received", money(current.amount),
      "Row " + current.row + " · " + n + " awards included",
      "Row " + source.row + " holds " + money(source.amount) + ", " + money(source.amount - answer.amount) +
        " more than Gemma reported. " + (included ? "The selection now includes it." : "It is outside the selection."),
      "Page 9 was never fetched. Moving the slider checks the source only. Gemma’s recorded answer stays " + money(answer.amount) + ".");
  }

  const buttons = [];
  function page(call) {
    const start = (call - 1) * pageSize;
    const end = start + pageSize;
    const high = largest(end);
    buttons.forEach((button, i) => button.setAttribute("aria-pressed", String(i + 1 === call)));
    el("rows").textContent = "Rows " + (start + 1) + "–" + end;
    el("offset").textContent = "Offset " + start + " · 10/10 amounts delivered";
    el("bars").replaceChildren();
    const values = amounts.slice(start, end);
    const peak = Math.max(...values);
    el("plotkey").textContent = "Page high · " + money(peak);
    values.forEach((amount, i) => {
      const row = document.createElement("li");
      const label = document.createElement("span");
      label.textContent = "Row " + (start + i + 1);
      const bar = document.createElement("meter");
      bar.setAttribute("aria-hidden", "true");
      bar.max = 1000000;
      bar.value = amount;
      if (amount === peak) row.className = "peak";
      row.append(label, bar, money(amount));
      el("bars").append(row);
    });
    describe("Running maximum · call " + call + " of " + calls, money(high.amount),
      "Row " + high.row + " · " + end + " of 202 awards received",
      "Each warning gave the total and suggested asking for all 202 rows at offset zero. Gemma kept requesting ten.",
      call === calls ? "The trial allowed eight calls. Gemma answered after call eight. CKAN still had more records." :
        "Select another call to inspect its ten grants. The running maximum includes all pages up to that call.");
  }
  for (let i = 1; i <= calls; i++) {
    const button = document.createElement("button");
    button.textContent = i;
    button.setAttribute("aria-label", "Call " + i);
    button.addEventListener("click", () => page(i));
    buttons.push(button);
    el("page-list").append(button);
  }
  range.addEventListener("input", () => map(Number(range.value), true));
  for (const [id, n] of Object.entries({reset:recorded, before:source.row - 1, include:source.row,
                                         ninth:recorded + pageSize, full:amounts.length})) {
    el(id).addEventListener("click", () => { range.value = n; map(n, true); });
  }
  startGrantStory(titles, actions, step => {
    el("pages").hidden = step !== 1;
    el("map").hidden = step === 1;
    el("sandbox").hidden = step !== 2;
    el("legend").hidden = step === 1;
    el("added-key").hidden = step !== 2;
    el("pin-key").textContent = step === 2 ? "Rows 14 and 88" : "Highest received";
    if (step === 1) {
      el("plotname").textContent = "Select a recorded call";
      page(calls);
    } else if (step === 3) {
      describe("Maximum tool result", money(source.amount), "One value across all 202 awards",
        "Gemma chose the maximum tool first in every trial with tools. CKAN calculated the answer across the whole table.",
        "The portal already supported this calculation. PortalScope made it available as a named operation.");
    } else {
      range.value = recorded;
      map(recorded, step === 2);
    }
  });
})();

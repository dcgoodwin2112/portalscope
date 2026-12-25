"use strict";
(() => {
  const el = id => document.getElementById(id);
  const {awards, limit, size} = JSON.parse(el("run").textContent);
  const grants = awards.map(([amount, end], i) => ({amount, end, row: i + 1}));
  const fmt = n => n.toLocaleString("en-US");
  const usd = n => "$" + fmt(n);
  const minimum = values => values.reduce((low, g) => !low || g.amount < low.amount ? g : low, null);
  const source = minimum(grants);
  const original = minimum(grants.filter(g => g.end <= limit));
  const range = el("limit");
  range.max = size;
  const titles = ["Where did the smallest grant go?", "The answer matched the preview.",
                  "The smallest grant was on row 188.", "Ask for the minimum directly."];
  const actions = ["Show the model’s view →", "Reveal the missing grant →", "Compare outcomes →", "↺ Start again"];
  let step = 0;

  function describe(kind, number, subtitle, explain, note) {
    for (const [id, text] of Object.entries({kind, number, subtitle, explain, note})) {
      if (el(id).textContent !== text) el(id).textContent = text;
    }
  }

  function draw(visible, low) {
    const svg = el("field");
    svg.replaceChildren();
    const w = Math.max(260, svg.clientWidth), h = Math.max(135, svg.clientHeight);
    svg.setAttribute("viewBox", [0, 0, w, h].join(" "));
    function mark(tag, attrs, label) {
      const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
      for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
      if (label) node.textContent = label;
      svg.append(node);
    }
    const left = 48, right = w - 9, bottom = h - 13;
    const dx = (right - left) / grants.length;
    const x = row => left + (row - .5) * dx;
    const y = amount => bottom - (bottom - 34) * (step ? (amount - 10000) / 20000 : amount / 1000000);
    const edge = left + dx * visible.length;
    const mint = "var(--mint)", amber = "var(--amber)", soft = "var(--soft)";
    const summary = step === 0 ? "Awards in ID order." :
      low ? "Lowest included amount " + usd(low.amount) + " on row " + low.row : "No complete amount";
    mark("desc", {id:"plotdesc"}, el("count").textContent + ". " + summary);
    if (step && visible.length < grants.length) {
      mark("rect", {x:edge, y:24, width:Math.max(0, right-edge), height:h-27, fill:"#070f19", opacity:.56});
      mark("line", {x1:edge,x2:edge,y1:22,y2:h-3,stroke:amber,"stroke-dasharray":"4 4"});
      const anchor = edge < w * .65 ? "start" : "end";
      mark("text", {x:edge, y:15, fill:amber, "text-anchor":anchor}, "Cut after " + visible.length);
    }
    const ticks = step ? [10000,15000,20000,25000,30000] : [0,250000,500000,750000,1000000];
    for (const t of ticks) {
      mark("line", {x1:left,x2:right,y1:y(t),y2:y(t),stroke:"var(--edge)"});
      mark("text", {x:left-7,y:y(t)+4,fill:soft,"text-anchor":"end"}, t === 1000000 ? "$1M" : t ? "$"+t/1000+"k" : "$0");
    }
    for (const g of grants) {
      const included = g.row <= visible.length;
      if (step && (g.amount > 30000 || (!included && step === 1))) continue;
      const cx = x(g.row), cy = y(g.amount);
      const color = included ? mint : amber;
      mark("line", {x1:cx,x2:cx,y1:cy,y2:bottom,stroke:color,opacity:step ? .45 : .24});
      mark("circle", {cx,cy,r:step ? 4 : Math.min(3,dx*.85),fill:included ? mint : "var(--base)",stroke:color});
      if (step && (g === original || g === source)) {
        mark("circle", {cx,cy,r:9,fill:"none",stroke:color});
        const start = g === original;
        mark("text", {x:cx+(start ? 13 : -13),y:cy+4,fill:color,"text-anchor":start ? "start" : "end",
          class:"pin"}, "Row "+g.row+" · "+usd(g.amount));
      }
    }
  }

  function refresh() {
    if (step === 3) {
      describe("Minimum tool result", usd(source.amount), "Across all 202 awards",
        "PortalScope’s minimum tool queried the full dataset. Its reply gave GPT-OSS the answer in a single number.",
        "For portal teams, the next test is whether an agent can find and use a whole-table calculation on their site.");
      return;
    }
    const n = step === 0 ? size : step === 1 ? limit : Number(range.value);
    const visible = grants.filter(g => g.end <= n);
    const low = minimum(visible);
    el("plotname").textContent = step ? "Small grants · $30,000 and under" : "All awards by grant amount";
    el("plotkey").textContent = !step ? "One dot per award" : step === 1 ? "Preview only" :
      visible.length === grants.length ? "All included" : "● Included   ○ Beyond cutoff";
    el("axis").textContent = "Row 1 → 202 in award ID order";
    el("count").textContent = visible.length + " of 202 complete amounts" +
      (step ? " · " + (grants.length-visible.length) + " beyond cutoff" : "");
    if (!step) {
      describe("DKAN response", "202 / 202", "Every award returned",
        "GPT-OSS asked for 10,000 rows. DKAN rejected the request. A retry for 500 returned the full table.",
        "The agent needed one number. With field guidance added, PortalScope prepared 35,213 characters of tool data.");
    } else if (step === 1) {
      describe("Recorded answer · four attempts", usd(original.amount), "Lowest amount in the preview",
        "PortalScope sent only the first 20,000 characters. In the reconstruction, 113 complete amounts fit. The smallest was on row 20.",
        "GPT-OSS gave this same answer four times. All four missed a smaller grant.");
    } else {
      const recorded = n === limit;
      el("mode").textContent = recorded ? "Recorded limit" : "What if?";
      el("length").textContent = fmt(n) + " / " + fmt(size) + " characters";
      range.setAttribute("aria-valuetext", el("length").textContent +
        (low ? ", minimum " + usd(low.amount) + " on row " + low.row : ", no complete amount"));
      describe(recorded ? "Reconstructed preview" : "What if? · preview minimum",
        low ? usd(low.amount) : "—", low ? "Lowest included amount · row " + low.row : "No complete amount yet",
        "Row 188 holds the true minimum of " + usd(source.amount) + ". Its amount ends at character " + fmt(source.end) +
        ", beyond the recorded cutoff. The original answer was " + usd(original.amount-source.amount) + " too high.",
        "Move the cutoff to see what fits. The four recorded answers stay at " + usd(original.amount) + ".");
    }
    draw(visible, low);
  }

  for (const [id, value] of Object.entries({reset:limit, before:source.end-1, include:source.end, full:size})) {
    el(id).addEventListener("click", () => { range.value = value; refresh(); });
  }
  range.addEventListener("input", refresh);
  startGrantStory(titles, actions, index => {
    step = index;
    el("sandbox").hidden = step !== 2;
    range.value = limit;
    refresh();
  });
  new ResizeObserver(refresh).observe(el("field"));
})();

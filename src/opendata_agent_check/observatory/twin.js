/* The fixture has one ordered source. A recorded call can return a page, the full table,
   or a projection of amounts. The source diagram never claims the model read a row. */
function amount(value) {
    return "$"+value.toLocaleString("en-US");
}

function grantPlot(parent, source, first) {
    const figure = add(parent, "figure", null, "grantPlot");
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 720 202");
    svg.setAttribute("aria-hidden", "true");
    figure.append(svg);
    function draw(tag, attrs, text) {
        const node = document.createElementNS(svg.namespaceURI, tag);
        for (const [key,value] of Object.entries(attrs)) node.setAttribute(key, value);
        if (text != null) node.textContent = text;
        svg.append(node);
        return node;
    }
    if (state.sourceStep === 2) {
        // Count a group once even when two separate awards belong to it.
        for (let n=0; n<source.singles; n++) {
            draw("circle", {cx:20+(n%22)*19, cy:24+Math.floor(n/22)*19, r:5.2, class:"oneAmount"});
        }
        draw("line", {x1:449, x2:449, y1:8, y2:192, class:"boundary"});
        draw("text", {x:477,y:37,class:"plotLabel"}, "SHARED AMOUNTS");
        source.pairs.forEach((pair,i) => {
            const cls = "match"+i+(i===state.pair ? " picked" : "");
            const y = 79+i*65;
            draw(i ? "rect" : "circle",i ? {x:479, y:y-9, width:18, height:18, rx:2,class:cls} :
                {cx:488,cy:y,r:10,class:cls});
            draw("text", {x:516,y:y+5,class:"pairLabel "+cls}, amount(pair.amount));
            draw("text", {x:516,y:y+27,class:"plotNote"}, "Rows "+pair.awards.map(a=>a.row).join(" + "));
        });
        add(figure, "figcaption", "Each dot is an amount awarded once. Each colored shape counts a shared amount once.", "sub muted");
        return;
    }
    const x = row => 16 + 688*(row-1)/(source.awards-1);
    const boundary = (x(source.page)+x(source.page+1))/2;
    draw("rect", {x:6, y:8, width:boundary-10, height:166, rx:10, class:"firstPage"});
    draw("line", {x1:boundary, x2:boundary, y1:9, y2:173, class:"boundary"});
    draw("text", {x:26, y:36, class:"plotLabel"}, "FIRST "+source.page+" ROWS");
    draw("text", {x:26, y:76, class:"plotCount"}, source.pageDistinct+" amounts");
    draw("text", {x:26, y:101, class:"plotNote"}, "Every value is different");
    const marks = new Map();
    if (!first) source.pairs.forEach((pair,i) => pair.awards.forEach(a => marks.set(a.row, i)));
    for (let row=1; row<=source.awards; row++) {
        const index = marks.get(row);
        const cls = index != null ? "match"+index : row<=source.page ? "mintTick" : first ? "unseen" : "otherTick";
        draw("line", {x1:x(row),x2:x(row),y1:index != null ? 128 : 136,y2:163,class:"tick "+cls});
    }
    for (const row of [1,source.page,source.awards])
        draw("text", {x:x(row),y:193,"text-anchor":row===1?"start":row===source.page?"middle":"end",class:"plotRow"}, row);
    if (first) {
        draw("text", {x:boundary+30,y:75,class:"plotCount rest"}, (source.awards-source.page)+" more awards");
        draw("text", {x:boundary+30,y:101,class:"plotNote"}, "Beyond the first page");
    } else {
        source.pairs.forEach((pair, i) => {
            const [a,b] = pair.awards.map(r => x(r.row));
            const height = i === 0 ? 37 : 98;
            const cls = "match"+i+(state.pair === i ? " picked" : "");
            draw("path", {d:`M${a} 131 C${a} ${height-25},${b} ${height-25},${b} 131`, class:"arch "+cls});
            for (const anchor of [a,b]) {
                draw(i ? "rect" : "circle", i ? {x:anchor-5,y:124,width:10,height:10,rx:1,class:cls} :
                    {cx:anchor,cy:129,r:5.5,class:cls});
            }
            draw("text", {x:(a+b)/2,y:i===0?30:74,"text-anchor":"middle",class:"pairLabel "+cls}, amount(pair.amount));
        });
    }
    add(figure, "figcaption", first ? "One mark per award. Gray marks fall outside the first page." :
        "One mark per award. An arc links two awards with the same amount.", "sub muted");
}

function pairInspector(parent, source) {
    const pair = source.pairs[state.pair];
    const box = add(parent, "section", null, "pairInspector");
    add(box, "div", "Inspect a repeated amount", "cap");
    const picker = add(box, "div", null, "pairPicker");
    source.pairs.forEach((item,i) => {
        const b = action(picker, null, "pair-"+i, i === state.pair, () => state.pair = i, "pairChoice pair"+i);
        add(b, "span", i ? "■" : "●");
        add(b, "b", amount(item.amount));
        b.setAttribute("aria-label", "Inspect "+amount(item.amount)+" pair");
    });
    const list = add(box, "div", null, "pairList");
    list.setAttribute("aria-live", "polite");
    for (const a of pair.awards) {
        const item = add(list, "div", null, "award");
        const id = add(item, "div", null, "flex");
        add(id, "b", a.award);
        add(id, "span", "Row "+a.row, "cap");
        add(item, "div", join(a.region, a.recipient), "muted");
        add(item, "div", join(a.date, amount(pair.amount)), "sub muted");
    }
    add(box, "p", "Two separate awards count as one amount.", "pairNote");
}

function sourceRequest(parent, row) {
    const strip = add(parent, "div", null, "sourceCalls");
    add(strip, "span", join("Recorded", labels[row.condition]), "cap");
    for (const c of row.sourceCalls) {
        const label = c.query === "distinct" ? "Distinct query · "+(state.sourceStep === 0 ? "1 value returned" :
            "1 value · "+tasks.twin.distinct+" total") :
            (c.query === "page" ? tasks.twin.page : tasks.twin.awards)+" award rows returned";
        const button = action(strip, join("Request #"+c.seq, label)+"  ↗", "source-call-"+c.number, null, () => {
            state.twin = false;
            state.proof = true;
            state.stage = c.query === "distinct" ? 2 : 0;
            choose(row, c.number);
        }, "requestLink");
        button.setAttribute("aria-label", button.textContent+" · Open recorded call "+c.number+" in Evidence");
    }
    add(strip, "span", state.sourceStep === 0 ? "Returned rows can exceed the input limit." :
        join("Script answered "+row.replay.answer, human(row.outcome)), "sub "+(state.sourceStep ? tone(row.outcome) : "muted"));
}

function digitalTwin(row, q) {
    const source = tasks.twin;
    const panel = add($("detail"), "div", null, "twin");
    if (source.reason) {
        describe("Digital Twin unavailable", source.reason+" Row positions are hidden. The recorded evidence is still available.");
        action($("caption"), "View evidence", "source-back", null, () => {state.twin = false; state.proof = true;}, "outline");
        return;
    }
    const first = state.sourceStep === 0, grouped = state.sourceStep === 2;
    const countRows = q.template === "row-count";
    $("title").classList.remove("long");
    $("title").textContent = countRows ?
        "How many grants were awarded?" : "How many different grant amounts were awarded?";
    const top = add(panel, "div", null, "flex sourceHeader");
    add(top, "span", "Independent source  /  FY 2025 grant awards  /  ordered by award ID", "cap");
    const options = add(top, "div", null, "seg");
    ["First "+source.page, "All awards", "Group by amount"].forEach((title,i) =>
        action(options, title, "source-step-"+i, state.sourceStep === i, () => state.sourceStep = i));
    const main = add(panel, "div", null, "sourceMain");
    const plot = add(main, "div", null, "sourcePlot");
    const math = add(plot, "div", null, "grantMath");
    const term = (value, label) => {
        const part = add(math, "div");
        add(part, "strong", value);
        add(part, "span", label);
    };
    if (countRows) {
        term(grouped ? source.singles : source.page, grouped ? "awards with unique amounts" : "on the first page");
        add(math, "span", "+");
        term(source.awards-(grouped ? source.singles : source.page), grouped ? "awards in pairs" : "beyond the page");
        add(math, "span", "=");
        term(source.awards, "total awards");
    } else {
        term(first ? source.page : grouped ? source.singles : source.awards,
            first ? "awards on page" : grouped ? "amounts used once" : "awards");
        add(math, "span", first ? "→" : grouped ? "+" : "−");
        if (!first) {
            term(grouped ? source.pairs.length : source.awards-source.distinct, grouped ? "shared amounts" : "extra occurrences");
            add(math, "span", "=");
        }
        term(first ? source.pageDistinct : source.distinct, "distinct amounts");
    }
    grantPlot(plot, source, first);
    if (first) {
        const intro = add(main, "section", null, "pairInspector teaser");
        add(intro, "div", "The first page", "cap");
        add(intro, "h3", countRows ? "One page is only a preview." : "Every amount looks unique.");
        add(intro, "p", countRows ? "The page ends at row 100. The complete table contains 202 separate awards." :
            "The first page covers fewer than half the awards. The remaining rows can change the answer.", "muted");
        add(intro, "p", row.sourceCalls[0].query === "page" ? "This is the page returned by the first request." :
            "This is a source preview. The first request returned the entire table.", "pairNote");
    } else pairInspector(main, source);
    sourceRequest(panel, row);
    if (countRows) describe("Every award counts.",
        "Each row has its own award ID. Two awards for the same dollar amount still count as two grants.");
    else describe(first ? "Can we use the row count?" : grouped ? "Count each amount once." : "Four awards share two amounts.",
        first ? "We need the remaining awards to check for repeated amounts." : grouped ?
        "All "+source.awards+" awards stay in the table. Only the dollar values are grouped." :
        "Each pair adds two awards but only one distinct amount. Select either amount to inspect its records.");
    action($("caption"), ["Reveal all awards", "Group by amount", "Start over"][state.sourceStep], "source-next", null,
        () => { state.sourceStep = (state.sourceStep+1)%3; if (!state.sourceStep) state.pair = 0; }, "go");
}

"use strict";

// Shared controls for the two fixed grant stories. Each page owns its evidence and plots.
function startGrantStory(titles, actions, render) {
  const el = id => document.getElementById(id);
  const steps = Array.from(document.querySelectorAll("nav button"));
  let step = 0;
  function show(index) {
    step = index;
    steps.forEach((button, i) => button.setAttribute("aria-current", i === step ? "step" : "false"));
    el("headline").textContent = titles[step];
    el("next").textContent = actions[step];
    el("prev").disabled = step === 0;
    el("plot").hidden = step === steps.length - 1;
    el("scores").hidden = step !== steps.length - 1;
    render(step);
    if (el("headline").getBoundingClientRect().top < 0) el("headline").scrollIntoView();
  }
  function present(enabled) {
    document.body.classList.toggle("projector", enabled);
    el("present").setAttribute("aria-pressed", String(enabled));
    el("present-label").textContent = enabled ? "Exit presentation" : "Present";
    if (enabled) document.querySelector("details").open = false;
  }
  steps.forEach((button, i) => button.addEventListener("click", () => show(i)));
  el("prev").addEventListener("click", () => show(step - 1));
  el("next").addEventListener("click", () => show((step + 1) % steps.length));
  el("present").addEventListener("click", () => present(!document.body.classList.contains("projector")));
  document.addEventListener("keydown", event => {
    if (event.key === "Escape") present(false);
    if (event.target.matches("input,select") || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    if (event.key === "ArrowRight" && step < steps.length - 1) show(step + 1);
    if (event.key === "ArrowLeft" && step > 0) show(step - 1);
  });
  el("story").hidden = el("present").hidden = false;
  show(0);
}

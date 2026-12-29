// Home page chart: a small, simple version of the timeline (maintainer request,
// 2026-12-29). One dot per model on the cumulative curve, with no names; the
// name shows when the pointer is near a dot. The full version is timeline.js.
// Inline SVG from window.TIMELINE_DATA. Colors come from CSS variables (see
// .growth-chart in style.css), so it follows the light and dark themes.
(function () {
  const figure = document.getElementById("growth-chart");
  const data = window.TIMELINE_DATA;
  if (!figure || !data || data.models.length === 0) return;

  const SVG = "http://www.w3.org/2000/svg";
  const HEIGHT = 210; // px. Keep in step with .chart-holder in style.css.
  const TICK_FONT = 11; // px. Departure Mono's own grid.
  const END_FONT = 16.5; // px
  const CHAR = 0.65; // Width of one character, in em, with a little room.
  const MAX_Y_INTERVALS = 3; // At most four labels on the count axis.
  const DOT = 3; // Radius, px.

  const time = (iso) => Date.parse(iso + "T00:00:00Z");
  const models = [...data.models].sort((a, b) => a.date.localeCompare(b.date) || a.name.localeCompare(b.name));
  const total = models.length;
  const firstYear = Number(models[0].date.slice(0, 4));
  const lastDate = models[total - 1].date;
  const lastYear = Number(lastDate.slice(0, 4));

  // Text equivalent, for screen readers only: the count at the end of each year.
  const parts = [];
  for (let year = firstYear; year < lastYear; year++) {
    const n = models.filter((model) => model.date <= `${year}-12-31`).length;
    parts.push(t("{n} by the end of {year}", { n, year }));
  }
  parts.push(t("{n} by {date}", { n: total, date: lastDate }));
  const summary = el("p", { id: "growth-summary", class: "visually-hidden" }, `${parts.join(", ")}.`);

  figure.querySelector("figcaption").id = "growth-caption";
  const holder = el("div", { class: "chart-holder" });
  figure.append(holder, summary);

  // A round step for the count axis: 0, step, 2 x step, ... up to the total.
  function yStep() {
    for (let base = 1; ; base *= 10) {
      for (const step of [1, 2, 2.5, 5].map((m) => m * base)) {
        if (Number.isInteger(step) && Math.ceil(total / step) <= MAX_Y_INTERVALS) return step;
      }
    }
  }

  function svg(tag, attributes, ...children) {
    const node = document.createElementNS(SVG, tag);
    for (const [name, value] of Object.entries(attributes || {})) node.setAttribute(name, value);
    node.append(...children);
    return node;
  }

  function draw() {
    const width = Math.floor(holder.clientWidth);
    if (width < 120) return;

    const step = yStep();
    const yMax = step * Math.ceil(total / step);
    const left = String(yMax).length * TICK_FONT * CHAR + 8;
    const right = String(total).length * END_FONT * CHAR + 14;
    const top = 8;
    const bottom = 24;
    const x0 = Date.UTC(firstYear, 0, 1);
    const x1 = time(lastDate);
    const x = (ms) => left + ((ms - x0) / (x1 - x0)) * (width - left - right);
    const y = (count) => top + (1 - count / yMax) * (HEIGHT - top - bottom);
    const baseline = y(0);

    const chart = svg("svg", {
      width,
      height: HEIGHT,
      viewBox: `0 0 ${width} ${HEIGHT}`,
      role: "img",
      "aria-labelledby": "growth-caption",
      "aria-describedby": "growth-summary",
    });

    // Count axis: faint lines with their values on the left.
    for (let value = 0; value <= yMax; value += step) {
      if (value) chart.append(svg("line", { class: "chart-grid", x1: left, x2: width - right, y1: y(value), y2: y(value) }));
      chart.append(
        svg("text", { class: "chart-tick", x: left - 6, y: y(value), "text-anchor": "end", "dominant-baseline": "middle" }, String(value))
      );
    }

    // Time axis: a line, with a mark and a label at the start of each year.
    chart.append(svg("line", { class: "chart-axis", x1: left, x2: width - right, y1: baseline, y2: baseline }));
    for (let year = firstYear; year <= lastYear; year++) {
      const at = x(Date.UTC(year, 0, 1));
      chart.append(svg("line", { class: "chart-axis", x1: at, x2: at, y1: baseline, y2: baseline + 5 }));
      chart.append(svg("text", { class: "chart-tick", x: at + 3, y: HEIGHT - 4 }, String(year)));
    }

    // The curve: a thin line through one dot per model.
    const dots = models.map((model, index) => ({ model, x: x(time(model.date)), y: y(index + 1) }));
    chart.append(
      svg("path", { class: "chart-curve", d: `M${left} ${baseline}` + dots.map((dot) => `L${dot.x} ${dot.y}`).join("") }),
      ...dots.map((dot) => svg("circle", { class: "chart-dot", cx: dot.x, cy: dot.y, r: DOT }))
    );

    // The current total, beside the last dot.
    const end = dots[total - 1];
    chart.append(svg("text", { class: "chart-end", x: end.x + 10, y: end.y, "dominant-baseline": "middle" }, String(total)));

    // Hover: the name and date of the nearest dot.
    const marker = svg("circle", { class: "chart-marker", r: DOT + 3, visibility: "hidden" });
    const labelBox = svg("rect", { class: "chart-label-box", height: TICK_FONT + 8, visibility: "hidden" });
    const label = svg("text", { class: "chart-label", "dominant-baseline": "middle", visibility: "hidden" });
    const hit = svg("rect", { class: "chart-hit", x: 0, y: 0, width, height: HEIGHT });
    chart.append(marker, labelBox, label, hit);

    hit.addEventListener("pointermove", (event) => {
      const box = chart.getBoundingClientRect();
      const px = event.clientX - box.left;
      const py = event.clientY - box.top;
      const distance = (dot) => Math.hypot(dot.x - px, dot.y - py);
      const near = dots.reduce((best, dot) => (distance(dot) < distance(best) ? dot : best));
      label.textContent = `${near.model.name}, ${near.model.date}`;
      const labelWidth = label.textContent.length * TICK_FONT * CHAR + 8;
      // Left of the dot and above it, the empty side of a rising curve.
      const labelX = Math.min(Math.max(near.x - labelWidth - 8, 0), width - labelWidth);
      const labelY = Math.max(near.y - TICK_FONT - 18, 0);
      marker.setAttribute("cx", near.x);
      marker.setAttribute("cy", near.y);
      labelBox.setAttribute("x", labelX);
      labelBox.setAttribute("y", labelY);
      labelBox.setAttribute("width", labelWidth);
      label.setAttribute("x", labelX + 4);
      label.setAttribute("y", labelY + (TICK_FONT + 8) / 2);
      for (const node of [marker, labelBox, label]) node.setAttribute("visibility", "visible");
    });
    hit.addEventListener("pointerleave", () => {
      for (const node of [marker, labelBox, label]) node.setAttribute("visibility", "hidden");
    });

    holder.replaceChildren(chart);
  }

  let lastWidth = 0;
  new ResizeObserver(() => {
    if (holder.clientWidth === lastWidth) return;
    lastWidth = holder.clientWidth;
    draw();
  }).observe(holder);
  draw();
})();

// The timeline, drawn into #timeline on timeline.html. The home page has a
// small, simple version (growth-chart.js).
// Data: data/timeline.js and data/forecast.js.
//
// - A chart with one dot per model: release date across, models released so far
//   up. The first model is at 1, the next at 2, so the dots draw the cumulative
//   curve themselves. Chronos-3's forecast continues the curve.
// - The details of one model, in a fixed place below the chart.
// - One column per month with every name. It shares the selection with the dots.
(function () {
  const root = document.getElementById("timeline");
  const data = window.TIMELINE_DATA;
  if (!root || !data) return;
  if (data.models.length === 0) {
    root.replaceChildren(el("p", {}, t("No models yet.")));
    return;
  }

  const HEIGHT = 400; // px, the chart.
  const TOP = 26; // Room for the forecast note.
  const LEFT = 40;
  const RIGHT = 20;
  const BOTTOM = 26;
  const DOT = 10; // Keep in step with .dot in timeline.css.
  const PICK_PX = 28; // The pointer picks the nearest dot within this distance.
  const NARROW = 700; // Below this width, months are single letters.
  const PERIODS = [[t("All"), 0], [t("Last 12 months"), 12], [t("Last 3 months"), 3]]; // Months shown; 0 is all.
  // Names: a name may be up to NAME_STEPS x NAME_STEP px away from its dot.
  const NAME_STEP = 7;
  const NAME_STEPS = 24;

  const DAY = 86400000;
  const MONTH_NAMES = t("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec").split(" ");
  const time = (iso) => Date.parse(iso + "T00:00:00Z");
  const monthLabel = (key) => `${MONTH_NAMES[Number(key.slice(5, 7)) - 1]} ${key.slice(0, 4)}`;
  const listed = (model) => model.on_leaderboard !== false;

  // Oldest first, so the keyboard order follows the curve.
  const models = [...data.models].sort((a, b) => a.date.localeCompare(b.date) || a.name.localeCompare(b.name));
  const newest = models[models.length - 1];
  const firstYear = Number(models[0].date.slice(0, 4));
  const lastMonth = newest.date.slice(0, 7);
  // The start of a month, counted from the end of the last month with a release.
  const monthFrom = (n) => Date.UTC(Number(lastMonth.slice(0, 4)), Number(lastMonth.slice(5)) + n, 1);

  // Shown only while it starts right after the last observed month, so a stale
  // forecast disappears once a new month of data arrives.
  const forecast =
    window.FORECAST_DATA && window.FORECAST_DATA.history_end === lastMonth ? window.FORECAST_DATA.months : [];
  const forecastText = (month) =>
    t("{month}, Chronos-3 forecast of {median} ({low}-{high})", { ...month, month: monthLabel(month.month) });

  // The selection, shared by the dots and the months. Pointing at a model shows
  // it; a click keeps it, so the pointer can reach the links; a second click or
  // Escape releases it.
  const details = el("div", { class: "timeline-details" });
  const sets = []; // One Map per part: model -> its button.
  const onSelect = []; // Called after each change with the model and the part it came from.
  let current = null;
  let kept = false;

  function select(model, from) {
    for (const buttons of sets) {
      const old = buttons.get(current);
      if (old) {
        old.setAttribute("aria-pressed", "false");
        old.tabIndex = -1;
      }
      buttons.get(model).setAttribute("aria-pressed", "true");
      buttons.get(model).tabIndex = 0; // One tab stop per part; the arrow keys move inside it.
    }
    current = model;
    drawDetails();
    for (const react of onSelect) react(model, from);
  }

  function hover(model, from) {
    if (!kept && model !== current) select(model, from);
  }

  function toggle(model, from) {
    kept = !(kept && model === current);
    select(model, from);
  }

  function drawDetails(model = current) {
    const paper = model.links && model.links.paper;
    details.replaceChildren(
      // The name links to the model's official page.
      el("p", { class: "details-name" }, model.url ? el("a", { href: model.url }, model.name) : model.name),
      el(
        "p",
        { class: "muted" },
        el("time", { datetime: model.date }, model.date),
        ` · ${t(model.organization || "Organization not stated")}`
      ),
      el("p", {}, t(model.purpose)),
      el(
        "ul",
        { class: "details-links" },
        model.url
          ? el("li", {}, el("a", { href: model.url, "aria-label": t("Official page for {name}", { name: model.name }) }, t("Official page")))
          : el("li", {}, `${t("Official page")} `, missing(t("Not available"))),
        paper
          ? el("li", {}, el("a", { href: paper, "aria-label": t("Paper for {name}", { name: model.name }) }, t("Paper")))
          : el("li", {}, `${t("Paper")} `, missing(t("Not available"))),
        listed(model)
          ? el("li", {}, el("a", { href: "leaderboard.html" }, t("On the leaderboard")))
          : el("li", { class: "muted" }, t("Not on the leaderboard"))
      ),
      el(
        "p",
        { class: "muted" },
        kept ? `[x] ${t("Kept here. Choose it again to release it.")}` : `[ ] ${t("Click a model to keep it here.")}`
      )
    );
  }

  // The box is as tall as its longest text at this width, so the months below
  // do not move while the pointer goes from model to model.
  function fixDetailsHeight() {
    details.style.minHeight = "";
    let tallest = 0;
    for (const model of models) {
      drawDetails(model);
      tallest = Math.max(tallest, details.offsetHeight);
    }
    details.style.minHeight = `${tallest}px`;
    drawDetails();
  }

  // Makes a button stand for a model in one part (0: dots, 1: months).
  function wire(button, model, part) {
    const buttons = (sets[part] = sets[part] || new Map());
    buttons.set(model, button);
    button.tabIndex = -1;
    button.setAttribute("aria-pressed", "false");
    button.addEventListener("pointerenter", (event) => {
      if (event.pointerType === "mouse") hover(model, part);
    });
    button.addEventListener("click", (event) => {
      event.stopPropagation(); // The chart has its own click handler.
      toggle(model, part);
    });
    button.addEventListener("keydown", (event) => {
      const index = models.indexOf(model);
      const next = { ArrowLeft: index - 1, ArrowRight: index + 1, Home: 0, End: models.length - 1 }[event.key];
      if (next === undefined || !models[next]) return;
      event.preventDefault();
      select(models[next], part);
      buttons.get(models[next]).focus();
    });
    return button;
  }

  root.addEventListener("keydown", (event) => {
    if (event.key !== "Escape" || !kept) return;
    kept = false;
    // The details are drawn again: do not lose focus when it is on one of their links.
    const inside = details.contains(document.activeElement);
    drawDetails();
    if (inside) sets[0].get(current).focus();
  });

  // The chart.
  function dotChart() {
    const back = el("div", { "aria-hidden": "true" }); // Lines, dates and the curve.
    const plot = el("div", { class: "dots", role: "group", "aria-label": t("Models by release date, oldest first"), style: `height:${HEIGHT}px` }, back);
    const items = models.map((model, index) => {
      const button = el("button", {
        type: "button",
        class: listed(model) ? "dot is-listed" : "dot",
        "aria-label": t("{name}, released {date}, model number {n}", { name: model.name, date: model.date, n: index + 1 }) + (listed(model) ? "" : `, ${t("not on the leaderboard")}`),
      });
      const label = el("span", { class: "dot-label", "aria-hidden": "true" }, model.name);
      plot.append(wire(button, model, 0), label);
      return { model, button, label, total: index + 1, left: 0, top: 0 };
    });
    let period = 0;
    let visible = items;

    function svgLine(points, className) {
      const SVG = "http://www.w3.org/2000/svg";
      const svg = document.createElementNS(SVG, "svg");
      svg.setAttribute("class", "dots-svg");
      const path = document.createElementNS(SVG, "path");
      path.setAttribute("class", className);
      path.setAttribute("d", points.map(([x, y], i) => `${i ? "L" : "M"}${x} ${y}`).join(""));
      svg.append(path);
      return svg;
    }

    function layout() {
      const width = plot.clientWidth;
      const span = PERIODS[period][1];
      const start = span ? monthFrom(-span) : Date.UTC(firstYear, 0, 1);
      // The forecast shows on the whole history only: a short period needs the room.
      const ahead = span ? [] : forecast;
      const end = monthFrom(ahead.length);
      const x = (ms) => LEFT + ((ms - start) / (end - start)) * (width - LEFT - RIGHT);

      visible = items.filter((item) => time(item.model.date) >= start);
      const before = visible[0].total - 1; // Models released before the period.
      const peak = Math.max(models.length, ...ahead.map((month) => month.high));
      const step = [5, 10, 25, 50, 100, 250].find((size) => (peak - before) / size <= 7) || 500;
      const floor = Math.floor(before / step) * step;
      const y = (n) => HEIGHT - BOTTOM - ((n - floor) / (peak - floor)) * (HEIGHT - BOTTOM - TOP);

      back.replaceChildren();
      for (let n = floor; n <= peak; n += step) {
        back.append(
          el("span", { class: "dots-line", style: `top:${y(n)}px;left:${LEFT}px` }),
          el("span", { class: "dots-tick", style: `top:${y(n)}px;width:${LEFT - 6}px` }, String(n))
        );
      }
      for (let ms = start; ms < end; ) {
        const date = new Date(ms);
        const year = date.getUTCFullYear();
        const month = date.getUTCMonth();
        const name = MONTH_NAMES[month];
        let text = String(year);
        if (span) text = span <= 3 || (month === 0 && width >= NARROW) ? `${name} ${year}` : width < NARROW ? name[0] : name;
        back.append(el("span", { class: "dots-date", style: `left:${x(ms)}px` }, text));
        ms = span ? Date.UTC(year, month + 1, 1) : Date.UTC(year + 1, 0, 1);
      }

      // Boxes that names must keep clear of: [left, top, right, bottom].
      const taken = [];
      const around = (left, top) => [left - DOT / 2, top - DOT / 2, left + DOT / 2, top + DOT / 2];
      const curve = [[x(start), y(before)]];
      for (const item of items) {
        const shown = item.total > before;
        item.button.hidden = !shown;
        item.label.hidden = true;
        if (!shown) continue;
        item.left = x(time(item.model.date) + DAY / 2);
        item.top = y(item.total);
        item.button.style.left = `${item.left}px`;
        item.button.style.top = `${item.top}px`;
        curve.push([item.left, item.top]);
        taken.push(around(item.left, item.top));
      }
      back.append(svgLine(curve, "dots-curve"));
      for (let i = 1; i < curve.length; i++) {
        const [ax, ay] = curve[i - 1];
        const [bx, by] = curve[i];
        const parts = Math.max(1, Math.ceil((bx - ax) / 8));
        for (let k = 0; k < parts; k++) {
          const from = ay + ((by - ay) * k) / parts;
          const to = ay + ((by - ay) * (k + 1)) / parts;
          taken.push([ax + ((bx - ax) * k) / parts, Math.min(from, to) - 2, ax + ((bx - ax) * (k + 1)) / parts, Math.max(from, to) + 2]);
        }
      }

      if (ahead.length) {
        const points = ahead.map((month, i) => [x(monthFrom(i + 1)), y(month.median)]);
        const last = curve[curve.length - 1];
        const high = [last, ...ahead.map((month, i) => [points[i][0], y(month.high)])];
        const low = [last, ...ahead.map((month, i) => [points[i][0], y(month.low)])];
        back.append(svgLine([...high, ...low.reverse()], "dots-range"));
        back.append(svgLine([last, ...points], "dots-curve is-forecast"));
        // Names keep clear of the band.
        for (let i = 1; i < high.length; i++) {
          taken.push([high[i - 1][0], high[i][1], high[i][0], low[low.length - 1 - i][1]]);
        }
        points.forEach(([left, top], i) => {
          back.append(el("span", { class: "dot-forecast", style: `left:${left}px;top:${top}px`, title: forecastText(ahead[i]) }));
          taken.push(around(left, top));
        });
        const note = el("span", { class: "dots-note", style: `right:${RIGHT}px` }, t("The Prediction of Chronos-3!"));
        back.append(note);
        taken.push([width - RIGHT - note.offsetWidth - 4, 0, width, 18]);
      }

      placeNames(taken, width);
    }

    // Names hang above the curve to the left or below it to the right, the two
    // empty sides of a rising curve, as near as they fit. A thin line joins a
    // name to its dot. Models on the leaderboard come first, then the newest. A
    // name that does not fit is left out; it still shows in the details.
    function placeNames(taken, width) {
      const free = ([l, t, r, b]) => taken.every(([l2, t2, r2, b2]) => r <= l2 || l >= r2 || b <= t2 || t >= b2);
      const fits = (left, w) => left >= LEFT && left + w <= width - 4;
      const order = [...visible].sort((a, b) => listed(b.model) - listed(a.model) || b.total - a.total);
      // Show and measure all names first, then move them: one layout pass, not one per name.
      for (const item of order) item.label.hidden = false;
      const sizes = new Map(order.map((item) => [item, [item.label.offsetWidth, item.label.offsetHeight]]));

      for (const item of order) {
        const [w, h] = sizes.get(item);
        let found = null;
        for (let k = 0; k < NAME_STEPS && !found; k++) {
          const gap = 9 + k * NAME_STEP;
          for (const above of [true, false]) {
            const left = above ? item.left - w + 1 : item.left - 1;
            const top = above ? item.top - gap - h : item.top + gap;
            if (!fits(left, w) || top < 2 || top + h > HEIGHT - BOTTOM) continue;
            const box = [left - 3, top, left + w + 3, top + h];
            const line = above
              ? [item.left - 2, top + h, item.left + 2, item.top - 6]
              : [item.left - 2, item.top + 6, item.left + 2, top];
            if (!free(box) || !free(line)) continue;
            found = { left, top, box, line };
            break;
          }
        }
        // Else right beside the dot, for models released on the same day.
        for (const left of found ? [] : [item.left - 9 - w, item.left + 9]) {
          const top = item.top - h / 2;
          const box = [left, top + 1, left + w, top + h - 1];
          if (!fits(left, w) || !free(box)) continue;
          found = { left, top, box, line: null };
          break;
        }
        item.label.hidden = !found;
        if (!found) continue;
        item.label.style.left = `${found.left}px`;
        item.label.style.top = `${found.top}px`;
        taken.push(found.box);
        if (found.line) {
          taken.push(found.line);
          back.append(el("span", {
            class: "dots-lead",
            style: `left:${item.left}px;top:${found.line[1]}px;height:${found.line[3] - found.line[1]}px`,
          }));
        }
      }
    }

    function nearest(event) {
      const box = plot.getBoundingClientRect();
      let best = null;
      let distance = PICK_PX;
      for (const item of visible) {
        const d = Math.hypot(item.left - (event.clientX - box.left), item.top - (event.clientY - box.top));
        if (d < distance) [best, distance] = [item.model, d];
      }
      return best;
    }
    plot.addEventListener("pointermove", (event) => {
      const model = event.pointerType === "mouse" && nearest(event);
      if (model) hover(model, 0);
    });
    plot.addEventListener("click", (event) => {
      const model = nearest(event);
      if (model) toggle(model, 0);
    });

    const periodButtons = PERIODS.map(([name], i) => {
      const button = el("button", { type: "button", "aria-pressed": String(i === period) }, name);
      button.addEventListener("click", () => setPeriod(i));
      return button;
    });
    function setPeriod(next) {
      period = next;
      periodButtons.forEach((button, i) => button.setAttribute("aria-pressed", String(i === period)));
      layout();
    }
    // Choosing a model outside the period goes back to the whole history.
    onSelect.push((model) => {
      if (sets[0].get(model).hidden) setPeriod(0);
    });

    const periods = el("div", { class: "view-switch", role: "group", "aria-label": t("Period") }, ...periodButtons);
    if (forecast.length) plot.append(el("p", { class: "visually-hidden" }, forecast.map(forecastText).join("; ") + "."));
    return { periods, plot, layout };
  }

  // One column per month, oldest on the left, with the newest model on top.
  function monthColumns() {
    const byMonth = new Map();
    for (let ms = Date.UTC(firstYear, 0, 1); ms < monthFrom(0); ) {
      const date = new Date(ms);
      byMonth.set(date.toISOString().slice(0, 7), []);
      ms = Date.UTC(date.getUTCFullYear(), date.getUTCMonth() + 1, 1);
    }
    for (const model of models) byMonth.get(model.date.slice(0, 7)).unshift(model);

    const columns = [...byMonth].map(([key, inMonth]) =>
      el(
        "li",
        { class: inMonth.length ? "month" : "month is-empty" },
        el(
          "p",
          { class: "month-name" },
          inMonth.length ? monthLabel(key) : MONTH_NAMES[Number(key.slice(5)) - 1],
          el("span", {}, inMonth.length ? String(inMonth.length) : "")
        ),
        ...inMonth.map((model) =>
          wire(
            el(
              "button",
              { type: "button", title: model.name, class: listed(model) ? "month-model" : "month-model is-unlisted" },
              model.name,
              listed(model) ? "" : el("span", { class: "visually-hidden" }, `, ${t("not on the leaderboard")}`)
            ),
            model,
            1
          )
        )
      )
    );
    const scroller = el("div", { class: "months-scroll" }, el("ol", { class: "months", "aria-label": t("Models by month") }, ...columns));
    // Bring the month of a dot into view. Not for the months' own buttons:
    // the columns must not move under the pointer.
    onSelect.push((model, from) => {
      if (from !== 0) return;
      const column = sets[1].get(model).parentElement.getBoundingClientRect();
      const view = scroller.getBoundingClientRect();
      if (column.left >= view.left && column.right <= view.right) return;
      scroller.scrollLeft += column.left - view.left - (view.width - column.width) / 2;
    });
    return { scroller, showNewest: () => (scroller.scrollLeft = scroller.scrollWidth) };
  }

  const chart = dotChart();
  const months = monthColumns();
  const legend = el(
    "p",
    { class: "timeline-legend" },
    el("span", {}, el("span", { class: "legend-dot is-listed", "aria-hidden": "true" }), t("on the leaderboard")),
    el("span", {}, el("span", { class: "legend-dot", "aria-hidden": "true" }), t("not on the leaderboard")),
    el("span", {}, t("One dot = one model."))
  );
  const box = (id, title, ...content) =>
    el("section", { class: "panel", "aria-labelledby": id }, el("h2", { id }, title), ...content);
  root.replaceChildren(
    box("curve-heading", t("Models released, cumulative"), el("div", { class: "timeline-head" }, legend, chart.periods), chart.plot, details),
    box("months-heading", t("Models by month"), months.scroller)
  );
  select(newest);

  let lastWidth = 0;
  new ResizeObserver(() => {
    if (chart.plot.clientWidth === lastWidth) return;
    lastWidth = chart.plot.clientWidth;
    chart.layout();
    fixDetailsHeight();
  }).observe(chart.plot);
  chart.layout();
  fixDetailsHeight();
  months.showNewest();
  document.fonts.ready.then(() => {
    chart.layout();
    fixDetailsHeight();
    months.showNewest();
  });
})();

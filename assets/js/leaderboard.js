(function () {
  const data = window.LEADERBOARD_DATA;
  const table = document.getElementById("leaderboard");
  const viewSwitch = document.getElementById("view-switch");
  const viewDescription = document.getElementById("view-description");

  // Keep in step with style.css.
  const SMALL_SCREEN = window.matchMedia("(max-width: 40rem)");
  // Rows shown before "Show all" (maintainer request, 2026-12-23). The limit
  // applies to the order shown, so after a new sort the first rows are the top ones.
  const ROW_LIMIT = 15;
  let expanded = false;
  const moreButton = document.getElementById("show-all");

  const OVERALL = {
    id: "overall",
    name: t("Overall"),
    description: "", // The task views define their task; Overall needs no line.
  };
  const tasks = data.tasks.map((task) => ({ ...task, name: t(task.name), description: t(task.description) }));
  const views = [OVERALL, ...tasks];

  let view = OVERALL;
  let columns = [];
  let rows = [];
  let sort = { column: "rank", descending: false };

  // One row per model. model.sources lists, for each task with a score, the
  // leaderboards behind it. In a task view only that task's sources count; in
  // Overall, every distinct source behind the scores shown.
  function buildRows() {
    const scores = data.models.map((model) => model.scores[view.id]);
    return data.models.map((model) => {
      const score = model.scores[view.id];
      const sources =
        view === OVERALL
          ? new Set(Object.values(model.sources).flat())
          : new Set(model.sources[view.id] || []);
      return {
        ...model.scores,
        model: model.name,
        url: model.url,
        organization: t(model.organization),
        // Sorts as a number: open weights first, then not open, then not verified.
        openWeights: model.open_weights === null ? null : Number(model.open_weights),
        sources: sources.size === 0 ? null : sources.size,
        // Equal scores share a rank. A model without a score has no rank.
        rank:
          score === null
            ? null
            : 1 + scores.filter((other) => other !== null && other > score).length,
      };
    });
  }

  function buildColumns() {
    const scoreColumns = (view === OVERALL ? views : [view]).map(({ id, name }) => ({
      id,
      name,
      number: true,
      highestFirst: true,
      format: formatScore,
      missing: t("No result"),
    }));
    const rank = { id: "rank", name: t("Rank"), number: true, missing: t("Not ranked") };
    const model = { id: "model", name: t("Model") };
    const organization = { id: "organization", name: t("Organization") };
    const sources = { id: "sources", name: t("Sources"), number: true, highestFirst: true, missing: t("No result") };
    const openWeights = {
      id: "openWeights",
      name: t("Open weights"),
      center: true,
      highestFirst: true,
      // √ is the check mark of old computer fonts; the site font has no ✓.
      format: (value) =>
        value === 1
          ? el("span", {}, el("span", { "aria-hidden": "true" }, "√"), el("span", { class: "visually-hidden" }, t("Yes")))
          : el("span", { class: "visually-hidden" }, t("No")),
      missing: t("Not verified"),
      missingMark: "?",
    };
    // On a small screen the organization goes last, so that scores show first.
    return SMALL_SCREEN.matches
      ? [rank, model, ...scoreColumns, sources, openWeights, organization]
      : [rank, model, organization, openWeights, ...scoreColumns, sources];
  }

  function compareRows(a, b) {
    const x = a[sort.column];
    const y = b[sort.column];
    // Missing values go last in both directions.
    if ((x === null) !== (y === null)) return x === null ? 1 : -1;
    let order = 0;
    if (x !== null) {
      order = typeof x === "string" ? x.localeCompare(y, "en", { numeric: true }) : x - y;
    }
    if (sort.descending) order = -order;
    return order || a.model.localeCompare(b.model, "en", { numeric: true });
  }

  function cellClass(column) {
    if (column.number) return { class: "number" };
    if (column.center) return { class: "center" };
    return column.id === "model" ? { class: "sticky" } : {};
  }

  function renderHead() {
    const cells = columns.map((column) => {
      const arrow = el("span", { "aria-hidden": "true" });
      const button = el("button", { type: "button" });
      // The arrow goes on the side that keeps the label in line with its cells.
      button.append(...(column.number ? [arrow, column.name] : [column.name, arrow]));
      button.addEventListener("click", () => {
        sort =
          sort.column === column.id
            ? { column: column.id, descending: !sort.descending }
            : { column: column.id, descending: Boolean(column.highestFirst) };
        renderBody();
      });
      column.arrow = arrow;
      column.header = el("th", { scope: "col", ...cellClass(column) }, button);
      return column.header;
    });
    table.tHead.replaceChildren(el("tr", {}, ...cells));
  }

  function renderBody() {
    for (const column of columns) {
      const sorted = column.id === sort.column;
      // Every arrow takes the same space, so columns keep their width.
      const symbol = !sorted ? "\u00a0" : sort.descending ? "▼" : "▲";
      column.arrow.textContent = column.number ? symbol + "\u00a0" : "\u00a0" + symbol;
      if (sorted) {
        column.header.setAttribute("aria-sort", sort.descending ? "descending" : "ascending");
      } else {
        column.header.removeAttribute("aria-sort");
      }
    }

    const sortedRows = [...rows].sort(compareRows).map((row) => {
      const cells = columns.map((column) => {
        const value = row[column.id];
        const content =
          value === null
            ? missing(column.missing, column.missingMark)
            : column.format
              ? column.format(value)
              : String(value);
        // The model name links to the model's official page.
        return column.id === "model"
          ? el("th", { scope: "row", ...cellClass(column) }, row.url ? el("a", { href: row.url }, content) : content)
          : el("td", cellClass(column), content);
      });
      return el("tr", {}, ...cells);
    });
    const limited = !expanded && sortedRows.length > ROW_LIMIT;
    table.tBodies[0].replaceChildren(...(limited ? sortedRows.slice(0, ROW_LIMIT) : sortedRows));
    moreButton.hidden = sortedRows.length <= ROW_LIMIT;
    moreButton.setAttribute("aria-expanded", String(!limited));
    moreButton.textContent = limited ? t("Show all {n} models", { n: sortedRows.length }) : t("Show the first {n}", { n: ROW_LIMIT });
  }

  moreButton.addEventListener("click", () => {
    expanded = !expanded;
    renderBody();
  });

  function showView(nextView) {
    view = nextView;
    sort = { column: "rank", descending: false };
    columns = buildColumns();
    rows = buildRows();
    for (const button of viewSwitch.children) {
      button.setAttribute("aria-pressed", String(button.dataset.view === view.id));
    }
    viewDescription.textContent = view.description;
    viewDescription.hidden = !view.description;
    renderHead();
    renderBody();
  }

  function renderSources() {
    const taskNames = new Map(tasks.map((task) => [task.id, task.name]));
    const sourceRows = data.sources.map((source) =>
      el(
        "tr",
        {},
        el("th", { scope: "row" }, el("a", { href: source.url }, source.name)),
        el("td", { class: "wrap" }, t(source.maintainer)),
        el("td", {}, source.tasks.map((id) => taskNames.get(id)).join(", ")),
        el("td", {}, source.retrieved === null ? missing(t("Unknown")) : source.retrieved)
      )
    );
    document.getElementById("sources").tBodies[0].replaceChildren(...sourceRows);
  }

  for (const item of views) {
    const button = el("button", { type: "button", "data-view": item.id }, item.name);
    button.addEventListener("click", () => showView(item));
    viewSwitch.append(button);
  }

  SMALL_SCREEN.addEventListener("change", () => showView(view));

  // Open on the view named in the address (leaderboard.html#forecasting, used by
  // the home page), else on the first view that has at least one score (Overall
  // stays empty until models have results in every task).
  const fromHash = views.find((v) => v.id === location.hash.slice(1));
  showView(fromHash || views.find((v) => data.models.some((m) => m.scores[v.id] != null)) || OVERALL);
  window.addEventListener("hashchange", () => {
    const next = views.find((v) => v.id === location.hash.slice(1));
    if (next) showView(next);
  });
  renderSources();
})();

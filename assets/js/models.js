// The Models page: one row per release, with filters and sortable columns.
// Data: data/features.js. The static copy of the table is written by
// pipeline/prerender.py: keep the markup in step.
(function () {
  const data = window.FEATURES_DATA;
  const table = document.getElementById("models");
  const filterForm = document.getElementById("filters");
  const count = document.getElementById("filter-count");
  const clearButton = document.getElementById("clear-filters");
  const moreButton = document.getElementById("show-all");

  // Rows shown before "Show all", as on the leaderboard. They follow the current order.
  const ROW_LIMIT = 15;
  let expanded = false;
  let sort = { column: "date", descending: true };

  const MILLION = 1e6;
  const SIZES = [
    { id: "s", name: t("Under 10M"), min: 0, max: 10 * MILLION },
    { id: "m", name: t("10M to 100M"), min: 10 * MILLION, max: 100 * MILLION },
    { id: "l", name: t("100M to 500M"), min: 100 * MILLION, max: 500 * MILLION },
    { id: "xl", name: t("500M or more"), min: 500 * MILLION, max: Infinity },
  ];

  // 85K, 9.6M, 316M, 2.5B: one decimal below 100, none above. Rounded on whole
  // tenths, so that prerender.py gets the same text.
  function formatSize(value) {
    const [unit, letter] = value >= 1e9 ? [1e9, "B"] : value >= 1e6 ? [1e6, "M"] : [1e3, "K"];
    const tenths = Math.floor((value * 10) / unit + 0.5);
    const text = tenths >= 1000 || tenths % 10 === 0 ? String(Math.floor(tenths / 10 + 0.5)) : formatScore(tenths / 10);
    return text + letter;
  }

  // 32,768 in English, 32.768 in the other languages.
  function formatSteps(value) {
    return String(value).replace(/\B(?=(\d{3})+$)/g, document.documentElement.lang === "en" ? "," : ".");
  }

  const CONTEXTS = [
    { name: t("Under {n} steps", { n: formatSteps(1000) }), min: 0, max: 1000 },
    { name: t("{min} to {max} steps", { min: formatSteps(1000), max: formatSteps(4999) }), min: 1000, max: 5000 },
    { name: t("{min} to {max} steps", { min: formatSteps(5000), max: formatSteps(9999) }), min: 5000, max: 10000 },
    { name: t("{n} steps or more", { n: formatSteps(10000) }), min: 10000, max: Infinity },
  ];

  function weights(value) {
    if (value === null) return missing(t("Not verified"), "?");
    if (value === false) return el("span", { class: "visually-hidden" }, t("No"));
    // √ is the check mark of old computer fonts; the site font has no ✓.
    const mark = el("span", { "aria-hidden": "true" }, "√");
    if (value === "some") return el("span", {}, mark, " ", el("span", { class: "muted" }, t("some sizes")));
    return el("span", {}, mark, el("span", { class: "visually-hidden" }, t("Yes")));
  }

  const translated = (text) => (text === null ? null : t(text));
  const joined = (texts) => texts.map((text) => t(text)).join(", ") || null;
  const rows = data.releases.map((release) => ({
    ...release,
    organization: translated(release.organization),
    primaryTask: translated(release.primary_task),
    domainName: translated(release.domain),
    architectureName: translated(release.architecture),
    detail: translated(release.architecture_detail),
    typeName: joined(release.types),
    outputName: joined(release.outputs),
    outputDetail: translated(release.output_detail),
    contextName: release.max_context !== null ? formatSteps(release.max_context) : release.no_context_limit ? t("No fixed limit") : null,
    contextDetail: release.context_detail.map((text) => t(text)).join(" ") || null,
    seriesName: translated(release.series),
    seriesDetail: translated(release.series_detail),
    covariatesName: translated(release.covariates),
    covariatesDetail: translated(release.covariates_detail),
    trainingMix: translated(release.training_mix),
    trainingData: translated(release.training_data),
    highlight: translated(release.highlight),
  }));
  for (const row of rows) {
    row.text = fold(
      [
        row.name, row.organization, row.primaryTask, row.typeName, row.domainName, row.architectureName, row.detail,
        row.outputName, row.outputDetail, row.seriesName, row.trainingMix, row.trainingData, row.highlight,
      ].join(" ")
    );
  }

  // Search ignores case and accents.
  function fold(text) {
    return text.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
  }

  const NOT_STATED = t("Not stated");
  // value(row, descending) is what the column sorts by; null goes last.
  const columns = [
    { id: "name", name: t("Model"), value: (row) => row.name },
    { id: "organization", name: t("Organization"), value: (row) => row.organization },
    { id: "date", name: t("Released"), highestFirst: true, value: (row) => row.date },
    { id: "task", name: t("Primary task"), value: (row) => row.primaryTask },
    { id: "type", name: t("Type"), value: (row) => row.typeName },
    { id: "domain", name: t("Domain"), value: (row) => row.domainName },
    {
      // A release with several sizes sorts by its smallest or its largest one.
      id: "size",
      name: t("Parameters"),
      value: (row, descending) => (row.parameters.length ? row.parameters.at(descending ? -1 : 0) : null),
    },
    {
      id: "weights",
      name: t("Open weights"),
      center: true,
      highestFirst: true,
      value: (row) => ({ true: 2, some: 1, false: 0 })[row.open_weights] ?? null,
    },
    { id: "architecture", name: t("Architecture"), value: (row) => row.architectureName },
    { id: "output", name: t("Output"), value: (row) => row.outputName },
    { id: "context", name: t("Max. context"), highestFirst: true, value: (row) => row.max_context },
    { id: "series", name: t("Series"), value: (row) => row.seriesName },
    { id: "covariates", name: t("Covariates"), value: (row) => row.covariatesName },
    // Sorts by the number of time points, the unit that most authors give.
    { id: "training", name: t("Training data"), highestFirst: true, value: (row) => row.training_points },
    { id: "highlight", name: t("What is different, according to its authors"), fixed: true },
  ];

  // Details of a cell, in a box beside it (maintainer request, 2026-12-31). Pointing at
  // the button shows the box; a click or tap keeps it, and a second one, Escape or a
  // click elsewhere closes it. Closed boxes stay in the page, hidden, so that search
  // engines that run JavaScript also read them.
  let details = null; // The open box: { holder, button, box, kept, onRight }

  function closeDetails() {
    if (!details) return;
    details.box.hidden = true;
    if (details.button.hasAttribute("aria-expanded")) details.button.setAttribute("aria-expanded", "false");
    details = null;
  }

  // The box is fixed to the window, because the table's scroll container would cut it.
  // On the left of the button it leaves the rest of the column free; a name has its box on
  // the right of its cell, for the same reason. Without room, below or above.
  function placeDetails() {
    const { holder, button, box, onRight } = details;
    const at = (onRight ? holder : button).getBoundingClientRect();
    const { width, height } = box.getBoundingClientRect();
    const page = document.documentElement;
    const within = (value, max) => Math.max(0, Math.min(value, max));
    let left = onRight ? at.right : at.left - width;
    let top = within(at.top - 8, page.clientHeight - height);
    if (onRight ? left + width > page.clientWidth : left < 0) {
      left = within(at.left, page.clientWidth - width);
      top = at.bottom + height <= page.clientHeight || at.top < height ? at.bottom : at.top - height;
    }
    box.style.left = `${left}px`;
    box.style.top = `${top}px`;
  }

  function openDetails(next) {
    closeDetails();
    details = next;
    details.box.hidden = false;
    placeDetails();
  }

  function showOnHover(holder, show) {
    // Touch screens also send these events, just before the click.
    holder.addEventListener("pointerenter", (event) => {
      if (event.pointerType === "mouse" && !details?.kept) show();
    });
    holder.addEventListener("pointerleave", (event) => {
      if (event.pointerType === "mouse" && details?.holder === holder && !details.kept) closeDetails();
    });
  }

  // The name of a model: a link to its official page. Pointing at its cell, or reaching the
  // link with the keyboard, shows the same details as the timeline (maintainer request, 2027-01-02).
  function nameCell(row) {
    if (!row.url) return el("th", { scope: "row", class: "sticky" }, row.name);
    const button = el("a", { href: row.url }, row.name);
    const box = el("div", { class: "details-box", hidden: "" }, el("div", {}, ...modelDetails(row)));
    const holder = el("th", { scope: "row", class: "sticky" }, button, box);
    const show = () => openDetails({ holder, button, box, kept: false, onRight: true });
    showOnHover(holder, show);
    button.addEventListener("focus", () => {
      // Not after a click or a tap, which opens the page.
      if (button.matches(":focus-visible") && details?.holder !== holder) show();
    });
    return holder;
  }

  function withDetails(name, content, label) {
    const button = el("button", { type: "button", class: "details-button", "aria-expanded": "false" }, name);
    if (label) button.setAttribute("aria-label", label);
    const box = el("span", { class: "details-box", hidden: "" }, el("span", {}, ...content));
    const holder = el("span", { class: "details" }, button, box);
    const show = (kept) => {
      openDetails({ holder, button, box, kept });
      button.setAttribute("aria-expanded", "true");
    };
    showOnHover(holder, () => show(false));
    button.addEventListener("click", () => {
      if (details?.holder !== holder) show(true);
      else if (details.kept) closeDetails();
      else details.kept = true;
    });
    return holder;
  }

  for (const type of ["click", "focusin"]) {
    document.addEventListener(type, (event) => {
      if (details && !details.holder.contains(event.target)) closeDetails();
    });
  }
  document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape" || !details) return;
    if (details.box.contains(document.activeElement)) details.button.focus();
    closeDetails();
  });
  // "true": also hears the table's own sideways scroll.
  window.addEventListener("scroll", () => details && placeDetails(), true);
  window.addEventListener("resize", () => details && placeDetails());

  function cells(row) {
    const none = () => missing(NOT_STATED);
    // The main value only. Its details, if any, open on it.
    const summary = (value, detail) =>
      el("td", {}, detail === null ? (value ?? none()) : withDetails(value ?? t("Details"), [detail]));
    const highlight = () => {
      const text = [el("span", {}, row.highlight)];
      if (row.url) text.push(el("a", { href: row.url, "aria-label": t("Official page for {name}", { name: row.name }) }, t("Official page")));
      return withDetails(t("Read more"), text, t("Read more about {name}", { name: row.name }));
    };
    return [
      nameCell(row),
      el("td", {}, row.organization ?? none()),
      el("td", {}, row.date === null ? none() : el("time", { datetime: row.date }, row.date)),
      el("td", {}, row.primaryTask ?? none()),
      el("td", {}, row.typeName ?? none()),
      el("td", {}, row.domainName ?? none()),
      el("td", {}, row.parameters.length ? row.parameters.map(formatSize).join(", ") : none()),
      el("td", { class: "center" }, weights(row.open_weights)),
      summary(row.architectureName, row.detail),
      summary(row.outputName, row.outputDetail),
      summary(row.contextName, row.contextDetail),
      summary(row.seriesName, row.seriesDetail),
      summary(row.covariatesName, row.covariatesDetail),
      summary(row.trainingMix, row.trainingData),
      el("td", {}, row.highlight === null ? none() : highlight()),
    ];
  }

  // Filters. Each option holds the test that a row must pass. The ones marked "extra"
  // show after "More filters" (maintainer request, 2027-01-02).
  const search = el("input", { type: "search", id: "filter-search", autocomplete: "off" });
  const selects = [
    {
      id: "task",
      name: t("Primary task"),
      options: [
        ...data.primary_tasks.map((task) => [t(task), (row) => row.primary_task === task]),
        [NOT_STATED, (row) => row.primary_task === null],
      ],
    },
    {
      id: "domain",
      name: t("Domain"),
      options: [
        ...data.domains.map((domain) => [t(domain), (row) => row.domain === domain]),
        [t("Any specific domain"), (row) => row.domain !== null && row.domain !== "General"],
        [NOT_STATED, (row) => row.domain === null],
      ],
    },
    {
      id: "size",
      name: t("Parameters"),
      options: [
        ...SIZES.map(({ name, min, max }) => [name, (row) => row.parameters.some((n) => n >= min && n < max)]),
        [NOT_STATED, (row) => row.parameters.length === 0],
      ],
    },
    {
      id: "weights",
      name: t("Open weights"),
      options: [
        [t("Yes"), (row) => row.open_weights === true || row.open_weights === "some"],
        [t("No"), (row) => row.open_weights === false],
        [t("Not verified"), (row) => row.open_weights === null],
      ],
    },
    {
      id: "leaderboard",
      name: t("On the leaderboard"),
      options: [
        [t("Yes"), (row) => row.on_leaderboard],
        [t("No"), (row) => !row.on_leaderboard],
      ],
    },
    {
      id: "type",
      name: t("Type"),
      extra: true,
      options: [
        ...data.types.map((type) => [t(type), (row) => row.types.includes(type)]),
        [NOT_STATED, (row) => row.types.length === 0],
      ],
    },
    {
      id: "output",
      name: t("Output"),
      extra: true,
      options: [
        ...data.outputs.map((output) => [t(output), (row) => row.outputs.includes(output)]),
        [NOT_STATED, (row) => row.outputs.length === 0],
      ],
    },
    {
      id: "context",
      name: t("Max. context"),
      extra: true,
      options: [
        ...CONTEXTS.map(({ name, min, max }) => [name, (row) => row.max_context !== null && row.max_context >= min && row.max_context < max]),
        [t("No fixed limit"), (row) => row.no_context_limit],
        [NOT_STATED, (row) => row.max_context === null && !row.no_context_limit],
      ],
    },
    {
      id: "series",
      name: t("Series"),
      extra: true,
      options: [
        ...data.series.map((series) => [t(series), (row) => row.series === series]),
        [NOT_STATED, (row) => row.series === null],
      ],
    },
    {
      id: "covariates",
      name: t("Covariates"),
      extra: true,
      options: [
        ...data.covariates.map((kind) => [t(kind), (row) => row.covariates === kind]),
        [NOT_STATED, (row) => row.covariates === null],
      ],
    },
    {
      id: "architecture",
      name: t("Architecture"),
      extra: true,
      options: [
        [t("Any transformer"), (row) => (row.architecture || "").startsWith("Transformer")],
        ...data.architectures.map((name) => [
          name === "Transformer" ? t("Transformer, type not stated") : t(name),
          (row) => row.architecture === name,
        ]),
        [NOT_STATED, (row) => row.architecture === null],
      ],
    },
    {
      id: "training",
      name: t("Training data"),
      extra: true,
      options: [
        ...data.training_mixes.map((mix) => [t(mix), (row) => row.training_mix === mix]),
        [t("Synthetic, all or part"), (row) => row.training_mix !== null && row.training_mix !== "Only real"],
        [NOT_STATED, (row) => row.training_mix === null],
      ],
    },
    {
      id: "amount",
      name: t("Amount of data"),
      extra: true,
      options: [
        [t("Stated"), (row) => row.training_amount],
        [NOT_STATED, (row) => !row.training_amount],
      ],
    },
  ];

  function field(id, name, control) {
    return el("div", { class: "filter" }, el("label", { for: id }, name), control);
  }

  const moreFilters = el("button", { type: "button", class: "show-all more-filters", "aria-expanded": "false", "aria-controls": "extra-filters" });
  const extraFilters = el("div", { id: "extra-filters", class: "filters", hidden: "" });

  // The closed button says how many of its filters are in use.
  function labelMoreFilters() {
    const open = !extraFilters.hidden;
    const used = selects.filter((s) => s.extra && s.control.value !== "").length;
    moreFilters.setAttribute("aria-expanded", String(open));
    moreFilters.textContent = open ? t("Fewer filters") : used ? t("More filters ({n} in use)", { n: used }) : t("More filters");
  }

  filterForm.append(field("filter-search", t("Search"), search));
  for (const item of selects) {
    // Options that no model matches are left out.
    item.options = item.options.filter(([, test]) => rows.some(test));
    item.control = el(
      "select",
      { id: `filter-${item.id}` },
      el("option", { value: "" }, t("All")),
      ...item.options.map(([name], i) => el("option", { value: String(i) }, name))
    );
    (item.extra ? extraFilters : filterForm).append(field(item.control.id, item.name, item.control));
  }
  filterForm.append(moreFilters, extraFilters);
  moreFilters.addEventListener("click", () => {
    extraFilters.hidden = !extraFilters.hidden;
    labelMoreFilters();
  });

  function visibleRows() {
    const words = fold(search.value).split(/\s+/).filter(Boolean);
    const tests = selects.filter((s) => s.control.value !== "").map((s) => s.options[Number(s.control.value)][1]);
    return rows.filter((row) => tests.every((test) => test(row)) && words.every((word) => row.text.includes(word)));
  }

  function compareRows(a, b) {
    const { value } = columns.find((column) => column.id === sort.column);
    const x = value(a, sort.descending);
    const y = value(b, sort.descending);
    // Missing values go last in both directions.
    if ((x === null) !== (y === null)) return x === null ? 1 : -1;
    let order = 0;
    if (x !== null) order = typeof x === "string" ? x.localeCompare(y, "en", { numeric: true }) : x - y;
    if (sort.descending) order = -order;
    return order || a.name.localeCompare(b.name, "en", { numeric: true });
  }

  function renderHead() {
    const headers = columns.map((column) => {
      const attributes = { scope: "col" };
      if (column.center) attributes.class = "center";
      if (column.id === "name") attributes.class = "sticky";
      if (column.fixed) return el("th", attributes, column.name);
      column.arrow = el("span", { "aria-hidden": "true" });
      const button = el("button", { type: "button" }, column.name, column.arrow);
      button.addEventListener("click", () => {
        sort =
          sort.column === column.id
            ? { column: column.id, descending: !sort.descending }
            : { column: column.id, descending: Boolean(column.highestFirst) };
        renderBody();
      });
      column.header = el("th", attributes, button);
      return column.header;
    });
    table.tHead.replaceChildren(el("tr", {}, ...headers));
  }

  function renderBody() {
    closeDetails();
    for (const column of columns.filter((c) => !c.fixed)) {
      const sorted = column.id === sort.column;
      // Every arrow takes the same space, so columns keep their width.
      column.arrow.textContent = "\u00a0" + (!sorted ? "\u00a0" : sort.descending ? "▼" : "▲");
      if (sorted) column.header.setAttribute("aria-sort", sort.descending ? "descending" : "ascending");
      else column.header.removeAttribute("aria-sort");
    }
    const found = visibleRows().sort(compareRows);
    const limited = !expanded && found.length > ROW_LIMIT;
    table.tBodies[0].replaceChildren(
      ...(found.length
        ? // Rows over the limit are hidden, not left out: search engines read them.
          found.map((row, i) => el("tr", limited && i >= ROW_LIMIT ? { hidden: "" } : {}, ...cells(row)))
        : [el("tr", {}, el("td", { colspan: String(columns.length) }, t("No model matches these filters.")))])
    );
    const filtered = search.value.trim() !== "" || selects.some((s) => s.control.value !== "");
    count.textContent = t("{n} of {total} models", { n: found.length, total: rows.length });
    clearButton.hidden = !filtered;
    labelMoreFilters();
    moreButton.hidden = found.length <= ROW_LIMIT;
    moreButton.setAttribute("aria-expanded", String(!limited));
    moreButton.textContent = limited ? t("Show all {n} models", { n: found.length }) : t("Show the first {n}", { n: ROW_LIMIT });
  }

  filterForm.addEventListener("submit", (event) => event.preventDefault());
  filterForm.addEventListener("input", renderBody);
  clearButton.addEventListener("click", () => {
    filterForm.reset();
    renderBody();
    search.focus();
  });
  moreButton.addEventListener("click", () => {
    expanded = !expanded;
    renderBody();
  });

  renderHead();
  renderBody();
})();

// Home page: the latest releases, the leaderboard summary and the main models.
// The small chart is drawn by growth-chart.js.
(function () {
  const PER_TASK = 5; // Models shown per task; ties at the last place are all shown.
  const RELEASES = 6; // Newest releases shown.

  const leaderboard = window.LEADERBOARD_DATA;
  const timeline = window.TIMELINE_DATA;

  function modelName(model) {
    return model.url ? el("a", { href: model.url }, model.name) : model.name;
  }

  // Same ranks as on the leaderboard page: equal scores share a rank.
  function topModels(taskId) {
    const scored = leaderboard.models.filter((model) => model.scores[taskId] != null);
    return scored
      .map((model) => ({
        model,
        score: model.scores[taskId],
        // Overall: every distinct leaderboard behind the task scores, as on the leaderboard page.
        sources:
          taskId === "overall"
            ? new Set(Object.values(model.sources).flat()).size
            : (model.sources[taskId] || []).length,
        rank: 1 + scored.filter((other) => other.scores[taskId] > model.scores[taskId]).length,
      }))
      .filter((row) => row.rank <= PER_TASK)
      .sort((a, b) => a.rank - b.rank || a.model.name.localeCompare(b.model.name, "en", { numeric: true }));
  }

  // Overall first, as on the leaderboard page (maintainer request, 2026-12-23).
  const views = [{ id: "overall", name: t("Overall") }, ...leaderboard.tasks];
  const tables = views.map((task) => {
    const rows = topModels(task.id).map((row) =>
      el(
        "tr",
        {},
        el("td", { class: "number" }, String(row.rank)),
        el("th", { scope: "row" }, modelName(row.model)),
        el("td", { class: "number" }, formatScore(row.score)),
        el("td", { class: "number" }, String(row.sources))
      )
    );
    const head = el(
      "tr",
      {},
      el("th", { scope: "col", class: "number" }, t("Rank")),
      el("th", { scope: "col" }, t("Model")),
      el("th", { scope: "col", class: "number" }, t("Score")),
      el("th", { scope: "col", class: "number" }, t("Sources"))
    );
    return el(
      "div",
      { class: "table-scroll" },
      el(
        "table",
        {},
        // The caption opens the leaderboard on this view (leaderboard.html#<view id>).
        el(
          "caption",
          {},
          el("a", { class: "heading-link", href: `leaderboard.html#${task.id}` }, t(task.name), " ", el("span", { "aria-hidden": "true" }, "→"))
        ),
        el("thead", {}, head),
        rows.length ? el("tbody", {}, ...rows) : el("tbody", {}, el("tr", {}, el("td", { colspan: "4" }, t("No ranked models yet."))))
      )
    );
  });
  document.getElementById("leaderboard-preview").replaceChildren(...tables);

  const latest = [...timeline.models]
    .sort((a, b) => b.date.localeCompare(a.date) || a.name.localeCompare(b.name))
    .slice(0, RELEASES);
  const items = latest.map((model) =>
    el(
      "li",
      {},
      el("p", { class: "release-name" }, modelName(model)),
      el(
        "p",
        { class: "release-meta" },
        el("time", { datetime: model.date }, model.date),
        model.organization ? ` · ${t(model.organization)}` : "",
        model.on_leaderboard === false ? ` · ${t("not on the leaderboard")}` : ""
      ),
      el("p", {}, t(model.purpose))
    )
  );
  document.getElementById("timeline-preview").replaceChildren(...items);

  // Main models: the boxes are in the HTML. The button switches between the first
  // five and the other five (style.css hides the rest).
  const mainModels = document.getElementById("main-models");
  const moreModels = document.getElementById("more-models");
  function showModels(second) {
    mainModels.classList.toggle("is-second", second);
    moreModels.textContent = second ? `← ${t("First models")}` : `${t("More models")} →`;
  }
  moreModels.addEventListener("click", () => showModels(!mainModels.classList.contains("is-second")));
  showModels(false);
  moreModels.hidden = false;
})();

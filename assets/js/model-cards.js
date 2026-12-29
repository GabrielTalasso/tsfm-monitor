// Timeline page: one card per model, below the timeline, newest first
// (maintainer request, 2026-12-23). Built from window.TIMELINE_DATA, the same
// data as the timeline. A model that no source leaderboard lists has a dashed
// border, as on the timeline, and says so in words.
(function () {
  const list = document.getElementById("model-cards");
  const data = window.TIMELINE_DATA;
  if (!list || !data) return;

  const models = [...data.models].sort(
    (a, b) => b.date.localeCompare(a.date) || a.name.localeCompare(b.name, "en", { numeric: true })
  );

  const count = document.getElementById("model-count");
  if (count) count.textContent = String(models.length);

  const cards = models.map((model) => {
    const onLeaderboard = model.on_leaderboard !== false;
    // The name links to the model's official page, as everywhere on the site.
    const name = model.url ? el("a", { href: model.url }, model.name) : model.name;
    const footer = [
      model.links && model.links.paper
        ? el("li", {}, el("a", { href: model.links.paper, "aria-label": t("Paper for {name}", { name: model.name }) }, t("Paper")))
        : "",
      el(
        "li",
        { class: onLeaderboard ? "" : "muted" },
        onLeaderboard ? el("a", { href: "leaderboard.html" }, t("On the leaderboard")) : t("Not on the leaderboard")
      ),
    ];
    return el(
      "li",
      { class: onLeaderboard ? "model-card" : "model-card is-unlisted" },
      el("p", { class: "model-card-meta" }, el("time", { datetime: model.date }, model.date)),
      el("h3", { class: "model-card-name", title: model.name }, name),
      el("p", { class: "model-card-org" }, t(model.organization || "Organization not stated")),
      el("p", { class: "model-card-purpose" }, t(model.purpose)),
      el("ul", { class: "model-card-links" }, ...footer)
    );
  });
  list.replaceChildren(...cards);

  // The first 10 cards, and a button for the rest (maintainer request, 2026-12-23).
  const LIMIT = 10;
  const more = document.getElementById("model-cards-more");
  let expanded = false;
  function update() {
    cards.forEach((card, index) => (card.hidden = !expanded && index >= LIMIT));
    more.hidden = cards.length <= LIMIT;
    more.setAttribute("aria-expanded", String(expanded));
    more.textContent = expanded ? t("Show the first {n}", { n: LIMIT }) : t("Show all {n} models", { n: cards.length });
  }
  more.addEventListener("click", () => {
    expanded = !expanded;
    update();
    // On closing, the first hidden card had focus or was in view: go back to the list.
    if (!expanded) list.scrollIntoView({ block: "nearest" });
  });
  update();
})();

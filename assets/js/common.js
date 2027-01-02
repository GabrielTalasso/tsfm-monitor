// Helpers shared by the pages.

// The text in the page's language. The English text is the key; the pages in
// other languages load data/i18n/<language>.js first. A text without a
// translation stays in English. "{name}" is replaced by values.name.
// Call it with a literal, so that pipeline/prerender.py finds the text.
function t(text, values = {}) {
  const translated = (window.TRANSLATIONS || {})[text] || text;
  return translated.replace(/\{(\w+)\}/g, (mark, name) => (name in values ? values[name] : mark));
}

// A score with one decimal place: a point in English, a comma in the other languages.
function formatScore(value) {
  return value.toFixed(1).replace(".", document.documentElement.lang === "en" ? "." : ",");
}

// Creates an element. Children can be nodes or strings; strings are never
// parsed as HTML.
function el(tag, attributes, ...children) {
  const node = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes || {})) {
    node.setAttribute(name, value);
  }
  node.append(...children);
  return node;
}

// The marker for a value that does not exist. Screen readers hear the label.
function missing(label, mark = "–") {
  return el(
    "span",
    { class: "muted" },
    el("span", { "aria-hidden": "true" }, mark),
    el("span", { class: "visually-hidden" }, label)
  );
}

// The details of one model: below the timeline's chart, and beside a name on the
// Models page. Takes a model of data/timeline.js or a release of data/features.js.
function modelDetails(model) {
  const paper = model.links && model.links.paper;
  return [
    // The name links to the model's official page.
    el("p", { class: "details-name" }, model.url ? el("a", { href: model.url }, model.name) : model.name),
    el(
      "p",
      { class: "muted" },
      model.date ? el("time", { datetime: model.date }, model.date) : missing(t("Not stated")),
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
      model.on_leaderboard !== false
        ? el("li", {}, el("a", { href: "leaderboard.html" }, t("On the leaderboard")))
        : el("li", { class: "muted" }, t("Not on the leaderboard"))
    ),
  ];
}

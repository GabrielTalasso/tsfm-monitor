// Helpers shared by the pages.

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

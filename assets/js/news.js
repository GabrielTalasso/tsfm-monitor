// News page: one box per item, newest first, three columns on wide screens.

// Pixel-art icons, one per item type, drawn on an 11 x 11 grid (the same grid
// as the site font). "#" is a filled pixel, "." is empty. The icon is drawn in
// the text color, so it follows the theme. Each box also names its type in
// words, so the icon is never the only way to tell types apart.
const NEWS_TYPES = {
  model: {
    label: t("Model"),
    // A chip with pins.
    pixels: [
      "...#.#.#...",
      "...#.#.#...",
      "..#######..",
      "###.....###",
      "..#.###.#..",
      "###.#.#.###",
      "..#.###.#..",
      "###.....###",
      "..#######..",
      "...#.#.#...",
      "...#.#.#...",
    ],
  },
  paper: {
    label: t("Paper"),
    // A page with a folded corner and lines of text.
    pixels: [
      ".######....",
      ".#....##...",
      ".#....#.#..",
      ".#....####.",
      ".#.......#.",
      ".#.#####.#.",
      ".#.......#.",
      ".#.#####.#.",
      ".#.......#.",
      ".#.###...#.",
      ".#########.",
    ],
  },
  benchmark: {
    label: t("Benchmark"),
    // Bars of different heights on a baseline.
    pixels: [
      "...........",
      "........##.",
      "........##.",
      ".....##.##.",
      ".....##.##.",
      "..##.##.##.",
      "..##.##.##.",
      "..##.##.##.",
      "..##.##.##.",
      "...........",
      "###########",
    ],
  },
  dataset: {
    label: t("Dataset"),
    // Stacked disks, the usual sign for stored data.
    pixels: [
      "..#######..",
      ".#.......#.",
      ".##.....##.",
      ".#.#####.#.",
      ".#.......#.",
      ".##.....##.",
      ".#.#####.#.",
      ".#.......#.",
      ".##.....##.",
      "..#######..",
      "...........",
    ],
  },
  leaderboard: {
    label: t("Leaderboard"),
    // A trophy.
    pixels: [
      ".#########.",
      "##.#####.##",
      "#..#####..#",
      "#..#####..#",
      ".#.#####.#.",
      "...#####...",
      "....###....",
      ".....#.....",
      ".....#.....",
      "...#####...",
      "...#####...",
    ],
  },
};

const SVG = "http://www.w3.org/2000/svg";

// Turns a pixel grid into an SVG: one 1 x 1 square per filled pixel.
// Runs of filled pixels in a row become one rectangle.
function pixelIcon(pixels) {
  const size = pixels.length;
  const svg = document.createElementNS(SVG, "svg");
  svg.setAttribute("viewBox", `0 0 ${size} ${size}`);
  svg.setAttribute("class", "news-icon");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("focusable", "false");
  pixels.forEach((row, y) => {
    for (const run of row.matchAll(/#+/g)) {
      const rect = document.createElementNS(SVG, "rect");
      rect.setAttribute("x", run.index);
      rect.setAttribute("y", y);
      rect.setAttribute("width", run[0].length);
      rect.setAttribute("height", 1);
      svg.append(rect);
    }
  });
  return svg;
}

(function () {
  const data = window.NEWS_DATA;

  const items = [...data.items]
    .filter((item) => NEWS_TYPES[item.type])
    .sort((a, b) => b.date.localeCompare(a.date) || a.title.localeCompare(b.title));

  const cards = items.map((item) => {
    const type = NEWS_TYPES[item.type];
    return el(
      "li",
      { class: "news-card" },
      el(
        "p",
        { class: "news-meta" },
        pixelIcon(type.pixels),
        el("span", { class: "news-type" }, type.label),
        el("time", { datetime: item.date }, item.date)
      ),
      // The link covers the whole box (see .news-card a::after in style.css).
      // The title fits one line; the full title shows on hover.
      el("h3", { class: "news-title" }, el("a", { href: item.url, title: t(item.title) }, t(item.title))),
      el("p", { class: "news-description" }, t(item.description))
    );
  });

  const list = document.getElementById("news-list");
  list.replaceChildren(...cards);
  if (!cards.length) list.replaceWith(el("p", {}, t("No news yet.")));
})();

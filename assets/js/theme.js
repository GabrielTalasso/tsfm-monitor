// Light and dark themes.
// Loaded without "defer" in the <head>, so the theme is set before the page
// is drawn and a dark page never flashes white.
// With no saved choice, the page follows the system setting.

(function () {
  const KEY = "theme";
  const root = document.documentElement;
  root.classList.add("js"); // Hides the content meant for readers without JavaScript (style.css).
  const systemDark = window.matchMedia("(prefers-color-scheme: dark)");

  function saved() {
    try {
      const value = localStorage.getItem(KEY);
      return value === "dark" || value === "light" ? value : null;
    } catch {
      return null; // Storage can be blocked; the page still works.
    }
  }

  // The reader's choice, kept here too in case storage is blocked.
  let choice = saved();

  function current() {
    return choice || (systemDark.matches ? "dark" : "light");
  }

  function apply(theme) {
    root.dataset.theme = theme;
    const button = document.getElementById("theme-toggle");
    if (button) {
      const dark = theme === "dark";
      button.setAttribute("aria-pressed", String(dark));
      button.firstChild.textContent = dark ? "[x]" : "[ ]";
    }
  }

  apply(current());

  // Follow changes to the system setting until the reader makes a choice.
  systemDark.addEventListener("change", () => {
    if (!choice) apply(current());
  });

  // The button needs JavaScript, so it is added here rather than in the HTML.
  document.addEventListener("DOMContentLoaded", () => {
    const header = document.querySelector(".site-header");
    if (!header) return;
    const mark = document.createElement("span");
    mark.setAttribute("aria-hidden", "true");
    const button = document.createElement("button");
    button.type = "button";
    button.id = "theme-toggle";
    button.className = "theme-toggle";
    // Pages in other languages load data/i18n/<language>.js; not every page loads common.js.
    button.append(mark, ` ${(window.TRANSLATIONS || {})["Dark mode"] || "Dark mode"}`);
    button.addEventListener("click", () => {
      choice = current() === "dark" ? "light" : "dark";
      try {
        localStorage.setItem(KEY, choice);
      } catch {
        // Not saved; the choice lasts until the page is left.
      }
      apply(choice);
    });
    header.append(button);
    apply(current());
  });
})();

// Light and dark themes, and the button that opens the menu on small screens.
// Loaded without "defer" in the <head>, so the theme is set before the page
// is drawn and a dark page never flashes white.
// Dark is the default, whatever the system setting. It is also set in the HTML
// (data-theme="dark"), for readers without JavaScript.

(function () {
  const KEY = "theme";
  const root = document.documentElement;
  root.classList.add("js"); // Hides the content meant for readers without JavaScript (style.css).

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
    return choice || "dark";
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

  // The buttons need JavaScript, so they are added here rather than in the HTML.
  document.addEventListener("DOMContentLoaded", () => {
    const header = document.querySelector(".site-header");
    if (!header) return;
    // Pages in other languages load data/i18n/<language>.js; not every page loads common.js.
    const label = (text) => (window.TRANSLATIONS || {})[text] || text;

    // Small screens: the menu, the languages and the theme button stay hidden until this
    // button is pressed. style.css shows it only there.
    const menuMark = document.createElement("span");
    menuMark.setAttribute("aria-hidden", "true");
    const menuButton = document.createElement("button");
    menuButton.type = "button";
    menuButton.className = "menu-toggle";
    menuButton.append(menuMark, ` ${label("Menu")}`);
    function showMenu(open) {
      header.classList.toggle("is-open", open);
      menuButton.setAttribute("aria-expanded", String(open));
      menuMark.textContent = open ? "[-]" : "[+]";
    }
    menuButton.addEventListener("click", () => showMenu(!header.classList.contains("is-open")));
    showMenu(false);
    header.querySelector(".site-name").after(menuButton);

    const mark = document.createElement("span");
    mark.setAttribute("aria-hidden", "true");
    const button = document.createElement("button");
    button.type = "button";
    button.id = "theme-toggle";
    button.className = "theme-toggle";
    button.append(mark, ` ${label("Dark mode")}`);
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

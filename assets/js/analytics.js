// Visit counts with two services.
//
// Cloudflare Web Analytics counts every visit. It sets no cookies and saves
// nothing in the browser, so the reader is not asked.
//
// Google Analytics counts only readers who accept. Nothing is requested from
// Google, and no cookie is set, before the reader presses "Accept". The answer
// is saved in the browser, and the "Cookie settings" button in the footer
// changes it at any time.

(function () {
  const CONTAINER = "GTM-M4BWD5ZM"; // Google Tag Manager; it loads the property below.
  const PROPERTY = "G-G5S28E76NB"; // Google Analytics.
  const CLOUDFLARE_TOKEN = "2c5297559948438c8a4e3eacacc6c060"; // Public: it only names the site.
  const PUBLIC_HOST = "tsfm-monitor.com"; // Local previews are never counted.
  const KEY = "tsfm-analytics";

  if (location.hostname === PUBLIC_HOST) {
    const beacon = document.createElement("script");
    beacon.type = "module";
    beacon.src = "https://static.cloudflareinsights.com/beacon.min.js";
    beacon.dataset.cfBeacon = JSON.stringify({ token: CLOUDFLARE_TOKEN });
    document.head.append(beacon);
  }

  // Not every page loads common.js.
  const t = (text) => (window.TRANSLATIONS || {})[text] || text;

  // The reader's answer, kept here too in case storage is blocked.
  let answer = null;
  try {
    answer = localStorage.getItem(KEY);
  } catch {
    // Storage can be blocked; the question then returns on the next page.
  }

  let loaded = false;

  function load() {
    if (loaded || location.hostname !== PUBLIC_HOST) return;
    loaded = true;
    window.dataLayer = window.dataLayer || [];
    function gtag() {
      window.dataLayer.push(arguments);
    }
    // Visit counts only: nothing for advertising.
    gtag("consent", "default", {
      analytics_storage: "granted",
      ad_storage: "denied",
      ad_user_data: "denied",
      ad_personalization: "denied",
    });
    window.dataLayer.push({ "gtm.start": Date.now(), event: "gtm.js" });
    const script = document.createElement("script");
    script.async = true;
    script.src = `https://www.googletagmanager.com/gtm.js?id=${CONTAINER}`;
    document.head.append(script);
  }

  function deleteCookies() {
    for (const name of ["_ga", `_ga_${PROPERTY.slice(2)}`]) {
      for (const domain of ["", `; domain=${location.hostname}`]) {
        document.cookie = `${name}=; max-age=0; path=/${domain}`;
      }
    }
  }

  function save(value) {
    answer = value;
    try {
      localStorage.setItem(KEY, value);
    } catch {
      // Not saved; the answer lasts until the page is left.
    }
    if (value === "accepted") {
      load();
      return;
    }
    window[`ga-disable-${PROPERTY}`] = true;
    deleteCookies();
    if (loaded) location.reload(); // Removes the Google script from the page.
  }

  function makeButton(text, onClick) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = text;
    button.addEventListener("click", onClick);
    return button;
  }

  if (answer === "accepted") load();
  // For a few hours on 2026-12-29 the site set cookies outside Europe without
  // asking. Delete them for readers who have not accepted.
  else if (document.cookie.includes(`_ga_${PROPERTY.slice(2)}=`)) deleteCookies();

  document.addEventListener("DOMContentLoaded", () => {
    const notice = document.createElement("section");
    notice.className = "cookie-notice";
    notice.setAttribute("aria-label", t("Cookie settings"));
    notice.tabIndex = -1;
    notice.hidden = answer !== null;

    const text = document.createElement("p");
    text.textContent = t("May this site count your visit with Google Analytics? It sets cookies only if you accept.");

    const settings = makeButton(t("Cookie settings"), () => {
      notice.hidden = false;
      notice.focus();
    });
    settings.className = "cookie-settings";

    const reply = (value) => () => {
      const hadFocus = notice.contains(document.activeElement);
      notice.hidden = true;
      if (hadFocus) settings.focus({ preventScroll: true });
      save(value);
    };
    const buttons = document.createElement("div");
    buttons.className = "cookie-buttons";
    buttons.append(makeButton(t("Accept"), reply("accepted")), makeButton(t("Decline"), reply("declined")));
    notice.append(text, buttons);

    const footer = document.querySelector(".site-footer");
    if (footer) footer.append(settings);
    document.body.append(notice);
  });
})();

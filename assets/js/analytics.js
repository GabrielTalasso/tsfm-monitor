// Visit counts with Google Analytics.
// In Europe the site asks first: nothing is requested from Google, and no cookie
// is set, before the reader presses "Accept". Elsewhere visits are counted unless
// the reader declines. The answer is saved in the browser, and the "Cookie
// settings" button in the footer changes it at any time.

(function () {
  const CONTAINER = "GTM-M4BWD5ZM"; // Google Tag Manager; it loads the property below.
  const PROPERTY = "G-G5S28E76NB"; // Google Analytics.
  const PUBLIC_HOST = "gabrieltalasso.github.io"; // Local previews are never counted.
  const KEY = "tsfm-analytics";

  // European Union, EEA, United Kingdom and Switzerland, by the browser's time zone,
  // so no location service is needed. All of "Europe/" is included, which also asks
  // in a few countries where it is not required. The others are European islands and
  // territories outside "Europe/", and old names of European zones.
  const EUROPE = new Set([
    "Atlantic/Azores", "Atlantic/Canary", "Atlantic/Faeroe", "Atlantic/Faroe", "Atlantic/Jan_Mayen",
    "Atlantic/Madeira", "Atlantic/Reykjavik", "Arctic/Longyearbyen", "Africa/Ceuta", "Asia/Famagusta",
    "Asia/Nicosia", "America/Cayenne", "America/Guadeloupe", "America/Marigot", "America/Martinique",
    "Indian/Mayotte", "Indian/Reunion",
    "CET", "EET", "MET", "WET", "Eire", "GB", "GB-Eire", "Iceland", "Poland", "Portugal",
  ]);

  // Also true when the time zone says nothing about the place (UTC, or none).
  function mustAsk() {
    let zone = "";
    try {
      zone = Intl.DateTimeFormat().resolvedOptions().timeZone || "";
    } catch {
      // Unknown: ask.
    }
    return !zone || /^(Europe\/|Etc\/|UTC|UCT|GMT|Zulu|Universal|Greenwich)/.test(zone) || EUROPE.has(zone);
  }

  const ask = mustAsk();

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

  if (answer === "accepted" || (answer === null && !ask)) load();

  document.addEventListener("DOMContentLoaded", () => {
    const notice = document.createElement("section");
    notice.className = "cookie-notice";
    notice.setAttribute("aria-label", t("Cookie settings"));
    notice.tabIndex = -1;
    notice.hidden = answer !== null || !ask;

    const text = document.createElement("p");
    text.textContent = ask
      ? t("May this site count your visit with Google Analytics? It sets cookies only if you accept.")
      : t("This site counts visits with Google Analytics, which sets cookies. You can decline.");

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

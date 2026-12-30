// Links to other sites open in a new tab, so the reader does not lose this page.
// Links between the pages of this site open in the same tab.
// The target is set at the moment of the click, so it also covers the links
// that the other scripts create.

document.addEventListener("click", (event) => {
  const link = event.target.closest("a[href]");
  if (!link || !/^https?:$/.test(link.protocol) || link.host === location.host) return;
  link.target = "_blank";
  link.relList.add("noopener"); // The other site cannot control this page.
}, true);

(() => {
  const isChristmas = new Date().getUTCMonth() === 11;
  document.documentElement.dataset.siteTheme = isChristmas ? "christmas" : "classic";
  if (isChristmas) return;

  const restoreOriginalAssets = root => {
    const images = root.querySelectorAll
      ? root.querySelectorAll('img[src*="assets/themed/christmas/"]')
      : [];
    images.forEach(image => {
      const current = image.getAttribute("src");
      if (!current) return;
      let original = current.replace("assets/themed/christmas/buttons/", "assets/buttons/");
      original = original.replace(
        /assets\/themed\/christmas\/legacy\/([^/?]+)(?=\?|$)/,
        (_, name) => "assets/legacy/" + ({
          "gears.gif": "gears-new.gif",
          "top-title-v2.png": "top-title.png"
        }[name] || name)
      );
      if (original !== current) image.setAttribute("src", original);
    });
  };

  restoreOriginalAssets(document);
  new MutationObserver(records => {
    for (const record of records) {
      if (record.type === "attributes") restoreOriginalAssets(record.target.parentElement || document);
      for (const node of record.addedNodes || []) {
        if (node.nodeType === 1) {
          if (node.matches?.('img[src*="assets/themed/christmas/"]')) {
            restoreOriginalAssets(node.parentElement || document);
          } else restoreOriginalAssets(node);
        }
      }
    }
  }).observe(document.documentElement, {
    subtree: true,
    childList: true,
    attributes: true,
    attributeFilter: ["src"]
  });
})();

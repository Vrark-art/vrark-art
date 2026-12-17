(function () {
  const fallback = 'assets/fallbacks/no-preview-available.png';
  const contributorIds = new Set((window.VRARK_CONTRIBUTOR_CATALOGUE || []).map(entry => entry.vdId).filter(Boolean));

  function escapeAttribute(value) {
    return String(value == null ? '' : value).replace(/[&<>"']/g, character => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
    }[character]));
  }

  function isContributorAnimation(item) {
    return Boolean(item && item.vdId && contributorIds.has(item.vdId));
  }

  function drivePreview(item) {
    return item && item.previewId
      ? 'https://drive.google.com/thumbnail?id=' + encodeURIComponent(item.previewId) + '&sz=w400'
      : fallback;
  }

  window.vrarkAnimationPreviewImage = function (item) {
    const contributor = isContributorAnimation(item);
    const drive = drivePreview(item);
    const local = 'assets/previews/' + encodeURIComponent(String(item && item.name || '').trim()) + '.gif';
    const source = contributor ? drive : local;
    const backupSource = contributor ? fallback : drive;
    const fallbackAttribute = source !== backupSource
      ? ' data-preview-fallback="' + escapeAttribute(backupSource) + '"'
      : '';

    return '<img src="' + escapeAttribute(source) + '" alt="' + escapeAttribute(item && item.name || '') + '" loading="lazy"' + fallbackAttribute + '>';
  };

  document.addEventListener('error', function (event) {
    const image = event.target;
    if (!(image instanceof HTMLImageElement) || !image.dataset.previewFallback) return;
    const fallbackSource = image.dataset.previewFallback;
    delete image.dataset.previewFallback;
    image.src = fallbackSource;
  }, true);
})();

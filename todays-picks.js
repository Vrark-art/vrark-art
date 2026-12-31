(function () {
  const animations = [
    ...(window.VRARK_DRIVE_CATALOGUE || []),
    ...(window.VRARK_CONTRIBUTOR_CATALOGUE || [])
  ];
  const statics = window.VRARK_STATIC_CATALOGUE || [];
  const sounds = window.VRARK_SOUND_CATALOGUE || [];
  const gumps = window.VRARK_GUMP_CATALOGUE || [];
  const toolCatalogue = window.VRARK_TOOL_CATALOGUE || [];
  const toolCatalogueByName = new Map(toolCatalogue.map(item => [String(item.name || '').toLowerCase(), item]));
  const tools = (window.VRARK_TOOL_METADATA || []).map(tool => ({
    ...(toolCatalogueByName.get(String(tool.name || '').toLowerCase()) || {}),
    ...tool
  }));
  const specialStaticCategories = new Set(['sliced art', 'spell effects', 'walls', 'animated statics', 'doors']);
  const staticArt = statics.filter(item => !specialStaticCategories.has(String(item.category || '').trim().toLowerCase()));
  const onlyCategory = category => statics.filter(item => String(item.category || '').trim().toLowerCase() === category);
  const onlySoundCategory = category => sounds.filter(item => String(item.category || '').trim().toLowerCase() === category);
  const bySlot = slot => animations.filter(item => String(item.slot || '').toUpperCase() === slot || new RegExp('(?:\\s*-\\s*|_)' + slot + '$', 'i').test(item.name || ''));
  const day = new Date().toISOString().slice(0, 10);

  function hash(value) {
    let result = 2166136261;
    for (let index = 0; index < value.length; index += 1) {
      result = Math.imul(result ^ value.charCodeAt(index), 16777619);
    }
    return result >>> 0;
  }

  function pick(items, category) {
    const ordered = items.slice().sort((left, right) => {
      const a = String(left.name || '') + '\u0000' + String(left.vdId || left.id || '');
      const b = String(right.name || '') + '\u0000' + String(right.vdId || right.id || '');
      return a < b ? -1 : a > b ? 1 : 0;
    });
    if (!ordered.length) return null;
    return ordered[hash(day + '|' + category) % ordered.length];
  }

  function escapeHtml(value) {
    return String(value == null ? '' : value).replace(/[&<>"']/g, character => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
    }[character]));
  }

  function drivePreview(id) {
    return id
      ? 'https://drive.google.com/thumbnail?id=' + encodeURIComponent(id) + '&sz=w400'
      : 'assets/fallbacks/no-preview-available.png';
  }

  function imageFor(item) {
    if (item.vdId && window.vrarkAnimationPreviewImage) {
      return window.vrarkAnimationPreviewImage(item);
    }
    const source = item.preview || drivePreview(item.previewId);
    return '<img src="' + escapeHtml(source) + '" alt="' + escapeHtml(item.name) + '" loading="lazy">';
  }

  function soundSource(item) {
    return item.audioUrl || item.previewUrl || (item.kind === 'set' ? (item.previewPath || '') : (item.audioPath || ''));
  }

  function soundPlayer(item) {
    const source = soundSource(item);
    const disabled = source ? '' : ' disabled';
    return '<div class="sound-player today-sound-card"><button type="button" class="sound-play today-sound-play"' + disabled + ' aria-label="Play ' + escapeHtml(item.name) + '">▶ Play</button><audio preload="none" src="' + escapeHtml(source) + '"></audio></div>';
  }

  function actionFor(item) {
    if (item.vdId) {
      return '<a download href="https://drive.google.com/uc?export=download&id=' + encodeURIComponent(item.vdId) + '">Download .vd</a>'
        + (item.miniatureId ? '<br><a download href="https://drive.google.com/uc?export=download&id=' + encodeURIComponent(item.miniatureId) + '">Download shrink miniature</a>' : '');
    }
    if (item.url) return '<a href="' + escapeHtml(item.url) + '" target="_blank" rel="noopener noreferrer">Visit tool page</a>';
    return item.id
      ? '<a download href="https://drive.google.com/uc?export=download&id=' + encodeURIComponent(item.id) + '">Download ' + (item.kind === 'Tool' ? 'tool' : 'file') + '</a>'
      : '<span>Preview only</span>';
  }

  const categories = [
    {key: 'static-art', label: 'Static art', items: staticArt, href: 'static-art.html'},
    {key: 'sliced-art', label: 'Sliced art', items: onlyCategory('sliced art'), href: 'static-art.html?type=sliced'},
    {key: 'spell-effects', label: 'Spell effects', items: onlyCategory('spell effects'), href: 'static-art.html?type=spells'},
    {key: 'walls', label: 'Walls', items: onlyCategory('walls'), href: 'static-art.html?type=walls'},
    {key: 'doors', label: 'Doors', items: onlyCategory('doors'), href: 'static-art.html?type=doors'},
    {key: 'sound-creatures', label: 'Creature sounds', items: onlySoundCategory('creatures'), href: 'sounds.html?category=Creatures'},
    {key: 'sound-effects', label: 'Sound effects', items: onlySoundCategory('effects'), href: 'sounds.html?category=Effects'},
    {key: 'sound-music', label: 'Music', items: onlySoundCategory('music'), href: 'sounds.html?category=Music'},
    {key: 'tools', label: 'Tools', items: tools, href: 'tools.html'},
    {key: 'h-slot', label: 'H slot', items: bySlot('H'), href: 'animations.html?slot=H'},
    {key: 'l-slot', label: 'L slot', items: bySlot('L'), href: 'animations.html?slot=L'},
    {key: 'p-slot', label: 'P slot', items: bySlot('P'), href: 'animations.html?slot=P'},
    {key: 'gump-art', label: 'Gump art', items: gumps, href: 'gump-art.html'}
  ];

  document.querySelector('#picks-date').textContent = 'One pick from each category · refreshes daily at 00:00 UTC · ' + day;
  document.querySelector('#todays-picks-grid').innerHTML = categories.map(category => {
    const item = pick(category.items, category.key);
    if (!item) {
      return '<section class="notice-card"><h2 class="animation-title">' + category.label + '</h2><p>No items are available in this category yet.</p></section>';
    }
    const downloadLabel = category.key === 'gump-art' ? 'gump'
      : category.key === 'sliced-art' ? 'sliced art'
        : category.key === 'spell-effects' ? 'spell effect'
          : category.key === 'walls' ? 'wall' : 'file';
    const isSoundPick = category.key.startsWith('sound-');
    const link = isSoundPick && item.downloadId
      ? '<a download href="https://drive.google.com/uc?export=download&id=' + encodeURIComponent(item.downloadId) + '">Download ' + (item.kind === 'set' ? '.zip' : 'sound') + '</a>'
      : category.key === 'tools' && item.url
        ? '<a href="' + escapeHtml(item.url) + '" target="_blank" rel="noopener noreferrer">Visit tool page</a>'
        : category.key === 'tools' && item.id
          ? '<a download href="https://drive.google.com/uc?export=download&id=' + encodeURIComponent(item.id) + '">Download tool</a>'
          : category.key.endsWith('-art') || ['spell-effects', 'walls', 'doors', 'gump-art'].includes(category.key)
            ? (item.id ? '<a download href="https://drive.google.com/uc?export=download&id=' + encodeURIComponent(item.id) + '">Download ' + (category.key === 'doors' ? 'door' : downloadLabel) + '</a>' : '')
            : actionFor(item);
    const media = isSoundPick ? soundPlayer(item) : '<div class="static-frame">' + imageFor(item) + '</div>';
    return '<section class="notice-card today-pick-card"><p class="section-kicker">' + category.label + '</p><h2 class="animation-title">' + escapeHtml(item.name) + '</h2><div class="animation-credit">By ' + escapeHtml(item.contributor || 'Vrark') + '</div>' + media + '<p class="download-links">' + link + '<br><a href="' + category.href + '">Browse ' + category.label + '</a></p></section>';
  }).join('');

  document.querySelectorAll('.today-sound-play').forEach(button => button.addEventListener('click', async () => {
    const audio = button.parentElement.querySelector('audio');
    if (audio.paused) {
      document.querySelectorAll('.today-sound-card audio').forEach(other => {
        if (other !== audio) {
          other.pause(); other.currentTime = 0;
          const otherButton = other.parentElement.querySelector('.today-sound-play');
          if (otherButton) otherButton.textContent = '▶ Play';
        }
      });
      try { await audio.play(); button.textContent = '❚❚ Pause'; }
      catch { button.textContent = 'Could not play'; }
    } else { audio.pause(); button.textContent = '▶ Play'; }
    audio.onended = () => { button.textContent = '▶ Play'; };
  }));

  const now = new Date();
  const nextUtcMidnight = Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate() + 1);
  window.setTimeout(() => window.location.reload(), nextUtcMidnight - now.getTime() + 1000);
})();

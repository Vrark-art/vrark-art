document.addEventListener('DOMContentLoaded', () => {
  const page = document.querySelector('.simple-page');
  if (!page) return;
  const fallback = 'assets/fallbacks/no-preview-available.png';
  const direct = id => `https://drive.google.com/uc?export=download&id=${encodeURIComponent(id)}`;
  const preview = id => id ? `https://drive.google.com/thumbnail?id=${encodeURIComponent(id)}&sz=w400` : fallback;
  const allFiles = (window.VRARK_STATIC_CATALOGUE || []).slice().sort((a, b) => (Date.parse(b.modifiedTime || b.createdTime || 0) || 0) - (Date.parse(a.modifiedTime || a.createdTime || 0) || 0));
  const params = new URLSearchParams(location.search);
  const type = params.get('type') || 'all';
  const categoryName = params.get('category');
  const labels = { all: 'Static art', sliced: 'Sliced art', animated: 'Animated statics', spells: 'Spell effects', walls: 'Walls', doors: 'Doors' };
  const categoryForType = { sliced: 'sliced art', animated: 'animated statics', spells: 'spell effects', walls: 'walls', doors: 'doors' };
  const typeCategory = categoryForType[type];
  const categoryRule = categoryName && window.VRARK_CATEGORY_RULES.static[categoryName];
  const files = categoryRule ? window.vrarkFilterCategory(allFiles, 'static', categoryName) : typeCategory ? allFiles.filter(item => String(item.category || '').toLowerCase() === typeCategory) : allFiles;
  const filterLinks = '<nav class="static-filters" aria-label="Static art categories">'
    + '<a href="static-categories.html">Categories</a>'
    + ' <span aria-hidden="true">|</span> '
    + `<a href="static-art.html"${type === 'all' ? ' aria-current="page"' : ''}>All static art</a>`
    + ' <span aria-hidden="true">|</span> '
    + `<a href="static-art.html?type=sliced"${type === 'sliced' ? ' aria-current="page"' : ''}>Sliced art</a>`
    + ' <span aria-hidden="true">|</span> '
    + `<a href="static-art.html?type=animated"${type === 'animated' ? ' aria-current="page"' : ''}>Animated statics</a>`
    + ' <span aria-hidden="true">|</span> '
    + `<a href="static-art.html?type=spells"${type === 'spells' ? ' aria-current="page"' : ''}>Spell effects</a>`
    + ' <span aria-hidden="true">|</span> '
    + `<a href="static-art.html?type=walls"${type === 'walls' ? ' aria-current="page"' : ''}>Walls</a>`
    + ' <span aria-hidden="true">|</span> '
    + `<a href="static-art.html?type=doors"${type === 'doors' ? ' aria-current="page"' : ''}>Doors</a>`
    + '</nav>';
  page.innerHTML = '<p class="section-kicker">Catalogue</p><h2>' + (categoryRule ? categoryRule.label : (labels[type] || labels.all)) + '</h2>' + filterLinks + '<p id="static-status"></p><div class="notice-grid static-grid"></div>';
  document.querySelector('#static-status').textContent = files.length + (files.length === 1 ? ' file' : ' files');
  page.querySelector('.static-grid').innerHTML = files.map(item => `<section class="notice-card"><h3 class="animation-title">${item.name}</h3><div class="animation-credit">${String(item.category || '').trim().toLowerCase() === 'doors' ? 'Door' : item.category} · By ${item.contributor || 'Vrark'}</div><div class="static-frame"><img src="${preview(item.previewId)}" alt="${item.name}"></div><p class="download-links"><a download href="${direct(item.id)}">Download ${item.name}</a></p></section>`).join('');
});

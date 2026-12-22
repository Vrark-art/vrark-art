document.addEventListener('DOMContentLoaded', () => {
  const page = document.querySelector('.sounds-page');
  if (!page) return;
  const entries = window.VRARK_SOUND_CATALOGUE || [];
  const categories = [...new Set(entries.map(item => item.category))];
  const selected = new URLSearchParams(location.search).get('category');
  const active = selected && categories.includes(selected) ? selected : categories[0];
  const visible = entries.filter(item => item.category === active);
  const direct = item => item.downloadUrl || (item.downloadId ? 'https://drive.google.com/uc?export=download&id=' + encodeURIComponent(item.downloadId) : '#');
  const stream = item => item.audioUrl || item.previewUrl || (item.kind === 'set' ? (item.previewPath || '') : (item.audioPath || ''));
  page.querySelector('#sound-categories').innerHTML = categories.map(category => '<a href="sounds.html?category=' + encodeURIComponent(category) + '"' + (category === active ? ' aria-current="page"' : '') + '>' + category + '</a>').join(' · ');
  page.querySelector('#sounds-heading').textContent = active || 'Sounds';
  page.querySelector('#sounds-status').textContent = visible.length + (visible.length === 1 ? ' sound' : ' sounds');
  page.querySelector('#sounds-grid').innerHTML = visible.map((item, index) => {
    const action = item.kind === 'set'
      ? '<a download href="' + direct(item) + '">Download .zip</a>'
      : '<a download href="' + direct(item) + '">Download sound</a>';
    return '<section class="notice-card sound-card"><h3 class="animation-title">' + item.name + '</h3><div class="sound-player"><button type="button" class="sound-play" data-sound-index="' + index + '"' + (stream(item) ? '' : ' disabled') + ' aria-label="Play ' + item.name.replace(/&/g, '&amp;').replace(/"/g, '&quot;') + '">▶ Play</button><audio preload="none" src="' + stream(item) + '"></audio></div><p class="download-links">' + action + '</p></section>';
  }).join('') || '<p>No sound files found in this category yet.</p>';
  page.querySelectorAll('.sound-play').forEach(button => button.addEventListener('click', async () => {
    const audio = button.parentElement.querySelector('audio');
    if (audio.paused) {
      page.querySelectorAll('.sound-card audio').forEach(other => { if (other !== audio) { other.pause(); other.currentTime = 0; const otherButton = other.parentElement.querySelector('.sound-play'); if (otherButton) otherButton.textContent = '▶ Play'; } });
      try { await audio.play(); button.textContent = '❚❚ Pause'; }
      catch { button.textContent = 'Could not play'; }
    } else { audio.pause(); button.textContent = '▶ Play'; }
    audio.onended = () => { button.textContent = '▶ Play'; };
  }));
});

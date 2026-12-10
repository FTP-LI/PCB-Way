(() => {
  const marker = document.currentScript.dataset.marker;
  if (location.protocol === 'file:') {
    const probe = new Image();
    probe.onload = () => {
      document.querySelectorAll('.sheet-local').forEach(a => { a.hidden = false; });
      document.querySelectorAll('img[data-archive-src]').forEach(img => { img.src = img.dataset.archiveSrc; });
    };
    probe.src = marker;
  }
  const query = document.getElementById('sheet-query');
  if (!query) return;
  const groups = [...document.querySelectorAll('#datasheets details')];
  const count = document.getElementById('sheet-count');
  query.addEventListener('input', () => {
    const term = query.value.trim().toUpperCase();
    const words = term.split(/\s+/).filter(Boolean);
    let found = 0;
    for (const group of groups) {
      let visible = 0;
      for (const row of group.querySelectorAll('li')) {
        const model = row.querySelector('strong').textContent.toUpperCase();
        const board = row.querySelector('a[data-board]');
        const name = board?.dataset.board.toUpperCase() || '';
        const refs = board?.dataset.refs.split(' ') || [];
        row.hidden = !words.every(word => model.includes(word) || name.includes(word) || refs.includes(word));
        if (!row.hidden) visible++;
      }
      group.hidden = !visible;
      group.open = !!term && !!visible;
      found += visible;
    }
    count.textContent = term ? '匹配到' + found + '项资料。' : '';
  });
})();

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
    const words = term.replace(/(GREENTOR)(?=[\u4e00-\u9fff])/g, '$1 ').replace(/([\u4e00-\u9fff])(?=(?:INAU|CN|SW|U|R|C|Q|D|J|P)\d+\s*$)/, '$1 ').split(/\s+/).filter(Boolean);
    const refsWanted = words.filter(word => /^(?:U|INAU|R|C|Q|D|CN|SW|J|P)\d+$/.test(word));
    const keywords = words.filter(word => !refsWanted.includes(word));
    let found = 0;
    for (const group of groups) {
      let visible = 0;
      for (const row of group.querySelectorAll('li')) {
        const model = row.querySelector('strong').textContent.toUpperCase();
        const boards = row.querySelectorAll('a[data-board]');
        let matched = !refsWanted.length && keywords.every(word => model.includes(word));
        for (const board of boards) {
          const name = board.dataset.board.toUpperCase();
          const refs = board.dataset.refs.split(' ');
          // 板名和位号必须在同一块板上匹配。
          const matches = refsWanted.every(ref => refs.includes(ref) || board.dataset.lcsc === ref) &&
            keywords.every(word => model.includes(word) || name.includes(word));
          board.hidden = !matches;
          if (matches) matched = true;
        }
        row.hidden = !matched;
        if (!row.hidden) visible++;
      }
      group.hidden = !visible;
      group.open = !!term && !!visible;
      found += visible;
    }
    count.textContent = term ? '匹配到' + found + '项资料。' : '';
  });
})();

(() => {
  const root = document.querySelector('[data-board-study]');
  if (!root) return;
  const cases = [...root.querySelectorAll('.board-scenario')];
  const picker = root.querySelector('.board-tools select');
  const key = root.querySelector('.board-key');
  const response = root.querySelector('output');
  const checks = cases.map(item => item.querySelector('.board-choice'));
  checks.forEach(box => {
    if (!box) return;
    box.hidden = false;
    const buttons = [...box.querySelectorAll('button')];
    const note = box.querySelector('[role="status"]');
    buttons.forEach(button => button.addEventListener('click', () => {
      buttons.forEach(b => b.setAttribute('aria-pressed', String(b === button)));
      const correct = button.hasAttribute('data-supported');
      note.textContent = (correct ? '判断与记录相符。' : '再核对一次。') + box.dataset.reason;
      box.querySelector('.board-next details').open = false;
      box.querySelector('.board-next').hidden = !correct;
    }));
  });
  function clearChecks() {
    checks.forEach(box => {
      if (!box) return;
      box.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', 'false'));
      box.querySelector('[role="status"]').textContent = '';
      box.querySelector('.board-next').hidden = true;
    });
  }
  function reset() {
    clearChecks();
    cases.forEach((item, i) => {
      item.hidden = i !== picker.selectedIndex;
      item.querySelectorAll('details').forEach(d => d.open = false);
    });
    root.querySelectorAll('input').forEach(c => c.checked = false);
    key.open = false;
    key.querySelectorAll('[data-answer]').forEach((node,i) => node.hidden = i !== picker.selectedIndex);
    response.textContent = '';
  }
  picker.addEventListener('change', reset);
  root.querySelector('.board-tools button').addEventListener('click', reset);
  key.addEventListener('toggle', () => {
    const active = cases[picker.selectedIndex];
    if (key.open) {
      const count = active.querySelectorAll(':scope > details[open]').length;
      response.textContent = count ? '已展开'+count+'组证据。请逐项核对自己的推理。' : '可以先回到原图选择测点，再核对推理。';
    } else response.textContent = '';
  });
  root.querySelectorAll('input').forEach(c => c.addEventListener('change', () => {
    const n = root.querySelectorAll('input:checked').length;
    response.textContent = n === 3 ? '三项均已自查。换一组读数，尝试用更少的测点得出判断。' : '已自查'+n+'项，共3项。';
  }));
  root.querySelector('.board-tools').hidden = false;
  const frame = root.querySelector('.board-view');
  if (frame) {
    const zoom = root.querySelector('.board-zoom');
    const pic = frame.querySelector('img');
    function focus() {
      const [x,y] = zoom.value.split(',').map(Number);
      const enlarged = x > 0;
      pic.style.width = enlarged ? Math.max(frame.clientWidth,1920)+'px' : '100%';
      frame.style.maxHeight = enlarged ? 'min(54vh,460px)' : '';
      frame.scrollLeft = pic.clientWidth*x - frame.clientWidth/2;
      frame.scrollTop = pic.clientHeight*y - frame.clientHeight/2;
    }
    zoom.parentElement.hidden = false;
    zoom.addEventListener('change', focus);
    pic.addEventListener('load', focus);
    window.addEventListener('resize', focus);
    focus();
  }
  reset();
})();

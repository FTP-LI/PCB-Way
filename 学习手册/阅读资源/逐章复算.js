(() => {
  function locate() {
    if (!location.hash) return;
    let id;
    try { id = decodeURIComponent(location.hash.slice(1)); } catch { return; }
    const el = document.getElementById(id);
    if (!el) return;
    const open = el.closest('.study-block') || document.querySelector('.study-block a[href="#' + CSS.escape(id) + '"]');
    if (!open) return;
    for (let n = el; n; n = n.parentElement) {
      if (n.tagName === 'DETAILS') n.open = true;
    }
    el.scrollIntoView({block:'start',behavior:'instant'});
  }
  for (const panel of document.querySelectorAll('.lab-panel[data-result]')) {
    const field = panel.querySelector('input');
    const choice = panel.querySelector('select');
    const result = panel.querySelector('output');
    const feedback = panel.querySelector('.lab-help');
    function reset() {
      field.value = '';
      feedback.textContent = choice.selectedOptions[0].dataset.y.includes('.') ? '核对到小数点后四位。也可以留空查看结果。' : '按整数核对。也可以留空查看结果。';
      result.textContent = '';
    }
    function show() {
      const opt = choice.selectedOptions[0];
      const expected = Number(opt.dataset.y);
      const value = field.value.trim().replace('−','-');
      const digits = (opt.dataset.y.split('.')[1] || '').length;
      feedback.textContent = value === '' ? '可切换输入，比较变化方向。' :
        !Number.isFinite(Number(value)) ? '请只输入数值，单位已标出。' :
        Math.abs(Number(value) - expected) <= 0.5 * Math.pow(10, -digits) + 1e-10 ?
        '与显示精度下的结果一致。再想想需要量哪两个点。' : '再核对单位、符号和取整顺序。';
      result.textContent = 'x＝' + opt.value + '，' + panel.dataset.result + '为' +
        opt.dataset.y.replace('-', '−') + panel.dataset.unit;
    }
    choice.addEventListener('change',reset);
    field.addEventListener('input',()=>{result.textContent=''; feedback.textContent='按回车或选择核对。'});
    field.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();show();}});
    panel.querySelector('button').addEventListener('click',show);
    reset();
  }
  addEventListener('hashchange',locate);
  if(location.hash) requestAnimationFrame(locate);
})();
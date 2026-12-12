// 仅复算ODrive fw-v0.5.6中本题涉及的分支。输入码代表DMA缓冲区的读数。
(() => {
  const box = document.getElementById('temperature-replay');
  const code = box.querySelector('select');
  const tick = box.querySelector('input');
  const f = Math.fround;
  const k = f(f(2 * 3500 * 3 / 168000000) / f(0.1));
  const convert = n => [363.93910201, -462.15369634, 307.55129571, -27.72569531]
    .reduce((sum, c) => f(f(sum * n / 4096) + f(c)), 0);
  function render() {
    const raw = convert(+code.value);
    let a = convert(1016), b = a;
    let i = 1;
    for (; i < +tick.value && b < 125; ++i) {
      a = f(a + f(k * f(raw - a)));
      b = f(b + f(k * f(a - b)));
    }
    const cap = Math.max(0, Math.min(10, f(10 * f(f(120 - b) / 20))));
    const state = b >= 125 ? '板载过温，停止推演' : cap === 0 ? '给定降到零' :
      cap < 8 ? '给定受限' : cap < 10 ? '上限降低，给定仍可通过' : '给定可通过';
    tick.setAttribute('aria-valuetext', '第' + tick.value + '拍');
    box.querySelector('output').textContent =
      '推演至第' + i + '拍（距首次读取' + ((i - 1) / 8).toFixed(3) + 'ms）　' + state;
    const values = [raw.toFixed(2) + '℃', b.toFixed(2) + '℃', cap.toFixed(2) + 'A',
      b >= 125 ? '已停机' : Math.min(cap, 8).toFixed(2) + 'A'];
    box.querySelectorAll('dd').forEach((dd, j) => { dd.textContent = values[j]; });
  }
  box.querySelectorAll('button').forEach(button => button.addEventListener('click', () => {
    tick.value = button.value;
    render();
  }));
  box.addEventListener('input', render);
  render();
})();

(() => {
  const box = document.getElementById('converter-pair');
  if (!box) return;
  const hex = (x,n=2) => x.toString(16).toUpperCase().padStart(n,'0');
  const control = id => box.querySelector('#'+id);
  function calculate() {
    const d = Number(control('dac-word').value);
    const reference = Number(control('dac-rail').value);
    const voltage = reference * d / 4096;
    const code = Math.round(voltage / 0.000125);
    const selected = control('adc-driver').value;
    const reduced = selected === 'ADS1015';
    const cnt = reduced ? code >> 4 : code;
    const recovered = cnt * (reduced ? 0.002 : 0.000125);
    const packet = '40 ' + hex(d >> 4) + ' ' + hex((d & 15) << 4);
    const cells = [packet,voltage.toFixed(6)+'V','0x'+hex(code,4),cnt+'码',recovered.toFixed(6)+'V'];
    box.querySelectorAll('dd').forEach((el,i)=>{el.textContent=cells[i];});
    box.querySelector('output').textContent = (reduced ? '按12位路径舍去低四位。' : '按16位路径保留原字。') +
      '相对理想输出的差值为' + ((recovered-voltage)*1000).toFixed(3)+'mV。';
  }
  box.addEventListener('input',calculate);
  calculate();
})();

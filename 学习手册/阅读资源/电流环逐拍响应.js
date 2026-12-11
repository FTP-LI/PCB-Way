(() => {
  const box = document.getElementById('current-response');
  if (!box) return;
  const find = id => box.querySelector('#rl-' + id);
  const dt = 0.000125, resistance = 0.2, inductance = 0.0004;
  const decay = Math.exp(-dt * resistance / inductance);
  const x = k => 39 + k * 346 / 240;
  const y = a => 16 + (5 - a) * (find("emf").checked ? 30 : 63);
  function simulate(bus, integral, ramp) {
    const limit = bus * 0.8 / Math.sqrt(3);
    const trace = [];
    let current = 0, memory = 0;
    for (let k = 0; k <= 240; k++) {
      const emf = ramp ? 5 * Math.min(1, Math.max(0, (k - 32) / 80)) : 0;
      const error = 4 - current;
      const request = 0.4 * error + memory;
      const limited = Math.abs(request) > limit;
      const voltage = Math.max(-limit, Math.min(limit, request));
      const nextMemory = limited ? 0.99 * memory : memory + (integral ? 200 * dt * error : 0);
      const equilibrium = (voltage - emf) / resistance;
      const next = equilibrium + (current - equilibrium) * decay;
      trace.push({current, error, memory, request, voltage, emf, limited, next, nextMemory});
      current = next;
      memory = nextMemory;
    }
    return trace;
  }
  function draw() {
    const ramp = find('emf').checked;
    const k = Number(find('sample').value);
    const bus = Number(find('bus').value);
    const grid = find('grid');
    const ticks = ramp ? [4, 2, 0, -2, -4, -6] : [4, 3, 2, 1, 0];
    grid.innerHTML = ticks.map(n => `<path d="M39 ${y(n)}H385" stroke="#ccd8dc"/><text x="22" y="${y(n)+5}">${n}</text>`).join('');
    find('target').setAttribute('d', 'M39 ' + y(4) + 'H385');
    const pi = simulate(bus, true, ramp);
    const proportional = simulate(bus, false, ramp);
    for (const [id, trace] of [['pi', pi], ['p', proportional]]) {
      find(id).setAttribute('points', trace.map((row, n) => x(n) + ',' + y(row.current)).join(' '));
      find(id + '-dot').setAttribute('cx', x(k));
      find(id + '-dot').setAttribute('cy', y(trace[k].current));
    }
    find('cursor').setAttribute('x1', x(k));
    find('cursor').setAttribute('x2', x(k));
    const row = pi[k];
    find('time').textContent = '第' + k + '拍 · ' + (k * dt * 1000).toFixed(3) + 'ms';
    find('result').textContent = 'PI电流' + row.current.toFixed(3) + 'A，纯比例电流' +
      proportional[k].current.toFixed(3) + 'A。反电动势' + row.emf.toFixed(3) + 'V。';
    const fmt = value => value.toFixed(4);
    find('terms').textContent = '比例项' + fmt(0.4 * row.error) + 'V，已有积分项' +
      fmt(row.memory) + 'V。请求' + fmt(row.request) + 'V，实际施加' + fmt(row.voltage) +
      'V（' + (row.limited ? '已限幅' : '未限幅') + '）。下一拍积分项' +
      fmt(row.nextMemory) + 'V，预测电流' + fmt(row.next) + 'A。';
    const first = pi.findIndex(r => r.limited);
    find('limit').textContent = first < 0 ? '图示时间内PI未限幅。' :
      'PI首次限幅在第' + first + '拍（' + (first * dt * 1000).toFixed(3) + 'ms）。';
    find('jump').hidden = first < 0;
    find('jump').onclick = () => {find('sample').value = first; draw();};
  }
  for (const id of ['bus', 'emf', 'sample']) find(id).addEventListener('input', draw);
  draw();
})();

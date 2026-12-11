(() => {
  const example = document.getElementById('pixel-example');
  const bits = example.querySelector('[name="bits"]');
  const height = example.querySelector('[name="height"]');
  const row = example.querySelector('[name="row"]');
  const column = example.querySelector('[name="column"]');
  const output = example.querySelector('output');
  const stride = 324;
  // 原厂示例固定使用全幅数组长度，窗口选择只改变传感器输出。
  const transferCount = stride * 324;

  function update() {
    row.max = Number(height.value) - 1;
    if (!/^[01]{8}$/.test(bits.value)) {
      output.textContent = '请按先后顺序输入8个采样位，每位填0或1。';
      return;
    }
    if (!row.value || !column.value || !row.validity.valid || !column.validity.valid) {
      output.textContent = `请填整数。行号范围为0～${row.max}，列号范围为0～323。`;
      return;
    }
    const pixel = parseInt(bits.value, 2);
    const hex = pixel.toString(16).padStart(2, '0').toUpperCase();
    const offset = row.valueAsNumber * stride + column.valueAsNumber;
    const frameBytes = stride * Number(height.value);
    const remaining = transferCount - offset - 1;
    output.textContent = `image_buf[${offset}]＝0x${hex}（${pixel}）。写完这一字节，当前帧还剩${frameBytes - offset - 1}字节，DMA还需搬运${remaining}字节。`;
  }

  example.addEventListener('input', update);
  update();
  example.hidden = false;
})();

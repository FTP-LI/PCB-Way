(() => {
  const root = document.getElementById("omni-decode");
  const sensor = root.querySelector("#omni-sensor");
  const range = root.querySelector("#omni-range");
  const input = root.querySelector("#omni-bytes");
  const result = root.querySelector("#omni-result");
  const profiles = {
    accel: {command: "92", ranges: [3,6,12,24], unit: "g", register: "0x41", example: "A5 00 10 00 F0 00 08", selected: 1, line: "INT1 → PB6，PB0拉低CSB1"},
    gyro: {command: "82", ranges: [2000,1000,500,250,125], unit: "°/s", register: "0x0F", example: "00 FF 00 01 00 00", selected: 0, line: "INT3 → PA4，PA0拉低CSB2"}
  };
  function render() {
    const p = profiles[sensor.value];
    const accel = sensor.value === "accel";
    const tokens = input.value.trim().split(/\s+/);
    result.replaceChildren();
    const add = (text) => {
      const row = document.createElement("p");
      row.textContent = text;
      result.append(row);
    };
    if (!tokens.every(x => /^[0-9a-f]{2}$/i.test(x))) {
      add("请用空格分隔两位十六进制数，例如00 FF。");
      return;
    }
    if (tokens.length !== (accel ? 7 : 6)) {
      add(accel ? "需要7字节。命令之后保留1个空字节和6个数据字节。若驱动已去掉空字节，请改用总线记录。" : "需要6字节。陀螺仪命令之后直接取三轴数据。");
      return;
    }
    const bytes = tokens.map(x => parseInt(x, 16));
    const span = p.ranges[range.selectedIndex];
    const offset = accel ? 1 : 0;
    add(accel ? "略过空字节0x" + tokens[0].toUpperCase() + "，再按低字节在前配对。" : "直接从第1字节配对，低字节在前。");
    for (let axis = 0; axis < 3; axis++) {
      const index = offset + axis * 2;
      const word = bytes[index] + bytes[index+1] * 256;
      const value = word >= 32768 ? word - 65536 : word;
      const physical = Number((value * span / 32768).toFixed(6));
      add("XYZ"[axis]+"轴　"+tokens.slice(index,index+2).join(" ").toUpperCase()+" → "+value+"码 → "+physical+p.unit);
    }
  }
  function reset() {
    const p = profiles[sensor.value];
    range.replaceChildren(...p.ranges.map((r,i) => new Option(p.register+"＝0x0"+i+"　±"+r+p.unit, String(i))));
    range.selectedIndex = p.selected;
    input.value = p.example;
    root.querySelector("#omni-wire").textContent = p.line+"，MOSI命令0x"+p.command+"。";
    render();
  }
  sensor.addEventListener("change", reset);
  range.addEventListener("change", render);
  input.addEventListener("input", render);
  root.querySelector("button").addEventListener("click", reset);
  root.hidden = false;
  reset();
})();

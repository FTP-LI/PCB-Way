(() => {
  const panel = document.getElementById("pip-loss");
  const node = key => panel.querySelector('[data-loss="' + key + '"]');
  function calculate() {
    const load = Number(node("current").value);
    const contact = Number(node("resistance").value);
    // VIN固定为24V，电源端电压由输入线束压降反推。电流用A，电阻用mΩ。
    const input = load + 0.05;
    const inputDrop = 4 * input;
    const loadDrop = contact * load;
    const shuntDrop = 2 * load;
    const power = 24 * load;
    const source = (24 + inputDrop / 1000) * input;
    const delivered = (24 - (shuntDrop + loadDrop) / 1000) * load;
    const set = (key, value, unit, digits) => {
      node(key).textContent = value.toFixed(digits) + unit;
    };
    set("supply", source, "W", 3);
    set("meter", power, "W", 3);
    set("load-w", delivered, "W", 3);
    set("input-v", inputDrop, "mV", 1);
    set("shunt-v", shuntDrop, "mV", 1);
    set("cable-v", loadDrop, "mV", 1);
    set("input-w", inputDrop * input / 1000, "W", 3);
    set("shunt-w", shuntDrop * load / 1000, "W", 3);
    set("cable-w", loadDrop * load / 1000, "W", 3);
    node("summary").textContent = load === 0
      ? "负载断开，R5压差为零。仪表仍从VIN取电，电源端仍有50mA电流。"
      : "电源端比仪表读数多" + (source-power).toFixed(3) + "W，来自输入线束损耗和仪表自用。仪表读数比负载所得多" + (power-delivered).toFixed(3) + "W，来自R5和输出线束。";
  }
  node("current").onchange = node("resistance").onchange = calculate;
  window.addEventListener("pageshow",calculate);
  calculate();
})();

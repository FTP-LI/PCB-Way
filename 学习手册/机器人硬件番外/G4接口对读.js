(() => {
  const wheel = document.getElementById("can-wheel");
  const sensor = document.getElementById("can-sensor");
  const result = document.getElementById("can-reply");
  const bus = {8:1, 15:1, 13:2, 17:2, 9:3, 16:3};
  const pins = {1:"PD1、PD0（AF9）", 2:"PB6、PB5（AF9）", 3:"PB4、PB3（AF11）"};
  function compare() {
    const a = bus[wheel.value], b = bus[sensor.value];
    if (wheel.value === sensor.value) {
      result.textContent = "两根线选中了同一个插座J" + wheel.value + "。它属于CAN" + a + "，请再选一个不同的座比较。";
    } else if (a === b) {
      result.textContent = "J" + wheel.value + "和J" + sensor.value + "共用CAN" + a + "。两者都通向" + pins[a] + "，不能为这两个座分别设置位速率。";
    } else {
      result.textContent = "轮端走CAN" + a + "，查" + pins[a] + "。传感器走CAN" + b + "，查" + pins[b] + "。板内两条总线分开，可分别配置位时序。还需确认外部线束未将它们并接。";
    }
  }
  wheel.onchange = sensor.onchange = compare;
  window.addEventListener("pageshow", compare);
  compare();
})();

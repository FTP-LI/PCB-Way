(() => {
  const root = document.querySelector('#pip-orientation');
  const find = s => root.querySelector(s);
  // Board coordinates in mm from the top-left of the rectangular envelope.
  const points = {"CN1.4": [9.9, 18.45], "CN1.3": [9.9, 4.95], "CN1.1": [15.9, 15.3], "CN1.2": [15.9, 8.1], "CN2.1": [12.8, 14.2], "CN2.2": [12.8, 9.2], "CN2.3": [2.8, 6.2], "CN2.4": [2.8, 17.2], "U1.1": [60.7, 4.95], "U1.2": [60.7, 18.45], "U1.3": [54.7, 8.1], "U1.4": [54.7, 15.3], "U2.4": [62.7, 6.2], "U2.3": [62.7, 17.2], "U2.2": [57.7, 14.2], "U2.1": [57.7, 9.2], "R5.1": [32.29, 8.2], "R5.2": [39.91, 8.2]};
  const pairs = {
    '60': ['CN1.2','U1.3','U1.4','CN1.1'],
    '30': ['CN2.2','U2.1','U2.2','CN2.1']
  };
  // Image number, pixel dimensions, projected left/right/top/bottom edges.
  // Figure 13 is a perspective view. Indicators there locate regions only.
  const views = [[23,1512,641,87,1328,117,567],[24,1512,670,65,1321,134,591],[21,1530,670,1399,251,117,536]];
  function draw() {
    const side = Number(find('#pip-side').value);
    const [pic,width,height,left,right,top,bottom] = views[side];
    const [vin,vout,ret,gnd] = pairs[find('#pip-plug').value];
    const paths = [
      [vin,'R5.1','输入正极至分流器。沿VIN找焊点与铜箔，插头配合面在起点之外。'],
      ['R5.1','R5.2','分流器两端。只看这一段时，10A流过2mΩ得到20mV。'],
      ['R5.2',vout,'分流器至输出正极。接头后的负载导线仍会产生额外压降。'],
      [ret,gnd,'负载负极回到电源负极。两端同名GND，实际回流铜箔仍有电阻。']
    ];
    const [start,end,reason] = paths[Number(find('#pip-segment').value)];
    const image = find('img');
    image.src = find('.pip-photo').href = '原图/pip-'+pic+'.png';
    image.alt = find('#pip-side').selectedOptions[0].textContent+'，从'+start+'到'+end;
    [start,end].forEach((id,i) => {
      const [x,y] = points[id];
      const dot = root.querySelectorAll('.pip-dot')[i];
      dot.style.left = (left+(right-left)*x/64.3)*100/width+'%';
      dot.style.top = (top+(bottom-top)*y/23.4)*100/height+'%';
      dot.title = id;
    });
    find('output').textContent = 'A　'+start+'　→　B　'+end+'。'+reason;
    find('.pip-view-note').textContent = [
      '图14　输入在左。R5位于背面，标记指向其投影。',
      '图15　输入仍在左。底层采用顶视坐标，可直接对照焊盘编号。',
      '图13　输入转到右侧。立体图仅标示区域，精确焊盘请看图15。'
    ][side];
  }
  root.addEventListener('change',draw);
  draw();
})();

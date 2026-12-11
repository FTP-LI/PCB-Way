// Classic CAN standard data frame. Only the prefix through ACK is shown on ACK error.
(() => {
  const root = document.querySelector('#can-wire');
  if (!root) return;
  const el = name => root.querySelector('[data-wire="'+name+'"]');
  const binary = (v,n) => v.toString(2).padStart(n,'0');
  const hex = n => n.toString(16).toUpperCase().padStart(4,'0');
  const position = el('position');
  let wire, ack, crc;
  function build() {
    const packet = el('packet').selectedOptions[0];
    const bytes = packet.dataset.bytes.split(' ');
    const source = [];
    function add(name,s) {
      for (const c of s) source.push({name,bit:Number(c)});
    }
    add('帧起始','0');
    add('标准标识符',binary(parseInt(packet.value,16),11));
    add('数据帧标志RTR','0');
    add('标准格式IDE','0');
    add('保留位r0','0');
    add('长度码DLC','1000');
    bytes.forEach((b,i)=>add('数据'+(i+1)+' · 0x'+b,binary(parseInt(b,16),8)));
    crc = 0;
    for (const {bit} of source) {
      const feedback = (crc >> 14) ^ bit;
      crc = (crc << 1) & 0x7fff;
      if (feedback) crc ^= 0x4599;
    }
    add('CRC序列',binary(crc,15));
    wire = [];
    let run=0, last=-1;
    for (const item of source) {
      wire.push(item);
      run = last === item.bit ? run+1 : 1;
      last = item.bit;
      if (run === 5) {
        last ^= 1;
        wire.push({name:'填充位',bit:last,stuff:true});
        run=1;
      }
    }
    wire.push({name:'CRC界定符',bit:1});
    ack = wire.length;
    const ok = el('ack').checked;
    wire.push({name:'应答槽ACK',bit:ok ? 0 : 1});
    if (ok) {
      wire.push({name:'应答界定符',bit:1});
      for (let i=0;i<7;i++) wire.push({name:'帧结束',bit:1});
    }
    const locations = wire.flatMap((x,i)=>x.stuff ? [i+1] : []);
    position.max = wire.length;
    el('payload').textContent = bytes.join(' ')+'　CRC-15 = 0x'+hex(crc);
    el('stuff').textContent = locations.join('、');
    el('bits').textContent = wire.map(x=>x.bit).join('');
    el('summary').textContent = ok
      ? '至帧结束共'+wire.length+'位，耗时'+wire.length*2+'µs，不计帧间隔。应答不能识别接收节点。'
      : '应答槽仍为隐性。图在此停止，后续可能出现错误标志和重发，不能沿用成功帧的时长。';
    draw();
  }
  function draw() {
    const i=Number(position.value)-1, active=wire[i];
    const count=9, start=Math.max(0,Math.min(i-4,wire.length-count));
    const step=34, x=k=>76+(k-start)*step, tx=k=>k===ack?1:wire[k].bit;
    let svg='<rect x="'+x(i)+'" width="34" y="2" height="158" fill="currentColor" opacity=".10"/>';
    for(let k=start;k<start+count;k++){
      svg+='<path d="M'+x(k)+' 26v125" stroke="currentColor" opacity=".19"/>';
      svg+='<text text-anchor="middle" x="'+(x(k)+17)+'" y="19">'+(k+1)+'</text>';
      if(wire[k].stuff) svg+='<text text-anchor="middle" x="'+(x(k)+17)+'" y="153">填</text>';
    }
    for(const [label,top,bit] of [['PB9',35,tx],['PB8',95,k=>wire[k].bit]]) {
      svg+='<text x="3" y="'+(top+20)+'">'+label+'</text>';
      let path='';
      for(let k=start;k<start+count;k++){
        const y=top+30*(1-bit(k));
        path+=(k===start?'M'+x(k)+' '+y:'V'+y)+'h34';
      }
      svg+='<path d="'+path+'" stroke="currentColor" stroke-width="2.5" fill="none"/>';
    }
    svg+='<path d="M'+(x(i)+step*15/18)+' 24v110" stroke="currentColor" stroke-dasharray="3 4"/>';
    el('plot').innerHTML=svg;
    el('out').textContent='第'+(i+1)+'位 · '+active.name+'　PB9发'+tx(i)+'，PB8读'+active.bit+'。采样时刻约'+(2*i+2*15/18).toFixed(2)+'µs。';
  }
  position.addEventListener('input',draw);
  el('packet').addEventListener('change',build);
  el('ack').addEventListener('change',()=>{build();position.value=ack+1;draw()});
  root.querySelectorAll('[data-seek]').forEach(btn=>btn.onclick=()=>{
    const s=btn.dataset.seek;
    position.value=1+wire.findIndex(x=>x.name.startsWith(s));
    draw();
  });
  build();
})();

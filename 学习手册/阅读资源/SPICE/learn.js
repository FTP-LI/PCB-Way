(() => {
 const $=s=>document.querySelector(s),all=s=>[...document.querySelectorAll(s)];
 const slider=$('#time'),graph=$('#chart'),colors=['var(--link)','var(--blue)','var(--focus)'];
 const tips=[
  '电压探针接到BUS，参考点为0。三个电容都由同一理想电压源驱动，因此三条曲线重合。',
  '电压探针接到PIN。电容越大，同一时刻读到的电压越低。末端三条曲线仍有细小差别。',
  '两端差分V(bus,pin)等于R6上的压降。输入跃升时，中点还来不及跟随，压降先增大再回落。',
  '令电流从BUS流向PIN，用两端压差除以10kΩ。若改读电压源电流I(V1)，符号恰好相反。',
  '先除去直流分压比，再看归一化增益。横轴每跨一格，频率增大十倍。把游标移到约−3.01dB处读截止频率。'
 ];
 const names=['V(bus) / V','V(pin) / V','V(bus,pin) / V','I(R6) / mA','dB(11·V(pin))'];
 const opts=[270,370,740],first=[80,80,80,80,281];
 let mode=1,rows,w,L=60,H=176;
 const fmt=(v,n=4)=>String(+v.toFixed(n));
 function set(m){
  all('[data-node]').forEach(a=>a.classList.toggle('selected',+a.dataset.node===m));
  mode=m;slider.max=m===4?500:400;slider.value=first[m];
  all('[data-probe]').forEach(el=>el.setAttribute('aria-pressed',String(+el.dataset.probe===m)));
  $('#tip').textContent=tips[m];$('#probe-name').textContent=names[m];
  $('#jump').textContent=m===4?'回到648kHz附近':'回到400ns';
  rows=opts.map(c=>{const [v,p,ac]=tutorialPoints[c];
   return m===4?ac:v.map((a,i)=>[a,p[i],a-p[i],(a-p[i])/10][m]);
  });
  draw();
 }
 const x=i=>L+(w-L-12)*i/Number(slider.max);
 const y=v=>{const [low,high]=[[21.9,24.1],[1.99,2.19],[19.9,22.1],[1.99,2.21],[-55,1]][mode];return 14+H*(high-v)/(high-low)};
 function draw(){
  w=Math.max(242,Math.floor(graph.clientWidth));
  let body='';
  const labels=mode===4?['1k','10k','100k','1M','10M','100MHz']:['0','400','800','1200','1600','2000ns'];
  labels.forEach((t,i)=>{if(w<410&&i===4)return;const pos=x(i*Number(slider.max)/5);body+='<path class="grid" d="M'+pos+' 14v176"/><text y="211" text-anchor="'+(!i?'start':i===5?'end':'middle')+'" x="'+pos+'">'+t+'</text>'});
  const marks=[[22,23,24],[2,2.08,2.18],[20,21,22],[2,2.1,2.2],[-50,-30,-10,-3.01]][mode];
  for(const v of marks)body+='<path class="grid" d="M'+L+' '+y(v)+'H'+(w-12)+'"/><text x="51" y="'+(y(v)+4)+'" text-anchor="end">'+v+'</text>';
  for(let j=0;j<3;j++)body+='<path fill="none" stroke="'+colors[j]+'" stroke-width="2.1" stroke-dasharray="'+['none','8 4','2 3'][j]+'" d="'+rows[j].map((v,i)=>(i?'L':'M')+x(i).toFixed(2)+' '+y(v).toFixed(2)).join('')+'"/>';
  graph.innerHTML='<svg viewBox="0 0 '+w+' 222" role="img" aria-label="'+names[mode]+'"><g>'+body+'</g><line id="marker" y1="8" y2="193" stroke="var(--ink)"/>'+colors.map(c=>'<circle fill="'+c+'" stroke="var(--surface)" r="4"/>').join('')+'</svg>';
  probe();
 }
 function probe(){
  const i=Number(slider.value),time=mode===4?fmt(10**(i/100),3)+'kHz':i*5+'ns',unit=['V','V','V','mA','dB'][mode];
  $('#marker').setAttribute('x1',x(i));$('#marker').setAttribute('x2',x(i));
  $('#read-time').textContent=time;slider.setAttribute('aria-valuetext',time);
  all('#chart circle').forEach((dot,j)=>{
   dot.setAttribute('cx',x(i));dot.setAttribute('cy',y(rows[j][i]));
   $('#probe-v'+j).textContent=rows[j][i].toFixed(mode===4?3:5)+unit;
  });
 }
 function pick(e){
   const r=graph.getBoundingClientRect();
   slider.value=Math.round(((e.clientX-r.left)*w/r.width-L)*Number(slider.max)/(w-L-12));probe();
 }
 graph.onpointerdown=e=>{graph.setPointerCapture(e.pointerId);pick(e)};
 graph.onpointermove=e=>{if(graph.hasPointerCapture(e.pointerId))pick(e)};
 all('[data-probe]').forEach(el=>el.onclick=()=>set(+el.dataset.probe));
 slider.oninput=probe;$('#jump').onclick=()=>{slider.value=first[mode];probe()};
 new ResizeObserver(()=>{if(graph.clientWidth&&w!==Math.floor(graph.clientWidth))draw()}).observe(graph);
  all('[data-node]').forEach(a=>a.addEventListener('click',()=>set(+a.dataset.node)));
  set(1);
 all('.cmd').forEach(block=>{
   const b=block.querySelector('button');
   b.onclick=async()=>{
    try{await navigator.clipboard.writeText(block.querySelector('pre').textContent);b.textContent='已复制'}
    catch{const range=document.createRange();range.selectNodeContents(block.querySelector('pre'));const sel=getSelection();sel.removeAllRanges();sel.addRange(range);b.textContent='已选中，请按Ctrl+C'}
   };
 });
})();
(() => {
 const box=document.querySelector('.lab');
 if(!box)return;
 const input=box.querySelector('input'), output=box.querySelector('output');
 const fmt=(v,d=2)=>v.toFixed(d).replace('-','−');
 const compute=[
 x=>Math.floor((8*x+8*(x+1))/16)*2/1000,
 x=>(x>=32768?x-65536:x)/2048,
 x=>Math.abs(x)<100?'('+150+', '+(-x*50)+')计数/秒':'本帧被拒收，计时起点保持',
 x=>'正前'+(x+50)+'mm，左侧'+(x+22)+'mm',
 x=>'第一轴'+fmt(-.5*(2+x))+'，第二轴'+fmt(-.5*(2-x)),
 x=>fmt(7*x,1)+'mV，单只损耗'+fmt(7*x*x,1)+'mW',
 x=>fmt((x-250)*180/2750)+'°'+(x<250||x>3000?'（超出标定区间）':''),
 x=>'第一轴'+fmt(-x*50/360)+'转，第二轴'+fmt(x*30/360)+'转',
 x=>'墙状态0b'+[x,4060,4050,4095].reduce((v,n,i)=>v|((n<=4050?1:0)<<i),0).toString(2).padStart(4,'0'),
 x=>x<=1000?'可用，滤波值3.72V':'已过期，保留的3.72V不能作为新值'
 ];
 function refresh(){
  const n=Number(box.dataset.lesson);
  if(!input.value||!input.validity.valid){output.textContent='输入范围为'+input.min+'至'+input.max+'，步长为'+input.step;return}
  const result=compute[n](input.valueAsNumber);
  output.textContent=n===0?fmt(result,3)+'V':n===1?fmt(result,3)+'g':result;
 }
 input.addEventListener('input',refresh);
 box.querySelector('button').onclick=()=>{input.value=input.defaultValue;refresh()};
 refresh();
 for(const trigger of document.querySelectorAll('.drawing'))
 trigger.onclick=()=>{
  const dialog=document.createElement('dialog');
  dialog.className='zoom';dialog.setAttribute('aria-label','放大读图');
  dialog.innerHTML='<button>放大</button> <button>缩小</button> <button>关闭</button><div tabindex="0"></div>';
  const svg=trigger.querySelector('svg').cloneNode(true);
  dialog.querySelector('div').append(svg);document.body.append(dialog);
  const [add,sub,close]=dialog.querySelectorAll('button');
  add.onclick=()=>svg.style.width=Math.min(3600,svg.clientWidth*1.4)+'px';
  sub.onclick=()=>svg.style.width=Math.max(750,svg.clientWidth/1.4)+'px';
  close.onclick=()=>dialog.close();
  dialog.onclose=()=>{dialog.remove();trigger.focus({preventScroll:true})};
  dialog.showModal();
 };
 if(location.protocol==='file:'){
  for(const a of document.querySelectorAll('.plates a[data-sheet-preview]')){
   const img=new Image();img.alt=a.textContent;img.className='plate';
   img.onload=()=>{if(a.hasAttribute('aria-haspopup'))a.prepend(img);else{const watcher=new MutationObserver(()=>{if(a.hasAttribute('aria-haspopup')){watcher.disconnect();a.prepend(img)}});watcher.observe(a,{attributes:true,attributeFilter:['aria-haspopup']})}};
   img.src=a.dataset.sheetPreview;
  }
 }
})();
(() => {
 const model=document.querySelector('.bench');
 if(!model)return;
 const kind=model.dataset.kind;
 const panel=model.querySelector('.controls'), result=model.querySelector('.interpret'), plot=model.querySelector('.plot');
 const f=(n,precision=2)=>n.toFixed(precision);
 const divisors=[80,40,26,20,13,10];
 const setups={
  divider:[[['电池端',5,8.4,.1,7.4,n=>f(n,1)+'V'],['下臂R7',.8,1.2,.01,1,n=>f(n)+'kΩ']],['下臂偏大10%',7.4,1.1],['模拟提前告警',7.3,.9]],
  bus:[[['从板数',1,8,1,6,n=>n+'块'],['SPI时钟',0,5,1,4,n=>f(80/divisors[n],3)+'MHz'],['每板附加时间',0,150,1,0,n=>n+'µs']],['切至1MHz',6,0,0],['增加调度耗时',6,4,125]],
  rc:[[['输入电压',3,4.2,.1,3.8,n=>f(n,1)+'V'],['接通后取样',0,400,5,50,n=>n+'µs'],['额外对地电导',0,10,.5,0,n=>n?n+'µS（'+f(1000/n,1)+'kΩ）':'无负载']],['等待250µs',3.8,250,0],['并入500kΩ',3.8,250,2]]
 };
 const [params,...presets]=setups[kind];
 const fields=params.map(([name,min,max,step,value,fmt])=>{
   const label=document.createElement('label'), field=document.createElement('input'), readout=document.createElement('b');
   Object.assign(field,{type:'range',min,max,step,value});
   field.setAttribute('aria-label',name);
   field.oninput=refresh;
   label.append(name,readout,field);
   panel.append(label);
   return ()=>{
     const n=field.valueAsNumber;
     readout.textContent=fmt(n);
     field.setAttribute('aria-valuetext',fmt(n));
     return n;
   };
 });
 const choices=document.createElement('div');
 choices.className='choices';
 for(const [label,...values] of [...presets,['恢复初值',...params.map(p=>p[4])]]){
   const b=document.createElement('button');
   b.type='button';b.textContent=label;
   b.onclick=()=>{panel.querySelectorAll('input').forEach((el,i)=>el.value=values[i]);refresh()};
   choices.append(b);
 }
 panel.append(choices);
 function chart(xmax,ymax,xunit,yunit,focus,curve,reference,labels){
   const w=plot.clientWidth<470?338:640, right=w-19;
   const X=n=>46+(right-46)*n/xmax,Y=n=>177-146*n/ymax;
   let art='';
   const txt=(x,y,s,align='middle')=>'<text x="'+x+'" y="'+y+'" text-anchor="'+align+'" fill="currentColor" font-size="13">'+s+'</text>';
   for(let j=0;j<=4;j++){
     const y=Y(j*ymax/4);
     art+='<path d="M46 '+y+'H'+right+'" stroke="var(--line)"/>'+txt(39,y+4,+(j*ymax/4).toFixed(2),'end')+txt(X(j*xmax/4),198,+(j*xmax/4).toFixed(2));
   }
   art+=txt(46,17,yunit,'start')+txt(right,220,xunit,'end');
   for(const func of [curve,reference]){
     const pts=Array.from({length:161},(_,i)=>X(xmax*i/160)+','+Y(func(xmax*i/160))).join(' ');
     art+='<polyline points="'+pts+'" stroke-width="'+(func===curve?'3.5':'2')+'" fill="none" '+(func===curve?'stroke="var(--link)"':'stroke="var(--focus)" stroke-dasharray="6 5"')+'/>';
   }
   art+='<path d="M'+X(focus)+' 31V177" stroke="var(--muted)" stroke-dasharray="2 3"/><circle cx="'+X(focus)+'" cy="'+Y(curve(focus))+'" r="5" fill="var(--link)" stroke="var(--surface)"/>';
   plot.innerHTML='<div class="legend"><span>'+labels[0]+'</span><span>'+labels[1]+'</span></div><svg viewBox="0 0 '+w+' 228" role="img" aria-label="'+yunit+'随'+xunit+'的变化曲线">'+art+'</svg>';
 }
 function show(title,reason){
   const strong=document.createElement('strong');
   strong.textContent=title;result.replaceChildren(strong,reason);
 }
 function refresh(){
   const [a,b,c]=fields.map(get=>get());
   if(kind==='divider'){
     const k=b/(10+b),mv=Math.round(1000*a*k),reported=mv*11;
     chart(8.4,10,'输入电压（V）','还原电压（V）',a,x=>11*k*x,x=>x,['固件还原','真实输入']);
     show('引脚约'+mv+'mV，报告'+reported+'mV，偏差'+Math.round(reported-1000*a)+'mV。','支路电流约'+f(a/(10+b),3)+'mA。'+(reported<=6700?'已达到电池告警阈值。':'高于电池告警阈值。')+(b===1?'只剩毫伏取整误差。':'电阻比改变，软件仍乘11。偏差随输入电压成比例变化。'));
   }else if(kind==='rc'){
     const at=(x,g)=>a*10/(20+g)*(1-Math.exp(-x*(20+g)/1000));
     const v=at(b,c),sample=2*Math.round(v*1000)/1000;
     chart(400,2.4,'接通后时间（µs）','A0电压（V）',b,x=>at(x,c),x=>at(x,0),['当前节点','空载参考']);
     show('τ约'+f(1000/(20+c),1)+'µs，A0约'+f(v,3)+'V，还原'+f(sample,3)+'V。',(sample<2||sample>4.5?'范围检查拒收。':'可通过范围检查。')+'稳态还原值为'+f(20*a/(20+c),3)+'V。'+(c?'并联负载改变了终值，延时无法校正比例。':'五倍时间常数后约达到终值的99.3%。'));
   }else{
     const time=272*divisors[b]/80, total=(time+c)*a;
     chart(8,Math.max(1200,Math.ceil(8*(time+c)/400)*400),'从板数（块）','轮询时间（µs）',a,x=>x*(time+c),()=>1000,['轮询时间','1ms周期']);
     show('每板传输'+f(time,1)+'µs，合计'+f(total,1)+'µs。',total<1000?'周期剩余'+f(1000-total,1)+'µs，还要覆盖未计入的任务和抖动。':'已用尽周期预算，超出'+f(total-1000,1)+'µs。增加板内采样频率不能缩短总线等待。');
   }
 }
 refresh();
 window.addEventListener('resize',refresh);
})();

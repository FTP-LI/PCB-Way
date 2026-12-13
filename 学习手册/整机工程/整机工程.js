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
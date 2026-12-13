// Series injection in an inverting type-II loop. The physical voltage probes
// are related by send - ret = 1, return ratio = -ret / send.
(()=>{
'use strict';
const cfg={
 regulation:{T:1/700000,start:[50,2.94117647,.0033,1],end:[10,15,.068,1],unit:'mV',factor:1000,time:'µs',scale:1e6},
 exchange:{T:.001,start:[4,1666.66667,10,1],end:[2.7,2500,47,1],unit:'A',factor:1,time:'ms',scale:1000},
 dq:{T:.000125,start:[6.5,153.846154,1,1],end:[1.8,560,12,1],unit:'A',factor:1,time:'ms',scale:1000}
};
const pi=Math.PI,fmt=(x,d=2)=>String(Number(x.toFixed(d))),hz=x=>x>=1000?fmt(x/1000,3)+'kHz':fmt(x,3)+'Hz';
const mul=([a,b],[c,d])=>[a*c-b*d,a*d+b*c];
function div([a,b],[c,d]){
 const g=c*c+d*d;return [(a*c+b*d)/g,(b*c-a*d)/g];
}
function model(k,params,measured=null){
 const {T}=cfg[k],hi=.5/T,lo=hi*1e-5;
 const [R,C,H,lag]=params,r=R*1e3,c=C*1e-9,h=H*1e-9;
 function point(f){
  const w=2*pi*f,theta=w*(lag+.5)*T;
  const [u,v]=div([1,w*r*c],[-w*w*r*c*h,w*(c+h)]);
  const [a,b]=mul([1e4+u,v],[1e-5,f/1e7]);
  const gain=div([u,v],[1e4+a,b]);
  const P=k==='regulation'?div([1,w*.005*14e-6],[-w*w*14e-6*6e-6,w*14e-6]):
          k==='exchange'?div([1,0],[.15,w*.001]):div([1,0],[.1,w*80e-6]);
  const [x,y]=mul(mul(P,gain),[Math.cos(theta),-Math.sin(theta)]);
  const send=div([1,0],[1+x,y]);
  return {f,db:20*Math.log10(Math.hypot(x,y)),phase:Math.atan2(y,x)*180/pi,send,ret:[send[0]-1,send[1]]};
 }
 const curve=[],pm=[],gm=[];
 for(let i=0;i<=1200;i++){
  const f=hi*10**(i/240-5),last=curve[i-1];
  const p=measured?{f,db:measured[i][0],phase:measured[i][1]}:point(f);
  if(last){
   p.phase+=360*Math.round((last.phase-p.phase)/360);
   for(const [field,base,arr] of [['db',0,pm],['phase',-180,gm]]){
    if((p[field]>base)===(last[field]>base))continue;
    const t=(base-last[field])/(p[field]-last[field]);
    const m={f:last.f*(f/last.f)**t,db:last.db+t*(p.db-last.db),phase:last.phase+t*(p.phase-last.phase)};
    m.margin=arr===pm?180+m.phase:-m.db;arr.push(m);
   }
  }
  curve.push(p);
 }
 return {curve,pm,gm,P:pm[0],G:gm[0],hi,lo,point,fz:1/(2*pi*r*c),fp:(c+h)/(2*pi*r*c*h)};
}
function asc(template,values){
 let s=template.replace('lag=1','lag='+values[3]).replace('Compensated','Interactive');
 ['Rz','Cz','Cp'].forEach((name,i)=>{
  const token='SYMATTR InstName '+name+'\nSYMATTR Value ';
  const a=s.indexOf(token)+token.length;
  s=s.slice(0,a)+values[i]+(i?'n':'k')+s.slice(s.indexOf('\n',a));
 });
 return s.replaceAll('\n','\r\n');
}
window.injectionLab={cfg,model,asc};
function mount(el){
 const k=el.dataset.inject,d=cfg[k],data=window.injectionData,$=s=>el.querySelector(s);
 const orig=model(k,d.start,data.initial.ac);
 const fields=['Rz / kΩ','Cz / nF','Cp / nF','额外延迟 / 拍'];
 const buttons=(a,b)=>'<button type="button" class="'+a+'">'+b+'</button>';
 const root=$('.ij-work');
 root.innerHTML='<div class="bd-tools">'+fields.map((s,i)=>{
  const a=Math.min(d.start[i],d.end[i]),b=Math.max(d.start[i],d.end[i]);
  return '<label>'+s+'<input aria-label="'+s+'" type="number" min="'+(i===3?0:a*.4)+'" max="'+(i===3?1:b*3)+'" step="'+(i===3?'1':'any')+'"></label>';
 }).join('')+'</div><div class="bd-bar">'+buttons('ij-first','初始网络')+buttons('ij-best','整定网络')+buttons('ij-tol','整定值的Cp增加20%')+buttons('ij-asc','导出当前原理图')+'</div>'+
 '<p class="ij-zero"></p><div class="bd-cards" aria-live="polite"></div><div class="bd-key"><span>当前计算</span><span>LTspice初始网络</span><label><input type="checkbox">全频段</label></div>'+
 '<div class="bd-chart ij-chart"></div><input class="ij-cursor" aria-label="注入频率" type="range" min="0" max="2000">'+
 '<div class="bd-bar"><output class="bd-read"></output>'+buttons('ij-p','定位0dB')+buttons('ij-g','定位−180°')+'</div><p class="ij-probe"></p>';
 const inputs=[...root.querySelectorAll('input[type=number]')],chart=$('.ij-chart'),cursor=$('.ij-cursor');
 let current,graph,focus='P',freq,values;
 const complex=z=>fmt(z[0],5)+(z[1]<0?' − j':' + j')+fmt(Math.abs(z[1]),5);
 function seek(f){
  freq=Math.min(graph.hi,Math.max(graph.lo,f));
  const x=graph.placed(freq),p=current.point(freq);
  const ref=current.curve[Math.min(1200,Math.max(0,Math.round(240*Math.log10(freq/current.lo))))];
  p.phase+=360*Math.round((ref.phase-p.phase)/360);
  chart.querySelectorAll('.needle').forEach(n=>{n.setAttribute('x1',x);n.setAttribute('x2',x)});
  cursor.value=(x-graph.l)*2000/(graph.r-graph.l);
  $('.bd-read').textContent=hz(freq)+'　'+fmt(p.db,3)+'dB　'+fmt(p.phase,3)+'°';
  $('.ij-probe').textContent='单位交流注入下，V(send)＝'+complex(p.send)+'V，V(ret)＝'+complex(p.ret)+'V。两者相减应为1＋j0V。';
 }
 function draw(){
  if(!current||!chart.clientWidth)return;
  graph=window.bodeLab.plot(current,orig,chart.clientWidth,$('.bd-key input').checked);
  chart.innerHTML=graph.svg;
  chart.querySelector('svg').setAttribute('aria-label','补偿网络幅相响应。实线为当前计算，虚线为LTspice初始网络');
  seek(current[focus]?.f??freq??Math.sqrt(graph.hi*graph.lo));
 }
 function update(){
  const valid=inputs.every(n=>n.value!==''&&n.checkValidity());
  $('.ij-asc').disabled=!valid;
  if(!valid){
   $('.ij-zero').textContent='请按输入框的上下限调整。图中保留上一次有效值。';return;
  }
  values=inputs.map(n=>n.valueAsNumber);current=model(k,values);
  const {P,G,fz,fp}=current;
  const card=(a,b,c)=>'<div>'+a+'<strong>'+b+'</strong>'+c+'</div>';
  $('.bd-cards').innerHTML=card('相位裕度',P?fmt(P.margin)+'°':'未交越',P?hz(P.f):'扫频范围内')+
   card('增益裕度',G?fmt(G.margin)+'dB':'未交越',G?hz(G.f):'扫频范围内')+
   card('整定判据',P&&G?(P.margin>=45&&G.margin>=10?'满足':'需调整'):'查频段','本例目标45°与10dB');
  $('.ij-zero').textContent='补偿零点为'+hz(fz)+'，高频极点为'+hz(fp)+'。'+
    (P&&P.margin<0?'相位裕度为负，回到阶跃响应检查增长趋势。':'改变Rz时还会移动零点。尝试固定Rz，只增加Cp。');
  $('.ij-p').disabled=!P;$('.ij-g').disabled=!G;draw();
 }
 function set(v){inputs.forEach((n,i)=>n.value=v[i]);focus='P';update()}
 inputs.forEach(n=>{n.oninput=update;n.title='范围 '+fmt(+n.min,7)+'～'+fmt(+n.max,7)});
 $('.ij-first').onclick=()=>set(d.start);$('.ij-best').onclick=()=>set(d.end);
 $('.ij-tol').onclick=()=>set(d.end.map((n,i)=>i===2?+((n*1.2).toPrecision(8)):n));
 $('.bd-key input').onchange=draw;
 for(const [selector,which] of [['.ij-p','P'],['.ij-g','G']])$(selector).onclick=()=>{focus=which;draw()};
 cursor.oninput=()=>{focus='';seek(graph.rev(graph.l+cursor.value*(graph.r-graph.l)/2000))};
 chart.onclick=e=>{focus='';const svg=chart.querySelector('svg'),b=svg.getBoundingClientRect();seek(graph.rev((e.clientX-b.left)*svg.viewBox.baseVal.width/b.width))};
 $('.ij-asc').onclick=()=>{
  const a=document.createElement('a');a.download=k+'-custom.asc';
  a.href=URL.createObjectURL(new Blob([asc(data.template,values)],{type:'application/octet-stream'}));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000);
 };
 const pick=$('.ij-tone');
 pick.innerHTML=data.tone.map(([n,f],i)=>'<option value="'+i+'">第'+n+'格 · '+hz(f)+'</option>').join('');
 pick.value=k==='exchange'?'2':'4';
 pick.onchange=()=>{
  const [n,f,a,b,c,e,db,angle,err,delta]=data.tone[pick.value];
  $('.ij-meters').textContent='送入相量为'+complex([a,b])+'V，返回相量为'+complex([c,e])+'V。相除并取负得到'+fmt(db,4)+'dB、'+fmt(angle,4)+'°。相对离散理论的差为'+fmt(err,5)+'dB和'+fmt(delta,5)+'°。';
 };
 pick.onchange();
 const step=$('.ij-step'),at=$('.ij-time');
 function sample(){
  const i=+at.value;
  const read=v=>fmt(v.step[i]*d.factor,5)+d.unit;
  $('.ij-step-read').textContent=fmt(i*.1*d.T*d.scale,4)+d.time+'　初始网络'+read(data.initial)+'　整定网络'+read(data.rc);
  const mark=step.querySelector('.needle');
  if(mark)for(const n of ['x1','x2'])mark.setAttribute(n,49+(step.clientWidth-60)*i/2000);
 }
 function trace(){
  const w=step.clientWidth;if(!w)return;
  const both=[data.initial.step,data.rc.step],low=Math.min(...both.flat()),high=Math.max(...both.flat());
  const X=i=>49+(w-60)*i/2000,Y=y=>20+146*(high-y)/(high-low);
  let s='<svg viewBox="0 0 '+w+' 210" role="img" aria-label="LTspice初始和整定网络阶跃波形">';
  for(let i=0;i<=4;i++){
   const y=low+(high-low)*i/4;
   s+='<line class="grid" x1="49" x2="'+(w-11)+'" y1="'+Y(y)+'" y2="'+Y(y)+'"/><text text-anchor="end" x="43" y="'+(Y(y)+4)+'">'+fmt(y*d.factor,3)+'</text>';
   s+='<text x="'+X(i*500)+'" y="185" text-anchor="'+(i===4?'end':'middle')+'">'+fmt(i*50*d.T*d.scale,2)+'</text>';
  }
  s+='<text x="8" y="12">'+d.unit+'</text><text x="'+w/2+'" y="205">时间 / '+d.time+'</text>';
  both.forEach((a,j)=>s+='<path class="'+(j?'actual':'other')+'" d="'+a.map((y,i)=>(i?'L':'M')+fmt(X(i))+','+fmt(Y(y))).join('')+'"/>');
  step.innerHTML=s+'<line class="needle" y1="20" y2="166"/></svg>';sample();
 }
 step.onclick=e=>{at.value=(e.clientX-step.getBoundingClientRect().left-49)*2000/(step.clientWidth-60);sample()};
 at.oninput=sample;
 set(d.end);sample();
 const resize=new ResizeObserver(()=>{draw();trace()});resize.observe(el);
 el.addEventListener('toggle',()=>{draw();trace()},true);
}
document.querySelectorAll('[data-inject]').forEach(mount);
})();

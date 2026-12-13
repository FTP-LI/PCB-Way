// Sample-to-sample loop gain. Arrays hold ascending powers of q = z^-1.
(() => {
'use strict';
const pi=Math.PI,deg=180/pi;
const sum=(a,b)=>Array.from({length:Math.max(a.length,b.length)},(_,i)=>(a[i]??0)+(b[i]??0));
const mul=(a,b)=>a.reduce((s,x,i)=>sum(s,[...Array(i).fill(0),...b.map(y=>x*y)]),[]);
const scale=(a,x)=>a.map(y=>x*y);
function div([a,b],[c,d]){const r=c*c+d*d;return [(a*c+b*d)/r,(b*c-a*d)/r]}
function times([a,b],[c,d]){return [a*c-b*d,a*d+b*c]}
function value(poly,z){return poly.reduceRight((s,x)=>sum(times(s,z),[x,0]),[0,0])}
// Simultaneous iteration for the roots of z^n(D(1/z)+N(1/z)).
function poles(coef){
 const n=coef.length-1;
 let roots=Array.from({length:n},(_,i)=>[1.2*Math.cos((i+.19)*2*pi/n),1.2*Math.sin((i+.19)*2*pi/n)]);
 const desc=coef.slice().reverse();
 for(let step=0;step<120;step++){
   let delta=0;
   roots=roots.map((r,j)=>{
     const denom=roots.reduce((w,p,i)=>i===j?w:times(w,[r[0]-p[0],r[1]-p[1]]),[1,0]);
     const e=div(value(desc,r),denom);
     delta=Math.max(delta,Math.hypot(...e));
     return [r[0]-e[0],r[1]-e[1]];
   });
   if(delta<2e-12)break;
 }
 return roots;
}
// Integrate exp([A B;0 0]T). The third column gives the exact held-input map.
function hold(R,L,C,T){
 const I=[1,0,0,0,1,0,0,0,1],K=[-R/L,-1/L,1/L,1/C,0,0,0,0,0];
 let term=I,m=I;
 for(let n=1;n<=22;n++){
   term=m.map((_,i)=>{
     const r=i-i%3,c=i%3;
     return (term[r]*K[c]+term[r+1]*K[c+3]+term[r+2]*K[c+6])*T/n;
   });
   m=sum(m,term);
 }
 return m;
}
function loop(key,x,mode='inner',lag=null){
 const v=x.values;
 let T,kp,ki,num,den,h=0,port=0,region='',info={};
 const delay=lag??v[key==='exchange'?5:4],q=delay?[0,1]:[1];
 if(key==='regulation'){
   T=1/700000;kp=v[2];ki=v[3];
   const R=.105,L=22e-6,G=L/6e-6,r=.005;
   const [a,b,u,c,d,w]=hold(R,L,v[1]*1e-6,T);
   const A=a+u*(R-G),B=b+u,C=c+w*(R-G),D=d+w;
   den=[1,-A-D,A*D-B*C];
   num=mul(q,[0,G*(r*u+w),G*(r*(B*w-D*u)+C*u-A*w)]);
   info={A,B,C,D,u,w};
 }else if(key==='exchange'){
   T=.001;kp=.001*v[6];ki=.15*v[6];
   const r=v[1]/1000;
   const [a,,u,c,,w]=hold(.1+r,.001,v[0],T);
   if(mode!=='inner'){
     const charge=mode==='charge',P=charge?v[3]:-v[2];
     port=x.y[0][charge?640:200];
     const target=P/Math.max(5,port),cap=8*(v[4]-port);
     const taper=charge&&cap>0&&cap<Math.min(target,16);
     const free=target>-24&&target<16&&(!charge||target<cap)&&port>5;
     h=taper?8:free?P/(port*port):0;
     region=taper?'限压斜坡':free?'恒功率':'目标钳位';
   }
   // Vcell feedforward cancels column two except the storage pole at z=1.
   // When h=0, remove this unobservable mode from the current-loop transfer.
   den=[1,-a];num=mul(q,[0,u]);
   if(h!==0){
     num=sum(mul(num,[1,-1]),scale([0,r*u+w,c*u-a*w-r*u],h));
     den=mul(den,[1,-1]);
   }
   info={a,c,u,w};
 }else{
   T=.000125;kp=1e-4*v[2];ki=.1*v[2];
   const a=Math.exp(-.1*T/(v[3]*1e-6));
   den=[1,-a];num=mul(q,[0,(1-a)/.1]);info={a};
 }
 const N=mul(num,[kp,ki*T-kp]),D=mul(den,[1,-1]);
 const roots=poles(sum(N,D)),rho=Math.max(...roots.map(r=>Math.hypot(...r)));
 const hi=.5/T,lo=hi*1e-5;
 function point(f){
   const t=2*pi*f*T,z=[Math.cos(t),-Math.sin(t)];
   const [r,i]=div(value(N,z),value(D,z));
   return {f,r,i,db:20*Math.log10(Math.hypot(r,i)),phase:deg*Math.atan2(i,r)};
 }
 const pm=[],gm=[],curve=[];
 function bisect(a,b,prop){
   for(let n=0;n<45;n++){
     const m=point((a.f+b.f)/2);
     if((a[prop]>0)===(m[prop]>0))a=m;else b=m;
   }
   const p=point((a.f+b.f)/2);
   p.phase+=360*Math.round((b.phase-p.phase)/360);
   return p;
 }
 let last;
 for(let j=0;j<=1000;j++){
   const p=point(hi*10**(j/200-5));
   if(last){
     p.phase+=360*Math.round((last.phase-p.phase)/360);
     if((last.db>0)!==(p.db>0)){
       const u=bisect(last,p,'db');
       u.phase+=360*Math.round((last.phase-u.phase)/360);
       pm.push({...u,margin:deg*Math.atan2(-u.i,-u.r)});
     }
     if((last.i>0)!==(p.i>0)&&(j<1000||Math.abs(p.i)>1e-9*Math.abs(p.r))){
       const u=bisect(last,p,'i');
       if(u.r<0)gm.push({...u,phase:180+360*Math.round((last.phase-180)/360),margin:-u.db});
     }
   }
   curve.push(p);last=p;
 }
 if(last.r<0&&Math.abs(last.i)<1e-9*Math.abs(last.r))gm.push({...last,edge:true,margin:-last.db});
 const closest=arr=>arr.slice().sort((a,b)=>Math.abs(a.margin)-Math.abs(b.margin))[0];
 return {key,N,D,T,kp,ki,delay,h,region,mode,port,info,roots,rho,curve,pm,gm,P:closest(pm),G:closest(gm),hi,lo,point,values:v.map((n,j)=>j===(key==='exchange'?5:4)?delay:n)};
}
function deck(m){
 const b=['PCB-Way | '+m.key+' | discrete return ratio | '+m.mode,
 '* inputs '+m.values.join(' ')+' | delay '+m.delay+' | h '+m.h,
 '* Plot V(num)/V(den). Each terminated line implements one sample of delay.',
 '.param Ts='+m.T,'Vtest x0 0 AC 1'];
 const n=Math.max(m.N.length,m.D.length);
 for(let i=1;i<n;i++){
   b.push('E'+i+' a'+i+' 0 x'+(i-1)+' 0 1','T'+i+' a'+i+' 0 x'+i+' 0 Z0=1 TD={Ts}','R'+i+' x'+i+' 0 1');
 }
 for(const [name,poly] of [['num',m.N],['den',m.D]]){
   const expr=poly.map((x,i)=>'('+x.toPrecision(16)+')*V(x'+i+')').join('+');
   b.push('B'+name+' '+name+' 0 V='+expr);
 }
 b.push('.ac dec 200 '+m.lo+' '+m.hi,'.end','');
 return b.join('\n');
}
const fmt=(v,n=2)=>Number(v.toFixed(n)).toString(),hz=f=>f>=1000?fmt(f/1000,3)+'k':fmt(f,f<1?4:2);
function plot(m,alt,width,full){
 const W=Math.max(235,width),l=43,r=W-14,H=108;
 const crossings=[m,alt].flatMap(s=>[s.P?.f,s.G?.f]).filter(Boolean);
 const lo=full||!crossings.length?m.lo:Math.max(m.lo,.32*Math.min(...crossings));
 const hi=full||!crossings.length?m.hi:Math.min(m.hi,1.6*Math.max(...crossings));
 const log=Math.log(hi/lo),placed=f=>l+(r-l)*Math.log(f/lo)/log;
 const rev=x=>lo*Math.exp((x-l)*log/(r-l));
 let svg='<svg viewBox="0 0 '+W+' 318" role="img" aria-label="开环幅值和相位随频率的变化，实线为当前设置，虚线为另一种延迟">';
 const line=(a,b,c,d,cls='grid')=>'<line class="'+cls+'" x1="'+a+'" y1="'+b+'" x2="'+c+'" y2="'+d+'"/>';
 const label=(x,y,v,anchor='end')=>'<text text-anchor="'+anchor+'" x="'+x+'" y="'+y+'">'+v+'</text>';
 const ticks=full?[0,1,2,3,4,5].filter(i=>W>380||i%2===0||i===5).map(i=>lo*10**i):Array.from({length:W>460?6:4},(_,j)=>rev(l+(r-l)*j/(W>460?5:3)));
 ticks.forEach((f,j)=>{
   const x=placed(f);
   svg+=line(x,23,x,280)+label(x,299,hz(f),j===0?'start':j===ticks.length-1?'end':'middle');
 });
 svg+=label((l+r)/2,315,'频率 / Hz · 对数轴','middle');
 const traces=[alt,m].map(a=>a.curve.filter(p=>p.f>=lo*.999999&&p.f<=hi*1.000001));
 for(const field of ['db','phase']){
   const db=field==='db',top=db?23:172,ref=db?0:-180;
   const all=traces.flat().map(p=>p[field]).concat(ref);
   const unit=db?5:30,step=Math.ceil((Math.max(...all)-Math.min(...all))/(4*unit))*unit||unit;
   const high=Math.ceil(Math.max(...all)/step)*step,low=Math.floor(Math.min(...all)/step)*step;
   const Y=v=>top+H*(high-v)/(high-low||1);
   svg+=label(l,top-8,db?'幅值 / dB':'相位 / °','start');
   for(let y=low;y<=high;y+=step)svg+=line(l,Y(y),r,Y(y))+label(l-7,Y(y)+4,y);
   svg+=line(l,Y(ref),r,Y(ref),'limit');
   traces.forEach((pts,i)=>{svg+='<path class="'+(i?'actual':'other')+'" d="'+pts.map((p,j)=>(j?'L':'M')+fmt(placed(p.f))+','+fmt(Y(p[field]))).join('')+'"/>'});
   for(const p of [...m.pm,...m.gm])if(p.f>=lo&&p.f<=hi)
     svg+='<circle cx="'+placed(p.f)+'" cy="'+Y(p[field])+'" r="3.5"/>';
   svg+=line(l,top,l,top+H,'needle');
 }
 return {svg:svg+'</svg>',placed,rev,l,r,lo,hi};
}
function mount(el,key,d,set){
 if(!el)return;
 const cap=key==='exchange',fields=cap?[6,5]:key==='dq'?[2,3,4]:[1,2,3,4];
 const $=sel=>el.querySelector(sel);
 const button=(c,t)=>'<button type="button" class="'+c+'">'+t+'</button>';
 el.innerHTML='<div class="bd-tools">'+(cap?'<label>反馈支路<select><option value="inner">固定电流指令</option><option value="discharge">100ms放电</option><option value="charge">320ms回充</option></select></label>':'')+
 fields.map(i=>'<label>'+d.controls[i][0]+' / '+d.controls[i][1]+'<output></output><input type="range" data-field="'+i+'" min="'+d.controls[i][4]+'" max="'+d.controls[i][5]+'" step="'+d.controls[i][6]+'"></label>').join('')+
 button('bd-reset','对照情景')+'</div><div class="bd-cards" aria-live="polite"></div><p class="bd-insight"></p>'+
 '<div class="bd-key"><span>当前</span><span>比较</span><label><input type="checkbox">全频段</label></div>'+
 '<div class="bd-chart"></div><input type="range" min="0" max="2000" step="1" aria-label="波特图频率游标" class="bd-cursor"><div class="bd-bar">'+
 '<output class="bd-read"></output>'+button('bd-p','定位0dB')+button('bd-g','定位−180°')+'</div>'+
 '<details><summary>复核交点、极点与多项式</summary><div class="bd-data"></div></details>'+
 '<div class="bd-bar">'+button('bd-ac','导出当前LTspice扫频网表')+button('bd-csv','导出当前频响CSV')+'</div>';
 let m,alt,x,graph,f,where='P',valid=false;
 const sliders=[...el.querySelectorAll('[data-field]')],chart=$('.bd-chart'),cursor=$('.bd-cursor'),full=$('.bd-key input');
 sliders.forEach(s=>s.oninput=()=>{const v=x.values.slice();v[+s.dataset.field]=+s.value;set(v)});
 $('.bd-reset').onclick=()=>{if(cap)$('select').value='inner';where='P';full.checked=false;set(d.controls.map(c=>c[3]))};
 function seek(freq){
   f=Math.min(graph.hi,Math.max(graph.lo,freq));
   const p=m.point(f),j=Math.max(0,Math.min(1000,Math.round(200*Math.log10(f/m.lo))));
   p.phase+=360*Math.round((m.curve[j].phase-p.phase)/360);
   const z=graph.placed(f);
   for(const n of chart.querySelectorAll('.needle')){n.setAttribute('x1',z);n.setAttribute('x2',z)}
   cursor.value=2000*(z-graph.l)/(graph.r-graph.l);
   $('.bd-read').textContent=hz(f)+'Hz　'+fmt(p.db,3)+'dB　'+fmt(p.phase,3)+'°';
 }
 function draw(){
   if(!m)return;
   graph=plot(m,alt,chart.clientWidth,full.checked);chart.innerHTML=graph.svg;
   seek(m[where]?.f??f??Math.sqrt(graph.lo*graph.hi));
 }
 cursor.oninput=()=>{where='';seek(graph.rev(graph.l+cursor.value*(graph.r-graph.l)/2000))};
 chart.onclick=e=>{const b=$('svg').getBoundingClientRect();where='';seek(graph.rev((e.clientX-b.left)*$('svg').viewBox.baseVal.width/b.width))};
 full.onchange=draw;
 for(const k of ['P','G'])$('.bd-'+k.toLowerCase()).onclick=()=>{where=k;seek(m[k].f)};
 const status=r=>Math.abs(r-1)<1e-7?'临界附近':r<1?'扰动衰减':'扰动放大';
 function update(data){
   x=data;valid=true;
   m=loop(key,x,$('select')?.value);alt=loop(key,x,m.mode,1-m.delay);
   sliders.forEach(s=>{s.value=x.values[s.dataset.field];s.previousElementSibling.value=s.value});
   for(const a of el.querySelectorAll('button,select,[data-field]'))a.disabled=false;
   const pm=p=>p?fmt(p.margin)+'°':'未交越',gm=p=>p?fmt(p.margin)+'dB':'未交越';
   const at=p=>p?hz(p.f)+'Hz'+(p.edge?' · 奈奎斯特频率':''):'本频段内';
   const card=(name,v,t)=>'<div>'+name+'<strong>'+v+'</strong>'+t+'</div>';
   $('.bd-cards').innerHTML=card('相位裕度 PM',pm(m.P),at(m.P))+card('增益裕度 GM',gm(m.G),at(m.G))+card('最大极点模 ρ',m.rho.toFixed(7),status(m.rho));
   const leading=m.roots.reduce((a,b)=>Math.hypot(...a)>Math.hypot(...b)?a:b);
   const pair=m.roots.filter(t=>t[1]>1e-7).sort((a,b)=>Math.hypot(...b)-Math.hypot(...a))[0];
   const resonance=pair?'共轭极点预测振铃频率'+hz(Math.atan2(pair[1],pair[0])/(2*pi*m.T))+'Hz，每拍幅值乘'+fmt(Math.hypot(...pair),6)+'。':'';
   const rise=m.rho>1&&Math.abs(leading[1])<1e-6&&leading[0]>0;
   $('.bd-insight').textContent=(m.region?m.region+'，端电压'+fmt(m.port,4)+'V，h='+fmt(m.h,5)+'A/V。':'')+
    '同一工作点切到'+alt.delay+'拍，PM为'+pm(alt.P)+'，GM为'+gm(alt.G)+'。'+resonance+
    (rise?'正实极点越过1，储能差异逐拍扩大。请与高频振铃分开判断。':m.rho>1?'检查越出单位圆的极点，再到上方瞬态图观察限幅。':m.P&&m.P.margin<30?'相位余量较小，检查阶跃后的连续峰值。':'用上方瞬态图核对响应速度和限幅。');
   $('.bd-key span').textContent='实线 · '+m.delay+'拍';
   $('.bd-key span+span').textContent='虚线 · '+alt.delay+'拍';
   $('.bd-p').disabled=!m.P;$('.bd-g').disabled=!m.G;
   const list=v=>v.map(z=>Number(z.toPrecision(10))).join(', ');
   $('.bd-data').innerHTML='<p>T='+fmt(m.T*1e6,5)+'µs，Kp='+fmt(m.kp,6)+'，Ki='+fmt(m.ki,6)+'。以下系数从q⁰开始排列。</p><code>N = ['+list(m.N)+']<br>D = ['+list(m.D)+']</code><p>闭环极点（实部，虚部）　'+m.roots.map(z=>'('+list(z)+')').join('、')+'</p>'+
   [...m.pm,...m.gm].map(p=>'<p>'+at(p)+'　'+fmt(p.db,4)+'dB，'+fmt(p.phase,4)+'°　'+(m.pm.includes(p)?'PM '+pm(p):'GM '+gm(p)+'，增益倍数'+fmt(10**(p.margin/20),4))+'</p>').join('');
   draw();
 }
 if(cap)$('select').onchange=()=>update(x);
 function save(ext,data){
   if(!valid)return;
   const a=document.createElement('a');a.download=key+'-'+m.mode+'-'+m.delay+'-ac.'+ext;
   a.href=URL.createObjectURL(new Blob([data],{type:'application/octet-stream'}));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000);
 }
 $('.bd-ac').onclick=()=>save('cir',deck(m));
 $('.bd-csv').onclick=()=>save('csv','Hz,real,imag,dB,phase_deg\n'+m.curve.map(p=>[p.f,p.r,p.i,p.db,p.phase].join(',')).join('\n'));
 const obs=new ResizeObserver(draw);obs.observe(chart);
 return {update,invalid(){valid=false;for(const a of el.querySelectorAll('button,select,[data-field]'))a.disabled=!a.matches('.bd-reset');$('.bd-insight').textContent='参数更新中或超出范围，保留上次有效读数。'},destroy(){obs.disconnect();el.replaceChildren()}};
}
window.bodeLab={loop,deck,mount,plot};
})();

// Times are in microseconds, except the gate (ns), energy and dq loops (ms).
// Each model returns a uniform grid plus a self-contained ngspice transient deck.
(() => {
const {min,max,sqrt,exp}=Math;
const limit=(x,a,b)=>min(b,max(a,x));
const f=x=>Number(x.toPrecision(12));
const ramp=(t,a,b)=>limit((t-a)/(b-a),0,1);
const pulse=(t,a,b,c,d)=>ramp(t,a,b)-ramp(t,c,d);
const configs={
 divider:[[5,30,.1],[0,1200,1]],
 buck:[[8,60,.1],[1,100,.5],[.5,35,.1]],
 storage:[[.05,5,.01],[1,80,.5],[1,900,1]],
 kelvin:[[0,1,.01],[.01,6,.01]],
 phase:[[.01,1.5,.01],[.5,15,.05]],
 gate:[[.5,50,.1],[1,60,.1]],
 bus:[[1,15,.1],[10,500,1]],
 foc:[[40,350,1],[1,300,1],[.05,10,.05]]
};
const loops={
 regulation:{label:'Buck闭环',stop:420,unit:'µs',n:1176,cursor:465,
  signals:[['输出端','V','v(out)'],['电感电流','A','i(L1)'],['占空比','%','v(duty)']],
  controls:[['负载增量','A',.2,.26,.03,.33,.005],['有效电容','µF',30.1,14,10,60,.1],['比例增益','A/V',5,5,1,8,.1],['积分增益','A/(V·s)',34000,34000,5000,65000,500],["反馈延迟","拍",0,1,0,1,1]]},
 exchange:{label:'双向充放电',stop:500,unit:'ms',n:1000,cursor:640,
  signals:[['接线端','V','v(port)'],['储能电压','V','v(cell)'],['充电为正','A','i(Lwire)'],['变换器平均电压','V','v(sw)']],
  controls:[['容量','F',1,1,.5,5,.05],['总串阻','mΩ',20,50,1,90,.5],['放电请求','W',84,140,10,180,1],['回充请求','W',126,60,10,180,1],['回充上限','V',21.5,21.5,20.5,23.5,.01],["电流反馈延迟","拍",0,1,0,1,1],["电流环带宽参数","rad/s",400,400,150,850,10]]},
 dq:{label:'FOC电流环',stop:12,unit:'ms',n:1152,cursor:180,
  signals:[['q轴目标','A','v(goal)'],['q轴反馈','A','i(Lq)'],['d轴反馈','A','i(Ld)'],['q轴电压','V','v(q)']],
  controls:[['目标电流','A',6,10,1,12,.1],['母线电压','V',24,12,8,36,.5],['带宽参数','rad/s',1800,6500,400,7500,50],['实际相电感','µH',100,80,60,260,1],['采样延迟','拍',0,1,0,1,1]]}
};
function config(k){
 if(loops[k])return {...loops[k],key:k};
 const d=window.spiceRuns[k];
 return {...d,key:k,controls:d.controls.map(([name,unit,vals],j)=>[name,unit,vals[d.ref[j]],vals[d.test[j]],...configs[k][j]])};
}
function rk(x,t,h,rate){
 const add=(a,b)=>x.map((v,j)=>v+a*b[j]);
 const p=rate(t,x),q=rate(t+h/2,add(h/2,p)),r=rate(t+h/2,add(h/2,q)),s=rate(t+h,add(h,r));
 return x.map((v,j)=>v+h*(p[j]+2*q[j]+2*r[j]+s[j])/6);
}
// Two non-overlapping switches form an edge-triggered memory. A samples next
// states from the previous B bank, then B publishes them together. No JS drives.
function sampled(period, registers, eq){
 const lines=[
  '.options method=gear reltol=0.000001',
  '.param Ts='+f(period)+' Ch={Ts*1e-5}',
  'Va clkA 0 PULSE(0 1 {Ts*.9995} {Ts*1e-5} {Ts*1e-5} {Ts*.0002} {Ts})',
  'Vb clkB 0 PULSE(0 1 {Ts*.9998} {Ts*1e-5} {Ts*1e-5} {Ts*.00016} {Ts})',

 ];
 for(const [name,expr,ic=0] of registers){
   lines.push('Bn'+name+' n'+name+' 0 V='+expr,
     'Ba'+name+' 0 a'+name+' I=v(clkA)*(v(n'+name+')-v(a'+name+'))',
     'Ca'+name+' a'+name+' 0 {Ch} IC='+ic,
     'Bb'+name+' 0 '+name+' I=v(clkB)*(v(a'+name+')-v('+name+'))',
     'Cb'+name+' '+name+' 0 {Ch} IC='+ic);
 }
 return eq+'\n'+lines.join('\n');
}
function simulate(d,values){
 const k=d.key,{stop,n,unit}=d,u={'µs':'u',ns:'n',ms:'m'}[unit];
 const y=d.signals.map(()=>[]),step=stop/n;
 const [a,b,c,e,g]=values;
 const emit=(...v)=>v.forEach((x,j)=>y[j].push(x));
 function walk(state,count,rate,read){
   const h=step/count;
   for(let i=0;i<=n;i++){
     const t=i*step;
     emit(...read(t,state));
     if(i<n)for(let j=0;j<count;j++)state=rk(state,t+j*h,h,rate);
   }
 }
 let body='',init=false,detail={};
 if(k==='divider'){
   const tau=(270+b)*.001*a/(1+a),vin=t=>22+2*ramp(t,.1,.11);
   walk([22/(1+a)],4,(t,[v])=>[(vin(t)/(1+a)-v)/tau],(t,[v])=>[vin(t),v]);
   body=`Vbus bus 0 PWL(0 22 100n 22 110n 24)
R6 bus pin ${a}k
R7 pin 0 1k
C1 pin 0 270p
${b?'Cextra pin 0 '+b+'p':'* No extra capacitance'}`;
 }else if(k==='gate'){
   walk([0,0],max(12,Math.ceil((a+2)/b)),(t,[v,i])=>[i/5.117,(10*ramp(t,20,25)-v-(a+2)*i)/b],(t,x)=>x);
   body=`Vdrive in 0 PWL(0 0 20n 0 25n 10)
Rout in ghs 2
R13 ghs x ${a}
Lloop x gate ${b}n
Ciss gate 0 5117p`;
 }else if(k==='bus'){
   const v0=3.3*.01/(a+.01);
   for(let j=0;j<=n;j++){
    const v=3.3-(3.3-v0)*exp(-max(0,step*j-.5)*1000/(a*b));emit(v,(3.3-v)/a);
   }
   body=`Vdd avdd 0 3.3
R14 avdd sda ${a}k
Cline sda 0 ${b}p
Vcmd cmd 0 PWL(0 3.3 0.49999u 3.3 0.5u 0)
Ssink sda 0 cmd 0 drain
.model drain SW(Ron=10 Roff=1e12 Vt=1.65 Vh=0)
Bsense ma 0 V=-1000*i(Vdd)`;
 }else if(k==='storage'||k==='kelvin'){
   const cap=k==='storage',s=cap?50:2,t=cap?120:4,r=cap?300:8,w=cap?370:10,peak=cap?7:8;
   for(let j=0;j<=n;j++){
    const x=step*j,i=peak*pulse(x,s,t,r,w),slope=peak*((x>s&&x<=t?1:0)-(x>r&&x<=w?1:0))/(t-s);
    if(cap){
      const area=x<=s?0:x<t?(x-s)*i/2:x<=r?peak*(x-(s+t)/2):x<w?peak*(r-(s+t)/2)+(peak+i)*(x-r)/2:peak*(r-s);
      const cell=21-area*1e-6/a;
      emit(cell-(b*i+c*slope)*.001,cell,i);
    }else emit((2+a)*i+b*slope,2*i);
   }
   init=cap;
   body=cap?`Cstore cell 0 ${a} IC=21
Resr cell mid ${b}m
Lwire mid port ${c}n IC=0
Iextra port 0 PWL(0 0 50u 0 120u 7 300u 7 370u 0)`:
`Idrive 0 tap PWL(0 0 2u 0 4u 8 8u 8 10u 0)
Lpick tap lead ${b}n
${a?'Rshared lead shunt '+a+'m':'Vkelvin lead shunt 0'}
R5 shunt 0 2m
Eprobe diffmv 0 tap 0 1000
Eshunt ideal 0 shunt 0 1000`;
 }else if(k==='phase'){
   const cur=t=>6*pulse(t,.5,1,3.5,4);
   // Use the midpoint to select the derivative on each linear ramp.
   let x=[1.65,1.65];
   for(let i=0;i<=n;i++){
     const t=i*step;emit(...x,cur(t));
     const slope=(cur(t+step)-cur(t))/step;
     x=rk(x,t,step,(z,[v,p])=>[(1.65+.05*(cur(z)+a*slope)-v)/.39788736,(v-p)/(.1*b)]);
   }
   body=`Iphase 0 tap PWL(0 0 0.5u 0 1u 6 3.5u 6 4u 0)
Lpick tap sh ${a}n
R24 sh 0 1m
Vzero ref 0 1.65
Eg gain ref tap 0 50
Rbw gain pole 1k
Cbw pole 0 397.88736p
Ebuf amp 0 pole 0 1
R35 amp pin 100
C29 pin 0 ${b}n`;
 }else if(k==='buck'){
   init=true;
   const T=10/7,on=T*3.67/24.35,iv=.2-20.68*on/44;
   function dynamics(t,[i,v]){
     const z=t%T,sw=-.35+24.35*pulse(z,0,.005,on,on+.005);
     const ic=i-.2-.2*ramp(t,5.7,5.8),slope=t>5.7000000001&&t<=5.8000000001?2:0;
     const di=(sw-.1*i-v-b*.001*ic+c*.001*slope)/(22+c*.001);
     return [di,ic/a,v+b*.001*ic+c*.001*(di-slope)];
   }
   walk([iv,3.3],12,dynamics,(t,x)=>[dynamics(t,x)[2],...x]);
   body=`Vsw sw 0 PULSE(-0.35 24 0 5n 5n ${f(on-.005)}u ${f(T)}u)
L1 sw x 22u IC=${f(iv)}
Rdc x out 0.1
Iload out 0 PWL(0 0.2 5.7u 0.2 5.8u 0.4)
Lesl out y ${c}n IC=${f(iv-.2)}
Resr y core ${b}m
Cbank core 0 ${a}u IC=3.3`;
 }else if(k==='foc'){
   const T=125/3,ds=[.5,.6,.4],v=t=>ds.map(d=>24*pulse(t%T,T*(1-d)/2-.01,T*(1-d)/2+.01,T*(1+d)/2-.01,T*(1+d)/2+.01));
   walk([0,0],20,(t,x)=>{
     const [va,vb,vc]=v(t),neutral=(va+vb+vc)/3;
     return [vb,vc].map((p,j)=>(p-neutral-(.1+b*.001)*x[j])/(a+c));
   },(t,[ib,ic])=>[v(t)[1]-v(t)[2],ib,ic,(ib-ic)/sqrt(3)]);
   body=ds.map((d,j)=>{
     const p='abc'[j];
     return `V${p} ${p} 0 PULSE(0 24 ${f((1-d)*T/2-.01)}u 20n 20n ${f(d*T-.02)}u ${f(T)}u)
Rw${p} ${p} x${p} ${b}m
Lw${p} x${p} y${p} ${c}u
R${p} y${p} z${p} 0.1
L${p} z${p} star ${a}u`;
   }).join('\n')+'\nBpark iq 0 V=(i(Lb)-i(Lc))/sqrt(3)';
 }else if(k==='regulation'){
   const dt=10/7,load=t=>.2+a*pulse(t,150,151,280,281);
   let z=0,x=[.2,3.3],drive=3.32,prev=3.3,clips=0;
   for(let i=0;i<=n;i++){
    const t=i*step,[il,vc]=x,v=vc+.005*(il-load(t));
    if(i%4===0){
     const err=3.3-(g?prev:v),raw=.2+c*err+z,command=limit(raw,0,.6);
     prev=v;
     z+=(e*err+(command-raw)/.00002)*dt*1e-6;
     if(raw!==command)clips++;
     drive=limit(v+.1*il+22*(command-il)/6,-.35,24);
    }
    emit(v,il,100*(drive+.35)/24.35);
    x=rk(x,t,step,(time,[i,u])=>[(drive-.1*i-u-.005*(i-load(time)))/22,(i-load(time))/b]);
   }
   detail={clips};init=true;
   body=sampled(dt*1e-6,[
     ['old','v(out)',3.3],
     ['mem','v(mem)+{Ts}*({ig}*v(err)+(v(cmd)-v(raw))/20u)'],
     ['hold','min(24,max(-0.35,v(out)+0.1*v(il)+22/6*(v(cmd)-v(il))))',3.32]
   ],`.param loadstep=${a} cval=${b}u pg=${c} ig=${e} lag=${g}
Berr err 0 V=3.3-((1-{lag})*v(out)+{lag}*v(old))
Braw raw 0 V=0.2+{pg}*v(err)+v(mem)
Bcmd cmd 0 V=min(0.6,max(0,v(raw)))
Bduty duty 0 V=100*(v(hold)+0.35)/24.35
Eavg sw 0 hold 0 1
L1 sw x 22u IC=0.2
Vsense x xx 0
Hread il 0 Vsense 1
Rdc xx out 0.1
Iload out 0 PWL(0 0.2 150u 0.2 151u {0.2+loadstep} 280u {0.2+loadstep} 281u 0.2)
Resr out mid 5m
Cbank mid 0 {cval} IC=3.3`);
 }else if(k==='exchange'){
   const dt=.001,lag=values[5],w=values[6],kp=.001*w,ki=.15*w,r=b*.001;
   let x=[0,21],z=0,old=0,drive=21,cut=false;
   for(let j=0;j<=n;j++){
    const t=step*j,[i,v]=x,port=v+i*r;
    if(j%2===0){
     const request=t>=25&&t<215?-c:t>=250&&t<460?e:0;
     const ceiling=max(0,8*(g-port)),demand=request/max(5,port);
     if(demand>ceiling)cut=true;
     const target=limit(demand,-24,min(16,ceiling));
     const err=target-(lag?old:i);old=i;
     const raw=port-r*i+kp*err+z;
     drive=limit(raw,0,30);
     z+=dt*(ki*err+(drive-raw)/.003);
    }
    emit(port,v,i,drive);
    x=rk(x,t,step,(time,[ii,vv])=>[drive-vv-(r+.1)*ii,ii*.001/a]);
   }
   detail={cut,kp,ki};init=true;
   body=sampled(dt,[
     ['old','v(il)'],
     ['mem','v(mem)+{Ts}*(0.15*{bw}*v(err)+(v(cmd)-v(raw))/3m)'],
     ['hold','v(cmd)',21]
   ],`.param capval=${a} rcap=${b}m pd=${c} pc=${e} vmax=${g} lag=${lag} bw=${w}
Vrequest req 0 PWL(0 0 24.999m 0 24.9992m {-pd} 214.999m {-pd} 214.9992m 0 249.999m 0 249.9992m {pc} 459.999m {pc} 459.9992m 0)
Bref ref 0 V=max(-24,min(16,min(v(req)/max(5,v(port)),max(0,8*({vmax}-v(port))))))
Berr err 0 V=v(ref)-((1-{lag})*v(il)+{lag}*v(old))
Braw raw 0 V=v(port)-{rcap}*v(il)+0.001*{bw}*v(err)+v(mem)
Bcmd cmd 0 V=max(0,min(30,v(raw)))
Eavg sw 0 hold 0 1
Lwire sw x 1m IC=0
Vsense x xx 0
Hread il 0 Vsense 1
Rpath xx port 0.1
Resr port cell {rcap}
Cstore cell 0 {capval} IC=21`);
 }else if(k==='dq'){
   const kp=.0001*c,ki=.1*c,rail=.8*b/sqrt(3);
   let id=0,iq=0,zd=0,zq=0,prevD=0,prevQ=0,vd=0,vq=0,goal=0,clips=0;
   const decay=exp(-step*100/e);
   for(let j=0;j<=n;j++){
    if(j%12===0){
     goal=j<96?0:j<672?a:-.5*a;
     const ed=-(g?prevD:id),eq=goal-(g?prevQ:iq);
     prevD=id;prevQ=iq;
     vd=zd+kp*ed;vq=zq+kp*eq;
     const mag=Math.hypot(vd,vq);
     if(mag>rail){
       vd*=rail/mag;vq*=rail/mag;zd*=.99;zq*=.99;clips++;
     }else{zd+=ki*ed*.000125;zq+=ki*eq*.000125}
    }
    emit(goal,iq,id,vq);
    const disturb=j>=288&&j<384?.5:0;
    id=id*decay+(vd+disturb)*10*(1-decay);iq=iq*decay+vq*10*(1-decay);
   }
   init=true;detail={clips,rail,kp,ki};
   const regs=[],axes=[];
   for(const p of ['q','d']){
    regs.push(['old'+p,'v(i'+p+')'],
      ['z'+p,'(v(mag)>{rail})?0.99*v(z'+p+'):v(z'+p+')+0.1*{bw}*{Ts}*v(err'+p+')'],
      ['h'+p,'v(raw'+p+')*v(scale)']);
    axes.push(`Be${p} err${p} 0 V=${p==='q'?'v(goal)':'0'}-((1-{lag})*v(i${p})+{lag}*v(old${p}))
Br${p} raw${p} 0 V=0.0001*{bw}*v(err${p})+v(z${p})
E${p} ${p} 0 h${p} 0 1
R${p} ${p==='d'?'src':'q'} x${p} 0.1
L${p} x${p} y${p} {lph} IC=0
Vs${p} y${p} 0 0
H${p} i${p} 0 Vs${p} 1`);
   }
   body=sampled(.000125,regs,`.param amp=${a} busval=${b} bw=${c} lph=${e}u lag=${g}
.param rail={0.8*busval/sqrt(3)}
Vref goal 0 PWL(0 0 0.99988m 0 0.9999m {amp} 6.99988m {amp} 6.9999m {-0.5*amp})
Vdist src d PWL(0 0 2.999999m 0 3m .5 3.999999m .5 4m 0)
Bmag mag 0 V=sqrt(v(rawd)*v(rawd)+v(rawq)*v(rawq)+1e-20)
Bscale scale 0 V=min(1,{rail}/v(mag))
${axes.join('\n')}`);
 }
 if(y.some(row=>row.length!==n+1||!row.every(Number.isFinite)))throw Error('参数超出可解范围');
 const h=f(step/(k==="exchange"?12:4))+u;
 const deck=`PCB-Way / ${k} / ${loops[k]?'sampled feedback':'transient'}
* inputs ${values.join(' ')}
${body}
.control
set wr_singlescale
set wr_vecnames
set numdgt=12
tran ${f(step/4)}${u} ${stop}${u} 0 ${h}${init?' uic':''}
wrdata wave.dat ${d.signals.map(s=>s[2]).join(' ')}
quit
.endc
.end
`;
 return {values,deck,y,detail};
}
function resample(d,wave){
 const rows=wave.trim().split(/\r?\n/).slice(1).map(l=>l.trim().split(/\s+/).map(Number));
 const end=d.stop*({ns:1e-9,'µs':1e-6,ms:.001}[d.unit]);
 if(!rows.length||Math.abs(rows.at(-1)[0]-end)>end*1e-6||rows.some(r=>r.length!==d.signals.length+1||!r.every(Number.isFinite)))throw Error('波形长度或列数不匹配');
 let j=0;
 const out=d.signals.map(()=>[]);
 for(let i=0;i<=d.n;i++){
   const t=i*end/d.n;
   while(j+1<rows.length&&rows[j+1][0]<t)j++;
   const a=rows[j],b=rows[j+1]||a,w=b[0]===a[0]?0:limit((t-a[0])/(b[0]-a[0]),0,1);
   out.forEach((r,m)=>r.push(a[m+1]+(b[m+1]-a[m+1])*w));
 }
 return out;
}
window.circuitLab={config,simulate,resample};
})();
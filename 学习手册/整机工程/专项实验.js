(()=>{
'use strict';
const el=id=>document.getElementById(id), id=+el("lab").dataset.i, fmt=(v,n=2)=>Number(v).toFixed(n), points=(n,f)=>Array.from({length:n},(_,i)=>f(i)), series=(n,f)=>points(n,i=>[i,f(i)]),clip=(v,a,b)=>Math.max(a,Math.min(b,v));
if(location.protocol==="file:"){
 for(const link of document.querySelectorAll("[data-path]")){
 const a=document.createElement("a");a.href="../../资料归档/全书交互/第二轮工程调研/"+link.dataset.path.split("/").map(encodeURIComponent).join("/");a.textContent="本机原件";a.target="_blank";link.append(a);
 if(link.closest('.preview')){const v=document.createElement(a.href.endsWith(".png")?"img":"iframe");v.title=a.href.endsWith(".html")?"源文件对读":"作者原图";v.loading="lazy";link.closest("details").addEventListener("toggle",()=>{if(link.closest("details").open&&!v.hasAttribute("src"))v.src=a.href});link.append(v)}
 }
} else {document.querySelectorAll('.preview').forEach(v=>v.remove())}
const labs={
1:[[['跌落电压','V',4.5,6.5,.01,5.3],['跌落时长','ms',0,3000,1,1500],['上臂实际阻值','kΩ',18,22,.1,20]], [5.3,1501,20],(v,d,r)=>{
 let first=null,lock=null,reading=[],mark=[];
 for(let t=0;t<=3500;t+=500){
 let raw=Math.round((t<d?v:7.4)*10/(r+10)*4095/3.1),val=Math.floor(raw*3100/4095)*.003;
 if(lock===null){if(val<5.5){first??=t;if(t-first>1000)lock=t}else first=null}
 reading.push([t,val]);mark.push([t,5.5])}
 return [reading,mark,"时间/ms · 电池侧电压/V","采样换算","低电门槛", "首个读数"+fmt(reading[0][1],3)+"V，"+(lock===null?"观察期内未锁存":"在"+lock+"ms锁存")+"。", "节点电压按实际电阻计算，程序仍固定乘3。锁存后的点表示外部继续采样的推算值，程序本身会提前返回。",true]}],
2:[[['半位处理时间','µs',.2,8,.1,1],['额外开销','µs',0,300,5,30],['观察窗口','µs',100,2000,10,500]], [3,30,500],(h,o,w)=>{
 const time=240*h+o;return [series(16,i=>o+16*h*i),[[0,w],[15,w]],"已传字节 · 累计时长/µs","累计时间","窗口终点","总用时"+fmt(time,1)+"µs，余量"+fmt(w-time,1)+"µs。","等效位频率"+fmt(500/h,1)+"kHz。"+(time>w?"窗口容不下整次读取。":"时间预算足够，仍需检查方向、片选和身份返回。")]}],
3:[[['整帧周期','ms',2,40,1,10],['每几次通知取一次','次',1,4,1,1]], [10,3],(period,k)=>{
 let m=[1,2],spare=3,copy=0,a=[],b=[];
 for(let j=0;j<8;j++){const other=1-j%2;[m[other],spare]=[spare,m[other]];if((j+1)%k===0)copy=spare;const t=(j+.5)*period;a.push([t,spare]);b.push([t,copy])}
 return [a,b,"半程通知时刻/ms · 内存块号（0为尚未复制）","备用块","计算区最近来源","8次通知，复制"+Math.floor(8/k)+"次。备用块顺序为"+a.map(p=>p[1]).join("、")+"。","块号只标识地址，同一块再次出现时，里面的帧可能已经更新。轮换间隔为"+period+"ms。",true]}],
4:[[['相对首条的偏移','B',-12,12,1,0],['请求长度','B',1,48,1,22],['长间隔门槛','ms',5,130,1,20],['同场地记录',['log00','log01','log02','log03'],0]],[1,22,10,1],(s,n,t,j)=>{
 const rec=samples[j],delta=rec[3],start=rec[2],overlap=Math.max(0,Math.min(22,s+n)-Math.max(s,0));
 return [series(delta.length,i=>delta[i]),[[0,t],[delta.length-1,t]],"间隔序号（从0计） · 时间/ms","相邻记录间隔","筛查门槛","窗口覆盖"+overlap+"/22B。前"+delta.length+"个间隔有"+delta.filter(i=>i>t).length+"个超过门槛。","文件读起点"+(start+s)+"B。"+(overlap===22?"事件号在读回缓冲第"+(-s)+"字节（从0计）。":"记录覆盖不完整。"),true]}],
5:[[['台架记录',['0500','1200','1500'],1],['时间常数','ms',10,150,1,50],['附加延时','ms',0,50,1,0]], [0,57,0],(j,t,d)=>{
 const [tag,n,best,err,common,raw]=[["0500", 15, 57, 0.08544381460309451, 0.08969832061644854, [[0.017439193725585778, 0.12903225806451624], [0.037439193725585795, 0.5376344086021511], [0.05791454315185529, 0.6129032258064522], [0.07791454315185531, 0.7096774193548393], [0.09791454315185533, 0.8709677419354847], [0.11654858589172346, 1.053763440860216], [0.13654858589172347, 0.7526881720430114], [0.1565485858917235, 1.021505376344087], [0.17698388099670392, 0.9139784946236568], [0.19698388099670394, 0.9354838709677428], [0.21698388099670396, 1.021505376344087], [0.23652725219726545, 0.9139784946236568], [0.25652725219726547, 1.043010752688173], [0.2765272521972655, 0.9247311827956998], [0.2956362247467039, 1.03225806451613]]], ["1200", 15, 51, 0.08965740070614063, 0.08982949556570435, [[0.018513126373290945, 0.13414634146341475], [0.03851312637329096, 0.3926829268292684], [0.058710241317748935, 0.6463414634146342], [0.07871024131774895, 0.8682926829268294], [0.09871024131774897, 0.9853658536585367], [0.11820759773254386, 0.9390243902439026], [0.13820759773254387, 0.9536585365853659], [0.1582075977325439, 0.9609756097560976], [0.1776029109954833, 1.0634146341463417], [0.19760291099548333, 1.1219512195121952], [0.21760291099548335, 1.0121951219512197], [0.23787083625793448, 0.9585365853658537], [0.2578708362579345, 0.9975609756097562], [0.2778708362579345, 1.0951219512195125], [0.29750027656555167, 1.0682926829268296]]], ["1500", 15, 47, 0.05751272422235352, 0.05899044477583448, [[0.013641729354858523, 0.1267123287671234], [0.0342517852783204, 0.4349315068493151], [0.05425178527832042, 0.7277397260273973], [0.07425178527832044, 0.7328767123287673], [0.09281096458435067, 0.9623287671232879], [0.11281096458435069, 0.9708904109589043], [0.1328109645843507, 0.9845890410958906], [0.15342578887939462, 0.9777397260273974], [0.17342578887939464, 1.0034246575342467], [0.19342578887939466, 1.0205479452054798], [0.21266613006591806, 1.0308219178082194], [0.23266613006591808, 1.0273972602739727], [0.2526661300659181, 1.0085616438356166], [0.27325448989868173, 0.9948630136986303], [0.29325448989868175, 0.9897260273972605]]]][j],obs=raw.map(([x,y])=>[x*1000,y]),f=x=>1-Math.exp(-Math.max(0,x-d)/t);
 const rm=Math.sqrt(obs.reduce((a,[x,y])=>a+(y-f(x))**2,0)/n);
 return [obs,points(151,i=>[i*2,f(i*2)]),"对齐后时间/ms · 归一化响应","台架样本","一阶模型",tag+"组误差"+fmt(rm,4)+"，零延时50ms基准为"+fmt(common,4)+"。","零延时扫描最优值"+best+"ms，误差"+fmt(err,4)+"。当前一阶极点频率"+fmt(1000/(2*Math.PI*t))+"Hz。纯延时会改变相位，不能改变一阶极点。",false,true]}],
6:[[['检测增益',['5倍','10倍','20倍','40倍'],2],['配置电流上限','A',5,80,1,40],['原码与零点之差','码',-1800,1800,10,500]],[3,40,500],(j,max,delta)=>{
 const g=[5,10,20,40][j],s=3.3/(4096*.002*g),limit=.95*1.4/(.002*g),raw=points(121,i=>[i-60,(i-60)*g*.002]);
 return [raw.map(([x,y])=>[x,clip(y,-1.4,1.4)]),raw,"分流电流/A · 相对零点的电压/V","摆幅约束","理想输出",fmt(s*1000,3)+"mA/码，换算"+fmt(s*delta)+"A，可测限值"+fmt(limit,3)+"A，取小后"+fmt(Math.min(max,limit),3)+"A。",Math.abs(delta)*3.3/4096>1.4?"所选码差超过模型线性范围，换算值不可信。":"高增益缩小了每码电流，也让曲线更早进入平顶。配置限值和放大器饱和点是两件事。"]}],
7:[[['压缩帧长','KiB',10,100,1,40],['有效吞吐量','Mbit/s',1,24,1,12],['采集周期','ms',20,120,5,40]],[40,4,40],(size,speed,period)=>{
 const ms=size*8.192/speed,arr=[],done=[];
 for(let i=0;i<12;i++){const available=i===0?0:Math.max(arr[i-1][1],done[i-2]?.[1]??0)+period;arr.push([i+1,available]);done.push([i+1,Math.max(available,done[i-1]?.[1]??0)+ms])}
 return [arr,done,"帧序号 · 相对时刻/ms","采集完成","发送完成","单帧发送"+fmt(ms)+"ms，第12帧发送结束于"+fmt(done[11][1])+"ms。",ms>period?"发送比采集慢，归还前已有另一块正在使用，下一次采集会等待。":"发送可以在下一帧采完前结束。该估算忽略驱动队列和帧长变化。"]}],
8:[[['磁场转换速率','Hz',10,100,5,75],['主控读取速率','Hz',25,400,25,200]],[75,50],(s,h)=>{
 const read=series(101,i=>Math.floor(Math.floor(i*h/1000)*s/h)),seq=series(101,i=>Math.floor(i*s/1000)),n=Math.floor(h/10)+1,k=new Set(points(n,j=>Math.floor(j*s/h))).size;
 return [seq,read,"时间/ms · 样本序号（含起点）","传感器转换","主控最近取得","100ms内读取"+n+"次，覆盖"+k+"个不同样本，重复"+(n-k)+"次。",h>s?"读取更快会重读同一转换。改变轮询频率不改变传感器的真实更新率。":"读取不快于转换，两个读数之间可能出现未取走的中间样本。",true]}],
9:[[['采集周期','ms',10,100,5,30],['消费耗时','ms',5,150,5,20]],[30,55],(c,p)=>{
 let ready=0,n=0,drop=0;const flow=series(601,t=>{if(t&&t%c===0){if(t>=ready){n++;ready=t+p}else drop++}return n});
 return [flow,series(601,t=>Math.floor((t+p)/(c+p))),"时间/ms · 累计交付帧数","流水模式","起停模式","流水交付"+n+"帧，未交付"+drop+"帧。起停交付"+Math.floor((600+p)/(c+p))+"帧。","一次原始帧占79056B。三块接收区合计237168B，尚需为队列、堆栈与发送区预留内存。",true]}],
10:[[['计划周期','ms',1,8,.5,2],['第二条回复到达','ms',.5,10,.1,1.5],['回复ID',['1（重复）','2（另一轮）'],1],['实际起点间隔','ms',1,12,.1,3]],[2,1.5,0,3.1],(t,d,j,dt)=>{
 const a=points(101,i=>{const time=t*i/100;return [time,Number(time>=.4)+Number(time>=d)]}),b=a.map(([x,y])=>[x,y===2&&!j?1:y]),n=b[100][1];
 return [a,b,"窗口内时间/ms · 数量","消息数","不同关节数","收到"+a[100][1]+"条，缺"+(2-n)+"个节点。"+(dt>1.5*t?"超过":"未超过")+fmt(1.5*t,1)+"ms告警门槛。","右轮未在窗口出现和调度延迟可以独立发生。两条曲线重叠表示观察到的消息没有重复ID。",true]}],
11:[[['第一轮正向计数','次',0,1700,10,900],['共同里程误差','%',-10,10,.5,3]],[40,3],(n,err)=>{
 const mean=(n+3100)/4,ok=n>=50&&mean>100;return [series(101,x=>x*(1+err/100)),series(101,x=>x),"外部距离/cm · 里程/cm","内部估算","理想配对","均值"+fmt(mean,1)+"，"+(ok?"第一轮增益"+fmt(mean/n,4):"单轮不足50计数，校准条件未满足")+"。1m处相差"+fmt(err,1)+"cm。","独立改变比例误差，观察校准系数保持不变。共同尺度和单轮相对响应需要不同的观测量。"]}],
12:[[['负载电流','A',.2,1,.05,.5],['升压效率','%',75,98,1,90],['电感','µH',1,4,.1,2.2],['网表电池条件',['3.0V','3.7V','4.2V'],1]],[.8,85,2.2,0],(load,eff,l)=>{
 const out=.5*(1+1000/180),avg=[],pk=[];
 for(let i=0;i<=120;i++){const v=2.4+i*.02,buck=v>=out,mid=buck?load:load*out/(v*eff*.01),di=(buck?out*(1-out/v):v*(1-v/out))/(l*2.4);avg.push([v,mid]);pk.push([v,mid+di/2])}
 return [pk,avg,"输入电压/V · 电感电流/A","估算峰值","周期平均","输入2.4V时估算峰值"+fmt(pk[0][1],3)+"A，4.8V时"+fmt(pk[120][1],3)+"A。","反馈设定"+fmt(out,3)+"V。降低输入电压后，升压区为维持输出功率需要更大的平均输入电流。"]}]
};
const samples=[[[4,11975,9.883,12.1682,217.359,501,9.28],[11974,11974,11974,11974,11974,2064,1858,1858,1858,1858,1858,1858,1858,1858,1858,501,493,493,493,493,493,493,493,493,493,190,189,189,189,189,189,189,189,189,189,95,95,95,95,95,95,95,95,95,95,50,50,50,50,50,50,50,50,50,50,30,30,30,30,30,30,30,30,30,29,17,17,17,17,17,17,17,17,17,17,10,10,10,10,10,10,10,10,10,7,6,6,6,6,6,6,6,6,6,5,5,5,5,5,5,5,5,5,5,3,3,3,3,3,3,3,3,3,3,2,2,2,2,2,2,2,2,2,2,2,2],1168,[9.89,108.694,9.868,19.776,9.861,9.904,9.858,9.888,9.873,19.767,9.876,9.884,9.886,9.883,9.882,9.888,9.879,9.876,9.888,9.881,29.648,9.896,9.889,9.861]],[[4,6948,9.882,10.9096,217.416,104,9.508],[6947,6947,6947,6947,6947,667,525,525,525,525,525,525,525,525,525,104,99,99,99,99,99,99,99,99,99,44,44,44,44,44,44,44,44,44,44,15,15,15,15,15,15,15,15,15,15,10,10,10,10,10,10,10,10,10,10,6,6,6,6,6,6,6,6,6,6,5,5,5,5,5,5,5,5,5,5,4,4,4,4,4,4,4,4,4,2,2,2,2,2,2,2,2,2,2,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],1190,[9.858,9.885,88.918,9.887,9.86,9.878,9.888,19.744,9.903,9.862,9.901,9.877,9.879,9.88,19.751,9.897,9.891,9.868,9.885,9.887,9.88,9.878,9.886,9.872]],[[4,5930,9.883,12.9177,108.737,363,9.486],[5929,5929,5929,5929,5929,1276,1172,1172,1172,1172,1172,1172,1172,1172,1172,363,358,358,358,358,358,358,358,358,358,149,149,149,149,149,149,149,149,149,149,67,67,67,67,67,67,67,67,67,67,29,29,29,29,29,29,29,29,29,29,21,21,21,21,21,21,21,21,21,21,13,13,13,13,13,13,13,13,13,13,6,6,6,6,6,6,6,6,6,4,4,4,4,4,4,4,4,4,4,2,2,2,2,2,2,2,2,2,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],926,[19.774,9.885,9.885,9.879,9.922,9.883,9.883,9.88,19.76,9.88,19.75,9.879,9.886,9.873,9.883,9.878,19.759,9.889,9.871,9.888,9.883,9.887,9.881,9.885]],[[4,5859,9.883,12.0113,88.949,237,9.371],[5858,5858,5858,5858,5858,963,850,850,850,850,850,850,850,850,850,237,234,234,234,234,234,234,234,234,234,95,95,95,95,95,95,95,95,95,95,44,44,44,44,44,44,44,44,44,44,22,22,22,22,22,22,22,22,22,22,9,9,9,9,9,9,9,9,9,9,5,5,5,5,5,5,5,5,5,5,3,3,3,3,3,3,3,3,3,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],1438,[19.765,19.755,19.764,9.881,9.883,9.913,9.875,19.764,9.882,9.959,9.876,9.814,9.877,29.636,19.762,9.881,9.883,19.758,9.878,9.89,9.882,9.883,9.878,9.885]]];
function compare(values,A){
 const [a,b,c,d]=values;
 switch(id){
 case 1:return '主机复核网格覆盖4.50至6.50V、18.0至22.0kΩ。'+([0,500,1000,1500,1501,2000,3000].includes(b)?'当前参数属于已跑过的57687组。':'当前跌落时长属于模型推算。选择1500或1501ms可与已跑工况对照。');
 case 2:return '一次读取占1ms控制周期的'+fmt((240*a+b)/10,1)+'%。作者软件在环每2ms导出一行，未测GPIO耗时。这里只把传输与控制周期放在同一时间尺度。';
 case 3:return '按64×64有效窗口，理想像素吞吐为'+fmt(4096/a,1)+'kB/s。若按188×120完整块传输则为'+fmt(22560/a,1)+'kB/s。改变帧周期不会改变ELF静态预留的112800B。';
 case 4:{const rec=samples[d],s=rec[0];return 'log0'+d+'首条光流事件偏移'+rec[2]+'B。全段'+(s[1]-1)+'个间隔的中位数为'+s[2]+'ms，最大'+s[4]+'ms。大于'+c+'ms的有'+rec[1][c-5]+'个，占'+fmt(100*rec[1][c-5]/(s[1]-1))+'%。'}
 case 5:{const point=A[0],pred=1-Math.exp(-Math.max(0,point[0]-c)/b);return '首个台架点在'+fmt(point[0],2)+'ms。记录为'+fmt(point[1],4)+'，模型为'+fmt(pred,4)+'，实测减模型为'+fmt(point[1]-pred,4)+'。提前上升和起点偏移都可能改变首点偏差。'}
 case 6:{const gain=[5,10,20,40][a];return '仅比较15A这一参考量。增益为'+gain+'倍时输出偏移'+fmt(15*.002*gain,3)+'V，距离1.4V单侧限幅还有'+fmt(1.4-15*.002*gain,3)+'V。电压余量不能说明温升合格。'}
 case 7:return '若帧长保持'+a+'KiB，采集周期'+c+'ms，持续传输至少需要'+fmt(a*8.192/c)+'Mbit/s的净吞吐。给定吞吐与所需值相差'+fmt(b-a*8.192/c)+'Mbit/s。代码使用fb->len，不能按固定长度推断实测带宽。';
 case 8:return '代码默认等待1500ms后才开始配置磁力计。按'+a+'Hz计，单次转换间隔约'+fmt(1000/a)+'ms，平均每次转换对应'+fmt(b/a)+'次主控读取。图从配置结束后开始计时。';
 case 9:{const n=Math.ceil(3*b/50);return '与60Hz编译选项对照。若每帧消费'+b+'ms，按本模型每'+n+'个采集周期才可交付一次，长期约'+fmt(60/n,1)+'帧/秒。上图仍按所选'+a+'ms周期计算。';}
 case 10:return '当前设定'+fmt(1000/a,1)+'Hz。作者默认400Hz，对应3.75ms告警门槛。相同的'+fmt(d,1)+'ms调度间隔在作者配置下'+(d>3.75?'超过':'未超过')+'门槛。';
 case 11:return '按源码两倍频换算，第一轮累计'+a+'次代表理想轮缘路程'+fmt(a*80*Math.PI/1092,2)+'mm。作者的10轮统计比较速度离散度，当前路程与共同里程误差不能替代那组统计。';
 case 12:{const vin=[2.754520,3.516964,4.044179][d],o=3.277760,mid=vin<o?a*o/(vin*b/100):a,di=vin<o?vin*(1-vin/o)/(c*2.4):o*(1-o/vin)/(c*2.4);return '作者三板网表在电池'+[3,3.7,4.2][d]+'V工况给出U3输入'+fmt(vin,6)+'V，输出3.277760V。只借用这对工作点电压，按上方自选负载与电感估峰值为'+fmt(mid+di/2,3)+'A。滑块不会重跑网表。'}
 }
}

const [spec,example,model]=labs[id],controls=spec.map(([name,unit,min,max,step,initial],i)=>{
 const label=document.createElement("label"),choice=Array.isArray(unit),field=document.createElement(choice?"select":"input"),out=document.createElement("output");
 label.append(name+" ");field.setAttribute("aria-label",name);
 if(choice)unit.forEach((text,j)=>field.add(new Option(text,j)));
 else{Object.assign(field,{type:"range",min,max,step});label.append(out)}
 label.append(field);el("params").append(label);field.oninput=draw;field.onchange=draw;
 return {field,out,initial:choice?min:initial,unit:choice?"":unit}
});
function draw(){
 const values=controls.map(({field,out,unit})=>{out.textContent=field.value+unit;return Number(field.value)});
 const [A,B,axis,one,two,summary,reason,stairs,dots]=model(...values);
 el('cross').textContent=compare(values,A);el('read').textContent=summary;el("reason").textContent=reason;el("axis").textContent=axis+"。实色线或圆点为"+one+"，橙色虚线为"+two+"。";
 const both=A.concat(B),xs=both.map(p=>p[0]),ys=both.map(p=>p[1]),xmin=id===12?Math.min(...xs):Math.min(0,...xs),xmax=Math.max(...xs),ymin=Math.min(0,...ys),ymax=Math.max(.01,...ys)*1.08;
 const x=v=>74+(v-xmin)/(xmax-xmin)*495,y=v=>196-(v-ymin)/(ymax-ymin)*171;
 const svg=document.querySelector(".graph svg"),font=svg.clientWidth<450?21:15;
 const num=v=>Number(v.toPrecision(3)).toString();
 let g='<g font-size="'+font+'">';
 for(let i=0;i<=4;i++){
 const vx=xmin+(xmax-xmin)*i/4,vy=ymin+(ymax-ymin)*i/4;
 g+='<path d="M74 '+y(vy)+'H569 M'+x(vx)+' 25V196" stroke="currentColor" opacity=".15"/><text x="66" y="'+(y(vy)+5)+'" text-anchor="end">'+num(vy)+'</text><text x="'+x(vx)+'" y="226" text-anchor="middle">'+num(vx)+'</text>';
 }
 for(const [pts,color,dash] of [[B,"var(--focus)",true],[A,"var(--link)",false]]){
 const line=pts.map(([u,v],i)=>i?(stairs?'H'+x(u)+'V'+y(v):'L'+x(u)+' '+y(v)):'M'+x(u)+' '+y(v)).join('');
 if(!dots||dash)g+='<path d="'+line+'" fill="none" stroke="'+color+'" stroke-width="3" '+(dash?'stroke-dasharray="9 5"':'')+'/>';
 if(pts.length<42)for(const [u,v] of pts)g+='<circle cx="'+x(u)+'" cy="'+y(v)+'" r="'+(dash?2.6:4)+'" fill="'+color+'"><title>'+num(u)+'，'+num(v)+'</title></circle>';
 }
 svg.innerHTML=g+'</g>';
}
function set(vals){controls.forEach(({field,initial},i)=>field.value=vals?vals[i]:initial);draw()}
if(id===10)el('period').onclick=()=>set([2.5,1.5,1,3.8]);function peakCheck(){
 const [ms,peak]=[[550.0, 53.9194], [550.0, 53.9194], [550.0, 53.9194], [552.0, 53.9067], [552.0, 53.9067], [550.0, 53.9194], [602.0, 53.83], [600.0, 53.8473], [582.0, 53.819], [580.0, 53.8124]][2*el("stride").selectedIndex+el("phase").selectedIndex],pct=(peak-51.5662)/50.0334*100;
 el("over").textContent="从502ms开始分组，保留点在"+fmt(ms,0)+"ms达到峰值"+fmt(peak,4)+"°/s。超调＝("+fmt(peak,4)+"−51.5662)÷50.0334＝"+fmt(pct,5)+"%，与作者结果相差"+fmt(Math.abs(pct-4.70323),5)+"个百分点。";
}
if(id===2){el("stride").onchange=el("phase").onchange=peakCheck;peakCheck()}
el("reset").onclick=()=>{set();if(id===2){el("stride").selectedIndex=el("phase").selectedIndex=0;peakCheck()}};el("contrast").onclick=()=>set(example);set();
const quiz=document.querySelector('.quiz');
quiz.onsubmit=ev=>{
 ev.preventDefault();const diff=Math.abs(el('number').valueAsNumber-Number(quiz.dataset.answer));
 quiz.querySelector('[role=status]').textContent=diff<=Number(quiz.dataset.tol)+1e-9?'数值吻合。继续用下面的现象判断下一处测点。':'请再检查代入条件与单位，或展开推导逐步核对。';
};
el('number').oninput=()=>quiz.querySelector('[role=status]').textContent='';
})();
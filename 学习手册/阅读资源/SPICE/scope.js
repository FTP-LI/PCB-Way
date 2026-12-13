/* All y data come from the selected netlist. Statistics use the displayed time grid. */
(() => {
  const fmt=(x,d=4)=>Number(x.toFixed(d)).toString();
  const question={
    divider:([r,c],[v,p],i)=>'按当前分压比反推母线为'+fmt(p[i]*(r+1))+'V，此刻比输入滞后'+fmt(1000*(v[i]-p[i]*(r+1)),2)+'mV。时间常数约'+fmt((270+c)*r/(r+1),1)+'ns。',
    buck:([c,r,l],[out,il,core],i)=>'端口电压减内部电压为'+fmt((out[i]-core[i])*1000,2)+'mV。负载上升前的末两周期纹波约'+fmt(1000*spread(out.slice(227,456)),2)+'mV，整窗最低输出'+fmt(Math.min(...out))+'V。',
    storage:([c,r,l],[v,u,a],i)=>'内部电压减端电压为'+fmt((u[i]-v[i])*1000,2)+'mV，其中电阻压降为'+fmt(a[i]*r,2)+'mV。脉冲结束后净放电压降'+fmt(1000*(21-u.at(-1)),3)+'mV。',
    kelvin:([r,l],[d,s],i)=>'若把瞬时压差直接除以2mΩ，读数偏差为'+fmt((d[i]-s[i])/2,3)+'A。6µs平台的偏差为'+fmt((d[300]-s[300])/2,3)+'A。芯片寄存器还受转换窗口限制。',
    phase:([l,c],[amp,p,a],i)=>'用理想零点和灵敏度反推为'+fmt((p[i]-1.65)/.05,3)+'A，较分流电流偏差'+fmt((p[i]-1.65)/.05-a[i],3)+'A。外部RC时间常数为'+fmt(100*c,1)+'ns。',
    gate:([r,l],[v,a],i)=>(v.findIndex(x=>x>=9)<0?'窗口内未升至9V':'首次越过9V距指令起点约'+(v.findIndex(x=>x>=9)-20)+'ns')+'，栅压峰值'+fmt(Math.max(...v),3)+'V。线性模型的阻尼比约'+fmt((2+r)*Math.sqrt(5.117/l)/2,2)+'。',
    bus:([r,c],[v],i)=>r*c*.8473<20?'RC估计上升时间'+fmt(.8473*r*c,1)+'ns，小于20ns显示间隔。请用原始网表缩小步长核查。':v.at(-1)<2.31?'10µs窗内未升至70%，RC估计上升时间'+fmt(.8473*r*c,1)+'ns。':'实线从30%升到70%用时约'+(v.findIndex(x=>x>=2.31)-v.findIndex(x=>x>=.99))*20+'ns，RC估计'+fmt(.8473*r*c,1)+'ns。低电平时上拉支路约'+fmt(3.3/(r+.01),3)+'mA。',
    foc:([l,r,w],[v,b,c,q],i)=>'第三周期的平均Iq为'+fmt(q.slice(800,1200).reduce((a,x)=>a+x,0)/400,3)+'A，峰峰值'+fmt(spread(q.slice(800)),3)+'A。此刻由两相重建Ia＝'+fmt(-b[i]-c[i],3)+'A。'
  };
  const spread=a=>Math.max(...a)-Math.min(...a);
  const {config,simulate,resample}=window.circuitLab;
  const extensions={buck:'regulation',storage:'exchange',foc:'dq'};
  function report(k,x,i){
    const [a,b,c,d]=x.y,h=x.detail;
    if(k==='regulation')return '加载后最低'+fmt(Math.min(...a.slice(420,784)))+'V，卸载后最高'+fmt(Math.max(...a.slice(784)))+'V。即时模型电流指令触限'+h.clips+'次。游标处相对3.3V的偏差为'+fmt((a[i]-3.3)*1000,2)+'mV。';
    if(k==='exchange')return '此刻端口功率'+fmt(a[i]*c[i],2)+'W，储能变化'+fmt(.5*x.values[0]*(b[i]**2-441),3)+'J。全程'+(h.cut?'电压反馈已压低回充请求。':'回充未进入电压调节段。');
    if(k==='dq')return '当前Iq误差'+fmt(a[i]-b[i],3)+'A。Kp＝'+fmt(h.kp)+'V/A，Ki＝'+fmt(h.ki)+'V/(A·s)。电压矢量上限'+fmt(h.rail,2)+'V，即时模型限幅'+h.clips+'拍，最大|Id|为'+fmt(Math.max(...c.map(Math.abs)),3)+'A。';
    return question[k](x.values,x.y,i);
  }
  function setup(box){
    const root=box.dataset.spice,ex=extensions[root],tabs=box.querySelector('.rt-tabs');
    let stop;
    const modes=[[root,'实时调参'],...(ex?[[ex,config(ex).label]]:[]),['archive','原始波形']];
    for(const [id,text] of modes){
      const button=document.createElement('button');
      button.type='button';button.dataset.mode=id;button.textContent=text;
      button.onclick=()=>{
        if(stop)stop();
        for(const b of tabs.children)b.setAttribute('aria-pressed',String(b===button));
        box.dataset.mode=id;
        for(const elem of box.querySelectorAll('[data-only]'))elem.hidden=elem.dataset.only!==(id===ex?'extra':'basic');
        stop=mount(box,root,id);
      };
      tabs.append(button);
    }
    tabs.firstChild.click();
  }
  function mount(box,root,id){
    const archive=id==='archive',key=archive?root:id;
    const d=archive?window.spiceRuns[root]:config(key);
    const $=s=>box.querySelector(s);
    const values=ids=>ids.map((i,j)=>d.controls[j][2][i]);
    const initial=archive?values(d.ref):d.controls.map(c=>c[2]);
    const baseline=archive?d.runs[d.ref.join('')]:simulate(d,initial);
    let ref=baseline;
    const label=initial.map((x,j)=>d.controls[j][0]+x+d.controls[j][1]).join('、');
    const ui=$('.sp-view');
    const control=([name,unit,v,,lo,hi,step])=>archive?
      '<label>'+name+'<select>'+v.map((x,i)=>'<option value="'+i+'">'+x+unit+'</option>').join('')+'</select></label>':
      '<div class="rt-field"><label>'+name+'（'+unit+'）<input type="number" min="'+lo+'" max="'+hi+'" step="'+(unit==='拍'?1:'any')+'" inputmode="decimal" value="'+v+'"></label><input aria-label="'+name+'滑块" type="range" min="'+lo+'" max="'+hi+'" step="'+step+'" value="'+v+'"><div><span>'+lo+'</span><span>'+hi+'</span></div></div>';
    ui.innerHTML='<div class="sp-controls">'+d.controls.map(control).join('')+
     '</div><div class="sp-actions"><button type="button">对照情景</button><button type="button">恢复基准</button>'+
     (archive?'<span>ngspice47 · '+Object.keys(d.runs).length+'组归档</span>':'<button type="button" class="rt-verify">用ngspice复算</button><span class="rt-mode">即时计算</span>')+
     '</div><div class="rt-notice" role="status"></div><div class="sp-key"><b>实线　当前</b>　虚线　基准（'+label+'）。重合时显示实线。点击波形可定位游标。</div>'+
     '<div class="sp-plot"></div><label class="sp-time">时间游标 <b></b><input aria-label="时间游标" type="range" min="0" max="'+d.n+'" step="1"></label>'+
     '<div class="sp-read" aria-live="polite"></div>';
    const controls=[...ui.querySelectorAll('.sp-controls select,.sp-controls input[type=number]')];
    const ranges=[...ui.querySelectorAll('.rt-field input[type=range]')];
    const slider=$('.sp-time input'),plot=$('.sp-plot'),msg=$('.rt-notice');
    const [preset,reset,verify]=ui.querySelectorAll('button');
    let revision=0,raf=0,pending=false;
    let current,pts,span,left=71,width;
    let pair=null;
    const loop=key!==root, lagIndex=key==='exchange'?5:4;
    const bode=loop?window.bodeLab?.mount($('.bode-ui'),key,d,set):null;
    const legend=$('.sp-key'),originalLegend=legend.innerHTML;
    if(loop){
      legend.insertAdjacentHTML('beforebegin','<div class="feedback-pair"><label><input type="checkbox" checked>只比较反馈延迟</label><p></p></div>');
      pair=$('.feedback-pair input');
      pair.onchange=()=>show(current);
    }
    function compareDelay(){
      ref=baseline;legend.innerHTML=originalLegend;
      if(!pair)return;
      const note=$('.feedback-pair p');
      if(!pair.checked){note.textContent='虚线恢复本实验的默认参数。';return;}
      const v=current.values.slice(),lag=v[lagIndex];
      v[lagIndex]=1-lag;
      ref=simulate(d,v);
      const [metric,unit,measure]={
        regulation:['150～280µs最低输出','V',x=>Math.min(...x[0].slice(420,784))],
        exchange:['25～50ms最小电流','A',x=>Math.min(...x[2].slice(50,100))],
        dq:['1～3ms最大Iq','A',x=>Math.max(...x[1].slice(96,288))]
      }[key];
      const results=[];
      results[lag]=measure(current.y);results[1-lag]=measure(ref.y);
      note.textContent=metric+'　0拍 '+fmt(results[0],4)+unit+'　1拍 '+fmt(results[1],4)+unit+'　差值（1拍减0拍）'+fmt(results[1]-results[0],4)+unit;
      legend.innerHTML='<b>实线　当前'+lag+'拍</b>　虚线　'+(1-lag)+'拍（网页即时计算）。其余参数相同。点击曲线定位游标。';
    }
    const time=i=>fmt(i*d.stop/d.n,4);
    function cursor(){
      const i=+slider.value,x=left+i/d.n*span;
      $('.sp-time b').textContent=time(i)+d.unit;
      slider.setAttribute('aria-valuetext',time(i)+d.unit);
      for(const [j,p] of pts.entries()){
        const v=current.y[j][i],base=ref.y[j][i];
        p.read.textContent=fmt(v,5)+p.unit+(pair?.checked?'　对比 ':'　基准 ')+fmt(base,5)+p.unit;
        p.dot.setAttribute('cx',x);
        p.dot.setAttribute('cy',p.y(v));
        p.bar.setAttribute('x1',x);p.bar.setAttribute('x2',x);
      }
      $('.sp-read').textContent=report(key,current,i);
    }
    function draw(){
      width=Math.max(250,Math.round(plot.clientWidth));span=width-left-13;
      const x=i=>left+i/d.n*span;
      const path=(arr,y)=>arr.map((v,i)=>(i?'L':'M')+x(i).toFixed(2)+' '+y(v).toFixed(2)).join('');
      const ticks=width<470?2:4;
      plot.replaceChildren();
      pts=d.signals.map(([name,unit],j)=>{
        const a=current.y[j],b=ref.y[j],high=Math.max(...a,...b),low=Math.min(...a,...b);
        const y=v=>8+80*(high-v)/(high-low||1);
        const row=document.createElement('div');
        const grid=Array.from({length:ticks+1},(_,k)=>{
          const pos=x(k*d.n/ticks);
          return '<path d="M'+pos+' 8v80"/><text y="105" x="'+pos+'" text-anchor="'+(k===ticks?'end':k?'middle':'start')+'">'+time(k*d.n/ticks)+(k===ticks?d.unit:'')+'</text>';
        }).join('');
        row.innerHTML='<div class="sp-values"><b>'+name+' / '+unit+'</b><span></span></div><svg role="img" aria-label="'+name+'随时间变化" viewBox="0 0 '+width+' 112"><g class="sp-grid">'+grid+
          [low,(high+low)/2,high].map(v=>'<path d="M'+left+' '+y(v)+'h'+span+'"/><text x="63" y="'+(y(v)+4)+'" text-anchor="end">'+fmt(v,5)+'</text>').join('')+
          '</g><path class="sp-ref" d="'+path(b,y)+'"/><path class="sp-signal" d="'+path(a,y)+'"/><line y1="5" y2="92"/><circle r="4"/></svg>';
        plot.append(row);
        return {y,unit,read:row.querySelector('span'),dot:row.querySelector('circle'),bar:row.querySelector('line')};
      });
      cursor();
    }
    function show(x){
      current=x;compareDelay();bode?.update(x);
      $('.sp-net').textContent=x.deck;
      box.dataset.case=x.id;
      draw();
    }
    function update(){
      const nums=controls.map(s=>Number(s.value));
      const valid=controls.map(s=>s.value!==''&&s.checkValidity());
      controls.forEach((s,i)=>s.setAttribute('aria-invalid',String(!valid[i])));
      for(const b of [verify,$('.sp-cir'),$('.sp-csv')])if(b)b.disabled=valid.includes(false)||(pending&&b===verify);
      clearReadback(valid.includes(false));
      if(valid.includes(false)){
        msg.textContent='请按标注范围输入数值。当前保留上一次有效波形。';
        return;
      }
      msg.textContent='';
      if(archive){
        const run=d.runs[nums.join('')];show({...run,values:values(nums)});return;
      }
      const t=performance.now();
      const x=simulate(d,nums);
      x.id='live-'+nums.join('_');show(x);
      $('.rt-mode').textContent='即时计算 · '+fmt(performance.now()-t,1)+'ms';
    }
    function schedule(){
      clearReadback(true);
      revision++;
      cancelAnimationFrame(raf);raf=requestAnimationFrame(update);
    }
    function set(vals){
      revision++;
      cancelAnimationFrame(raf);
      controls.forEach((s,j)=>{s.value=vals[j];if(ranges[j])ranges[j].value=vals[j]});
      slider.value=d.cursor;update();
    }
    if(verify)verify.onclick=async()=>{
      const token=revision;
      pending=true;verify.disabled=true;
      msg.textContent='正在校验引擎并运行网表。'+(location.protocol==='file:'?'使用本机离线包。':'首次从npm下载约2.5MB，请保留此页。');
      try{
        const x=simulate(d,current.values);
        const y=resample(d,(await window.solveNg(x.deck)).wave);
        if(token!==revision)return;
        const delta=y.map((row,j)=>(key==='exchange'&&j===2?'电流':d.signals[j][0])+'（'+fmt(Math.max(...row.map((v,i)=>Math.abs(v-x.y[j][i]))),6)+d.signals[j][1]+'）');
        show({...x,y,id:'ng-'+x.values.join('_')});
        $('.rt-mode').textContent='ngspice · 当前网表';
        msg.textContent='实线已切换到ngspice。逐点比较两种算法，最大绝对差分别为'+delta.join('、')+'。'+(key===root?'':'网表内的两相采样保持电路独立更新控制量。');
      }catch(err){
        if(token===revision)msg.textContent='本次未取得ngspice结果，波形来源以右上角为准。可下载网表在本机复算。'+String(err.message).slice(0,85);
      }finally{pending=false;verify.disabled=controls.some(s=>s.getAttribute('aria-invalid')==='true')}
    };
    function locate(e) {
      const r=plot.getBoundingClientRect();
      slider.value=Math.round(d.n*((e.clientX-r.left)*width/r.width-left)/span);cursor();
    }
    plot.onpointerdown=e=>{plot.setPointerCapture(e.pointerId);locate(e)};
    plot.onpointermove=e=>{if(plot.hasPointerCapture(e.pointerId))locate(e)};
    slider.oninput=cursor;
    preset.onclick=()=>set(archive?d.test:d.controls.map(c=>c[3]));
    reset.onclick=()=>set(archive?d.ref:initial);
    controls.forEach((s,i)=>{
      if(archive)s.onchange=update;
      else{
        s.oninput=()=>{if(s.value!==''&&s.checkValidity())ranges[i].value=s.value;schedule()};
        ranges[i].oninput=()=>{s.value=ranges[i].value;schedule()};
      }
    });
    function save(type,text){
      const a=document.createElement('a');
      a.href=URL.createObjectURL(new Blob([text],{type:'text/plain;charset=utf-8'}));
      a.download='PCB-Way-'+key+'-'+current.id+'.'+type;a.click();
      setTimeout(()=>URL.revokeObjectURL(a.href),5000);
    }
    const desk=$('.desktop-panel'),importer=desk.querySelector('input[type=file]'),feedback=desk.querySelector('[role=status]');
    const [ng,lt]=desk.querySelectorAll('button');
    const signals=d.signals.map(([name,u,v])=>v+' → '+name+'（'+u+'）').join('　·　');
    const tasks={
      divider:'用400ns的中点读数核对分压建立时间。起步包的270pF是实装值，网页上的电容输入表示额外接入的负载。',
      buck:'放大5.7～5.8µs。先叠加输出端与电容内部电压，再分窗看电感电流。两点相减可见ESR和回路电感的贡献。',
      storage:'在55µs、200µs和350µs读取内部与接线端的压差。此处放电为正。',
      kelvin:'V(diffmv)与V(ideal)通过受控源将1mV映射为1V，直接按数值读作mV。3µs看斜坡，6µs看平台。',
      phase:'先叠加V(amp)与V(pin)，再单独画I(Lpick)。1.5µs处比较两个电压，用(V(pin)−1.65)/0.05折算电流。',
      gate:'横轴使用ns。测V(gate)第一次越过9V的时刻，减去20ns。对照I(Lloop)是否反向，观察振铃。',
      bus:'读V(sda)上升穿越0.99V和2.31V的两个时刻。V(ma)是电流监视量，数值按mA读。',
      foc:'线电压用V(b,c)，电流取I(Lb)、I(Lc)。把V(iq)的数值按A读，对照两相电流差除以√3。',
      regulation:'测150µs加载后的最低电压与280µs卸载后的峰值。V(duty)的数值按百分比读。查看V(hold)怎样跟随反馈更新。',
      exchange:'双向实验用充电为正。对比25～215ms与250～460ms的电流方向，调低回充上限，再看电压反馈如何收小电流请求。',
      dq:'在1ms目标跳变后量第一拍电流。V(goal)的数值按A读，I(Lq)为q轴电流。V(q)为电压指令，限幅时检查它和反馈的关系。'
    };
    desk.querySelector('.desktop-signals').textContent=signals;
    desk.querySelector('.desktop-task').textContent=tasks[key];
    function clearReadback(invalid=false){
      if(invalid)bode?.invalid();
      feedback.textContent='';importer.value='';
      ng.disabled=lt.disabled=importer.disabled=invalid;
    }
    ng.onclick=()=>save('cir',current.deck);
    lt.onclick=()=>{
      const [model,control]=current.deck.split('.control');
      const tran=control.trim().split(/\r?\n/).find(line=>line.startsWith('tran '));
      const at=(+slider.value*d.stop/d.n*({ns:1e-9,'µs':1e-6,ms:.001}[d.unit])).toExponential(11);
      const measures=d.signals.map((s,i)=>'.meas TRAN probe'+(i+1)+' FIND '+(s[2]==='v(b,c)'?'v(monitor_bc)':s[2])+' AT='+at);
      const tap=key==='foc'?'Eline monitor_bc 0 b c 1\n':'';
      // DCR is already represented by explicit resistors. A second series term changes milliohm sensing.
      const circuit=model.replace(/^L[^\r\n]+/gmi,line=>/\bRser\s*=/i.test(line)?line:line+' Rser=0');
      const options='.options plotwinsize=0'+(key==='kelvin'?' method=gear':'')+'\n';
      save('LTspice.cir',circuit+tap+options+'.'+tran+'\n'+measures.join('\n')+'\n.end\n');
    };
    importer.onchange=async()=>{
      const file=importer.files[0];if(!file)return;
      const token=++revision;
      feedback.textContent='正在读取本机文件…';
      try{
        if(file.size>16*1024*1024)throw Error('请选择小于16MB的本章瞬态数据。');
        const text=(await file.text()).trim();
        if(token!==revision)return;
        const lines=text.split(/\r?\n/);
        const head=lines.shift().trim().toLowerCase().split(/\s+/);
        const expected=['time',...d.signals.map(s=>s[2].toLowerCase())];
        if(head.join(' ')!==expected.join(' '))throw Error('列名不符。应选择本次网表写出的wave.dat，表头为'+expected.join(' ')+'。');
        const end=d.stop*({ns:1e-9,'µs':1e-6,ms:.001}[d.unit]);
        let last=-1;
        if(lines.length<2||lines.length>160000)throw Error('文件行数超出本章回读范围。');
        for(const [j,line] of lines.entries()){
          const v=line.trim().split(/\s+/).map(Number);
          if(v.length!==expected.length||!v.every(Number.isFinite)||v[0]<0||v[0]<=last)throw Error('第'+(j+2)+'行的列数、数值或时间顺序有误。');
          if(!j&&v[0]>end/d.n)throw Error('文件缺少仿真起点。');
          last=v[0];
        }
        if(Math.abs(last-end)>end*1e-6)throw Error('文件终点与本实验不符，请检查分析时长和日志。');
        const actual=resample(d,text);
        const refRun=archive?baseline:simulate(d,current.values);
        const compare=archive?d.runs[current.id]:refRun;
        const delta=actual.map((ch,j)=>{
          let m=0;ch.forEach((v,i)=>m=Math.max(m,Math.abs(v-compare.y[j][i])));
          return d.signals[j][0]+'（'+fmt(m,6)+d.signals[j][1]+'）';
        });
        feedback.textContent='已对齐'+lines.length+'行原始数据。各通道相对本页当前参数的最大绝对差为'+delta.join('、')+'。请核对文件对应的参数，表头相同不代表工况相同。';
        // The live trace remains intact. Imported data are for comparison only.
      }catch(error){if(token===revision)feedback.textContent=error.message}
    };
    $('.sp-cir').onclick=()=>save('cir',current.deck);
    $('.sp-csv').onclick=()=>save('csv','\uFEFFtime_'+d.unit+','+d.signals.map(([name,u])=>name+'_'+u).join(',')+'\n'+
      current.y[0].map((_,i)=>[(i*d.stop/d.n).toFixed(9),...current.y.map(a=>a[i])].join(',')).join('\n'));
    set(archive?d.ref:initial);
    const observer=new ResizeObserver(()=>{if(plot.clientWidth&&width!==Math.max(250,Math.round(plot.clientWidth)))draw()});
    observer.observe(plot);box.dataset.ready=key;
    return ()=>{revision++;cancelAnimationFrame(raf);observer.disconnect();bode?.destroy()};
  }
  document.querySelectorAll('[data-spice]').forEach(setup);
})();

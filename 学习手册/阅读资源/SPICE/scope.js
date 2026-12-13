/* All y data come from the selected netlist. Statistics use the displayed time grid. */
(() => {
  const fmt=(x,d=4)=>Number(x.toFixed(d)).toString();
  const question={
    divider:([r,c],[v,p],i)=>'按当前分压比反推母线为'+fmt(p[i]*(r+1))+'V，此刻比输入滞后'+fmt(1000*(v[i]-p[i]*(r+1)),2)+'mV。时间常数约'+fmt((270+c)*r/(r+1),1)+'ns。',
    buck:([c,r,l],[out,il,core],i)=>'端口电压减内部电压为'+fmt((out[i]-core[i])*1000,2)+'mV。负载上升前的末两周期纹波约'+fmt(1000*spread(out.slice(227,456)),2)+'mV，整窗最低输出'+fmt(Math.min(...out))+'V。',
    storage:([c,r,l],[v,u,a],i)=>'内部电压减端电压为'+fmt((u[i]-v[i])*1000,2)+'mV，其中电阻压降为'+fmt(a[i]*r,2)+'mV。脉冲结束后净放电压降'+fmt(1000*(21-u.at(-1)),3)+'mV。',
    kelvin:([r,l],[d,s],i)=>'若把瞬时压差直接除以2mΩ，读数偏差为'+fmt((d[i]-s[i])/2,3)+'A。6µs平台的偏差为'+fmt((d[300]-s[300])/2,3)+'A。芯片寄存器还受转换窗口限制。',
    phase:([l,c],[amp,p,a],i)=>'用理想零点和灵敏度反推为'+fmt((p[i]-1.65)/.05,3)+'A，较分流电流偏差'+fmt((p[i]-1.65)/.05-a[i],3)+'A。外部RC时间常数为'+fmt(100*c,1)+'ns。',
    gate:([r,l],[v,a],i)=>'首次越过9V距指令起点约'+(v.findIndex(x=>x>=9)-20)+'ns，栅压峰值'+fmt(Math.max(...v),3)+'V。线性模型的阻尼比约'+fmt((2+r)*Math.sqrt(5.117/l)/2,2)+'。',
    bus:([r,c],[v],i)=>'实线从30%升到70%用时约'+(v.findIndex(x=>x>=2.31)-v.findIndex(x=>x>=.99))*20+'ns，RC估计'+fmt(.8473*r*c,1)+'ns。低电平时上拉支路约'+fmt(3.3/(r+.01),3)+'mA。',
    foc:([l,r,w],[v,b,c,q],i)=>'第三周期的平均Iq为'+fmt(q.slice(800,1200).reduce((a,x)=>a+x,0)/400,3)+'A，峰峰值'+fmt(spread(q.slice(800)),3)+'A。此刻由两相重建Ia＝'+fmt(-b[i]-c[i],3)+'A。'
  };
  const spread=a=>Math.max(...a)-Math.min(...a);
  function mount(box) {
    const key=box.dataset.spice,d=window.spiceRuns[key],ref=d.runs[d.ref.join('')];
    const $=s=>box.querySelector(s);
    const values=ids=>ids.map((i,j)=>d.controls[j][2][i]);
    const label=ids=>values(ids).map((x,j)=>d.controls[j][0]+x+d.controls[j][1]).join('、');
    const ui=$('.sp-view');
    ui.innerHTML='<div class="sp-controls">'+d.controls.map(([name,unit,v])=>'<label>'+name+'<select>'+v.map((x,i)=>'<option value="'+i+'">'+x+unit+'</option>').join('')+'</select></label>').join('')+
      '</div><div class="sp-actions"><button type="button">对照情景</button><button type="button">恢复基准</button><span>ngspice47 · '+Object.keys(d.runs).length+'组离线波形</span></div>'+
      '<div class="sp-key"><b>实线　当前</b>　虚线　基准（'+label(d.ref)+'）。重合时显示实线。点击波形可定位游标。</div>'+
      '<div class="sp-plot"></div><label class="sp-time">时间游标 <b></b><input aria-label="时间游标" type="range" min="0" max="'+d.n+'" step="1"></label>'+
      '<div class="sp-read" aria-live="polite"></div>';
    const controls=[...ui.querySelectorAll('select')],slider=$('.sp-time input'),plot=$('.sp-plot');
    const [preset,reset]=ui.querySelectorAll('button');
    let current,pts,span,left=71,width;
    const time=i=>fmt(i*d.stop/d.n,4);
    function cursor(){
      const i=+slider.value,x=left+i/d.n*span;
      $('.sp-time b').textContent=time(i)+d.unit;
      slider.setAttribute('aria-valuetext',time(i)+d.unit);
      for(const [j,p] of pts.entries()){
        const v=current.y[j][i],base=ref.y[j][i];
        p.read.textContent=fmt(v,5)+p.unit+'　基准 '+fmt(base,5)+p.unit;
        p.dot.setAttribute('cx',x);
        p.dot.setAttribute('cy',p.y(v));
        p.bar.setAttribute('x1',x);p.bar.setAttribute('x2',x);
      }
      $('.sp-read').textContent=question[key](values(current.id.split('')),current.y,i);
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
    function update(){
      current=d.runs[controls.map(s=>s.value).join('')];
      $('.sp-net').textContent=current.deck;
      draw();
    }
    function set(ids){
      controls.forEach((s,i)=>s.value=ids[i]);slider.value=d.cursor;update();
    }
    function locate(e) {
      const r=plot.getBoundingClientRect();
      slider.value=Math.round(d.n*((e.clientX-r.left)*width/r.width-left)/span);cursor();
    }
    plot.onpointerdown=e=>{plot.setPointerCapture(e.pointerId);locate(e)};
    plot.onpointermove=e=>{if(plot.hasPointerCapture(e.pointerId))locate(e)};
    slider.oninput=cursor;
    preset.onclick=()=>set(d.test);reset.onclick=()=>set(d.ref);
    controls.forEach(s=>s.onchange=update);
    function save(type,text){
      const a=document.createElement('a');
      a.href=URL.createObjectURL(new Blob([text],{type:'text/plain;charset=utf-8'}));
      a.download='PCB-Way-'+key+'-'+current.id+'.'+type;a.click();
      setTimeout(()=>URL.revokeObjectURL(a.href),5000);
    }
    $('.sp-cir').onclick=()=>save('cir',current.deck);
    $('.sp-csv').onclick=()=>save('csv','\uFEFFtime_'+d.unit+','+d.signals.map(([name,u])=>name+'_'+u).join(',')+'\n'+
      current.y[0].map((_,i)=>[(i*d.stop/d.n).toFixed(9),...current.y.map(a=>a[i])].join(',')).join('\n'));
    set(d.ref);
    new ResizeObserver(()=>{if(plot.clientWidth&&width!==Math.max(250,Math.round(plot.clientWidth)))draw()}).observe(plot);
    box.dataset.ready=key;
  }
  document.querySelectorAll('[data-spice]').forEach(mount);
})();

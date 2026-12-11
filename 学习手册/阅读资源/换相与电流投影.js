(() => {
  const byId = id => document.getElementById(id);
  const names = "ABC";
  const steps = [[0,1],[0,2],[1,2],[1,0],[2,0],[2,1]];
  const buttons = [...byId("sector-list").querySelectorAll("button")];
  let sector = 0;
  const source = "#006c68", sink = "#a34b14", idle = "#71818b";
  const wire = (path, color, width = 3) =>
    `<path d="${path}" fill="none" stroke="${color}" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round"/>`;
  const label = (x,y,msg,color="#173448") => `<text x="${x}" y="${y}" fill="${color}">${msg}</text>`;
  function drawBridge() {
    const [from,to] = steps[sector];
    const free = byId("freewheel").checked;
    const floating = 3 - from - to;
    const y = i => 64 + i*116;
    buttons.forEach((button,i) => button.setAttribute("aria-pressed", String(i === sector)));
    let diagram = wire("M410 64V296", idle, 2) + wire(`M410 ${y(from)}V${y(to)}`,source,4);
    diagram += label(429,186,"N");
    for (let i=0; i<3; i++) {
      const entering = i===from, leaving = i===to;
      const upper = entering && !free, lower = leaving || (entering && free);
      const color = entering ? source : leaving ? sink : idle;
      const top = upper ? color : idle, bottom = lower ? color : idle;
      diagram += `<g transform="translate(0 ${y(i)})">`;
      diagram += label(36,6,names[i]+"相",color);
      diagram += label(88,-36,"＋",top) + label(88,49,"−",bottom);
      diagram += wire("M104 -42H137V-32 M137 -12V0",top,upper?4:2);
      diagram += wire(upper?"M137 -32V-12":"M137 -32L124 -14",top,upper?4:2);
      diagram += wire("M137 0V12 M137 32V42H104",bottom,lower?4:2);
      diagram += wire(lower?"M137 12V32":"M137 12L124 30",bottom,lower?4:2);
      diagram += label(185,-19,upper?"上管通":"上管断",top) + label(185,32,lower?"下管通":"下管断",bottom);
      diagram += wire("M137 0H264"+ "a10 10 0 0 1 20 0 ".repeat(4)+"H410",color,i===floating?2:4);
      diagram += `<circle cx="137" r="4" fill="${color}"/><circle cx="410" r="4" fill="${color}"/>`;
      if (i!==floating) diagram += `<path d="${entering?"M235 -7L249 0L235 7Z":"M249 -7L235 0L249 7Z"}" fill="${color}"/>`;
      diagram += label(304,29,entering?"流入":leaving?"流出":"悬空",color) + "</g>";
    }
    byId("bridge-map").innerHTML = diagram;
    const start = free ? "母线负端 → "+names[from]+"相下管反向导电" : "母线正端 → "+names[from]+"相上管";
    const path = start+" → "+names[from]+"相绕组 → N → "+names[to]+"相绕组 → "+names[to]+"相下管 → 母线负端";
    byId("six-path").textContent = path;
    byId("bridge-map").setAttribute("aria-label",path+"，"+names[floating]+"相悬空");
    byId("six-note").textContent = free
      ? "两端都接近母线负端，线电压接近零。电感让原方向的电流延续，这一刻仍处在第"+(sector+1)+"扇区。"
      : "第"+(sector+1)+"扇区，"+names[floating]+"相两管均关断。沿箭头从正端经过两相绕组，再回到负端。";
  }
  buttons.forEach((button,i)=>button.onclick=()=>{sector=i;drawBridge()});
  byId("freewheel").onchange=drawBridge;
  const angle=byId("rotor-angle");
  const fixed = v => (Math.abs(v)<0.0005 ? 0 : v).toFixed(3);
  function project() {
    const phase=Number(angle.value)*Math.PI/180;
    const c=Math.cos(phase),s=Math.sin(phase);
    const alpha=-2,beta=4/Math.sqrt(3);
    const id=c*alpha+s*beta,iq=c*beta-s*alpha;
    const point=(x,y)=>[160+34*x,160-34*y].join(" ");
    const end=point(alpha,beta),foot=point(c*id,s*id);
    const axis=(x,y,color,name) => wire("M"+point(-3.8*x,-3.8*y)+"L"+point(3.8*x,3.8*y),color,1.6)
      + label(...point(4.2*x,4.2*y).split(" ").map((n,i)=>Number(n)+(i?5:0)),name,color);
    const arrow=(p,q,color,marker)=>`<path d="M${p}L${q}" stroke="${color}" stroke-width="3" marker-end="url(#${marker})"/>`;
    byId("projection").innerHTML=axis(c,s,source,"d")+axis(-s,c,sink,"q")+
      arrow("160 160",foot,source,"d-tip")+arrow(foot,end,sink,"q-tip")+
      arrow("160 160",end,"#1b3552","i-tip")+'<circle cx="160" cy="160" r="3" fill="#1b3552"/>';
    byId("degrees").textContent=angle.value+"°";
    byId("dq-result").textContent="Id＝"+fixed(id)+"A，Iq＝"+fixed(iq)+"A，q轴误差＝"+fixed(3-iq)+"A。";
  }
  angle.oninput=project;
  byId("angle-presets").querySelectorAll("button").forEach(b=>b.onclick=()=>{angle.value=b.value;project()});
  window.addEventListener("pageshow",()=>{drawBridge();project()});
  drawBridge();project();
})();

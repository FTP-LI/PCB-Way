(() => {
  const root = document.documentElement;
  const handbook = new URL('../', document.currentScript.src);
  const key = 'pcb-way-reading-theme';
  const guide = document.currentScript.hasAttribute('data-guide');
  let theme = 'light';
  try {
    if (localStorage.getItem(key) === 'dark') theme = 'dark';
  } catch {}
  root.dataset.theme = theme;

  document.addEventListener('DOMContentLoaded', () => {
    const host = document.querySelector('main') || document.body;
    const bar = document.createElement('div');
    bar.className = 'reader-bar';
    const label = document.createElement('label');
    label.append('阅读主题');
    const choice = document.createElement('select');
    choice.id = 'reading-theme';
    choice.add(new Option('深色', 'dark'));
    choice.add(new Option('浅色', 'light'));
    choice.value = theme;
    choice.addEventListener('change', () => {
      root.dataset.theme = choice.value;
      try { localStorage.setItem(key, choice.value); } catch {}
    });
    label.append(choice);
    if (guide) {
      const links = host.querySelector(':scope > nav:first-child');
      if (links) bar.append(links);
      else bar.classList.add('theme-only');
      bar.append(label);
      host.prepend(bar);
      return;
    }
    const route = document.createElement('a');
    route.href = document.querySelector('script[data-route-home]').dataset.routeHome;
    const routePage = decodeURIComponent(new URL(route.href).pathname.split('/').pop());
    route.textContent = routePage.replace(/\.html$/, '');
    const navigation = document.createElement('nav');
    navigation.setAttribute('aria-label', '站点导航');
    const library = document.createElement('a');
    library.href = new URL('工程与资料库.html', handbook).href;
    library.textContent = '工程与资料库';
    const home = document.createElement('a');
    home.href = new URL('../index.html', handbook).href;
    home.textContent = '手册首页';
    navigation.append(home, route, library);
    bar.append(navigation, label);
    host.prepend(bar);
  });
})();

function revealReadingSection() {
  let target;
  try { target = document.getElementById(decodeURIComponent(location.hash.slice(1))); } catch { return; }
  if (!target) return;
  let expanded = false;
  for (let node = target; node; node = node.parentElement) {
    if (node.matches('details:not([open])')) {
      node.open = true;
      expanded = true;
    }
  }
  if (expanded) target.scrollIntoView();
}
window.addEventListener('hashchange', revealReadingSection);
document.addEventListener('DOMContentLoaded', revealReadingSection);
// Page outline and reading position for long chapters.
document.addEventListener('DOMContentLoaded', () => {
 const main = document.querySelector('main') || document.body;
 if (main.querySelector('.open-outline')) return;
 const sections = [...main.querySelectorAll('h2')].filter(h=>h.textContent.trim() && !h.closest('template,dialog,[hidden]'));
 if (sections.length < 2) return;
 const rail = document.createElement('div');
 rail.className = 'read-position';
 rail.setAttribute('aria-hidden','true');
 const button = document.createElement('button');
 button.className = 'open-outline';
 button.type = 'button';
 button.textContent = '本页目录';
 const caption=document.createElement('span');
 caption.className='outline-current';
 caption.setAttribute('aria-hidden','true');
 button.prepend(caption);
 button.setAttribute('aria-haspopup','dialog');
 const dialog = document.createElement('dialog');
 dialog.className='reader-outline';
 dialog.setAttribute('aria-label','本页目录');
 const panel=document.createElement('div');
 const heading=document.createElement('strong');
 heading.textContent='本页目录';
 const close=document.createElement('button');
 close.type='button';close.textContent='关闭';
 close.onclick=()=>dialog.close();
 panel.append(heading,close);
 const nav=document.createElement('nav');
 nav.setAttribute('aria-label','各节标题');
 const entries=[main,...sections].map((el,i)=>{
   if(!el.id && i)el.id='reading-section-'+i;
   const a=document.createElement('a');
   a.textContent=i ? el.textContent.trim().replace(/\s+/g,' ').replace(/^(0\d)(?=[一-鿿])/,'$1　') : '回到页首';
   a.href=i ? '#'+encodeURIComponent(el.id) : '#';
   a.onclick=event=>{
     event.preventDefault();dialog.close();
     if(!i){location.hash='';window.scrollTo(0,0);return}
     for(let n=el.parentElement;n;n=n.parentElement)if(n.tagName==='DETAILS')n.open=true;
     if(location.hash!==a.hash)location.hash=a.hash;
     el.tabIndex=-1;el.focus({preventScroll:true});el.scrollIntoView({block:'start'});
   };
   nav.append(a);return a;
 });
 dialog.append(panel,nav);
 document.body.append(rail,button,dialog);
 button.onclick=()=>{
   let ix=0;
   sections.forEach((s,i)=>{if(s.getClientRects().length && s.getBoundingClientRect().top<innerHeight*.4)ix=i+1});
   entries.forEach((a,i)=>{if(i===ix)a.setAttribute('aria-current','location');else a.removeAttribute('aria-current')});
   dialog.showModal();
   entries[ix].scrollIntoView({block:'nearest'});
 };
 dialog.onclick=e=>{if(e.target===dialog)dialog.close()};
 let waiting=false;
 const update=()=>{
   if(waiting)return;
   waiting=true;
   requestAnimationFrame(()=>{
     const max=document.documentElement.scrollHeight-innerHeight;
     rail.style.transform='scaleX('+(max>0?Math.min(1,Math.max(0,scrollY/max)):0)+')';
     button.hidden=max<400 || scrollY<275 || max-scrollY<64;
     if (!button.hidden && innerWidth<=1120) {
       let current=-1;
       sections.forEach((h,i)=>{if(h.getClientRects().length && h.getBoundingClientRect().top<innerHeight*.35)current=i});
       const title=current>=0 ? entries[current+1].textContent : main.querySelector('h1')?.textContent || '';
       if (caption.textContent!==title) caption.textContent=title;
     }
     waiting=false;
   });
 };
 window.addEventListener('scroll',update,{passive:true});
 window.addEventListener('resize',update);
 document.addEventListener('toggle',update,true);
 update();
 if(location.hash.startsWith('#reading-section-'))revealReadingSection();
});

// The chapter guide uses headings already on the page, including folded material.
document.addEventListener('DOMContentLoaded',()=>{
 const chapters={
 "硬件读图基础.html": {
  "need": "只需认识电压、电流和电阻。",
  "aim": "从DCBUS顺着R6、R7找到AGND，再把中点的2V换成程序读数。",
  "exit": "读到能解释并联负载为什么让读数偏低，就可以选路线了。",
  "heads": [
   "一、先找电流的往返路径",
   "三、从同一个网名读到程序里的电压",
   "五、换板读图 图纸上的三组数都能对上吗？"
  ],
  "next": "机器人硬件番外/整机板卡学习路线.html"
 },
 "01 原件与学习手册怎么配合.html": {
  "need": "能辨认器件位号与网络名。",
  "aim": "从一根DQ0出发，在图纸、PCB和装配文件之间确认同一对象。",
  "exit": "给出芯片两端的焊盘及文件出处。",
  "heads": [
   "本章必学",
   "从一根DQ0读懂整套工程文件",
   "阅读自查"
  ],
  "next": "02 嘉立创工艺与打样成本.html"
 },
 "02 嘉立创工艺与打样成本.html": {
  "need": "能区分焊盘、钻孔与孔壁。",
  "aim": "把孔径和环宽还原成外径，再算相邻焊盘间能留下多少铜间隙。",
  "exit": "指出限制来自板厂能力还是布局余量。",
  "heads": [
   "本章必学",
   "这块六层板能按嘉立创常规工艺做吗",
   "阅读自查"
  ],
  "next": "03 嘉立创EDA专业版设计与生产输出.html"
 },
 "03 嘉立创EDA专业版设计与生产输出.html": {
  "need": "知道铜层、阻焊和丝印的用途。",
  "aim": "沿同一器件核对符号、封装、物料与贴片坐标。",
  "exit": "能从一套输出中指出会让装配方向出错的字段。",
  "heads": [
   "本章必学",
   "像接手生产文件一样审一次交付包",
   "阅读自查"
  ],
  "next": "04 拆读H7MS-Core-A1与达妙DM-MC02控制板.html"
 },
 "04 拆读H7MS-Core-A1与达妙DM-MC02控制板.html": {
  "need": "会按页码和网名跨页追线。",
  "aim": "分清板上供电、总线和调试口，再对照每一端的方向。",
  "exit": "在第二张板图上独立找到电源入口与复位路径。",
  "heads": [
   "本章必学",
   "沿达妙DM-MC02的三个接口读图",
   "阅读自查"
  ],
  "next": "05 STM32H743四层最小主控板.html"
 },
 "05 STM32H743四层最小主控板.html": {
  "need": "知道复位与时钟各自控制什么。",
  "aim": "把最小系统的启动条件排好次序，再看电流如何返回电源。",
  "exit": "能为无启动迹象选出两个有先后关系的测点。",
  "heads": [
   "本章必学",
   "在一张H743整板图上分开调试与USB",
   "阅读自查"
  ],
  "next": "06 STM32H743与16位FMC SDRAM主控板.html"
 },
 "06 STM32H743与16位FMC SDRAM主控板.html": {
  "need": "能辨认地址线、数据线和时钟。",
  "aim": "从一笔外存写入找出片选、字节选通和实际参与的DQ线。",
  "exit": "用不同测试图样区分某位固定与地址混叠。",
  "heads": [
   "本章必学",
   "从数据位、字节屏蔽读到一次可解释的写入",
   "阅读自查"
  ],
  "next": "07 Cadence Allegro高速约束管理.html"
 },
 "07 Cadence Allegro高速约束管理.html": {
  "need": "理解走线传播需要时间。",
  "aim": "先规定测量端点，再看约束是否覆盖焊盘、换层与支路。",
  "exit": "能解释两个等长报告为何可能得出不同结论。",
  "heads": [
   "本章必学",
   "在约束管理器里明确测量端点",
   "阅读自查"
  ],
  "next": "08 瑞芯微载板与启动调试.html"
 },
 "08 瑞芯微载板与启动调试.html": {
  "need": "知道模块和底板的分工。",
  "aim": "从底板电源入口追到复位释放，再辨认第一条串口信息。",
  "exit": "能区分供电没建立、模块未启动与串口观察错误。",
  "heads": [
   "本章必学",
   "从底板输入追到第一行启动日志",
   "阅读自查"
  ],
  "next": "09 RK3566与LPDDR4选型及扇出.html"
 },
 "09 RK3566与LPDDR4选型及扇出.html": {
  "need": "能在PCB上跟踪同一网络换层。",
  "aim": "把一组DQ和自己的DQS配对，再检查每次换层的参考平面。",
  "exit": "能指出哪一处扇出需要同时检查过孔与回流。",
  "heads": [
   "本章必学",
   "先认字节组，再换到有PCB证据的板上量线",
   "阅读自查"
  ],
  "next": "10 RK3566与LPDDR4核心板验证.html"
 },
 "10 RK3566与LPDDR4核心板验证.html": {
  "need": "理解读写时钟与采样窗口。",
  "aim": "把内存训练日志与供电和初始化的先后顺序对齐。",
  "exit": "提出一个只改一个条件就能检查的启动假设。",
  "heads": [
   "本章必学",
   "用启动停在哪一步决定下一张图",
   "阅读自查"
  ],
  "next": "11 RK3588核心板或主控板.html"
 },
 "11 RK3588核心板或主控板.html": {
  "need": "知道核心板与载板各自提供哪些电源。",
  "aim": "在同一套工程上追供电、启动介质和调试路径。",
  "exit": "能指出换板后哪些实装信息必须重新核对。",
  "heads": [
   "本章必学",
   "在同一套核心板与底板间追四条路径",
   "阅读自查"
  ],
  "next": "从原理图到首板验证的参考工程导读.html"
 },
 "greentor的STM32H743IIT6核心板与底板.html": {
  "need": "会按连接器针号对照两张图。",
  "aim": "先辨认两个3.3V电源域，再看哪一颗芯片真正执行了程序。",
  "exit": "能解释调试器枚举成功为何不能证明主控外存正常。",
  "heads": [
   "一 先固定两张图的坐标",
   "二 各读一条5V到3.3V的路径",
   "从U10的地址脚读到一个掉电保存的字节"
  ],
  "next": "imrx的RK3588四层测试板.html"
 },
 "imrx的RK3588四层测试板.html": {
  "need": "能读懂电源树和上电顺序。",
  "aim": "从变换器输出找到用电端，区分板图能说明的连接与训练日志能说明的启动阶段。",
  "exit": "列出四层板内存连线还需哪些测量资料。",
  "heads": [
   "一 先区分工程板型、图框和物料",
   "二 从第5页的变换器追到第3页的负载",
   "四 从四层PCB读到一次可重复的启动判据"
  ],
  "next": "Rockchip RV摄像机与OpenIPC选学支线.html"
 },
 "lixidixi的STM32H743IIT6开发板.html": {
  "need": "知道线性稳压器的压差与耗散。",
  "aim": "先用位号区分版本，再核对供电和例程使用的外设。",
  "exit": "能区分存储测试失败与显示接口失败。",
  "heads": [
   "一 先用三个位置辨认板版",
   "二 从5V供电算到稳压器损耗",
   "五 将存储与显示分开验收"
  ],
  "next": "greentor的STM32H743IIT6核心板与底板.html"
 },
 "Rockchip RV摄像机与OpenIPC选学支线.html": {
  "need": "已能从串口定位启动阶段。",
  "aim": "把传感器电源、参考时钟、控制总线和图像数据分别追到接收端。",
  "exit": "说清能读传感器ID之后还差哪段采集路径。",
  "heads": [
   "精读一块板 从H1到第一帧",
   "按板型对读原图、设备树与驱动"
  ],
  "next": "全书模块与学习目标.html"
 },
 "从原理图到首板验证的参考工程导读.html": {
  "need": "认识原理图、PCB、BOM和制造文件。",
  "aim": "选同一个板版，从外存数据线追到实际焊盘与生产输出。",
  "exit": "给出足以继续做首板核查的文件组合。",
  "heads": [
   "按工程拆读",
   "必学 · UCL-CPUM-H7-2的外置内存与启动",
   "三个立创EDA工程怎样选读"
  ],
  "next": "lixidixi的STM32H743IIT6开发板.html"
 },
 "EVSPIN32G4合封电调评估板.html": {
  "need": "能分清上管、下管与续流路径。",
  "aim": "在STSPIN32G4和外置MOSFET之间找出驱动电流与负载电流的分界。",
  "exit": "能说明哪一路测量能辨别电压限幅与电流误差。",
  "heads": [
   "一、先分清三个电流回路",
   "二、先找能让控制器启动的电源",
   "六、误差已经归零，为什么三相占空比仍不相等？"
  ],
  "next": "MCF8316AEVM合封电调评估板.html"
 },
 "IMCA超级电容控制器.html": {
  "need": "理解电容储能与电流正方向。",
  "aim": "分别读出端电压、储能电压与支路电流，再判断什么时候切换功率方向。",
  "exit": "能解释断开负载后为什么电压会回弹。",
  "heads": [
   "为什么换MOS管，又为什么重新布板？",
   "从定时器输出追到四颗MOS管",
   "把电子负载设置与功率响应放在一起读"
  ],
  "next": "../全书模块与学习目标.html"
 },
 "MCF8316AEVM合封电调评估板.html": {
  "need": "读过六步换相和三相桥。",
  "aim": "从供电、速度命令、启动状态读到FG反馈。",
  "exit": "能区分主机通信成功与电机已达到目标转速。",
  "heads": [
   "一、从三相桥到速度闭环",
   "二、从J7找出母线与通信电源",
   "七、从一次速度请求追到FG的两个边沿"
  ],
  "next": "南京邮电大学Potential战队N630电调.html"
 },
 "主控与扩展.html": {
  "need": "能辨认电源、复位和调试引脚。",
  "aim": "沿上电与采样路径读到程序能使用的数据。",
  "exit": "判断错误来自物理量、ADC码还是板型配置。",
  "heads": [
   "先判断主控处在哪种上电状态",
   "从插针追到ADC",
   "换板读图 软件显示18.15V，母线一定是18.15V吗？"
  ],
  "next": "通信与调试.html"
 },
 "供配电与储能.html": {
  "need": "会用电流和电阻求压降。",
  "aim": "从电池端沿连接器到负载端，逐段找出电压在哪里变化。",
  "exit": "能分别说明稳态压降和负载突变时的瞬时跌落。",
  "heads": [
   "电池接入以后，电能去了哪里？",
   "仪表3.3V从哪里来",
   "换板读图 4.742V是在哪里量到的？"
  ],
  "next": "功率测量.html"
 },
 "功率测量.html": {
  "need": "知道功率等于同一时刻的电压乘电流。",
  "aim": "沿分流器差分端、仪表寄存器与显示任务追一条测量结果。",
  "exit": "能用第二个测点区分增益偏差与更新滞后。",
  "heads": [
   "先分清两个电压",
   "第3页图2的三个电压",
   "换板读图 电流变了，功率为什么还是0W？"
  ],
  "next": "主控与扩展.html"
 },
 "南京邮电大学Potential战队N630电调.html": {
  "need": "读过三相桥与低侧分流采样。",
  "aim": "把采样支路的位号与ADC索引、板型配置和换算函数配在一起。",
  "exit": "能说明更换目标电机后哪几项比例或限制需要重查。",
  "heads": [
   "1 从分流器读到ADC",
   "尖峰被滤掉，电流就采准了吗",
   "读图问题"
  ],
  "next": "IMCA超级电容控制器.html"
 },
 "哈尔滨工业大学（深圳）南工骁鹰Jetson NX载板.html": {
  "need": "了解常供电与受控电源。",
  "aim": "按常供电、管理器启动、模块使能、复位和串口日志逐步核对。",
  "exit": "能从中断入口追到实际链接的电源良好信号回调。",
  "heads": [
   "1 确认作者板与管理工程",
   "2 从24V输入读到常供电的管理器",
   "6 用作者工具链验证发布映像"
  ],
  "next": "../全书模块与学习目标.html"
 },
 "姿态与位置传感.html": {
  "need": "了解片选、时钟和数据就绪。",
  "aim": "从传感器安装方向追到原始字节，再换成带符号的三轴样本。",
  "exit": "用时间戳和就绪事件分辨静止与旧数据。",
  "heads": [
   "先问传感器跟着谁动",
   "共享总线上的两枚器件",
   "换板读图 连续两次三轴值相同，能说明陀螺仪停了吗？"
  ],
  "next": "小电脑与载板.html"
 },
 "小电脑与载板.html": {
  "need": "能辨认电压轨和串口方向。",
  "aim": "先确认模块供电和复位，再从启动阶段追到第一帧。",
  "exit": "能说明日志出现与可用帧交付各自证明什么。",
  "heads": [
   "1 从12V入口追到模块的5V脚",
   "2 分清电源已建立和模块获准启动",
   "初读自查"
  ],
  "next": "视觉采集与帧同步.html"
 },
 "底盘轮端与机械臂关节.html": {
  "need": "知道电机电流方向和编码器计数的含义。",
  "aim": "跟随一次速度请求，比较左右轮的给定与返回值。",
  "exit": "先判定底盘转向，再选读关节与夹爪。",
  "heads": [
   "从Pololu左轮读懂方向与占空比",
   "一条负速度命令",
   "初读自查"
  ],
  "next": "姿态与位置传感.html"
 },
 "整机板卡学习路线.html": {
  "need": "读完一条电压采样链即可开始。",
  "aim": "以左转为观察事件，追到电池、车轮与记录端。",
  "exit": "找出能证明车轮实际转向的反馈量。",
  "heads": [
   "整机第一课 底盘向左转，怎样从记录里确认？",
   "1 装配、线束与保护",
   "整机读图自查 底盘起步后，为什么画面停了一下？"
  ],
  "next": "装配、线束与保护.html"
 },
 "装配、线束与保护.html": {
  "need": "会沿一条供电路径寻找往返端。",
  "aim": "把插头、焊点、分流器和线束分别看作带电阻的连接。",
  "exit": "能选出区分接触压降与电源跌落的两对测点。",
  "heads": [
   "先找到承载电流的铜",
   "把接口图、采样图与供电图连起来",
   "换板判断 电流下降能否证明是软件切断了负载？"
  ],
  "next": "供配电与储能.html"
 },
 "西浦太仓OmniX战队OmniSense 1惯性测量模组.html": {
  "need": "能分清SPI时钟和片选。",
  "aim": "分别核对BMI088两路片选与各自数据格式。",
  "exit": "能说明首个有效样本需要哪些读回与时序证据。",
  "heads": [
   "预备知识、学习目标与验证依据",
   "U6与U9之间的四根控制线",
   "读图问题"
  ],
  "next": "哈尔滨工业大学（深圳）南工骁鹰Jetson NX载板.html"
 },
 "视觉采集与帧同步.html": {
  "need": "理解时钟沿、行有效和帧边界。",
  "aim": "让同一帧从接收端经过DMA，到达应用可以读取的缓冲区。",
  "exit": "说明DMA完成和一帧完成为何可能发生在不同时间。",
  "heads": [
   "先画出一帧的边界",
   "跟一帧走到image_buf",
   "换板读图 搬完38400个字，够一帧吗？"
  ],
  "next": "遥测记录与人机界面.html"
 },
 "通信与调试.html": {
  "need": "能区分逻辑电平与总线差分电压。",
  "aim": "从CAN引脚和收发器读到一帧数据的字节序与符号。",
  "exit": "能判断消息停在物理层、过滤器还是应用层。",
  "heads": [
   "从PB9走到双绞线",
   "从一个原始帧复核符号",
   "换板读图 J8收到了一帧，J15为什么没有记录？"
  ],
  "next": "底盘轮端与机械臂关节.html"
 },
 "遥测记录与人机界面.html": {
  "need": "能分辨采样时刻与显示刷新时刻。",
  "aim": "跟一条记录经过缓存和存储，再核对主机取回的字段。",
  "exit": "能说清一条曲线少一个点时先核对哪两个序号。",
  "heads": [
   "测量任务如何计能",
   "一笔绘图如何抵达屏幕",
   "初读自查"
  ],
  "next": "../机器人硬件系统与开源工程导读.html"
 },
 "长安大学VGD战队LinkZap三端校准系统.html": {
  "need": "理解零点与增益误差。",
  "aim": "把参考端、被校板与上位机的同一组采样配对。",
  "exit": "能指出校准拟合与独立验收各自需要的数据。",
  "heads": [
   "预备知识、学习目标与验证依据",
   "从控制板U3找到被校通道",
   "读图问题"
  ],
  "next": "西浦太仓OmniX战队OmniSense 1惯性测量模组.html"
 },
 "香港科技大学ENTERPRIZE战队G4主控板V2.html": {
  "need": "读过CAN收发器与终端电阻。",
  "aim": "把核心板与扩展板的网络配对，再追控制器过滤与回调。",
  "exit": "区分接插件可达、控制器收到和应用已处理。",
  "heads": [
   "预备知识、学习目标与验证依据",
   "从U4追到扩展板J8",
   "读图问题"
  ],
  "next": "长安大学VGD战队LinkZap三端校准系统.html"
 },
 "机器人硬件系统与开源工程导读.html": {
  "need": "了解供电、控制与反馈的方向。",
  "aim": "先跟一个编码器样本，再换到相同功能的另一块板。",
  "exit": "用一项测量排除两种可能解释中的一种。",
  "heads": [
   "必学 · 从整机走到一帧数据",
   "从磁编码器追到达妙CAN1",
   "八组工程判断题"
  ],
  "next": "全书模块与学习目标.html"
 },
 "电调与FOC基础.html": {
  "need": "认识直流电源、电阻和电感。",
  "aim": "从半桥电流路径学到六步换相，再看电流反馈为什么要与转子位置配合。",
  "exit": "能指出有效采样窗口，再进入FOC整定与工程对读。",
  "heads": [
   "一、用半桥把直流电压加到绕组",
   "二、让磁场依次转过六个扇区",
   "读图实战 一次电流反馈怎样回到桥臂"
  ],
  "next": "机器人硬件番外/EVSPIN32G4合封电调评估板.html"
 },
 "Algernon迷宫机器人.html": {
  "need": "能辨认总线地址与复位脚。",
  "aim": "跟随一次上电分配多路测距地址。",
  "exit": "用单路复位检验地址冲突的解释。",
  "heads": [
   "01 先确定观察量",
   "02 沿信号读图",
   "06 独立判断"
  ],
  "next": "Micro-Wheeled_leg-Robot双轮腿机器人.html"
 },
 "Circuit-Digest LiteWing微型四旋翼.html": {
  "need": "知道三轴方向与加速度单位。",
  "aim": "将安装方向和程序的轴映射一一配对。",
  "exit": "能区分符号颠倒与偏置。",
  "heads": [
   "01 先确定观察量",
   "02 沿信号读图",
   "06 独立判断"
  ],
  "next": "乐鑫ESP-Drone主板与光流扩展板.html"
 },
 "Dummy-Robot六轴机械臂.html": {
  "need": "了解传动比和负载轴。",
  "aim": "把关节角度换算到电机端，再回读报文字段。",
  "exit": "区分转数比例错误与丢帧。",
  "heads": [
   "01 先确定观察量",
   "02 沿信号读图",
   "06 独立判断"
  ],
  "next": "Ratatouille 3团队Remi 3迷宫机器人.html"
 },
 "ElectronBot桌面机器人.html": {
  "need": "理解关节零位和计数范围。",
  "aim": "从目标角读到缓存更新与输出。",
  "exit": "解释DMA结束时关节可能还未到位的原因。",
  "heads": [
   "01 先确定观察量",
   "02 沿信号读图",
   "06 独立判断"
  ],
  "next": "Dummy-Robot六轴机械臂.html"
 },
 "Micro-Wheeled_leg-Robot双轮腿机器人.html": {
  "need": "了解轮速符号与电压模式FOC。",
  "aim": "把左右轮各自的速度和转向分量分开。",
  "exit": "能通过左右轮反馈识别单侧方向错误。",
  "heads": [
   "01 先确定观察量",
   "02 沿信号读图",
   "06 独立判断"
  ],
  "next": "Open Dynamic Robot Initiative Solo12四足机器人.html"
 },
 "Open Dynamic Robot Initiative Solo12四足机器人.html": {
  "need": "会用时钟频率计算串行传输时间。",
  "aim": "按驱动板顺序估算轮询耗时，再核对返回帧。",
  "exit": "区分数据错误与传输超期。",
  "heads": [
   "01 先确定观察量",
   "02 沿信号读图",
   "06 独立判断"
  ],
  "next": "ElectronBot桌面机器人.html"
 },
 "Open32Drone微型无人机.html": {
  "need": "读过分压与RC建立过程。",
  "aim": "从开关接通到A0读数，计算采样过早时的偏差。",
  "exit": "能用两次不同延时的读数区分电池欠压与建立不足。",
  "heads": [
   "01 先确定观察量",
   "02 从开关后的电压追到A0",
   "06 独立判断"
  ],
  "next": "../全书模块与学习目标.html"
 },
 "Ratatouille 3团队Remi 3迷宫机器人.html": {
  "need": "了解红外发射与接收。",
  "aim": "沿一次扫描配对环境光和反射读数。",
  "exit": "能判断旧样本会怎样影响判墙。",
  "heads": [
   "01 先确定观察量",
   "02 沿信号读图",
   "06 独立判断"
  ],
  "next": "Open32Drone微型无人机.html"
 },
 "SparrowFlight微型四旋翼.html": {
  "need": "会读分压比和ADC码。",
  "aim": "从电池测量追到程序中的整数换算。",
  "exit": "能区分比例误差和整数截断。",
  "heads": [
   "01 先确定观察量",
   "02 沿信号读图",
   "06 独立判断"
  ],
  "next": "Circuit-Digest LiteWing微型四旋翼.html"
 },
 "乐鑫ESP-Drone主板与光流扩展板.html": {
  "need": "会识别总线时序和数据有效性。",
  "aim": "沿光流扩展板追到主控筛选样本的条件。",
  "exit": "能解释一次通信成功为何仍可能没有可用样本。",
  "heads": [
   "01 先确定观察量",
   "02 沿信号读图",
   "06 独立判断"
  ],
  "next": "Algernon迷宫机器人.html"
 }
};
 const filename=decodeURIComponent(location.pathname.split('/').pop());
 const row=chapters[filename],h=document.querySelector('main h1,body h1');
 if(!row||!h)return;
 const canon=s=>s.replace(/\s/g,'');
 const headings=[...document.querySelectorAll('h2')];
 const make=(tag,cls,value)=>{const n=document.createElement(tag);n.className=cls;if(value)n.textContent=value;return n};
 const lead=make('aside','lesson-guide');lead.setAttribute('aria-label','本章学习顺序');
 const intro=make('div','lesson-task');
 intro.append(make('b','','读前准备'),document.createTextNode(row.need),make('p','',row.aim));
 const steps=make('div','lesson-jumps');
 row.heads.forEach((s,i)=>{
  const to=headings.find(el=>canon(el.textContent)===canon(s));
  if(!to)return;
  if(!to.id)to.id='lesson-part-'+(i+1);
  const a=make('a','',['01　基础','02　读图','03　自查'][i]);
  a.href='#'+encodeURIComponent(to.id);a.title=s;
  a.addEventListener('click',()=>{for(let n=to;n;n=n.parentElement)if(n.matches('details'))n.open=true});
  steps.append(a);
 });
 const check=make('details','lesson-exit');
 check.append(make('summary','','读到哪里可以停？'),make('p','',row.exit));
 const cases=[...document.querySelectorAll('details.evidence-test')];
 if(cases.length){
  const list=make('ul','lesson-cases');
  cases.forEach((test,i)=>{
   if(!test.id)test.id='lesson-judgment-'+(i+1);
   const li=make('li',''),target=make('a','',test.querySelector('summary').textContent);
   target.href='#'+test.id;
   target.addEventListener('click',()=>{for(let n=test;n;n=n.parentElement)if(n.matches('details'))n.open=true});
   li.append(target);list.append(li);
   if(location.hash===target.hash)target.click();
  });
  check.append(list);
 }
 const link=make('a','','下一节　'+row.next.split('/').pop().replace(/\.html$/,''));
 link.href=row.next;check.append(link);lead.append(intro,steps,check);
 h.after(lead);
 const old=h.parentElement.querySelector(':scope > .sim-nav');
 if(old){
  const drawer=make('details','lesson-tools');
  drawer.append(make('summary','','本章实验与波形'));
  old.before(drawer);drawer.append(old);
 }
});

// Reader responses stay in this document unless the reader downloads a copy.
document.addEventListener('DOMContentLoaded',()=>{
 document.querySelectorAll('details.evidence-test').forEach((item,index)=>{
  const node=document.createElement('div');
  node.className='ev-notes';
  const id='ev-form-'+(index+1);
  node.innerHTML='<button class="ev-start" type="button" aria-controls="'+id+'" aria-expanded="false">写下我的判断</button>'+
   '<div id="'+id+'" hidden><p>先写预期，再展开下方两处观测。答题内容只在本页保留，离开前可下载。</p>'+
   '<label>信号从哪里出发，经过什么，在哪里读回？<textarea rows="2"></textarea></label>'+
   '<label>这里为什么这样选？换一种方案会怎样？<textarea rows="2"></textarea></label>'+
   '<label>哪一项观测能区分两种原因？写下预期结果与单位。<textarea rows="3"></textarea></label>'+
   '<label>核对后，我还需要确认什么？<textarea rows="2"></textarea></label>'+
   '<button class="ev-save" type="button" disabled>下载本题记录</button><span role="status"></span></div>';
  const button=node.firstElementChild,panel=node.lastElementChild;
  const fields=Array.from(panel.querySelectorAll('textarea'));
  const save=panel.querySelector('button'),status=panel.querySelector('[role=status]');
  const title=item.querySelector('summary').textContent.trim();
  const topic=decodeURIComponent(location.pathname.split('/').pop()).replace(/\.html$/,'');
  button.onclick=()=>{
   panel.hidden=!panel.hidden;
   button.setAttribute('aria-expanded',String(!panel.hidden));
   button.textContent=panel.hidden?'写下我的判断':'收起作答';
   if(!panel.hidden)fields[0].focus();
  };
  panel.oninput=()=>{
   const n=fields.filter(t=>t.value.trim()).length;
   save.disabled=!n;
   status.textContent=n?'已填写'+n+'项，共4项':'';
  };
  save.onclick=()=>{
   const answer=[topic,title,item.querySelector('.ev-condition').textContent.trim(),
    ...fields.map(t=>t.parentElement.firstChild.textContent+'\r\n'+(t.value.trim()||'待填写'))];
   const url=URL.createObjectURL(new Blob(['\ufeff'+answer.join('\r\n\r\n')],{type:'text/plain;charset=utf-8'}));
   const a=document.createElement('a');
   a.href=url;a.download=topic+'-工程判断-'+(index+1)+'.txt';node.append(a);a.click();a.remove();
   setTimeout(()=>URL.revokeObjectURL(url),30000);
  };
  item.querySelector(':scope > details').before(node);
 });
});

// 教学模型只使用本页给定的数值，不连接实物。
(() => {
'use strict';
const f=(n,d=2)=>Number(n.toFixed(d)).toLocaleString('zh-CN',{useGrouping:false,maximumFractionDigits:d});
const {abs,ceil,floor,exp,log,log2,min,max,round,sqrt,sin,cos,PI}=Math;
const hex=(n,width=4)=>'0x'+n.toString(16).toUpperCase().padStart(width,'0');
function ladder(x) {
 const l=(3-sqrt(5))/2, h=3-l;
 return [100*(1-(h*exp(-l*x)-l*exp(-h*x))/(h-l)),'理想缓冲时为'+f(100*(1-(1+x)*exp(-x)))+'%'];
}
function infra(t,i,c){
 const mv=3300-i*(1-exp(-t/c)),code=round(4095*mv/3300);
 return [code,'IR_Right约'+f(mv,1)+'mV，bit0＝'+Number(code<=4050)];
}


const models={
  boost:[(a,b,c)=>[14/3*b*100/(a*c),'BAT_ADC约'+f(a/2,2)+'V，转换损耗约'+f(14/3*b*(100/c-1),1)+'mW'],[["电池电压", "V", 3, 4.2, 0.1, 3.8], ["输出电流", "mA", 50, 450, 10, 200], ["假设效率", "%", 75, 95, 1, 90]], ["输入电流", "mA", 1], ["低电压同负载", 3.2, 200, 90]],
  imu:[(a,b,c)=>[1000-9000*(b+3)/a-c,'传输'+(9*(b+3))+'个时钟，线时约'+f(9000*(b+3)/a,1)+'µs'],[["总线频率", "kHz", 100, 400, 25, 400], ["数据字节", "B", 14, 28, 1, 14], ["附加等待", "µs", 0, 800, 10, 100]], ["每毫秒余量", "µs", 1], ["慢速总线", 100, 14, 100]],
  flow:[(a,b,c)=>[-b*1000/((a+1)*c),'accpx＝'+(-b)+'，入队间隔'+((a+1)*c)+'ms'],[["拒收次数", "帧", 0, 6, 1, 0], ["末帧ΔY", "计数", -30, 30, 1, -3], ["读取间隔", "ms", 5, 40, 1, 20]], ["X轴计数率", "计数/秒", 1], ["漏掉两帧", 2, -3, 20]],
  wheel:[(a,b,c)=>[(b-a)/c,'电阻两端'+f(b-a,2)+'V，等效铜损'+f((b-a)**2/c,3)+'W'],[["反电动势", "V", 0, 4, 0.1, 1], ["等效电压", "V", 0, 4, 0.1, 2], ["等效电阻", "Ω", 1, 4, 0.1, 2]], ["稳态电流", "A", 2], ["提高转速", 3, 2, 2]],
  servo:[(a,b,c)=>[(1+a)*b*180000/(2750*c),'两次新样本相隔'+(a+1)*c+'ms，按真实间隔为'+f(b*180000/(2750*c),1)+'°/s'],[["重复旧值", "轮", 0, 5, 1, 0], ["每轮新增", "码", 5, 80, 5, 25], ["控制周期", "ms", 2, 10, 1, 5]], ["追赶时表观速度", "°/s", 1], ["重复一轮", 1, 25, 5]],
  ladder:[(a,b,c)=>ladder(a/(b*c)),[["阶跃后时间", "µs", 0, 1500, 10, 100], ["每级电阻", "kΩ", 0.5, 2, 0.1, 1], ["每级电容", "nF", 50, 200, 10, 100]], ["VREF完成比例", "%", 2], ["等待五个RC", 500, 1, 100]],
  infra:[(a,b,c)=>infra(a,b,c),[["采样延时", "µs", 0, 600, 5, 100], ["光电流", "µA", 10, 100, 5, 50], ["接收电容", "nF", 50, 300, 10, 100]], ["槽0读数", "码", 0], ["延迟采样", 300, 50, 100]],
  bit:[(a,b,c)=>[a&~(1<<b),'写入'+hex(a,2)+'，读回'+hex(a&~(1<<b),2)+'，异或'+hex(a&(1<<b),2)],[["写入字节", "", 0, 255, 1, 165], ["固定低位序", "", 0, 7, 1, 0]], ["读回十进制值", "码", 0], ["换互补图案", 90, 0]],
  via:[(a,b,c)=>[1000*(b-a-c-.2),'单边名义焊环'+f((a-.3)*500,1)+'µm，盘间空隙'+f(b-a,3)+'mm'],[["铜盘直径", "mm", 0.35, 0.65, 0.01, 0.4], ["中心距", "mm", 0.65, 1, 0.01, 0.8], ["线宽", "mm", 0.08, 0.2, 0.01, 0.12]], ["通道余量", "µm", 0], ["扩大铜盘", 0.5, 0.8, 0.12]],
  origin:[(a,b,c)=>[1000*a*sin(b*PI/180)+c,'旋转贡献'+f(1000*a*sin(b*PI/180),1)+'µm，平移贡献'+c+'µm'],[["距原点", "mm", 0, 160, 0.01, 113.24], ["整板偏角", "°", -0.5, 0.5, 0.01, 0.1], ["原点偏移", "µm", -100, 100, 5, 0]], ["纵向偏移", "µm", 1], ["只平移", 113.24, 0, 50]],
  canpair:[(a,b,c)=>[2-a,'H＝'+f(3.5+b)+'V，L＝'+f(1.5+b+a)+'V，共模'+f(2.5+b+a/2)+'V'],[["L线额外变化", "V", -1, 1.5, 0.1, 0], ["共同变化", "V", -1, 1, 0.1, 0]], ["差分电压", "V", 2], ["两线同升", 0, 0.5]],
  usbrc:[(a,b,c)=>[log(9)*(a+b)*c/1000,'占全速位宽约'+f(log(9)*(a+b)*c*.0012,2)+'%'],[["附加电容", "pF", 0, 40, 1, 3], ["已有负载", "pF", 5, 50, 1, 15], ["等效源阻", "Ω", 25, 75, 1, 45]], ["上升时间", "ns", 2], ["加大电容", 30, 15, 45]],
  dqm:[(a,b,c)=>[(c?165:60)*256+(b?90:a),'读回'+hex((c?165:60)*256+(b?90:a))+'，写入'+(2-b-c)+'个字节'],[["输入低字节", "", 0, 255, 1, 195], ["LDQM", "", 0, 1, 1, 0], ["UDQM", "", 0, 1, 1, 1]], ["写后无符号值", "码", 0], ["改写高字节", 195, 1, 0]],
  skew:[(a,b,c)=>[a*b-180+c,'数据板级延时'+f(a*b,1)+'ps，参考线180ps'],[["数据单位延时", "ps/mm", 5, 7, 0.1, 6], ["数据铜长", "mm", 25, 35, 0.5, 30], ["额外相对延时", "ps", -40, 40, 1, 0]], ["到达差", "ps", 1], ["相同铜长换层", 6.5, 30, 0]],
  cm3:[(a,b,c)=>[5*a*(100/b-1),'线性方案耗散'+f(7*a)+'W，开关方案输入约'+f(500*a/(12*b),2)+'A'],[["模块电流", "A", 0.2, 3, 0.1, 1], ["假设效率", "%", 75, 95, 1, 90]], ["降压级损耗", "W", 2], ["负载增加1A", 2, 90]],
  dqwindow:[(a,b,c)=>[abs(b)*a/10000,'UI＝'+f(1e6/a,1)+'ps，数据'+(b<0?'较早':b>0?'较晚':'对齐')],[["传输率", "MT/s", 800, 4000, 100, 1600], ["有符号偏斜", "ps", -120, 120, 5, 60]], ["偏斜占UI", "%", 2], ["传输率翻倍", 3200, 60]],
  localcap:[(a,b,c)=>[1000*b*c/a,'电容需补出'+f(b*c)+'µC，未计ESR和寄生电感'],[["有效电容", "µF", 10, 100, 5, 40], ["电流缺口", "A", 0.1, 1, 0.1, 0.4], ["持续时间", "µs", 1, 10, 1, 5]], ["电容跌落", "mV", 1], ["容量减半", 20, 0.4, 5]],
  btb:[(a,b,c)=>[b/(.15+1/a),'各正常针'+f(b/(3+20/a))+'A，第四针'+f(b/(1+.15*a))+'A'],[["第四针电阻", "mΩ", 10, 200, 5, 20], ["负载电流", "A", 0.5, 4, 0.25, 2]], ["正向接点压降", "mV", 2], ["单针接触变差", 160, 2]],
  vcom:[(a,b,c)=>[c-ceil(a*b/10000),'暂停段约需'+ceil(a*b/10000)+'B，单字符'+f(1e7/b,1)+'µs'],[["主机暂停", "ms", 1, 30, 1, 5], ["波特率", "Bd", 57600, 230400, 57600, 115200], ["初始空位", "B", 32, 512, 32, 128]], ["剩余空位", "B", 0], ["暂停延长", 15, 115200, 128]],
  dvfs:[(a,b,c)=>[((.5+a*.00625)/.8)**2*b,'选中组'+hex(a,2)+'，目标'+f(.5+a*.00625,5)+'V'],[["所选组码值", "", 32, 72, 1, 48], ["相对频率", "%", 50, 150, 5, 100]], ["相对动态功耗", "%", 1], ["同频提高八码", 56, 100]],
  aliasing:[(a,b,c)=>[2**(a+b-17),'最高线性地址位权重'+f(2**(a+b-18),2)+'MiB'],[["行地址位数", "位", 11, 14, 1, 13], ["列地址位数", "位", 8, 11, 1, 9]], ["组织容量", "MiB", 0], ["少一位行地址", 12, 9]],
  csi:[(a,b,c)=>[2304*1296*10*a/b/1e6,'每帧有效载荷3.73248MB，模式参考'+(a===30?24:27)+'MHz'],[["每秒帧数", "fps", 25, 30, 5, 30], ["假想数据通道", "条", 1, 4, 1, 2]], ["每通道净速率", "Mbit/s", 2], ["切到25帧", 25, 2]],
  bootram:[(a,b,c)=>[c-a-b,'初始化前需'+(a+b)+'KiB，超额'+max(0,a+b-c)+'KiB'],[["早期数据", "KiB", 0, 96, 4, 32], ["栈与保留区", "KiB", 4, 32, 4, 12], ["可用片内区", "KiB", 32, 128, 16, 64]], ["启动前余量", "KiB", 0], ["提前放入缓存", 64, 12, 64]],
  hubload:[(a,b,c)=>[c-a-b,'总需求'+(a+b)+'MB/s，占用约'+f(100*(a+b)/c,1)+'%'],[["设备二", "MB/s", 0, 32, 1, 8], ["设备一", "MB/s", 0, 32, 1, 18], ["有效上行", "MB/s", 20, 45, 1, 32]], ["带宽余量", "MB/s", 0], ["两台并发", 18, 18, 32]],
  sample:[(a,b,c)=>[10*(100-a)/b-c,'单段低侧时间'+f(10*(100-a)/b)+'µs，周期'+f(1000/b)+'µs'],[["高侧占比", "%", 20, 99, 1, 80], ["开关频率", "kHz", 10, 40, 1, 20], ["所需时间", "µs", 1, 8, 0.5, 3]], ["采样余量", "µs", 2], ["靠近周期末端", 96, 20, 3]],
  imca:[(a,b,c)=>[(441-a*a)*c/(200*b),'电容释放'+f((441-a*a)/2)+'J，末端约需'+f(b*100/(a*c))+'A'],[["终点电压", "V", 8, 20, 1, 15], ["负载功率", "W", 10, 80, 5, 60], ["效率", "%", 75, 98, 1, 90]], ["理想支撑时间", "s", 2], ["下限降到10V", 10, 60, 90]],
  mcf:[(a,b,c)=>[1000/(a+b),'占空比'+f(100*a/(a+b))+'%，周期'+(a+b)+'µs'],[["高电平", "µs", 10, 200, 5, 50], ["低电平", "µs", 10, 200, 5, 50]], ["输入频率", "kHz", 2], ["周期加倍", 100, 100]],
  batlev:[(a,b,c)=>[b*150/(150+a),'A1约'+f(b*50/(150+a),3)+'V，误差'+f(-100*a/(150+a))+'%'],[["附加电导", "µS", 0, 50, 1, 0], ["开关后电压", "V", 5, 9, 0.1, 7.4]], ["理想还原电压", "V", 3], ["接入100kΩ", 10, 7.4]],
  buck:[(a,b,c)=>[(a-3.3)*3.3e6/(a*b*c),'理想占空比'+f(330/a)+'%，导通'+f(3300/(a*c),3)+'µs'],[["输入", "V", 8, 32, 1, 24], ["电感", "µH", 11, 44, 1, 22], ["开关频率", "kHz", 400, 1000, 50, 700]], ["电流峰峰纹波", "mA", 1], ["电感减半", 24, 11, 700]],
  kelvin:[(a,b,c)=>[b*(2+a)/2,'输入差分'+f(b*(2+a))+'mV，R5耗散'+f(2*b*b)+'mW'],[["额外铜阻", "mΩ", 0, 0.6, 0.01, 0.2], ["实际电流", "A", -12, 12, 0.5, 10]], ["推算电流", "A", 2], ["独立取样", 0, 10]],
  n630:[(a,b,c)=>[.05*b*exp(-a/c)*4095/3.3,'等待'+f(a/c)+'τ，距终值'+f(50*b*exp(-a/c),3)+'mV'],[["等待时间", "µs", 0, 4.7, 0.01, 0.47], ["电流阶跃", "A", 1, 15, 1, 10], ["时间常数", "µs", 0.2, 1, 0.01, 0.47]], ["残余误差", "码", 2], ["等待五倍τ", 2.35, 10, 0.47]],
  jetson:[(a,b,c)=>[6620*a*b/(16*4095),'ADC节点约'+f(6620*a*1000/(16*4095),1)+'mV，平均码413.75'],[["参考电压", "V", 3, 3.5, 0.01, 3.3], ["分压倍率", "倍", 19, 23, 0.1, 21]], ["估算放行点", "V", 3], ["参考下降", 3.1, 21]],
  gyro:[(a,b,c)=>[a*.07*b,'等效偏置'+f(.07*a)+'°/s，理想静止角速度为零'],[["残差", "码", -10, 10, 1, 2], ["持续时间", "s", 1, 60, 1, 10]], ["累计角度误差", "°", 2], ["校正残差", 0, 10]],
  buffers:[(a,b,c)=>[c-1-ceil(a*b/1000),'在用约'+ceil(a*b/1000)+'块，帧间隔'+f(1000/b,1)+'ms'],[["持有时间", "ms", 0, 200, 5, 100], ["帧率", "fps", 10, 60, 5, 30], ["可用缓冲", "块", 2, 10, 1, 4]], ["缓冲余量", "块", 0], ["提高帧率", 100, 60, 4]],
  ocr:[(a,b,c)=>[8000/a,'占比'+f(abs(b)*100/a)+'%，'+(b===0?'零给定':b<0?'反向':'正向')],[["计数上限", "", 200, 800, 20, 400], ["带符号命令", "计数", -200, 200, 10, -200]], ["PWM频率", "kHz", 2], ["上限加倍", 800, -200]],
  gripper:[(a,b,c)=>[min(b+20*c,max(b-20*c,1000+20*a)),'直接目标'+(1000+20*a)+'码，本轮最大变化'+(20*c)+'码'],[["请求行程", "%", 0, 100, 1, 80], ["当前原码", "码", 1000, 3000, 20, 2000], ["单次限制", "百分点", 1, 40, 1, 10]], ["提交位置", "码", 0], ["反向请求", 20, 2000, 10]],
  burger:[(a,b,c)=>[b-a*c/2000,'右轮'+f(b+a*c/2000,3)+'m/s，左轮轴速'+f((b-a*c/2000)/.033)+'rad/s'],[["左转角速度", "rad/s", 0, 2.5, 0.05, 1], ["前进速度", "m/s", 0, 0.2, 0.01, 0.1], ["轮距", "mm", 120, 220, 5, 160]], ["左轮线速度", "m/s", 3], ["内轮刚好停止", 1.25, 0.1, 160]],
  contact:[(a,b,c)=>[a*a*b/1000,'接点压降'+f(a*b,1)+'mV'],[["负载电流", "A", 0, 12, 0.5, 5], ["附加接触电阻", "mΩ", 1, 15, 1, 5]], ["单点耗散", "W", 3], ["电流翻倍", 10, 5]],
  little:[(a,b,c)=>[(a>=128?a-256:a)*256+b,'接收顺序'+hex(b,2)+'、'+hex(a,2)+'，寄存器字'+hex(a*256+b)],[["高字节", "", 0, 255, 1, 255], ["低字节", "", 0, 255, 1, 0]], ["有符号样本", "码", 0], ["符号位刚置位", 128, 0]],
  frame:[(a,b,c)=>[(b-a)*324,'相机有效'+a*324+'B，DMA等待'+b*324+'B'],[["有效行", "行", 244, 324, 80, 324], ["请求行", "行", 244, 324, 80, 324]], ["请求减实际", "B", 0], ["只改传感器", 244, 324]],
  canduty:[(a,b,c)=>[a*b*c/5000,'一帧占'+b*2+'µs，合计'+a*c+'帧/秒'],[["每节点发送频率", "Hz", 10, 500, 10, 100], ["每帧占用", "bit", 70, 140, 5, 120], ["节点数", "个", 1, 12, 1, 4]], ["总线需求", "%", 2], ["高并发", 400, 130, 10]],
  energy:[(a,b,c)=>[min(a,500)*b/3600,'计入'+min(a,500)+'ms，本次乘积'+min(a,500)*b*1000+'mW·ms'],[["成功间隔", "ms", 20, 1000, 20, 100], ["有符号功率", "W", -72, 72, 1, 36]], ["本笔能量", "mWh", 3], ["长间隔", 800, 36]],
  nor:[(a,b,c)=>[a+20,'取页内'+b+'～'+(a+b-1)+'，'+(b===32?'起点符合布局':'起点错误，长度仍可能对')],[["载荷长度", "B", 1, 64, 1, 3], ["取数起点", "B", 30, 36, 1, 32]], ["拼接长度", "B", 0], ["错开一个字节", 3, 33]],
  calib:[(a,b,c)=>[-20*b*exp(-a/100),'稳态变化'+20*b+'mV，此刻变化'+f(20*b*(1-exp(-a/100)),3)+'mV'],[["等待", "µs", 0, 800, 10, 100], ["差分步长", "mV", -10, 10, 1, 5]], ["距目标的有符号误差", "mV", 3], ["从高处回落", 100, -5]],
  fdcan:[(a,b,c)=>[a*262144,hex(a,3)+'写成'+hex(a*262144,8)+'，载荷首字节'+hex(b,2)],[["标准ID", "", 0, 2047, 1, 291], ["首字节序号", "", 0, 255, 1, 42]], ["标识位段十进制", "", 0], ["只改序号", 291, 43]],
  park:[(a,b,c)=>[(2*sin(a*PI/180)+4/sqrt(3)*cos(a*PI/180))*b/100,'Id＝'+f((-2*cos(a*PI/180)+4/sqrt(3)*sin(a*PI/180))*b/100,3)+'A，矢量长度'+f(sqrt(28/3)*b/100,3)+'A'],[["电角度", "°", 0, 360, 1, 0], ["测量倍率", "%", 80, 120, 1, 100]], ["q轴电流", "A", 3], ["角度偏30°", 30, 100]],
  rangeadc:[(a,b,c)=>[floor(a*4096/((b+1)*3.3)),'中点'+f(a/(b+1),3)+'V，母线步长'+f(3300*(b+1)/4096,2)+'mV/码'],[["母线电压", "V", 6, 24, 0.5, 22], ["上臂", "kΩ", 10, 18, 8, 10]], ["量化结果", "码", 0], ["换18kΩ上臂", 22, 18]],
  ready:[(a,b,c)=>[max(0,floor(a*b/1000)-1),'已完成'+floor(a*b/1000)+'次，间隔'+f(1000/b,3)+'ms'],[["等待", "ms", 1, 80, 1, 20], ["转换率", "SPS", 128, 256, 128, 128]], ["未单独保存的结果", "笔", 0], ["加快转换", 20, 256]],
  ttl:[(a,b,c)=>[a-10000/b,'一字节'+f(10000/b)+'µs，距应答还有'+f(10000/b+20-a)+'µs'],[["切换时刻", "µs", 0, 120, 1, 15], ["波特率", "kBd", 100, 1000, 100, 1000]], ["相对停止位结束", "µs", 2], ["切得太早", 5, 1000]],
  wrap:[(a,b,c)=>[(a-b+540)%360-180,'直接相减为'+(a-b)+'°'],[["当前角度", "°", 0, 359, 1, 1], ["上次角度", "°", 0, 359, 1, 359]], ["最短有向差", "°", 0], ["跨越半圈", 179, 359]],
  pd:[(a,b,c)=>[a-b*c/1000,'导线压降'+f(b*c)+'mV，请求值固定为12V'],[["实测源端", "V", 5, 12, 1, 12], ["负载", "A", 0, 2, 0.1, 1], ["往返电阻", "mΩ", 20, 300, 10, 100]], ["导线末端电压", "V", 2], ["仅有5V", 5, 1, 100]],
  bridgeadc:[(a,b,c)=>[a*b/50,'归一化信号'+f(a/50,3)+'mV/V'],[["载荷比例", "%", 0, 100, 5, 50], ["桥路激励", "V", 1.5, 5, 0.1, 3]], ["电桥输出", "mV", 3], ["激励减半", 50, 1.5]],
  gripgap:[(a,b,c)=>[40-2*max(0,a-b),'两侧有效闭合量'+f(2*max(0,a-b),1)+'mm'],[["每侧给定位移", "mm", 0, 18, 0.5, 8], ["每侧空行程", "mm", 0, 3, 0.1, 0]], ["剩余开口", "mm", 1], ["引入空行程", 8, 1.5]],
  cells:[(a,b,c)=>[2*a,'分别为'+f(b+a/1000,3)+'V和'+f(b-a/1000,3)+'V，合计'+f(2*b)+'V'],[["偏离均值", "mV", 0, 200, 5, 0], ["平均电压", "V", 3.5, 3.9, 0.05, 3.7]], ["两节极差", "mV", 0], ["相反变化", 120, 3.7]],
  sdstall:[(a,b,c)=>[c-64*ceil(a*b/1000),'停顿期间新增'+ceil(a*b/1000)+'条，共'+64*ceil(a*b/1000)+'B'],[["写入暂停", "ms", 0, 500, 10, 200], ["采样率", "条/s", 50, 300, 10, 100], ["可用缓存", "B", 512, 8192, 512, 2048]], ["缓存余量", "B", 0], ["延长停顿", 300, 150, 2048]],
  plotter:[(a,b,c)=>[b/(10*a),'需求占线速'+f(1000*a*c/b,1)+'%，未计空闲'],[["每帧长度", "B", 16, 128, 4, 64], ["波特率", "Bd", 57600, 230400, 57600, 115200], ["采样率", "帧/s", 50, 300, 10, 150]], ["理论吞吐", "帧/s", 1], ["增加字段", 96, 115200, 150]],
  pullups:[(a,b,c)=>[.8473*4.7*a*b/(4.7+a),'等效上拉'+f(4.7*a/(4.7+a))+'kΩ，拉低需约'+f(3.3*(1/4.7+1/a))+'mA'],[["扩展上拉", "kΩ", 1, 20, 0.1, 10], ["线电容", "pF", 50, 300, 5, 100]], ["上升时间", "ns", 1], ["同值并联", 4.7, 100]],
  sync:[(a,b,c)=>[a*b+c,'时钟贡献'+a*b+'µs，起始差'+c+'µs'],[["运行时间", "s", 0, 120, 1, 10], ["相对频差", "ppm", -50, 50, 1, 20], ["起始差", "µs", -300, 300, 10, 0]], ["累计时差", "µs", 0], ["连续一分钟", 60, 20, 0]],
  rfcase:[(a,b,c)=>[100*(b-a)/b,'已收到'+(b-a)+'个唯一序号，强度变化'+c+'dB'],[["缺失帧", "帧", 0, 100, 1, 5], ["总发送量", "帧", 100, 2000, 100, 500], ["强度变化", "dB", -15, 5, 1, -3]], ["帧交付率", "%", 2], ["强度相同而漏收增多", 35, 500, -3]],
  coast:[(a,b,c)=>[.0005*b*(a*PI/30)**2,'机械角速度'+f(a*PI/30)+'rad/s'],[["转速", "r/min", 0, 1500, 10, 600], ["假设惯量", "g·m²", 1, 20, 1, 4]], ["转动动能", "J", 3], ["转速减半", 300, 4]],
  ground:[(a,b,c)=>[c-a*b/1000,'远端地抬升'+f(a*b,1)+'mV'],[["公共回流", "A", 0, 6, 0.2, 2], ["共用电阻", "mΩ", 10, 120, 5, 40], ["发送电平", "V", 3, 5, 0.1, 3.3]], ["远端相对电平", "V", 3], ["增加回流", 5, 40, 3.3]],
  sixstep:[(a,b,c)=>[1e7/(a*b),'每秒换相'+f(a*b/10,1)+'次，每步约'+f(1e4*c/(a*b),1)+'个PWM周期'],[["转速", "r/min", 300, 6000, 100, 1500], ["极对数", "对", 1, 14, 1, 4], ["载波", "kHz", 10, 40, 1, 20]], ["每步持续", "µs", 1], ["改成七对极", 1500, 7, 20]],
  temp:[(a,b,c)=>[min(b,sqrt(max(0,min(10,(120-a)/2)**2-c*c))),'板温上限'+f(min(10,(120-a)/2))+'A，'+(c>min(10,(120-a)/2)?'直轴请求也超限':'仍需与实际电流比较')],[["滤波后温度", "℃", 80, 120, 1, 100], ["交轴请求", "A", 0, 10, 0.5, 8], ["直轴幅值", "A", 0, 5, 0.5, 0]], ["可给交轴幅值", "A", 2], ["给直轴留余量", 110, 8, 3]]
};
const make=(name,cls,txt)=>{
 const el=document.createElement(name);
 if(cls)el.className=cls;
 if(txt!=null)el.textContent=txt;
 return el;
};
function init(box){
 const spec=models[box.dataset.sim];
 const [fn,params,[name,unit,digits],[action,...example]]=spec;
 const scene=box.querySelector('.sim-body');
 const controls=make('div','sim-controls'), tools=make('div','sim-tools');
 const axis=make('select');
 axis.setAttribute('aria-label','横轴变量');
 const fields=params.map(([label,u,lo,hi,step,v],idx)=>{
   const wrap=make('label'),number=make('b'),slider=make('input');
   Object.assign(slider,{type:'range',min:lo,max:hi,step,value:v});
   slider.setAttribute('aria-label',label);
   wrap.append(make('span','',label),number,slider);
   controls.append(wrap);
   axis.add(new Option(label+ (u?'（'+u+'）':''),idx));
   slider.oninput=draw;
   return {slider,number,u};
 });
 const values=()=>fields.map(({slider})=>slider.valueAsNumber);
 let ref=values();
 const output=make('div','sim-output'),statement=make('strong'),meta=make('span'),diff=make('span','sim-diff');
 output.setAttribute('role','status');
 output.append(statement,meta,diff);
 const chart=make('div','sim-chart'),legend=make('div','sim-legend');
 const pick=make('label','', '横轴');pick.append(axis);
 axis.onchange=draw;
 legend.append(pick,make('span','','当前曲线'),make('span','','对照值'));
 const render=make('div','sim-graph');
 chart.append(legend,render);
 const initial=params.map(p=>p[5]);
 const set=v=>{fields.forEach(({slider},i)=>slider.value=v[i]);draw()};
 for(const [label,cb]of [[action,()=>set(example)],['记为对照',()=>{ref=values();draw()}],['恢复初值',()=>{ref=initial;axis.selectedIndex=0;set(ref)}]]){
   const b=make('button','',label);b.type='button';b.onclick=cb;tools.append(b);
 }
 const group=make('div','sim-settings');group.append(controls,tools);
 const grid=make('div','sim-grid');grid.append(group,chart);
 scene.append(grid,output);
 function draw(){
   const v=values(),j=axis.selectedIndex;
   fields.forEach(({slider,number,u},i)=>{
     number.textContent=f(v[i],6)+u;
     slider.setAttribute('aria-valuetext',number.textContent);
   });
   const [y,note]=fn(...v),base=fn(...ref)[0];
   statement.textContent=name+'　'+f(y,digits)+unit;
   meta.textContent=note;
   const delta=Number((y-base).toFixed(digits));
   diff.textContent='对照'+f(base,digits)+unit+'　变化'+(delta>0?'＋':'')+f(delta,digits)+(unit==='%'?'个百分点':unit);
   diff.title=params.map(([l,u],i)=>l+ref[i]+u).join('，');
   const [,,lo,hi,step]=params[j], count=round((hi-lo)/step),n=min(280,count);
   const val=x=>{const arg=v.slice();arg[j]=x;return fn(...arg)[0]};
   const pts=Array.from({length:n+1},(_,i)=>{
     const x=Number((lo+round(count*i/n)*step).toFixed(8));return [x,val(x)];
   });
   pts.push([v[j],y]);pts.sort((p,q)=>p[0]-q[0]);
   const ys=pts.map(p=>p[1]),low=min(...ys,base),high=max(...ys,base);
   const pad=(high-low)*.09||abs(y)*.1||1;
   const X=x=>76+302*(x-lo)/(hi-lo),Y=h=>162-132*(h-low+pad)/(high-low+2*pad);
   const tick=a=>Math.abs(a)>=1e6||Math.abs(a)>0&&Math.abs(a)<.001?a.toExponential(1):f(a,Math.min(6,Math.max(1,digits+1)));
   const label=(x,h,align,str)=>'<text x="'+x+'" y="'+h+'" text-anchor="'+align+'" font-size="15" fill="currentColor">'+str+'</text>';
   let svg=label(76,18,'start',name+(unit?'（'+unit+'）':''));
   const line=(x1,y1,x2,y2,color,dash='')=>'<line x1="'+x1+'" y1="'+y1+'" x2="'+x2+'" y2="'+y2+'" stroke="var(--'+color+')" stroke-width="1.4" '+(dash?'stroke-dasharray="'+dash+'"':'')+'/>';
   for(const z of high===low?[low]:[low,(low+high)/2,high])svg+=line(76,Y(z),378,Y(z),'line')+label(69,Y(z)+5,'end',tick(z));
   for(const k of [0,.5,1]){
     const x=lo+round(k*count)*step;
     if(k===.5&&count===1)continue;
     svg+=label(X(x),184,k===0?'start':k===1?'end':'middle',tick(x));
   }
   svg+=line(76,Y(base),378,Y(base),'focus','6 4')+line(X(v[j]),29,X(v[j]),164,'muted','3 3');
   const path=pts.map(([x,y],i)=>(i?'L':'M')+X(x)+' '+Y(y)).join(' ');
   svg+='<path d="'+path+'" stroke="var(--link)" stroke-width="2.8" fill="none" stroke-linejoin="round"/><circle cx="'+X(v[j])+'" cy="'+Y(y)+'" r="5.5" fill="var(--link)" stroke="var(--surface)" stroke-width="2"/>';
   render.innerHTML='<svg viewBox="0 0 400 196" role="img" aria-label="'+name+'随'+params[j][0]+'的变化，圆点为当前设定">'+svg+'</svg>';
 }
 draw();
}
document.querySelectorAll('[data-sim]').forEach(init);
// Leave a way back beside the reference, keeping the current sliders unchanged.
for(const a of document.querySelectorAll('.sim-backlinks a')){
 a.addEventListener('click',e=>{
   if(e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;
   const el=document.getElementById(a.hash.slice(1));
   if(!el)return;
   for(let p=el;p;p=p.parentElement)if(p.tagName==='DETAILS')p.open=true;
   document.querySelector('a.sim-resume')?.remove();
   const back=make('a','sim-resume','返回实验　'+a.closest('.experiment').querySelector('h4').textContent);
   back.href='#'+a.closest('.experiment').id;
   back.onclick=event=>{
     event.preventDefault();
     const target=a.closest('.experiment');
     back.remove();
     target.scrollIntoView({block:'start'});
     a.focus({preventScroll:true});
   };
   el.before(back);
   e.preventDefault();
   back.focus({preventScroll:true});
   back.scrollIntoView({block:'start'});
 });
}
const input=document.querySelector('.sim-filter input');
if(input){
 const groups=[...document.querySelectorAll('.sim-category')];
 const refresh=()=>{
   const term=input.value.trim().toLowerCase();
   let found=0;
   for(const group of groups){
     let count=0;
     for(const a of group.querySelectorAll('a')){
       a.hidden=!(a.textContent+' '+a.dataset.hints).toLowerCase().includes(term);
       if(!a.hidden)count++;
     }
     const summary=group.querySelector('summary');
     summary.textContent=summary.textContent.replace(/（\d+）$/, '（'+count+'）');
     group.hidden=count===0;
     group.open=!!term && count>0;
     found+=count;
   }
   input.closest('.sim-filter').querySelector('span').textContent=found?'共'+found+'项':'未找到，请尝试较短的关键词';
 };
 input.oninput=refresh;refresh();
}
})();

"""在本地归档上复核已收录的22份专项脚本。输出为本机主机试验记录。"""
import subprocess,sys,os
from pathlib import Path
stage=Path('阶段成果')
r=Path('资料归档/机器人硬件番外')
cc=Path('C:/Program Files/mingw64/bin')
os.environ['PATH']=str(cc)+os.pathsep+os.environ['PATH']
imca=r/'五邑大学IMCA/RM2025/RM2025_SuperCapController_G4_FMAC'
args={'ODrive板载温度与限流复算':['--verify'],'Pico4ML配置复算':[r/'ArduCAM/原厂采集/rp2040_hm01b0',cc/'gcc.exe'],'BMI088双片选读回复算':['--src',r/'Bosch/BMI08x'],'香港科技大学超级电容采样复算':['--repo',r/'香港科技大学ENTERPRIZE/RM2024/repo'],'IMCA电压采样核对':[imca/'Hardware/RM2025_超级电容控制器_IMCA.eprj'],'IMCA电流与功率更新复算':['--src',imca],'MCF8316AEVM测试点与装配核对':[Path('资料归档/电调器件/MCF8316AEVM/SLLR119A.zip')]}
for name in ['MCF8316AEVM通信桥逐地址核对','H747帧分段复算','H747双中断与帧回调复算','OmniX惯性样本回调复算','Adafruit扩展口中断读取核对','Adafruit模拟给定与采集复算','LinkZap采样复算','OpenLog写入与同步复算','Pololu巡线反馈复算','Pololu底盘联合自检复算','Pololu电池自检复算','SirinEmbedOS总线复算','南工骁鹰载板焊盘核对','逐章读图数值核对','lixidixi的H743外存映像与稀疏读回复算']:args[name]=[]
args['OmniX惯性样本回调复算']=[r/'西浦太仓OmniX/SirinEmbedOS/Source/Devices/IMU/BMI088/BMI088.c',cc/'gcc.exe']
os.environ['PYTHONPATH']=str(Path('资料归档/电调器件/MCF8316AEVM/核验/lib').resolve())+os.pathsep+os.environ.get('PYTHONPATH','')
dest=Path('资料归档/全书交互/阅读顺序/主机复核')
dest.mkdir(parents=True,exist_ok=True)
bad=[]
for k,v in args.items():
 p=stage/(k+'.py')
 run=subprocess.run([sys.executable,'-X','utf8',p,*v],capture_output=True,timeout=95)
 (dest/(k+'.txt')).write_bytes(run.stdout+run.stderr)
 if run.returncode:
  bad.append(k)
  print(k,(run.stdout+run.stderr).decode('utf8','replace')[-210:],flush=True)
print('passed',len(args)-len(bad),'of',len(args),bad)
if bad:sys.exit(1)

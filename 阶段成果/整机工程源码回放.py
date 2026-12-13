"""从归档中按哈希取出原文片段，以主机编译器核对软件行为。"""
from pathlib import Path
import tempfile, json, hashlib, subprocess, sys
root=Path(__file__).resolve().parent.parent
rd=root/'资料归档/机器人硬件番外/民用无人机与机器人项目调研'
db=json.loads((root/'阶段成果/整机工程原件核验.json').read_text(encoding='utf8'))['原件']
def excerpt(path,lo,hi):
    p,=[k for k in db if k==path or k.endswith('/'+path)]
    data=(rd/p).read_bytes()
    if hashlib.sha256(data).hexdigest()!=db[p]['SHA256']:
        raise ValueError(p)
    return '\n'.join(data.decode('utf-8-sig').splitlines()[lo-1:hi])+'\n'

src="""using uint32_t=unsigned int; using uint8_t=unsigned char; using int16_t=short;
bool near(float a,float b){return a-b<0.00001f&&b-a<0.00001f;}
namespace sparrow{
int count=0,PIN_BAT_ADC=1;
int analogReadMilliVolts(int){return 1900+(count++%2);}
struct {float vbatCal;} unitCal={1};
"""+excerpt('SparrowFlight/firmware/src/main.cpp',575,579)+"""
bool test(){return near(readVbat(),3.8f)&&count==16;}
}
bool lite(){
uint8_t buffer[14]={0xf8,0,8,0};
struct {int16_t x,y,z;}accelRaw,gyroRaw;
"""+excerpt(next(k for k in db if k.startswith('LiteWing/') and 'sensors_mpu6050' in k),346,362)+"""
return accelRaw.y==-2048&&accelRaw.x==2048;
}
namespace deck{
int abs(int v){return v<0?-v:v;}
struct {int deltaX,deltaY,motion,shutter;}currentMotion={6,-3,176,0};
struct flowMeasurement_t{float dt,dpixelx,dpixely,stdDevX,stdDevY;} last;
int lastTime=100000,outlierCount=0,count=0,now=120000;
bool useFlowDisabled=false,useAdaptiveStd=false;
float stdFlow,flowStdFixed=1;
int usecTimestamp(){return now;}
void estimatorEnqueueFlow(flowMeasurement_t *v){last=*v;count++;}
void run(){
"""+excerpt('flowdeck_v1v2.c',43,48)+excerpt('flowdeck_v1v2.c',99,166)+"""
}
bool test(){run();now=130000;currentMotion.deltaX=100;run();
currentMotion.deltaX=6;currentMotion.motion=0;run();
return last.dpixelx==3&&last.dpixely==-6&&near(last.dt,0.02f)&&lastTime==120000&&outlierCount==1&&count==1;}
}
bool mouse(){int i=2,distance=120;
"""+excerpt('taskVL53L1X.cpp',42,42)+excerpt('taskVL53L1X.cpp',59,59)+"""
return correctedDistance==170;}
bool wheels(){struct{float target;}motor1,motor2;float LQR_u=2,YAW_output=.4f;
"""+excerpt('wl_pro_robot.ino',266,267)+"""
return near(motor1.target,-1.2f)&&near(motor2.target,-.8f);}
bool solo(){int mtrNum=1;
struct V{int value[3];}gOffsets_I_pu[2]={{{60,80,90}},{{500,490,450}}};
struct{V I;}gAdcData[2]={{{{0,0,0}}},{{{517,490,440}}}};
"""+excerpt('dual_motor_torque_ctrl.c',1091,1096)+"""
auto v=gAdcData[1].I.value;return v[0]==17&&v[1]==0&&v[2]==-10;}
bool servo(){struct{float mechanicalAngleMin,mechanicalAngleMax,adcValAtAngleMin,adcValAtAngleMax,angle;}motor={0,180,250,3000,0};
int adcData[]={1625};
"""+excerpt('ServoDrive-fw/UserApp/main.cpp',230,233)+"""
return motor.angle==90;}
struct CtrlStepMotor{bool inverseDirection;int reduction;float target;
void SetPositionSetPoint(float v){target=v;}void SetAngle(float);};
"""+excerpt('ctrl_step.cpp',230,235)+"""
bool arm(){CtrlStepMotor a={true,50,0},b={false,30,0};a.SetAngle(36);b.SetAngle(36);return a.target==-5&&b.target==3;}
uint8_t walls;int IR_READINGS[]={4049,4060,4050,4095};
int rightLedPort,rightLedPin,frontLedPort,frontLedPin,leftLedPort,leftLedPin;
void gpio_writePin(int,int,int){}
"""+excerpt('movement.c',564,579)+"""
bool remi(){int a=readWalls();IR_READINGS[0]=4051;return a==5&&readWalls()==4;}
namespace voltage_test{
double t;uint32_t now,raw;
int A0=1,INPUT,ADC_11db;
#define NAN (__builtin_nanf(""))
#define isfinite(x) __builtin_isfinite(x)
void pinMode(int,int){} void analogSetPinAttenuation(int,int){}
uint32_t analogReadMilliVolts(int){return raw;}
uint32_t millis(){return now;}
"""+excerpt('lpf.h',8,35)+excerpt('util.h',49,62)+excerpt('power.ino',17,24)+excerpt('power.ino',32,62)+excerpt('power.ino',72,84)+"""
bool test(){
setupPower();t=.1;now=100;raw=1850;readVoltage();if(voltageLastValidMs!=0)return false;
t=.101;now=101;readVoltage();
t=.202;now=202;raw=1900;readVoltage();
t=.31;now=310;raw=2500;readVoltage();
now=1200;bool first=voltageAvailable();now=1203;
return near(voltage,3.72f)&&voltageLastValidMs==202&&voltageAdcMilliVolts==2500&&first&&!voltageAvailable();}
}
int main(){bool ok[]={sparrow::test(),lite(),deck::test(),mouse(),wheels(),solo(),servo(),arm(),remi(),voltage_test::test()};
for(int i=0;i<10;i++)if(!ok[i])return i+1;return 0;}
"""
zig=rd/'专篇编排/工具/ziglang/zig.exe'
compiler=sys.argv[1:] or ([str(zig),'c++','-nostdlib++','-fno-exceptions','-fno-threadsafe-statics'] if zig.is_file() else ['g++'])
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp)/'check.cpp'
    exe=p.with_suffix('.exe')
    p.write_text(src,encoding='utf8')
    subprocess.run(compiler+['-std=c++17','-O1',str(p),'-o',str(exe)],check=True,cwd=tmp)
    code=subprocess.run([str(exe)],cwd=tmp).returncode
    if code:raise ValueError(f'第{code}章结果不符')
    print('10项主机片段回放通过，外设与时钟使用模拟输入。')

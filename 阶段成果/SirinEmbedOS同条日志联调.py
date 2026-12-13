"""内存回放。测试消息由手册定义，不连接USB、串口或实物NOR。"""
import argparse, hashlib, importlib.util, json, os, shutil, struct, subprocess, sys, tempfile
from pathlib import Path
from types import SimpleNamespace
here=Path(__file__).resolve().parent
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--src',type=Path,default=here.parent/'资料归档/机器人硬件番外/西浦太仓OmniX/SirinEmbedOS')
parser.add_argument('--save',type=Path,help='新建目录保存成功场景的原始数据')
parser.add_argument('--cc',default='gcc')
parser.add_argument('--revision', choices=['7458c3af','1753dfb1'], default='7458c3af')
args=parser.parse_args()
if not __debug__:raise SystemExit("请保留Python断言")
root=args.src.resolve()
cc=shutil.which(args.cc)
if not cc:raise SystemExit("请使用--cc指定GCC或Zig")
os.environ['PATH']=str(Path(cc).resolve().parent)+os.pathsep+os.environ['PATH']
spec=importlib.util.spec_from_file_location('model',here/'SirinEmbedOS异步读回.py')
model=importlib.util.module_from_spec(spec)
sys.dont_write_bytecode=True
spec.loader.exec_module(model)
service=root/'Source/Services/Blackbox'
codec=root/'Source/Services/SirinLink/Codec'
tools=root/'Tools'
adapter=here/'SirinEmbedOS日志教学适配.c'
def sha(p):
    return hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
expected={
    "Include/SirinEmbedOS/Core/C/Bounds.h": "9de9fbe027d3fc6835e902cc04963e4de7f1970706f457b2b69a95d114433751",
    "Include/SirinEmbedOS/Core/C/CRC32.h": "d9f471845bff340e9bae64a0d4688f7e5d604dde89fdc44d015e846a6d47f3a5",
    "Include/SirinEmbedOS/Core/C/Endian.h": "ac6ab98faed213dc0763dcf908ea8408cd302d17ccaeef24619d1bdd70af7acc",
    "Include/SirinEmbedOS/Core/C/Memory.h": "113fec5f6a2b8ce6fedb55eed65888a7221d7d5e15ffa912142bdc6742aa4e0b",
    "Include/SirinEmbedOS/Services/Blackbox.h": "d01788a7d096cc39c781fbbde5820da28e36fccdbd33b60b385bf9069e1450c4",
    "Include/SirinEmbedOS/Services/SirinLink/Codec/COBS.h": "9e085ecb35e48e2bc6bdc83bdf7e602a58b9848632457a9e74b7dc9d3f58ee1a",
    "Include/SirinEmbedOS/Services/SirinLink/Codec/Link.h": "8a785c961090590dd5015633d46e009353eec85dc7734930c921fc5512622555",
    "Include/SirinEmbedOS/Services/SirinLink/Codec/Protocol.h": "3fdc4ecac77bf477e5b4412550cbeefb3faa7a095110f907c1b46cc8b28165f4",
    "Source/Core/CRC32.c": "dab73836cc43a006d816c43ea255c33e1dbfb5217bde5b88741120e55b1aa003",
    "Source/Services/Blackbox/blackbox.c": "9f848795ba3cecd1a16f51fca2dde252191007f0b5b3bdce68e5a71124eabe68",
    "Source/Services/Blackbox/blackbox_ring.c": "e98381dd0d01aa2df84661a1e9f2b43fa5a5c4f1b99d0f69f2413c03560a2472",
    "Source/Services/Blackbox/blackbox_ring.h": "b7e6b9f663e960c775e2662afdaf0609215e15f0040061aba4515b6164c09fc5",
    "Source/Services/SirinLink/Codec/COBS.c": "f54bf42c93bc215bbdb7923180a5b1c73de2797913937bb6c51d51527a5a6ec0",
    "Source/Services/SirinLink/Codec/Link.c": "f0dce8a9ade2a7e553f4769223b5c0dcd87d2644bc4f17ec5e593ace448af060",
    "Source/Services/SirinLink/Codec/Protocol.c": "e65701a915fcaae05a191ab7f89e2c889a111127a2d9a38bd39a18f69cca99f0",
    "Source/Services/SirinLink/Codec/link_internal.h": "afafa4e115899fc5ac4bc078626aa9ecef24f9f88995cd35e3cd508081465ed4",
    "Tools/CmdLineTool/src/srneos/__init__.py": "141a11a850a257fc37fe9e112881924949e97ab8175afcac031d634db9cd0029",
    "Tools/CmdLineTool/src/srneos/core.py": "5003a16baabc8994ae74e343a96614d6c49309e415956ff6f791c1c2bd926d8f",
    "Tools/CmdLineTool/src/srneos/usb.py": "662fceabee647ce1667f528ce23401d9585b73044f6240290104a9003c309b55",
    "Tools/SirinLink/imu_telemetry.py": "0462ad269ee55d40cd2dd7176f79d0d45c1623a20f98cf2629cc2f672eb87ed4"
}
if args.revision=='1753dfb1':
    expected.update({
        "Source/Services/SirinLink/Codec/Link.c": "56a99684a365e913fb024551f623ad011b3667e89afc63b77b86e1619f62fd25",
        "Source/Services/SirinLink/Codec/link_internal.h": "acbac254d3a79dd81c100b5e80d8ed9ed5783fa01eda2f1fccf7ab4b9c148c2d"
})
for path,digest in expected.items():
    if sha(root/path)!=digest:raise SystemExit(f'请核对{args.revision}源码 {path}')
def compile_model(folder):
    lines=(service/'blackbox.c').read_bytes().decode().splitlines(True)
    parts=[lines[9:25],lines[28:45],lines[101:142],lines[208:259]]
    shutil.copyfile(here/'SirinEmbedOS日志页对读.c',folder/'pages.c')
    (folder/'bridge.c').write_text(model.STUBS+''.join(map(''.join,parts))+adapter.read_text('utf8'),encoding='utf8')
    units=[service/'blackbox_ring.c',root/'Source/Core/CRC32.c',codec/'COBS.c',codec/'Protocol.c',codec/'Link.c',folder/'bridge.c']
    subprocess.run([cc,*(['cc'] if Path(cc).stem.lower()=='zig' else []),'-std=c11','-O2','-UNDEBUG',*(['-DSIRIN_TX_META'] if args.revision=='1753dfb1' else []),'-I'+str(root/'Include'),'-I'+str(service),'-I'+str(codec),*units,'-o',folder/'read.exe'],check=True,cwd=folder)

class Port:
    def __init__(self,folder,mode):
        self.folder=folder
        self.mode=mode
    def write(self,data):
        f=self.folder
        (f/'tx.bin').write_bytes(data)
        p=subprocess.run([f/'read.exe',str(self.mode)],cwd=f,check=True,stdout=subprocess.PIPE)
        print('\n'.join(p.stdout.decode().splitlines()[-2:]))
        raw=(f/'rx.bin').read_bytes()
        first,second=raw[:len(raw)//2],raw[len(raw)//2:]
        assert first and first==second, 'missing or inconsistent response'
        self.parts=[first[:7],first[7:]]
        return len(data)
    @property
    def in_waiting(self):return len(self.parts[0]) if self.parts else 0
    def read(self,n):return self.parts.pop(0)

def run(f,usb,wire,mode,cursor):
    folder=f/f'run{mode}-{cursor}'
    folder.mkdir()
    sess=usb.Session('memory',SimpleNamespace(output=folder,data={'artifacts':[],'states':{}}))
    sess.port=Port(f,mode);sess.sequence=41
    body=None
    try:
        body=sess.request(0x7e,1,struct.pack('<Q',cursor))
    except usb.Failure as e:
        print('host',str(e))
        assert mode!=1 or cursor!=15
    finally:sess.rec.close()
    tx=(folder/'cdc1_tx.bin').read_bytes();rx=(folder/'cdc1_rx.bin').read_bytes()
    assert tx==(f/'tx.bin').read_bytes() and rx*2==(f/'rx.bin').read_bytes()
    request,=wire.Decoder().feed(tx)
    answer,=wire.Decoder().feed(rx)
    assert request==(0,126,1,42,struct.pack('<Q',cursor))
    assert answer[:4]==(1,126,1,42)
    status=int.from_bytes(answer[4][:2],'little')
    page=(f/'page.bin').read_bytes()
    assert len(page)==256 and page[:4]==b'SBR1' and page[28:32]==b'CMIT'
    if mode==1 and cursor==15:
        assert status==0 and body==answer[4][2:]==page[4:24]+page[32:35]
        assert struct.unpack('<QQHH3s',body)==(16,1016,7,3,b'\x12\x34\xab')
        if args.save:
            args.save.mkdir(parents=True,exist_ok=False)
            for file,data in [('tx.bin',tx),('rx.bin',rx),('nor-102100.bin',page),('body.bin',body)]:
                (args.save/file).write_bytes(data)
        print('page',page[:35].hex(' '));print('TX',tx.hex(' '));print('RX',rx.hex(' '))
    else:
        assert status==(0x104 if mode==0 else 0x109) and body is None and len(answer[4])==2
    print(f'mode={mode} cursor={cursor} status={status:04X} TX={len(tx)} RX={len(rx)}')
with tempfile.TemporaryDirectory() as directory:
    f=Path(directory)
    compile_model(f)
    package=f/'srneos';legacy=package/'_legacy';legacy.mkdir(parents=True)
    for name in ('__init__.py','core.py','usb.py'):
        shutil.copyfile(tools/'CmdLineTool/src/srneos'/name,package/name)
    shutil.copyfile(tools/'SirinLink/imu_telemetry.py',legacy/'imu_telemetry.py')
    sys.path.insert(0,str(f))
    from srneos import usb
    from srneos._legacy import imu_telemetry
    for mode,cursor in [(0,15),(1,15),(1,16),(2,15)]:
        run(f,usb,imu_telemetry,mode,cursor)
print('PASS')

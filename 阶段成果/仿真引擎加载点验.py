"""Use an isolated Chromium profile and real package bytes to test the HTTPS code path.
Default uses an in-memory local mirror with byte ranges. --online exercises actual Pages and npm.
"""
import sys,hashlib,re,json
from pathlib import Path
root=Path.cwd()
sys.path.insert(0,str(root/'资料归档/机器人硬件番外/验页工具'))
from playwright.sync_api import sync_playwright
from urllib.parse import unquote,urlsplit
web='--online' in sys.argv
host='https://ftp-li.github.io/PCB-Way/' if web else 'https://check.invalid/'
pkg=(root/'资料归档/SPICE实验/实时仿真/wasm.tgz').read_bytes()
assert hashlib.sha256(pkg).hexdigest()=='fdf6c2e257a4c9104b8df0bea35349fa18c13734b8cbbcf960f1c428d0664ca3'
def static(route):
 file=(root/unquote(urlsplit(route.request.url).path).lstrip('/')).resolve()
 if file==root:file=root/'index.html'
 assert root in file.parents
 if file.name=='divider.js' and 'retry=1' not in route.request.url:
  route.abort()
  return
 if file.is_file():route.fulfill(path=file)
 else:route.fulfill(status=404)
def part(route):
 key=route.request.headers.get('range')
 a,b=map(int,key.split('=')[1].split('-'))
 route.fulfill(status=206,body=pkg[a:b+1],headers={'Access-Control-Allow-Origin':'*','Content-Range':f'bytes {a}-{b}/{len(pkg)}'})
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='C:/Program Files/Google/Chrome/Application/chrome.exe',args=['--disable-quic'])
 p=b.new_page()
 if not web:
  p.route('https://check.invalid/**',static)
  p.route('https://registry.npmjs.org/**',part)
 p.set_default_timeout(65000 if web else 8000)
 p.goto(host,wait_until='domcontentloaded')
 p.locator('a[href$="#spice"]').first.click()
 p.locator('.sp-index a').first.click()
 v=p.locator('.sp-lab[data-ready] .sp-view')
 solve=v.locator('.rt-verify')
 solve.wait_for(state='visible')
 v.evaluate("v=>{v.querySelector('.rt-verify').click();Array.from(v.querySelectorAll('button')).find(b=>b.textContent==='停止下载').click()}")
 p.wait_for_function("document.querySelector('.rt-notice').textContent.includes('已停止下载')")
 print('cancel OK',flush=True)
 for round_ in range(2):
  if round_:p.reload(wait_until='domcontentloaded')
  solve.click()
  for j in range(45):
   try:p.wait_for_function("!document.querySelector('.rt-verify').disabled",timeout=8500);break
   except Exception:print(v.locator('.rt-notice').inner_text(),flush=True)
  msg=v.locator('.rt-notice').inner_text()
  assert '实线已切换到ngspice' in msg,msg
  print(['download','cache'][round_],msg,flush=True)
 b.close()
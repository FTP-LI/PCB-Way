"""由本机原件生成带行号的离线阅读副本。运行 python 阶段成果/生成本地源码对读.py。
只读学习手册和原件。生成物只写入已排除发布的资料归档/源码对读目录。
"""
from pathlib import Path
from html import escape, unescape
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote, quote
import argparse, hashlib, json, os, re, shutil

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "资料归档"
OUTPUT = ARCHIVE / "源码对读"
PATTERN = re.compile(r"L(\d+)(?:-L(\d+))?")
STYLE = """
*{box-sizing:border-box}body{margin:0 auto;max-width:1180px;background:#fff;color:#1e3344;font:15px/1.6 system-ui}
header{background:#edf3f6;padding:.8rem 1rem;overflow-wrap:anywhere}h1{font-size:1.1rem;margin:0}a{color:#155d75}
main{padding:.8rem 0 80vh}main div{display:grid;grid-template-columns:4.6em minmax(0,1fr);font:14px/1.65 Consolas,monospace;scroll-margin-top:14vh}
main a{text-align:right;text-decoration:none;padding-right:1rem;color:#536b7b;user-select:none}
code{white-space:pre-wrap;overflow-wrap:anywhere;tab-size:4;padding-right:.5rem}
.hit{background:#fff0c6;box-shadow:inset 3px 0 #c08620}
@media(max-width:520px){main div{font-size:13px;grid-template-columns:3.9em minmax(0,1fr)}main a{padding-right:.6rem}}
@media(prefers-color-scheme:dark){body{background:#101720;color:#e4edf2}header{background:#192431}a,main a{color:#8cdece}.hit{background:#423922;box-shadow:inset 3px 0 #edc66a}}
"""
SCRIPT = """
function locate(){
 const m=/^#L([0-9]+)(?:-L([0-9]+))?$/.exec(location.hash);
 if(!m)return;
 document.querySelectorAll('.hit').forEach(el=>el.classList.remove('hit'));
 const first=document.getElementById('L'+m[1]);
 if(!first)return;
 for(let i=+m[1];i<=+(m[2]||m[1]);i++){
   const row=document.getElementById('L'+i);
   if(!row)break;
   row.classList.add('hit');
 }
 first.scrollIntoView();
}
addEventListener('hashchange',locate);locate();
"""
class Sources(HTMLParser):
    def __init__(self, chapter):
        super().__init__()
        self.chapter=chapter
        self.refs=[]
    def handle_starttag(self, tag, attrs):
        d=dict(attrs)
        if tag!='a' or not d.get('data-local-original'):return
        remote=urlsplit(d.get('href',''))
        local=urlsplit(d['data-local-original'])
        match=PATTERN.fullmatch(remote.fragment or local.fragment)
        if not match:return
        src=(self.chapter.parent / unquote(local.path)).resolve()
        if not src.is_relative_to(ARCHIVE) or not src.is_file():raise ValueError(src)
        if remote.scheme!='https':raise ValueError(remote)
        self.refs.append((src,remote._replace(fragment='').geturl(),match,local.fragment))

def build(src, remote, lines, digest):
    dest=OUTPUT / (src.relative_to(ARCHIVE).as_posix()+'.html')
    dest.parent.mkdir(parents=True,exist_ok=True)
    name=escape(src.name)
    raw=quote(os.path.relpath(src,dest.parent).replace(os.sep,'/'))
    version=re.search(r'/blob/([^/]+)/',remote)
    header=f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{name}</title><style>{STYLE}</style>
<header><h1>{name}</h1><a href="{raw}" target="_blank" rel="noopener">打开本机原件</a> · <a href="{escape(remote)}" target="_blank" rel="noopener">作者资料</a>
<details><summary>版本与SHA256</summary>{escape(version[1]) if version else ''}<br>{digest}<br>仅供本机对读，许可见作者原件。</details></header><main>"""
    body=''.join(f'<div id="L{i}"><a href="#L{i}">{i}</a><code>{escape(t)}</code></div>' for i,t in enumerate(lines,1))
    dest.write_text(header+body+'</main><script>'+SCRIPT+'</script></html>',encoding='utf8')

def verify_text(views):
    """核对阅读副本的整份逐行正文。原件与副本分开归档时按文件名找候选。"""
    rows = re.compile(r'id="L(\d+)"[^>]*>(?:(?!</div>).)*?<code>(.*?)</code>')
    by_name = {}
    for view, source in views.items():
        if not source.is_file():
            by_name.setdefault(source.name, [])
    if by_name:
        for directory, _, files in os.walk(ARCHIVE):
            for name in by_name.keys() & set(files):
                by_name[name].append(Path(directory) / name)

    for view, source in views.items():
        matches = rows.findall(view.read_text("utf-8-sig"))
        if not matches or any(int(n) != i for i, (n, _) in enumerate(matches, 1)):
            raise ValueError(f"阅读副本行号不连续：{view}")
        expected = [unescape(code) for _, code in matches]
        candidates = [source] if source.is_file() else by_name[source.name]
        for candidate in candidates:
            data = candidate.read_bytes()
            for encoding in ("utf-8-sig", "gbk", "latin1"):
                try:
                    actual = data.decode(encoding).splitlines()
                except UnicodeDecodeError:
                    continue
                if actual == expected:
                    break
            else:
                continue
            break
        else:
            raise ValueError(f"找不到逐行相同的原件：{view}")

def main():
    arguments = argparse.ArgumentParser(description=__doc__)
    arguments.add_argument("--verify-text", action="store_true", help="逐行比较所有被引用的离线副本与本机原件")
    verify = arguments.parse_args().verify_text
    views={}
    old={}
    chapters=0
    refs=0
    for chapter in sorted((ROOT/'学习手册').rglob('*.html')):
        parser=Sources(chapter)
        parser.feed(chapter.read_text('utf-8-sig'))
        chapters += bool(parser.refs)
        for src,url,match,frag in parser.refs:
            refs+=1
            a=int(match[1]); b=int(match[2] or match[1])
            if not 1<=a<=b:raise ValueError((src,a,b))
            if src.suffix=='.html':
                if src not in old:
                    old[src]=set(map(int,re.findall(r'id="L(\d+)"',src.read_text('utf-8-sig'))))
                if frag!=match[0] or not all(i in old[src] for i in range(a,b+1)):
                    raise ValueError((src,match[0],frag))
                continue
            if src not in views:
                data=src.read_bytes()
                try:
                    source_text = data.decode('utf-8-sig')
                except UnicodeDecodeError:
                    # The CH32V203 DAPLink descriptor uses GBK for its comments.
                    source_text = data.decode('gbk')
                lines = source_text.splitlines()
                digest=hashlib.sha256(data).hexdigest()
                views[src]=(url,lines,digest)
            if views[src][0]!=url or b>len(views[src][1]):raise ValueError((src,url,a,b))
    for src,(url,lines,digest) in views.items():
        build(src,url,lines,digest)
    manifest={s.relative_to(ARCHIVE).as_posix():dict(source=v[0],lines=len(v[1]),sha256=v[2]) for s,v in views.items()}
    (OUTPUT/'索引.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
    shutil.copyfile(ARCHIVE/'主要器件数据手册/本机归档标记.png',OUTPUT/'就绪.png')
    if verify:
        pairs = {view: view.with_suffix("") for view in old}
        for source in views:
            pairs[OUTPUT / (source.relative_to(ARCHIVE).as_posix() + ".html")] = source
        verify_text(pairs)
        print(f"已逐行比对{chapters}页引用的{len(pairs)}份阅读副本与本机原件。")
    print(f'已核对{refs}处行号，复用{len(old)}份已有阅读副本，生成{len(views)}份本机阅读副本。')

if __name__=='__main__': main()

"""Rebuild the offline handbook + release ZIP with Python Markdown 3.11.4."""
from pathlib import Path
from html import escape
import re, markdown, zipfile,hashlib
from urllib.parse import unquote
from html.parser import HTMLParser
root=Path(__file__).resolve().parents[1]
chapters=[
    ('K21.md','总览','intro'),
    ('docs/工程流程.md','打样与验收','process'),
    ('preview/README.md','交互样机','preview'),
    ('hardware/mechanical/README.md','结构与尺寸','body'),
    ('hardware/keypad/README.md','按键子板','keypad'),
    ('hardware/mainboard/README.md','主板及供电','mainboard'),
    ('system/README.md','安卓系统','android'),
    ('retro/README.md','怀旧游戏','retro'),
]
links={n:'#'+k for n,t,k in chapters}
start='''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>拾光 K21 · 开发手册</title>
<style>
*{box-sizing:border-box}body{margin:0;font:16px/1.85 "Segoe UI","Microsoft YaHei",sans-serif;color:#202621;background:#fbfaf7}
main{max-width:1240px;margin:auto;display:grid;grid-template-columns:200px minmax(0,1fr);gap:7%;padding:0 5% 70px}
aside{align-self:start;position:sticky;top:0;padding-top:38px}nav a{display:block;color:#343c37;text-decoration:none;font-weight:bold;padding:8px 0;font-size:15px}
.brand{font-size:25px;font-weight:bold;letter-spacing:-1px;padding:0 0 14px;border-bottom:2px solid #222;margin:16px 0}b{color:#cc460c;font:14px Consolas,monospace;margin-right:12px}
h1{font-size:32px;line-height:1.35;letter-spacing:-.5px;margin:0 0 28px}h2{margin:36px 0 12px;border-top:1px solid #d6d6d1;padding-top:17px;font-size:22px}h3{margin:24px 0 12px}
a{color:#065f5d;text-underline-offset:4px}a:hover,a:focus{color:#c33a0a}
section{padding-top:56px;overflow-wrap:anywhere}section+section{margin-top:65px;border-top:4px solid #232c27}
section:target h1{color:#ad3c0c}
code,pre{font:14px/1.7 Consolas,monospace}code{padding:1px 4px;background:#e9eee8;border-radius:4px}pre{background:#172521;color:#fff;padding:18px;overflow:auto;border-radius:8px}pre code{background:none;padding:0}
table{font-size:14px;width:100%;border-collapse:collapse;line-height:1.7}td,th{border:1px solid #d6d8d1;padding:10px;vertical-align:top}th{background:#e6ece5;text-align:left}td:first-child{min-width:7em}
.table{max-width:100%;overflow:auto}li{margin:8px 0}ul,ol{padding-left:22px}img{max-width:100%}p{margin:12px 0}.num{font:bold 14px Consolas;color:#ae3d0c;margin:0 0 14px}
@media(max-width:850px){main{display:block}aside{position:relative;padding-top:15px}nav{display:grid;grid-template-columns:1fr 1fr}h1{font-size:26px}table{min-width:570px}section{padding-top:25px}}
@media print{main{display:block}aside{display:none}section{break-before:page}pre{white-space:pre-wrap}tr,img{break-inside:avoid}table{font-size:10pt}}
</style></head><body><main><aside><a href="index.html">← 项目首页</a><div class="brand">拾光　K21</div><nav>'''
nav=[]; parts=[]
for i,(source,title,key) in enumerate(chapters,1):
    nav.append(f'<a href="#{key}"><b>{i:02}</b>{title}</a>')
    f=root/source
    def resolve(m):
        dest=m[2]
        if dest.startswith(('http:','https:','#')): return m[0]
        loc=(f.parent/dest).resolve()
        assert loc.exists() and loc.is_relative_to(root),loc
        path=loc.relative_to(root).as_posix()
        return m[1]+'="'+links.get(path,path)+'"'
    segment=markdown.markdown(f.read_text('utf8'),extensions=['tables','fenced_code','sane_lists'])
    segment=re.sub(r'(href|src)="([^"]+)"',resolve,segment)
    segment=segment.replace('<table>','<div class="table"><table>').replace('</table>','</table></div>')
    parts.append(f'<section id="{key}"><div class="num">{i:02}　/　{title}</div>{segment}</section>')
page=start+''.join(nav)+'</nav></aside><div>'+''.join(parts)+'</div></main></body></html>'
(root/'handbook.html').write_text(page,encoding="utf8")
class Check(HTMLParser):
    def handle_starttag(self,tag,attrs):
        for k,v in attrs:
            if k not in ('src','href') or v.startswith(('http:','https:','#','data:')):continue
            dest,_,anchor=unquote(v).partition('#')
            assert (root/dest).is_file(),dest
            if anchor and dest=='handbook.html': assert 'id="'+anchor+'"' in page
for item in ['index.html','handbook.html']: Check().feed((root/item).read_text('utf8'))
# Package only these project directories and reviewed root files.
files=[root/n for n in ['index.html','handbook.html','K21.md','LICENSE']]
for folder in ['android','docs','hardware','preview','retro','system','tests']:
    files.extend(f for f in sorted((root/folder).rglob('*')) if f.is_file() and
                 not any(x.startswith('.') or x=='__pycache__' for x in f.relative_to(root).parts)
                 and f.suffix.lower() not in ['.pyc','.p12','.jks','.bak','.kicad_prl','.keystore','.pfx','.pem','.key','.idsig','.log'])
release=root/'K21-A0.zip'
with zipfile.ZipFile(release,'w',zipfile.ZIP_DEFLATED,compresslevel=8) as z:
    hashes=[]
    for f in files:
        rel=f.relative_to(root).as_posix()
        hashes.append(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+rel)
        z.write(f,'K21/'+rel)
    z.writestr('K21/SHA256SUMS.txt','\n'.join(hashes)+'\n')
with zipfile.ZipFile(release) as z:
    assert z.testzip() is None
    for l in z.read('K21/SHA256SUMS.txt').decode().splitlines():
        digest,relative=l.split('  ',1)
        assert digest==hashlib.sha256(z.read('K21/'+relative)).hexdigest()
print('PASS: HTML links and release hashes for',len(files),'files;',release.stat().st_size,'bytes')

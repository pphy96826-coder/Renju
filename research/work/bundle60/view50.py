from pathlib import Path
from check import D,group
from release50 import view_data,folder
import json
def doc(f):return json.loads(Path(f).read_bytes())
source=(D/'g11page.py').read_text().split("doc=read('width8/fold3/index.json')")[0]
ns={'__file__':str(D/'g11page.py')}
exec(compile(source,'g11page.py','exec'),ns)
html=ns['html'].replace('v49','v50').replace('G11 续着','已验证续着').replace('起点为 H8 G11 I9 G9，黑 5 走 G7。','从下方菜单选择已闭合的白 4 路线。').replace('G11 的另外七个白 4 尚未闭合。','其他白 4 路线需要另外验证。').replace('白 4 局部证明','选择白 4 证明').replace("up to 8","8").replace("value='0';jump()","value=location.hash.slice(1)||'0';jump()")
rows=[]
for x in sorted(view_data(),key=lambda r: r['graph']['path']):
    g=x['graph'];p=g['path']
    title='白 2 '+group(p[1:2])+' · 白 4 '+group(p[3:])+' · '+format(len(g['nodes']),',')+' 节点'
    rows.append(dict(g=g,h=x['digest'],title=title,key=group(p),tag=group(p[1:2])+' → '+group(p[3:])))
def encode(d):return json.dumps(d,separators=(',',':'),ensure_ascii=False)
standalone=html.replace('__ROWS__',encode(rows))
(D/'Lines-v50.html').write_text(standalone)
s=(D/'frontpage.py').read_text().split('page="""',1)[1].split('"""',1)[0]
old=doc(D/'width8/fold4/pressure.json')
new=doc(folder()/'pressure.json')
s=s.replace("v49","v50").replace("已闭合白 4 路线 1 / 64（白 2 G11 → 黑 3 I9 → 白 4 G9），","已闭合白 4 路线 "+str(len(rows))+" / 64，").replace("去重后的待搜索局面从","与 v49 相比，待搜索的不同局面从")
s=s.replace('<div id="roots">','<div id="roots">').replace('<aside><b>选择白 2','''<nav id="solved" aria-label="已验证棋谱"><b>逐手看棋</b></nav>
<dialog id="proof" aria-label="逐手看棋"><div class="bar"><span id="lineTitle"></span><button id="dismiss">关闭棋盘 ×</button></div><iframe id="frame" title="交互棋谱"></iframe></dialog>
<aside><b>选择白 2''')
s=s.replace('</style>','''#solved{display:flex;align-items:center;flex-wrap:wrap;gap:7px;margin:8px 0 22px}
#solved b{font-size:15px}#solved button,#view{background:#e0eee6;border:1px solid #91baa8;color:#1a5040;font-weight:600;border-radius:20px;padding:5px 13px;font-size:14px}
#proof{width:min(1170px,97vw);max-width:97vw;padding:0;border:1px solid #afc4bb;border-radius:14px;background:#f5f4ef;color:#19342e}
#proof::backdrop{background:rgba(10,25,20,.50)}
#frame{width:100%;height:calc(90dvh - 54px);border:none;display:block}
.bar{display:flex;align-items:center;justify-content:space-between;padding:6px 12px;border-bottom:1px solid #cddad4;font-size:14px;font-weight:600}.bar button{padding:5px 10px;font-size:14px}
body:has(dialog[open]){overflow:hidden}
</style>''')
s=s.replace('function mk(k,title,sub,n,d){',"""const records=__LIST__, shell=__PAGE__;
function openLine(i){
 $('lineTitle').textContent=records[i].tag+' · 已验证';
 $('frame').srcdoc=shell.replace("location.hash.slice(1)||'0'",String(i));
 $('proof').showModal()
}
$('dismiss').onclick=()=>$('proof').close();
records.forEach((r,i)=>{let b=document.createElement('button');b.textContent=r.tag;b.onclick=()=>openLine(i);$('solved').append(b)});
function mk(k,title,sub,n,d){""")
s=s.replace(" r.white4.forEach((x,j)=>", " r.white4.forEach((x,j)=>")
mark=s.index(' r.white4.forEach((x,j)=>')
a=s[:mark].rfind(' }')
s=s[:a]+"""  if(x.solved){
    let k=records.findIndex(v=>v.key===['H8',r.white,r.black,x.white].join(' '));
    if(k<0)throw Error('missing line');
    let b=document.createElement('button');b.id='view';b.textContent='打开这条棋谱';b.onclick=()=>openLine(k);$('detail').append(b)
  }
"""+s[a:]
s=s.replace('__DATA__',encode([old,new])).replace('__LIST__',encode([dict(tag=r['tag'],key=r['key']) for r in rows])).replace('__PAGE__',encode(standalone).replace('<',r'\u003c'))
(D/'Width8-v50.html').write_text(s)
print([x['title'] for x in rows])

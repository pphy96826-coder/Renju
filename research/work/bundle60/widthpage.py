"""Create a second, explicitly width-limited viewer for the accepted focused parent strategies."""
from pathlib import Path
import sys,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D/'base'/'graph-v43'/'src'))
import replay43 as B
from closure43 import group as seq
def read(f):return json.loads((D/f).read_bytes())
z=(D/'template.html').read_text()
pre=z[:z.index('<body>')].replace('蒲月 H9 · 218 个白应全覆盖','H8 · 宽度 4 四条主线')
html=pre+'''<body><main><header><b>连珠研究　 /　 H8</b><span class="muted">v49　·　宽度 4　·　离线版</span></header>
<h1>H8 · 宽度 4 的四条主路线</h1>
<p>四个白 2 分支均已通过复验。可从 H9、G9、H10、G10 任选一路。绿色数字表示已保存的白应排名。黑棋有禁手，整盘上限 35 手。</p>
'''+z[z.index('<section>'):z.index('<div class="info">')].replace('回到白 8','回到起点').replace('跳到指定局面','选择白 2 的落点').replace('十五路连珠棋盘','十五路宽度 4 棋盘')
html+='''<div class="info"><b>如何读这组棋谱</b><p>黑方只需找到一种有效走法，白方的四个应手都必须有已验证的后续。一个缺口补齐后，所有依赖它的父局面都可以重新检查。点击“沿最长分支走一步”，可优先查看记录手数最多的后续。连续冲四只列黑方攻击点。</p><p>宽度 4 仅覆盖当前选择的四个白应。扩到宽度 8 时，每个白方回合新增的应手都要单独检查。H8 先手必胜仍待证明。</p></div></main><script>const samples=__ROWS__'''+z[z.index(', $=id=>document'):z.index('let stack=')]
html+='''
let stack=[],entry=0;
const lengths=samples.map(()=>new Map());
function distance(i){let cache=lengths[entry];if(cache.has(i))return cache.get(i);let z=samples[entry].g.nodes[i],d=z.vcf?2*z.vcf.length-1:z.white?2+Math.max(...Object.values(z.white).map(distance)):1;cache.set(i,d);return d}
const set=(k,s)=>$(k).textContent=s;
samples.forEach((s,i)=>$('sample').add(new Option(s.title,i)));
function step(w){let z=samples[entry].g.nodes[stack.at(-1).i];
 if(!z.white||!Object.hasOwn(z.white,w))throw Error('unranked');
 stack.push({i:z.white[w],pair:[z.black,+w]});render()}
function jump(){entry=+$('sample').value;stack=[{i:0,pair:[]}];render()}
$('sample').onchange=jump;$('restart').onclick=jump;
$('back').onclick=()=>{if(stack.length>1){stack.pop();render()}};
function render(){
 let r=samples[entry],g=r.g,z=g.nodes[stack.at(-1).i],ws=z.order||[],p=g.path.concat(stack.flatMap(t=>t.pair));
 $('back').disabled=$('restart').disabled=stack.length===1;
''' + z[z.index(' let finalVCF=false'):z.index(' let mark=views')]+'''
 set('track',g.path.length===2?'宽度 4 · 主分支':'宽度 4 · 局部续着');set('size',g.nodes.length.toLocaleString()+' 个节点');
 set('id','证书摘要 '+r.h);set('line','');set('path',p.map(co).join(' '));
 set('context','起始局面有 '+g.path.length+' 手 · 已选 '+(stack.length-1)+' 次白应');
 set('turn','第 '+p.length+' 手 · '+(p.length%2?'黑':'白')+' '+co(p.at(-1)));
 set('legend',ws.length?'绿色标号为白应排名':'已到证书末端');
 let html='',act=$('actions');act.replaceChildren();
 if(ws.length){
   set('title','黑 '+co(z.black)+' 后的四个白应');
   set('scope','每个标记点都有后续证明。可选择棋盘上的点或下方按钮。');
   ws.forEach((w,i)=>{let b=document.createElement('button');b.textContent=(i+1)+' · '+co(w);b.className='quick';b.onclick=()=>step(w);act.append(b)})
   let forward=document.createElement('button'),long=ws.reduce((a,b)=>distance(z.white[a])>=distance(z.white[b])?a:b);
   forward.id='long';forward.textContent='沿最长分支走一步 · '+co(long);forward.onclick=()=>step(long);act.append(forward);
''' +z[z.index(' }else if(z.vcf&&!finalVCF)'):z.index(' ws.forEach(m=>{let [x,y]=pt(m);html+=circle')]+'''
 ws.forEach((m,i)=>{let [x,y]=pt(m);html+=circle(x,y,13,'#d7f6dd','#206649',2)+label(x,y,i+1,'#18472d')+circle(x,y,15.6,'transparent','none',1,'hit','data-w="'+m+'"')});
 $('board').innerHTML=html;$('board').querySelectorAll('.hit').forEach(t=>t.onclick=()=>step(+t.dataset.w))
}
$('sample').value='0';jump()
</script></body></html>'''

import gzip
from check import ranks
rows=[]
doc=read('gate49/index.json')
mf=read('r14/manifest.json')
for h,d in doc['roots'].items():
    file=mf['phases']['4']['results'][h]['receipt']
    g=json.loads(gzip.decompress((D/'gate49'/file).read_bytes()))['graph']
    p=bytes(g['path'])
    if B.validate(g,ranks(g),bytes.fromhex(doc['profile']),35).hex()!=d['digest']:raise ValueError(h)
    title='白 2 '+seq(p[1:])+'　·　黑 3 '+seq([g['nodes'][0]['black']])+'　·　'+format(len(g['nodes']),',')+' 个节点'
    rows.append(dict(g=g,title=title,h=d['digest']))
(D/'Width4-v49.html').write_text(html.replace('__ROWS__',json.dumps(rows,separators=(',',':'),ensure_ascii=False)))
print([r['title'] for r in rows])

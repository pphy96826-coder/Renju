from pathlib import Path
import json
D=Path(__file__).resolve().parent
def read(z):return json.loads((D/'width8'/z).read_bytes())
old=read('pressure.json')
new=read('fold1/pressure.json') if (D/'width8/fold1/pressure.json').exists() else old
if (D/'width8/fold2/pressure.json').exists():new=read('fold2/pressure.json')
if (D/'width8/fold3/pressure.json').exists():new=read('fold3/pressure.json')
if (D/'width8/fold4/pressure.json').exists():new=read('fold4/pressure.json')
assert [r['h'] for r in old['rows']]==[r['h'] for r in new['rows']]
page="""<!doctype html>
<html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>H8 · 宽度 8 搜索进度</title>
<style>
:root{background:#f5f4ef;color:#19342e;font:16px/1.6 -apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif;--green:#20584a;--border:#d5ddd7}
*{box-sizing:border-box}body{max-width:1032px;margin:0 auto;padding:28px 24px}header,aside,footer{color:#506961;font-size:14px}header,aside{display:flex;flex-wrap:wrap;justify-content:space-between;gap:8px}header{padding-bottom:14px;border-bottom:1px solid #b9c8bf}
h1,h2{font-family:"Songti SC",serif;line-height:1.35}h1{font-size:34px;margin:20px 0 5px}h2{font-size:24px;margin:0 0 5px}p{margin:6px 0 14px}strong{font-size:23px}button{font:inherit;text-align:left;color:inherit;background:#fffefa;border:1px solid var(--border);border-radius:12px;padding:12px;cursor:pointer;transition:background 0.1s}
button:hover{border-color:#2a765e}button[aria-pressed=true]{color:white;background:var(--green);border-color:var(--green)}button:focus-visible{outline:3px solid #d49b40;outline-offset:2px}button span{display:block;font-size:13px}button b{display:block;font-size:17px}
#roots,#replies{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin-top:12px}
meter{display:block;width:100%;height:12px;margin:5px 0}meter::-webkit-meter-optimum-value{background:#69a389}meter::-webkit-meter-bar{background:#dee5dc;border:0}
section{border-radius:15px;background:#fffefa;border:1px solid var(--border);padding:20px;margin:18px 0}
#detail{background:#e6eee9;border-radius:10px;padding:14px 18px;margin-top:16px}#detail p:last-child{margin-bottom:0}
code{font:15px/1.6 ui-monospace,monospace;white-space:normal;overflow-wrap:anywhere}
footer{padding:0 3px}footer p{margin-bottom:8px}
@media(max-width:690px){body{padding:16px 12px}h1{font-size:26px}h2{font-size:21px}#roots,#replies{grid-template-columns:repeat(2,minmax(0,1fr));gap:7px}button{padding:9px}section{padding:13px}header{font-size:13px}#detail{padding:11px;font-size:15px}button b{font-size:16px}}
</style>
<header><b>连珠研究　 /　 H8</b><span id="stamp"></span></header>
<h1>宽度 8 · 还缺哪些白应</h1>
<p id="lead"></p><aside><b>选择白 2，查看各条路线</b><span>数字为待搜索的不同局面数</span></aside>
<div id="roots"></div>
<section><h2 id="title"></h2><aside id="summary"></aside><div id="replies"></div>
<div id="detail" aria-live="polite"></div></section>
<footer><p><b>计数方法</b>　沿目前选定的黑棋走法往下检查。某个白应若还缺后续黑棋策略，就记为一个待搜索局面。同一开局下棋子颜色和位置完全相同的局面只计一次，几条路线可能共有一个缺口。</p>
<p>每个开局的进度条仅表示这次跟踪的父局面中有多少已通过复验。新开局刚展开两层，初始样本很少。数字不表示整棵树的完成比例或剩余时间。</p>
<p>此页为宽度 8 候选库的离线快照。上限为 35 手，限生成区，黑有禁手，白不含停着。宽度 4 四根已通过，H8 全局结论仍待验证。</p></footer>
<script>
const [old,now]=__DATA__, $=x=>document.getElementById(x),fmt=n=>n.toLocaleString('zh-CN'),change=(a,b)=>a===b?fmt(b):fmt(a)+' → '+fmt(b);
$('stamp').textContent='v49　·　'+now.utc;
$('lead').textContent='已闭合白 4 路线 1 / 64（白 2 G11 → 黑 3 I9 → 白 4 G9），已闭合开局 '+now.verified+' / 8。去重后的待搜索局面从 '+fmt(old.pending)+' 个降到 '+fmt(now.pending)+' 个。';
function mk(k,title,sub,n,d){
 let b=document.createElement('button');b.dataset.idx=k;b.innerHTML='<b>'+title+'</b>'+(d?'<meter min="0" max="'+d+'" value="'+n+'"></meter>':'')+'<span>'+sub+'</span>';return b;
}
function choose(id,i){[...$(id).children].forEach((b,j)=>b.setAttribute('aria-pressed',String(i===j)))}
function branch(i){
 choose('roots',i);let r=now.rows[i],a=old.rows[i];
 $('title').textContent='白 2 '+r.white+'　→　黑 3 '+r.black;
 $('summary').textContent='已闭合父局面 '+fmt(r.closed)+' / '+fmt(r.parents)+'，另有 '+fmt(r.one)+' 个只缺一个白应。选择白 4 可看后续。';
 $('replies').replaceChildren();
 function show(j){
  choose('replies',j);let x=r.white4[j],f=x.order.split(' '),miss=x.missing.split(' ');
  $('detail').innerHTML='<b>白 4 '+x.white+' → 黑 5 '+x.black+'</b><p>白 6 排序　<code>'+x.order+'</code></p>'+
   (x.solved?'<p>这条白 4 路线已闭合。</p>':'<p>仍缺后续的白 6　<code>'+x.missing+'</code></p><p>待搜索局面示例<br><code>'+x.sample+'</code></p>');
 }
 r.white4.forEach((x,j)=>{let b=mk(j,'白 '+x.white+' → 黑 '+x.black,x.solved?'已闭合':change(a.white4[j].pending,x.pending)+' 个待查');b.onclick=()=>show(j);$('replies').append(b)});
 show(r.white4.reduce((j,x,k,v)=>x.pending>v[j].pending?k:j,0));
}
now.rows.forEach((r,i)=>{let b=mk(i,'白 '+r.white+' → 黑 '+r.black,change(old.rows[i].pending,r.pending)+' 个待查',r.closed,r.parents);b.onclick=()=>branch(i);$('roots').append(b)});
branch(0);
</script></html>"""
(D/'Width8-v49.html').write_text(page.replace('__DATA__',json.dumps([old,new],ensure_ascii=False,separators=(',',':'))))

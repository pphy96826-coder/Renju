"""Run beside H11-v57.html after build_h11.py. All operations are local."""
import base64
import gzip
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
from build_h11 import assemble

D = Path(__file__).resolve().parent
pagefile = D/'H11-v57.html'
payload = pagefile.read_text().split("atob('")[1].split("'")[0]
expected = json.loads(json.dumps(assemble()))
assert json.loads(gzip.decompress(base64.b64decode(payload))) == expected

CHECK = r"""()=>{
 const assert=(v,s)=>{if(!v)throw Error(s)};
 const click=id=>$(id).click();
 const point=w=>document.querySelector('#board [data-w="'+w+'"] .hit').dispatchEvent(new MouseEvent('click',{bubbles:true}));
 const fits=()=>document.documentElement.scrollWidth<=innerWidth&&[...document.querySelectorAll('button')].every(b=>!b.clientWidth||b.scrollWidth<=b.clientWidth+1);
 const validate=()=>{
   const {id,q}=current(),[b,t,l,n,end]=rows[id],free=224-q.length;
   assert(queue.flat().length===free&&new Set(queue.flat()).size===free,'unique replies');
   assert(document.querySelectorAll('#board [data-w]').length===free&&$('white').options.length===free+1,'tap coverage');
   assert(![...q,b].some(w=>cell[w]),'occupied');
   assert(queue[3].length===n&&queue[1].length+queue[2].length===l.length,'counts');
   assert(!!end===(!n&&!queue[2].length)&&end<=35,'closure');
   assert($('state').textContent===(end?'本局面全域已证':'本局面未闭合'),'state');
   assert(fits(),'layout '+id)
 };
 const shortcutButtons=[...document.querySelectorAll('.shortcut')];
 assert(shortcutButtons.length===db.shortcuts.length,'shortcut count');
 let entered=0;
 for(const [k,button] of shortcutButtons.entries()){
   button.click();validate();
   let {id,q}=current();
   assert(rows[id][4]&&stack.length===db.shortcuts[k].length+1&&button.getAttribute('aria-pressed')==='true','shortcut');
   for(const [w,j] of rows[id][2]){
     point(w);validate();assert(current().id===j&&current().q.at(-1)===w,'closed child');
     click('back');assert(current().id===id,'return from closed child');entered++
   }
   for(let g of groups){
     const w=g.points[0];point(w);assert(selected===w&&$('detail').classList.contains('ok')&&$('white').value===String(w),'direct');
     click('back');assert(selected==null&&current().id===id,'back from line')
   }
 }
 $('picks').firstElementChild.click();validate();
 assert(current().id===0&&$('back').disabled,'opening');
 const root=rows[0];
 for(const [w,j] of root[2]){
    point(w);validate();assert(current().id===j,'opening link');
    click('back');assert(current().id===0,'back from opening link')
 }
 if(root[3]){
   click('next');assert(cell[selected].kind===3&&$('detail').classList.contains('wait'),'open point');
   const old=selected;click('next');assert(root[3]===1||selected!==old,'next gap');
   click('back');assert(selected==null&&stack.length===1,'back from gap')
 }
 const choice=root[2][0];$('white').value=String(choice[0]);$('white').onchange();
 assert(current().id===choice[1],'combobox');$('crumbs').firstElementChild.click();assert(current().id===0,'crumb');
 // Exercise a real multi-attack line by following only explicit adjudicated links.
 let longest=[],seq=null,winner;
 const seen=new Set();
 function route(j,path){
   if(seen.has(j))return;seen.add(j);
   for(let [line,hex] of rows[j][1]){
     const pts=cells(hex);
     if(line.length>longest.length){longest=line;seq=path;winner=pts[0]}
   }
   for(let [w,k] of rows[j][2])route(k,[...path,w])
 }
 route(0,[]);
 assert(seen.size===db.counts.reachable,'reachability');
 for(let w of seq)point(w);
 point(winner);validate();
 assert(cell[selected].line.join()===longest.join()&&$('detail').textContent.includes('连续冲四'),'long attack');
 assert([...document.querySelectorAll('#board .marks circle')].length===current().q.length+2+longest.length,'attack markers');
 assert($('detail').textContent.includes('第 '+(current().q.length+1+2*longest.length)+' 手胜'),'attack length');
 $('crumbs').firstElementChild.click();assert(current().id===0&&selected==null,'reset');
 click('attackDemo');validate();
 assert(rows[current().id][4]&&cell[selected].line.length===longest.length,'shortcut to long attack');
 shortcutButtons[0].click();validate();
 return {shortcuts:shortcutButtons.length,entered,covered:seen.size,longest:longest.length}
}"""

with sync_playwright() as pw:
    chrome=Path('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
    browser=pw.chromium.launch(executable_path=str(chrome) if chrome.exists() else None,
                               headless=True,args=['--disable-background-networking','--disable-extensions','--disable-sync'])
    page=browser.new_page()
    bugs=[]
    page.on('pageerror',lambda e:bugs.append(str(e)))
    page.set_default_timeout(90000)
    page.goto(pagefile.as_uri())
    page.wait_for_function('window.ready===true')
    page.set_viewport_size(dict(width=340,height=830))
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    for width in [390,1150]:
        page.set_viewport_size(dict(width=width,height=930))
        page.screenshot(path=f'H11-v57-{width}.png',full_page=True)
        outcome=page.evaluate(CHECK)
        page.locator('#attackDemo').click()
        page.screenshot(path=f'H11-attack-{width}.png',full_page=True)
        page.locator('#picks button').first.click()
        page.locator('#board [data-w="0"] .hit').click()
        assert page.evaluate('selected===0&&cell[0].kind===3')
        page.locator('button.shortcut').first.click()
        assert not bugs, bugs
        print(width, outcome, flush=True)
    browser.close()

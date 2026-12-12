"""Exercise every available stage in both viewport sizes and verify the rate conversion."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from build_swing import rate, compare
import math
D=Path(__file__).resolve().parent
assert rate(None) is None and rate('?') is None
assert rate('+M0')==rate('+M*')==rate('+M')==1 and rate('-M18')==rate('-M*')==0
assert rate('0')==.5 and abs(rate('200')-1/(1+math.exp(-1)))<1e-12
assert compare({'rate':.8},{'rate':.6})==.2 and compare({'rate':None},{'rate':0}) is None
check="""()=>{
 const test=(b,msg)=>{if(!b)throw Error(msg)},fits=()=>document.documentElement.scrollWidth<=innerWidth;
 let checks=0,candidates=0,answers=0;
 for(let i=0;i<filters.length;i++){
  const b=$('filters').children[i],n=db.rows.filter(filters[i][1]).length;
  test(b.disabled===!n&&Number(b.firstChild.textContent)===n,'count');
  if(n){b.click();test(pool.length===n&&fits(),'filter')}
 }
 $('filters').children[0].click();
 $('prev').click();test(idx===pool.length-1,'previous wraps');
 $('next').click();test(idx===0,'next wraps');
 for(let i=0;i<pool.length;i++){
   $('cases').selectedIndex=i;$('cases').onchange();
   test(r===pool[i]&&fits()&&q.length===p.length+2,'case '+i);
   test($('route').hidden===!r.route,'plan visibility');
   if(r.route&&r.route.new!=null){
      test($('route').textContent.includes(co(r.route.new)),'new move');
      if(r.alternatives.some(z=>z.move===r.route.new))test(point().move===r.route.new&&$('right').textContent.includes('计划改走'),'auto choice')
   }
   test($('steps').children.length===1+Number(r.alert)+Number(valid(r)),'stages');
   for(let k=0;k<=Number(r.alert);k++){
    $('steps').children[k].click();
    test(stage===k&&fits()&&$('left').querySelectorAll('circle[r="14"]').length===p.length+1,'before');
    test($('right').querySelectorAll('circle[r="14"]').length===q.length,'after');
    test($('left').textContent.includes(pct(before()?.rate))&&$('right').textContent.includes(pct(after()?.rate)),'win rates');
    test($('headline').textContent.includes(dropLabel(k?r.delta2:r.delta)),'spread');checks++
   }
   if(valid(r)){
    $('steps').children[2].click();
    r.alternatives.forEach((x,j)=>{
     $('options').children[j].click();
     test(point()===x&&choice===j&&stage===2&&fits(),'option');
     test($('right').textContent.includes(co(x.move))&&$('right').textContent.includes(pct(x.rate))&&x.move!==r.b,'alternative');
     if(x.ws){
       for(let k=0;k<x.ws.length;k++){
        const g=$('right').querySelector('svg [data-i="'+k+'"] circle');
        g.dispatchEvent(new MouseEvent('click',{bubbles:true}));
        test(reply===x.ws[k]&&fits()&&$('right').textContent.includes(co(reply)),'white reply');
        $('right').querySelector('.row').children[k].click();test(reply===null,'undo');answers++
       }
     }
     candidates++
    })
   }
 }
 openCase(0);return {n:pool.length,checks,candidates,answers}
}"""
def run(html,shots=True):
    with sync_playwright() as pw:
        chrome=Path('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
        browser=pw.chromium.launch(executable_path=str(chrome) if chrome.exists() else None,args=['--disable-background-networking','--disable-extensions','--disable-sync'])
        page=browser.new_page()
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.set_default_timeout(30000)
        page.goto(html.as_uri())
        assert not errors,errors
        page.wait_for_function('window.ready===true')
        for width in [390,1150]:
            page.set_viewport_size(dict(width=width,height=1000))
            if shots:page.screenshot(path=D/f'swing-{width}.png',full_page=True)
            print(width,page.evaluate(check),flush=True)
            assert not errors,errors
        browser.close()
if __name__=='__main__':run(D/'Swing-v63.html')

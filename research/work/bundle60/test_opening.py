"""Exercise the offline v66 study. Pass --shots to capture screenshots beside this script."""
import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright
from build_opening import HERE, rate, score

assert rate('+M12')==1 and rate('-M*')==0 and rate('0')==.5
assert score('+M12')==12 and score('-M*')==999 and score('200')==199.98
check="""()=>{
const test=(b,s)=>{if(!b)throw Error(s)},fit=()=>document.documentElement.scrollWidth<=innerWidth;
let candidates=0,replies=0,stages=0,absent=0,ties=0;
for(let [j,[label,f]] of filters.entries()){
 let n=db.rows.filter(f).length,b=$('filters').children[j];
 test(b.disabled===!n&&+b.firstChild.textContent===n,'filter count');
 if(n){
   b.click();test(pool.length===n&&pool.every(f)&&fit(),'filter layout '+label);
   test(pool.every((x,i)=>!i||latest(pool[i-1]).gain>=latest(x).gain),'gain order');
 }
}
$('filters').children[0].click();
$('order').children[1].click();test(pool.every((x,i)=>!i||byFloor(pool[i-1],x)<=0)&&sortMode===1,'highest floor');
$('order').children[0].click();test(sortMode===0,'gain sort');
$('prev').click();test(idx===pool.length-1,'wrap');$('next').click();
for(let i=0;i<pool.length;i++){
 $('cases').selectedIndex=i;$('cases').onchange();test(r===pool[i]&&stage===r.stages.length-1,'opening');
 test($('stages').children.length===r.stages.length,'stage count');
 test($('trials').hidden===!r.trial,'trial visibility');
 if(r.trial){
    $('trials').querySelector('button').click();test(s.ms===2100&&choice===s.best,'trial jump')
 }
 for(let j=0;j<r.stages.length;j++){
  $('stages').children[j].click();stages++;
  test(s===r.stages[j]&&fit(),'stage '+i);
  test(s.best===s.options.find(o=>!o.shadow).b&&$('brief').textContent.includes(co(s.best)),'eligible best');
  test($('headline').textContent.includes(pct(pick(s,s.best).floor))&&s.options.every((o,k)=>k===0||o.floor<=s.options[k-1].floor),'maximin');
  test(s.gain===pick(s,s.best).floor-pick(s,r.old).floor,'floor gain');
  test($('list').children.length===r.stages[0].options.length,'missing candidates');
  for(const [k,o] of s.options.entries()){
   const button=$('list').children[k];test(button.textContent.includes(pct(o.mean))&&button.textContent.includes(pct(o.floor)),'mean floor');
   test(button.textContent.includes('仅供对照')===o.shadow,'shadow flag');
   if(s.options.some(y=>y!==o&&equal(o,y))){test(button.textContent.includes('辅助值'),'tie');ties++}
   if(mates(o)===8)test(button.textContent.includes('引擎报杀 8 / 8')&&$('difference').textContent.includes('发证'),'engine only');
   button.click();candidates++;
   const orig=o.b===r.old,host=orig?$('left'):$('right');
   test(choice===o.b&&$('right').hidden===orig&&fit(),'candidate');
   test(host.querySelector('h2').textContent.includes(co(o.b))&&host.querySelectorAll('svg [data-i]').length===8,'diagram');
   for(let z=0;z<8;z++){
      const v=o.values[z],w=o.ws[z],tiles=host.querySelector('.replies');
      test(tiles.children[z].textContent.includes(co(w))&&tiles.children[z].textContent.includes(pct(v.rate)),'white reply');
      if(z===0)host.querySelector('svg [data-i] circle').dispatchEvent(new MouseEvent('click',{bubbles:true}));
      else tiles.children[z].click();
      const text=host.querySelector('.chosen').textContent;
      test(focus===w&&text.includes(String(v.eval))&&text.includes(pct(v.rate))&&text.includes(co(v.move)),'reply selection '+i+' '+o.b+' '+z);
      const base=pick(s,r.old),z2=base.ws.indexOf(w),left=$('left').querySelector('.chosen').textContent;
      test(left.includes(co(w))&&(z2<0?left.includes('未测'):left.includes(pct(base.values[z2].rate))),'sync');
      replies++
   }
   $('reset').click();test(focus===null,'reset')
  }

 }
}
const w=r.p[1];$('other').firstChild.click();test(r.p[1]===w,'related');
chooseFilter(0);return {rows:pool.length,stages,candidates,replies,absent,ties}
}"""
def run(path,shots):
    with sync_playwright() as pw:
        chrome=Path('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
        browser=pw.chromium.launch(executable_path=str(chrome) if chrome.exists() else None,args=['--disable-background-networking','--disable-extensions','--disable-sync'])
        page=browser.new_page(offline=True)
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(path.resolve().as_uri())
        assert not errors,errors
        page.wait_for_function('window.ready===true')
        for width in [340,390,1150]:
            page.set_viewport_size(dict(width=width,height=1000))
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            if width==340:continue
            if shots:page.screenshot(path=HERE/f'opening-{width}.png',full_page=True)
            print(width,page.evaluate(check),flush=True)
            assert not errors,errors
        browser.close()
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('page',type=Path,nargs='?',default=HERE/'Opening-v66.html')
    parser.add_argument('--shots',action='store_true');args=parser.parse_args()
    run(args.page,args.shots)

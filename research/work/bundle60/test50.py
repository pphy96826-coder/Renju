from pathlib import Path
from playwright.sync_api import sync_playwright
from release50 import view_data
import json
D=Path(__file__).resolve().parent
expected=list(sorted(view_data(),key=lambda x:x['graph']['path']))
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True,args=['--disable-background-networking','--disable-sync','--disable-extensions'])
    page=browser.new_page();page.set_default_timeout(8000)
    bugs=[];page.on('pageerror',lambda e:bugs.append(str(e)))
    page.goto((D/'Width8-v50.html').as_uri())
    for width in (390,1110):
        page.set_viewport_size(dict(width=width,height=930))
        count=page.evaluate("""()=>{let n=0;const els=id=>Array.from(document.querySelectorAll('#'+id+' button'));if(els('roots').length!==8)throw Error('roots');
        for(let r of els('roots')){r.click();if(els('replies').length!==8)throw Error('replies');
        for(let b of els('replies')){b.click();if(!document.getElementById('detail').textContent.includes('白 6 排序')||b.getAttribute('aria-pressed')!=='true')throw Error('detail');if(document.querySelector('#view'))n++}}
        els('roots')[0].click();if(document.documentElement.scrollWidth>window.innerWidth)throw Error('overflow');return n}""")
        assert count==len(expected)==page.locator('#solved button').count()
        page.screenshot(path=f'v50-{width}.png',full_page=True)
        for i,x in enumerate(expected):
            page.locator('#solved button').nth(i).evaluate('(b)=>b.click()')
            frame=page.frame_locator('#frame')
            frame.locator('.hit').first.wait_for(state='attached')
            assert frame.locator('.hit').count()==8 and x['digest'] in frame.locator('#id').text_content()
            if i==1:page.screenshot(path=f'v50-detail-{width}.png')
            frame.locator('body').evaluate("""b=>{
            let d=b.ownerDocument,hit=()=>d.querySelectorAll('.hit'),btn=id=>d.getElementById(id);
            for(let i=0;i<8;i++){hit()[i].dispatchEvent(new MouseEvent("click"));if(btn('back').disabled)throw Error('click');btn('back').click()}
            let n=0;while(btn("long")&&n++<17)btn('long').click();if(n>16||d.querySelector('.quick'))throw Error("long");
            btn('restart').click();if(hit().length!==8)throw Error('reset')
            }""")
            page.locator('#dismiss').click()
        assert not bugs,bugs
        print(width,'64/64, proofs',count,flush=True)
    browser.close()

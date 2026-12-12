from pathlib import Path
from playwright.sync_api import sync_playwright
D=Path(__file__).resolve().parent
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True,args=['--disable-background-networking','--disable-sync','--disable-extensions'])
    page=browser.new_page()
    bugs=[];page.on('pageerror',lambda e:bugs.append(str(e)))
    page.goto((D/'Width8-v49.html').as_uri())
    for width in (390,1110):
        page.set_viewport_size(dict(width=width,height=920))
        page.evaluate("""()=>{const els=id=>Array.from(document.querySelectorAll('#'+id+' button'));if(els('roots').length!==8)throw Error('roots');
        for(let r of els('roots')){r.click();if(els('replies').length!==8)throw Error('replies');
        for(let b of els('replies')){b.click();if(!document.getElementById('detail').textContent.includes('白 6 排序')||b.getAttribute('aria-pressed')!=='true')throw Error('detail')}}
        els('roots')[0].click();if(document.documentElement.scrollWidth>window.innerWidth)throw Error('overflow')}""")
        page.screenshot(path=f'w8-v49-{width}.png',full_page=True)
        assert not bugs,bugs
        print(width,'64/64')
    browser.close()

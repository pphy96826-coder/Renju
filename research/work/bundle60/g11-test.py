from pathlib import Path
from playwright.sync_api import sync_playwright
import json
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True,args=['--disable-background-networking','--disable-sync','--disable-extensions'])
 page=browser.new_page(viewport=dict(width=1110,height=955))
 errors=[]
 page.on('pageerror',lambda e: errors.append(str(e)))
 page.set_default_timeout(12000)
 page.goto(Path(__file__).with_name('G11-v49.html').resolve().as_uri(),timeout=60000)
 print('loaded',errors,flush=True)
 def click(target):page.locator(target).first.evaluate('(el)=>el.click()')
 def step(m):page.locator('[data-w="'+str(m)+'"]').dispatch_event('click')
 def choose(k):page.select_option('#sample',str(k))
 n=page.locator('#sample option').count()
 assert n==1
 for width in (1110,390):
    page.set_viewport_size(dict(width=width,height=950))
    choose(0)
    page.screenshot(path=f'g11-v49-{width}.png',full_page=True)
    for k in range(n):
        choose(k)
        assert page.locator('.hit').count()==8
        for i in range(8):
            w=page.locator('.hit').nth(i).get_attribute('data-w')
            step(w)
            assert not page.locator('#back').is_disabled()
            click('#back')
        page.evaluate('''()=>{let count=0;while(document.getElementById("long")&&count++<17)document.getElementById("long").click();if(count>16||document.querySelector(".quick"))throw Error("long") }''')
        click('#restart')
        assert page.evaluate('document.documentElement.scrollWidth<=window.innerWidth')
        page.evaluate("""()=>{
         let count=0;
         while(nodeAvailable()&&count++<17){document.querySelector('.quick').click()}
         function nodeAvailable(){return !!document.querySelector('.quick')}
         if(count>16||document.querySelectorAll('.hit').length)throw Error('failed to reach leaf')
        }""")
        assert page.inner_text('#line') or '成五' in page.inner_text('#title')
        click('#restart')
    print(width,n,errors)
 assert not errors
 browser.close()

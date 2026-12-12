from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright()as p:
 b=p.chromium.launch(channel='chrome',headless=True)
 page=b.new_page(viewport={'width':1220,'height':920});errors=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto((Path.cwd().parents[1]/'outputs/Map-v78.html').as_uri())
 print(page.locator('#stats').inner_text())
 print(page.evaluate('''()=>{let count=0,n=0;for(let i=0;i<7;i++){document.querySelectorAll('#tabs button')[i].click();if(document.querySelectorAll('#board button').length!==222)throw Error();document.querySelector('#sort').click();for(let j=0;j<document.querySelectorAll('#queue button').length;j++){document.querySelectorAll('#queue button')[j].click();if(!document.querySelector('#detail .line'))throw Error();count++;n+=document.querySelectorAll('#detail .line').length}document.querySelector('#board button.done').click();if(!document.querySelector('#info').textContent.includes('最晚'))throw Error()}return [count,n]}'''))
 page.set_viewport_size({'width':390,'height':810})
 print('mobile',page.evaluate('document.body.scrollWidth'))
 assert page.evaluate('document.body.scrollWidth')<=390 and not errors
 b.close()

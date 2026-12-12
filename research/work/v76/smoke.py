from playwright.sync_api import sync_playwright
from pathlib import Path
from collections import Counter
with sync_playwright()as pw:
    browser=pw.chromium.launch(channel='chrome',headless=True)
    p=browser.new_page(viewport={'width':1220,'height':944})
    err=[];p.on('pageerror',lambda e:err.append(str(e)))
    p.goto((Path(__file__).resolve().parents[2]/'outputs/Tree-v76.html').as_uri())
    p.wait_for_selector('#content:visible')
    assert p.locator('#cards button').count()==222
    p.screenshot(path=str(Path(__file__).parent/'preview.png'))
    p.locator('#board [data-w="19"]').click()
    assert 'J6' in p.locator('#title').inner_text()
    p.locator('#back').click()
    p.locator('#filter').fill('E14')
    assert p.locator('#cards button').count()==1
    p.locator('#cards button').click()
    p.locator('#long').click()
    print(p.locator('#end').inner_text())
    assert p.locator('#done').is_visible() and '31' in p.locator('#end').inner_text()
    p.locator('#again').click()
    p.set_viewport_size({'width':375,'height':850})
    assert p.evaluate('document.documentElement.scrollWidth<=375')
    result=p.evaluate("""()=>{
       let rootMoves=choices.slice(),out=[],reached=0;
       const reset=()=>{path=[112,64,128];ids=[root];compute()};
       for (let v of rootMoves){
          reset();play(v.w,false);
          if(path.at(-1)!==v.b||choices.length!==220)throw Error('white4');
          for (let j=0;j<choices.length;j++) {
             let u=choices[j];if(u.b===u.w||path.includes(u.b))throw Error('invalid');
             reached++;
          }
          while(!won&&path.length<35)play(choices[0].w,false);
          if(!won||path.length!==v.last)throw Error('distance');
          out.push(path.length)
       }
       for (let i=0;i<400;i++){
          reset();while(!won&&path.length<35)play(choices[(i*47+path.length*23)%choices.length].w,false);
          if(!won)throw Error('terminal')
       }
       return [out,reached]
    }""")
    print(Counter(result[0]),result[1],err)
    assert not err
    browser.close()

"""Optional end-to-end tests with an isolated browser and the offline bundle."""
import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--url',default=(BASE/'docs/Play-v81.html').as_uri())
    p.add_argument('--channel',default=None,help='e.g. chrome')
    p.add_argument('--software',action='store_true')
    p.add_argument('--bench',action='store_true')
    args=p.parse_args()
    errors=[]
    with sync_playwright() as pw:
        flags=['--disable-webgl'] if args.software else []
        browser=pw.chromium.launch(channel=args.channel,headless=True,args=flags,timeout=240000)
        tab=browser.new_page(viewport={'width':1440,'height':900})
        tab.set_default_timeout(180000)
        tab.on('pageerror',lambda e:errors.append(str(e)))
        tab.add_init_script("""window.longlist=[];
            new PerformanceObserver(l=>longlist.push(...l.getEntries().map(x=>x.duration)))
            .observe({type:'longtask',buffered:true});""")
        if args.url.startswith('file:'):
            tab.context.set_offline(True)
        tab.goto(args.url)
        tab.locator('#waiting').wait_for(state='hidden')
        print('WebGL2',tab.evaluate('!!front.batch.gl'))
        tab.evaluate("()=>{if(numbers)$('numbers').click();resetGame()}")
        for name in ('projection','spatial-test','checks'):
            print(name,tab.evaluate((BASE/'tests'/(name+'.js')).read_text()))
        if args.bench:
            print('3D',tab.evaluate((BASE/'tests/perf3.js').read_text()))
            tab.evaluate("""()=>{const f=front.draw.bind(front);window.pts=[];
              front.draw=t=>{let before=performance.now();f(t);pts.push([before,performance.now()-before,t])};}""")
            for scale in [1,2.85,4,8,13,16,19,30,53,0]:
                print(tab.evaluate((BASE/'tests/bench.js').read_text(),scale))
        browser.close()
    if errors:raise RuntimeError(errors)
if __name__=='__main__':main()

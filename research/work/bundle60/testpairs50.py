from playwright.sync_api import sync_playwright
from release50 import D,read50
cases=read50("examples.json")["records"]
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True,args=['--disable-background-networking','--disable-sync','--disable-extensions'])
    p=b.new_page();err=[];p.on("pageerror",lambda e:err.append(str(e)))
    p.goto((D/'Reuse-v50.html').as_uri())
    for width in [390,1120]:
        p.set_viewport_size({'width':width,'height':975})
        seen=p.evaluate("""()=>{let a=[];for(let btn of el('tabs').children){btn.click();for(let i=0;i<list.length;i++){
        let x=list[i];let verify=()=>{if(el('digest').textContent!==x.digest||document.documentElement.scrollWidth>window.innerWidth||document.querySelectorAll('svg').length!==2)throw Error('layout');
        for(let id of ['a','b']){let v=el(id).querySelector('svg circle[fill="#def0d9"]');let n=(v.cx.baseVal.value-26)/25+15*(v.cy.baseVal.value-26)/25;
        if(n!==(id==='a'&&!el('align').checked?x.move:x.target))throw Error('bad alignment')}};verify();el('align').click();verify();el('align').click();a.push(el('digest').textContent);el('next').click()}
        if(idx!==0)throw Error('wrap')}tab('sym');return a}""")
        assert sorted(seen)==sorted(x['digest'] for x in cases) and not err
        print(width,len(seen),'verified')
        p.screenshot(path=f'transfer-{width}.png',full_page=True)
    b.close()

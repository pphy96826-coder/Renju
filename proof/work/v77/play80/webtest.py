from pathlib import Path
from playwright.sync_api import sync_playwright
import sys,tempfile
from build import build
P=Path(__file__).resolve().parent
Archive=Path(sys.argv[1] if len(sys.argv)>1 else '../../../outputs/Renju-v79.zip').resolve()
def await_js(pg,expr):
    for i in range(1200):
        if pg.evaluate(expr):return
        pg.wait_for_timeout(100)
    raise AssertionError((expr,pg.locator('#err').inner_text()))
def wait(pg):
    await_js(pg,'!busy')
    assert not pg.locator('#err').inner_text(),pg.locator('#err').inner_text()
def try_line(pg,opening):
    pg.locator('#input').fill(opening);pg.locator('#jump button').click()
    wait(pg)
    assert pg.evaluate('state.q.length>=5')
    count=0
    while not pg.evaluate('state.terminal'):
        pg.locator('#hint').click()
        wait(pg);count+=1
        assert count<=15
    print('finished',pg.evaluate('state.q.map(coord).join(" ")'),flush=True)
    pg.locator('#back').click()
    wait(pg)
    assert not pg.evaluate('state.terminal')
    pg.locator('#return').click()
    wait(pg)
    assert pg.evaluate('state.q.length')==3
def test(b,light):
    errors=[];pg=b.new_page(viewport={'width':1310,'height':900})
    pg.on('pageerror',lambda e:errors.append(str(e)))
    pg.on('console',lambda msg:print('console',msg.text[:160]) if msg.type=='error'else None)
    pg.goto((test_dir/('Light.html' if light else 'Play.html')).as_uri(),timeout=120000)
    print('opened',light,pg.locator('#roots').inner_text(),errors,flush=True)
    if light:
        pg.locator('#file').set_input_files(Archive)
        await_js(pg,'zip!=null')
    for width in (320,390,680,911,1310):
        pg.set_viewport_size(dict(width=width,height=860))
        print('width',width,pg.evaluate('document.documentElement.scrollWidth'))
        assert pg.evaluate('document.documentElement.scrollWidth')<=width
        
    pg.locator('[data-cell="H9"]').click()
    pg.locator('[data-cell="I8"]').click()
    wait(pg)
    print('H9',pg.evaluate('state.q.map(coord).join(" ")'),flush=True)
    assert pg.evaluate('state.q.map(coord).join(" ")')=='H8 H9 I9 I8 G10'
    pg.locator('#input').fill('H8 H9 I9 I8 G10');pg.locator('#jump button').click();wait(pg)
    assert pg.evaluate('state.q.length===5')
    pg.locator('#input').fill('H8 H9 I9 I8 H10');pg.locator('#jump button').click();await_js(pg,'!busy')
    assert '第 5 手' in pg.locator('#err').inner_text()
    pg.locator('#reset').click()
    pg.evaluate("()=>{show([97,0]);abort()}")
    wait(pg)
    assert pg.evaluate('state.q.length===1')
    if light:
        try_line(pg,'O1 A15')
        try_line(pg,'F9 E8')
        try_line(pg,'E11 A15')
        pg.locator('#input').fill('H9 H8');pg.locator('#jump button').click()
        assert pg.locator('#err').inner_text()
        pg.locator('#reset').click()
        if pg.evaluate('books.total<49728'):
            gap=pg.evaluate('''()=>{for(const [p,cs]of Object.entries(books.claims))for(const x of range)if(!cs[x]&&![112,+p,books.physical[p][2]].includes(x))return [coord(+p),coord(x)].join(' ')}''')
            pg.locator('#input').fill(gap);pg.locator('#jump button').click()
            assert pg.evaluate('state.gap')
    else:
        try_line(pg,'H9 A15')
        try_line(pg,'G9 A15')
    pg.close();assert not errors,errors
with tempfile.TemporaryDirectory(dir=P) as temp,sync_playwright()as p:
    test_dir=Path(temp)
    build(Archive,test_dir/'Play.html')
    build(Archive,test_dir/'Light.html',light=True)
    b=p.chromium.launch(channel='chrome',headless=True)
    test(b,True)
    test(b,False)
    print('PASS',flush=True)
    b.close()

"""Assemble the static site and a single, self-contained local file."""
import base64, json, os
from pathlib import Path
from serialize import serialize
P=Path(__file__).resolve().parent
W=P/'web'
out=Path(os.environ.get('OUT',P.parent/'docs'))
out.mkdir(parents=True,exist_ok=True)
SOURCES='rules policy base grove flow paint camera minis tiles software view graph board app'.split()

def bundle():
    meta,book=serialize()
    js='\n;\n'.join((W/(name+'.js')).read_text()for name in SOURCES)
    assert '</script' not in js.lower()
    obj=json.loads(meta)
    obj['positions']=json.loads((W/'positions.json').read_text())
    meta=json.dumps(obj,ensure_ascii=False,separators=(',',':'))
    worker='\n;\n'.join((W/(name+'.js')).read_text()for name in 'rules policy grove flow paint minis worker'.split())
    assert '</script' not in worker.lower()
    raw=(W/'page.html').read_text().replace('@@STYLE@@',(W/'ui.css').read_text()).replace('@@ATLAS@@',(W/'atlas.json').read_text()).replace('@@META@@',meta).replace('@@SCRIPTS@@',js).replace('@@WORKER@@',worker)
    webp=(W/'canopy.webp').read_bytes()
    def inline(name,data):
        return '<script type="application/octet-stream" id="'+name+'">'+base64.b64encode(data).decode('ascii')+'</script>'
    poster=(W/'poster.webp').read_bytes()
    (out/'poster.webp').write_bytes(poster)
    preload='<link rel="preload" as="image" fetchpriority="high" href="canopy.webp"><link rel="preload" as="fetch" href="strategy.h8" crossorigin="anonymous">'
    full=raw.replace('@@PRELOAD@@','').replace('@@POSTER@@','data:image/webp;base64,'+base64.b64encode(poster).decode('ascii')).replace('@@BINARY@@',inline('texture',webp)+inline('book',book))
    url=raw.replace('@@PRELOAD@@',preload).replace('@@POSTER@@','poster.webp').replace('@@BINARY@@','')
    assert '@@' not in url
    (out/'index.html').write_text(url)
    (out/'Play-v81.html').write_text(full)
    (out/'canopy.webp').write_bytes(webp)
    (out/'strategy.h8').write_bytes(book)
    (out/'.nojekyll').touch()
    print('site',len(url.encode()),'offline',len(full.encode()),'engine',len(book),'nodes',json.loads(meta)['count'])
if __name__=='__main__':bundle()

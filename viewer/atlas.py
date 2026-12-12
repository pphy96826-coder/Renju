"""One-time procedural texture export, optionally rebuilt using local Chromium."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json, base64
root=Path(__file__).resolve().parent
web=root/'web'; cache=root/'cache'
def build():
    files=['rules','policy','grove','atlas']
    scripts='\n'.join((web/(name+'.js')).read_text()for name in files)
    scripts=scripts.replace("im.getContext('2d')","im.getContext('2d',{willReadFrequently:true})")
    early=json.loads((cache/'meta.json').read_text())
    ends={}
    for r in (cache/'roots.tsv').read_text().splitlines():
        w,b,x,i,d,v=map(int,r.split());ends[str(w)]=max(ends.get(str(w),0),d)
    scripts+='\nconst meta='+json.dumps({'physical':early['physical'],'ends':ends})+';'
    scripts+="""
const game={meta,root:{q:[112]},distribution:()=>{
 const ds=R.map(i=>i===112?0:meta.ends[meta.physical[i][0]]);
 const bs=R.map(i=>i===112?0:meta.physical[i][2]);
 return {xs:R.filter(i=>i!==112),ds,bs,min:Math.min(...ds.filter(x=>x)),max:35};
}};
"""
    with sync_playwright()as p:
        b=p.chromium.launch(channel='chrome',headless=True,args=['--disable-gpu'])
        t=b.new_page();t.on('console',lambda m:print(m.text[:110],flush=True))
        t.add_script_tag(content=scripts)
        data=t.evaluate("""()=>{
           let im;
           for(const s of [1.58,1.45,1.33,1.22,1.1])if((im=makeAtlas(s)))break;
           if(!im)throw Error('atlas overflow');
           return [im.toDataURL('image/webp',.91),placements]
        }""")
        b.close()
    assert data[0].startswith('data:image/webp;')
    (web/'canopy.webp').write_bytes(base64.b64decode(data[0].split(',')[1]))
    (web/'atlas.json').write_text(json.dumps(data[1],separators=(',',':')))
    print('bytes',(web/'canopy.webp').stat().st_size)
if __name__=='__main__':build()

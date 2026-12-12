"""Inspect the round-12 driver, before-image and retained ranks without modifying the search."""
from probe47 import HOME47 as OUT
from index45 import *
def status():
    files,=Y.glob('before-12-*')
    hashes=read(files/'hashes.json')
    for path,x in hashes.items():require(sha((files/path).read_bytes()).hex()==x,'backup')
    lines=(OUT/'round12.log').read_text().splitlines()
    records=[]
    for line in lines:
        if line.startswith('{') and line.endswith('}'):
            try:records.append(json.loads(line))
            except ValueError:pass
    m=read(MAIN/'manifest.json');s=read(C.STATE)
    out=dict(utc=time.strftime('%Y-%m-%d %H:%M:%S UTC',time.gmtime()),round=s['round'],state=s['state'],
         errors=sum('Traceback' in l or 'Error:' in l or 'width28-worker-transport' in l for l in lines),
         active=m['active'],backup=len(hashes),width=m['width'],cap=m['max_ply'],roots={})
    for h in ROOTS:
        name=h+'-progress.json';old=read(files/'width-v21'/name);cur=read(MAIN/name)
        trace=read(V.W/('w4-width21-'+h+'.json'))
        require(all(cur['ranks'].get(k,[])[:len(v)]==v for k,v in old['ranks'].items()),'prefix')
        events=[j for j in records if j.get('root')==seq(bytes.fromhex(h))]
        launch=next((j for j in events if j['event']=='v44-relay'),{})
        work=[j for j in events if j['event']=='v44-relay-job']
        j8=board(moves('H8 H10 G7 I9 H6 J8')).hex()
        out['roots'][h]=dict(root=seq(bytes.fromhex(h)),retained=True,launch=launch,work=work,
           current=seq(bytes(trace['current'])),phase=trace['phase'],ranks=len(cur['ranks']),plans=len(cur['choices']),
           ready=[j for j in events if j["event"]in ('v47-ready',)],six={w:len(cur["shallow"].get(board(moves("H8 G9 G7 I9 F7 "+w)).hex(),{}).get("nodes",[])) for w in ("F9","I8","E7","H7")} if h=="7060" else {},shallow_j8=len(cur['shallow'].get(j8,{}).get('nodes',[])),last_open=cur['hole'],
           closed=bool(m['phases']['4']['results'].get(h,{}).get('receipt')))
    return out
if __name__=='__main__':
    z=status()
    if '--capture' in sys.argv:atomic(OUT/'r12'/'sample.json',z)
    print(z['utc'],z['state'],z['round'],z['active'],z['errors'])
    for h,row in z['roots'].items():
        print(h,row['launch'].get('skip'),row['closed'],row['shallow_j8'],row['ranks'],row['plans'],row['phase'],len(row['work']),sum(q['verified'] for q in row['work']),row['current'],row['six'],len(row['ready']))







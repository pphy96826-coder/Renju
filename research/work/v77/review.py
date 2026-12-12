"""Check all physical six-ply boards and save independent per-triple distances."""
from grid import *
def check(rows):
    checked=[];nodes=0
    for v,a,b,t in rows:
        p=board(v,a,b);d=0
        if t:
            rec=verify(p,token(p,t),19)
            need(0<rec['d']<=19,'distance')
            d=rec['d'];nodes+=rec['nodes']
        checked.append([v,a,b,d])
    return checked,nodes
def review(n,wait=False):
    start=time.monotonic()
    with mp.get_context('fork').Pool(n) as pool:
        for v,jobs in groups():
            name=cell(NORMAL[v])
            src=OUT/('g'+name+'.json.gz')
            dest=OUT/('v'+name+'.json.gz')
            while not src.exists():
                need(wait and time.monotonic()-start<1600,'incomplete input '+name)
                time.sleep(1)
            digest=hashlib.sha256(src.read_bytes()).hexdigest()
            if wait and dest.exists() and read(dest)['source']==digest:continue
            row=read(src)
            rows=row['rows'];need(sorted(tuple(x[:3])for x in rows)==jobs,'wrong groups')
            began=time.monotonic()
            out=[];nodes=0
            for checked,cnt in pool.imap_unordered(check,[rows[i:i+8]for i in range(0,len(rows),8)],chunksize=1):
                out.extend(checked);nodes+=cnt
            need(len(out)==len(jobs),'incomplete check')
            dump(dest,dict(verified=sorted(out),source=digest,nodes=nodes))
            print(name,len(out),sum(bool(r[3])for r in out),nodes,round(time.monotonic()-began,2),round(time.monotonic()-start,2),flush=True)
if __name__=='__main__':review(int(sys.argv[1]),'--wait' in sys.argv[2:])

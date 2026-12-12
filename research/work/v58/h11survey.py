"""Try every White point below each explicit Black move of the fixed H11 witness. No result is accepted here."""
import json,sys,hashlib,os,gzip,time,subprocess,multiprocessing as mp
from collections import Counter,defaultdict
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
import source_h8_rapfi_width_v21 as V
from stage import board
from source_h8_width_guard_v24 import scoped_room
D=Path(__file__).resolve().parent.parent
W=V.W
SOURCE='647f661bcb2edf30e0f27b0b0a16cc0495610b197fa10fb6066670968b3fc99a'
ID='9e1431e8fae2522ea7e70c020d5402135aae6c44b0e42337954fc4d617f60bf4'
def require(v,k):
    if not v:raise RuntimeError(str(k))
def live():
    return scoped_room() and all(not (W/('solver-v'+str(x))/'STOP').exists() for x in range(50,59))
def js(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def save(path,data):
    tmp=path.with_suffix('.part');tmp.write_bytes(data);tmp.replace(path)
def sha(b):return hashlib.sha256(b).hexdigest()
def source():
    raw=(W/'solver-v54'/'integrated'/(SOURCE+'.json.gz')).read_bytes()
    require(sha(raw)==SOURCE,'source hash')
    claim,=json.loads(gzip.decompress(raw));g=claim['graph']
    require(g['path']==[112,67] and claim['digest']==ID and len(g['nodes'])==43279,'H11 source')
    return g
def paths(g):
    starts={}
    def walk(q,i):
        z=g['nodes'][i]
        if 'white' not in z:return
        if i in starts:
            require(board(q)==board(starts[i]),'transposition');return
        starts[i]=q;a=q+bytes([z['black']])
        for v in z['order']:walk(a+bytes([v]),z['white'][str(v)])
    walk(bytes(g['path']),0)
    require(len(starts)==6727,'count')
    return starts
def admissible(a,t):
    if not t or len(a)+2*len(t)>35:return False
    v=list(a)
    for b in t:
        if not 0<=b<225 or b in v or not V.in_area(b,v):return False
        v.append(b)
    return True
def run(ids):
    require(live(),'stopped')
    proc=subprocess.Popen([str(W/'solver-v46'/'discover')],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    try:
        out=[]
        for i in ids:
            p=starts[i];z=g['nodes'][i];a=p+bytes([z['black']])
            pool=Counter()
            for w in z['order']:
                sub=g['nodes'][z['white'][str(w)]]
                if 'vcf' in sub:pool[tuple(sub['vcf'])]+=1
            lines=[l for l,count in pool.most_common()]
            proc.stdin.write(js(dict(path=list(a),lines=lines,budget=3,rescue=12))+b'\n');proc.stdin.flush()
            row=json.loads(proc.stdout.readline())
            require('error' not in row,('discover',i,row.get('error')))
            if 'counter' in row:
                out.append([i,[],[],[],row['counter']]);continue
            raw=defaultdict(int);opened=[];links=[];seen=set()
            for w,idx in row['hits']:
                t=tuple(row['lines'][idx])
                if not admissible(a,t) or w in t or (board(a+bytes([w])) in pins and pins[board(a+bytes([w]))][0]!=t[0]):
                    row['missing'].append(w);continue
                raw[t]|=1<<w;seen.add(w)
            for w in row['missing']:
                require(w not in seen,'duplicates');seen.add(w)
                j=z['white'].get(str(w))
                if j is not None and 'white' in g['nodes'][j]:links.append([w,j])
                elif j is not None and 'vcf' in g['nodes'][j]:raw[tuple(g['nodes'][j]['vcf'])]|=1<<w
                else:opened.append(w)
            require(seen==set(range(225))-set(a),'coverage')
            out.append([i,[[list(t),hex(m)] for t,m in raw.items()],sorted(links),sorted(opened),None])
        return out
    finally:
        proc.stdin.close();proc.stdout.close();require(proc.wait(timeout=20)==0,'batch exit')
def plan(rows,starts):
    proven={};used=set();n=Counter();miss=Counter()
    for i,blocks,links,gaps,counter in sorted(rows,key=lambda row:-len(starts[row[0]])):
        n['branches']+=1;n['white']+=224-len(starts[i])
        if counter is not None:n['counter']+=1;continue
        n['tactical']+=sum(int(h,16).bit_count() for t,h in blocks);n['links']+=len(links)
        n['gaps']+=len(gaps);miss[len(gaps)]+=1
        if not gaps and all(j in proven for v,j in links):
            proven[i]=1+sum(proven[j] for v,j in links);used.update(j for v,j in links)
    roots=sorted(set(proven)-used,key=lambda i:(len(starts[i]),-proven[i],i))
    return roots,proven,n,miss
def main():
    global g,starts,pins
    g=source();starts=paths(g);pins=V.proof_pins(True)
    t=time.monotonic();indices=list(starts);rows=[];folder=D/'h11-full';folder.mkdir(exist_ok=True)
    require(not (folder/'index.json').exists(),'finished')
    parts=[indices[i::180] for i in range(180)]
    with mp.get_context('fork').Pool(10) as pool:
        results={}
        for i,p in enumerate(parts):
            if not (folder/(str(i)+'.gz')).exists():results[i]=pool.apply_async(run,(p,))
        for i,p in enumerate(parts):
            require(live(),'stopped');f=folder/(str(i)+'.gz')
            if i in results:save(f,gzip.compress(js(results[i].get()),mtime=0))
            r=json.loads(gzip.decompress(f.read_bytes()));require([v[0] for v in r]==p,'parts');rows+=r
            if not i%15:print('PART',i,len(rows),time.monotonic()-t,flush=True)
    roots,solved,stats,miss=plan(rows,starts)
    record=dict(source=SOURCE,id=ID,stats=stats,roots=roots,missing=miss,solved=len(solved),max=max(solved.values()),parts=[sha((folder/(str(i)+'.gz')).read_bytes()) for i in range(len(parts))],seconds=time.monotonic()-t)
    save(folder/'index.json',js(record))
    print('CANDIDATES',stats,len(solved),len(roots),max(solved.values()),Counter(len(starts[j]) for j in roots),flush=True)
if __name__=='__main__':main()

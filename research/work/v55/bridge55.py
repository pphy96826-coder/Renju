"""Index past AND/OR edges from finished tasks. Their missing replies are only hints."""
from base55 import *
from collections import defaultdict
def savepath(d,f):
    p=HOME55/'bridge.dat'
    raw=pickle.dumps(d,5);p.with_suffix('.tmp').write_bytes(raw);p.with_suffix('.tmp').replace(p)
    atomic(HOME55/'bridge.json',dict(base=HASH54,profile=ident8(),sha256=sha(raw).hex(),**f))
def loadindex():
    h=read(HOME55/'bridge.json')
    raw=(HOME55/'bridge.dat').read_bytes()
    require(h['base']==HASH54 and h['profile']==ident8() and h['sha256']==sha(raw).hex(),'history')
    return Safe(io.BytesIO(raw)).load()
def build():
    guard55();f=restore55();grow(f);before=set(f.trees)
    boardset={rt(p) for p in f.frontier()}
    opts=defaultdict(dict);seeds={};count=Counter();receipts=[]
    def ingest(q,t):
        k=rt(q)
        if k in f.trees:return
        f.trees[k]=t
        if t[0]=='g':
            for v,s in t[3].items():ingest(q+bytes([t[1],v]),s)
    def offer(a,ws,v,miss,pv=()):
        if len(ws)!=8 or f.rank.get(rt(a),[])[:8]!=ws:return
        k=rt(a[:-1]);b=a[-1]
        if k in before:return
        if b not in opts[k]:opts[k][b]=[v,len(miss),1,pv,tuple(miss)]
        else:
            d=opts[k][b];d[0]=min(d[0],v);d[2]+=1
            if len(miss)<d[1]:d[1]=len(miss);d[4]=tuple(miss)
            if pv:d[3]=pv
    for n in range(54,49,-1):
        for plan in sorted((HOME55.parent/('solver-v'+str(n))).glob('*/plan.json')):
            root=plan.parent;s=root/'summary.json'
            if not s.is_file() or not read(s).get('complete'):continue
            cfg=read(plan)
            if 'tasks' not in cfg or cfg.get('profile')!=ident8():continue
            receipts.append([n,root.name,sha(plan.read_bytes()).hex(),sha(s.read_bytes()).hex()])
            for d in pack(str(root)):
                count['prior']+=1
                for e in d.get('gaps',[]):offer(bytes.fromhex(e['a']),e['ws'],e.get('value',100),e['miss'])
                for x in d.get('proofs',[]):
                    g=x['graph'];q=bytes(g['path']);k=rt(q)
                    if k in f.trees:continue
                    reg=required(V,g)
                    if not all(f.rank.get((k[0],bytes.fromhex(h)),[])[:8]==v for h,v in reg.items()):count['discard']+=1;continue
                    require(validate8(g,reg,repair8.profile,35).hex()==x['digest'],'history integrity')
                    ingest(q,V.from_json(g));count['proved']+=1
        print('HISTORY',n,len(opts),len(f.trees)-len(before),len(boardset&set(opts)),len(boardset&set(f.trees)),dict(count),flush=True)
    for row in read(HOME53/'six.json')['rows']:
        p=bytes.fromhex(row['p'])
        for o in row['options']:offer(p+bytes([o['b']]),o['ws'],o['estimate'],o['miss'],o.get('pv',[]))
    proof={k:v for k,v in f.trees.items() if k not in before}
    savepath((dict(opts),proof),dict(receipts=receipts,counts=dict(count),choices=len(opts),roots=len(boardset&set(opts)),proofs=len(proof)))
    print('CACHED',len(boardset&set(opts)),len(boardset&set(proof)),flush=True)
if __name__=='__main__':build()


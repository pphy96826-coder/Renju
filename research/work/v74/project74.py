"""Move legacy projection of already checked leaves off the search queue.
Every root still passes Local8.issue(), the original rank, rule and digest checks.
"""
from drive74 import *
from multiprocessing.util import Finalize
def init_projector():
    global tmp,verifier
    tmp=tempfile.TemporaryDirectory(dir=D74)
    verifier=Local8(tmp.name);verifier.counts=Counter()
    Finalize(None,verifier.close,exitpriority=10)
def project_leaf(entry):
    idx,q,token=entry
    p=bytes.fromhex(token['p'])
    require(rt(q)==rt(p) and len(q)==len(p),'invalid short transposition')
    witness=mate.reopen(p,token)['proof']
    return idx,project(verifier,q,witness)
def issue_pair(pair):
    p,t,n=pair
    from paralleljudge74 import issue
    return issue(verifier,p,t,n)
def batchsign(items,n=10):
    start=time.monotonic()
    entries=[];out=[];lists=[];by_leaf={}
    for p,t in items:
        memo={};tokens=[]
        def skeleton(q,x):
            k=rt(q)
            if k in memo:return memo[k]
            if isinstance(x,Short):
                # Same namespace, exact colored board, remaining budget, and
                # bit-for-bit equal complete short token. Keep all root markers.
                original=bytes.fromhex(x.token['p'])
                require(k==rt(original) and len(q)==len(original),'bad token key')
                tag=(k,len(q),js(x.token))
                if tag not in by_leaf:
                    by_leaf[tag]=len(entries)
                    entries.append((len(entries),q,x.token))
                y=by_leaf[tag]
                tokens.append(dict(reached=q.hex(),token=x.token))
            elif x[0]=='g':
                _,b,ws,kids=x
                require(len(ws)==8 and len(kids)==8,'invalid children')
                y=('g',b,ws,{w:skeleton(q+bytes([b,w]),kids[w]) for w in ws})
            else:y=x
            memo[k]=y
            return y
        out.append((p,skeleton(p,t)))
        lists.append(tokens)
    def fill(x):
        if isinstance(x,int):return proved[x]
        if x[0]!='g':return x
        key=id(x)
        if key not in attached:attached[key]=('g',x[1],x[2],{w:fill(c) for w,c in x[3].items()})
        return attached[key]
    n=min(n,max(len(items),1+len(entries)//28))
    ready=[]
    with mp.get_context('fork').Pool(n,initializer=init_projector) as pool:
        proved=dict(pool.imap_unordered(project_leaf,entries,chunksize=3))
        require(len(proved)==len(entries),'missing leaves')
        attached={}
        from align74 import align
        roots=[]
        for j,(q,t) in enumerate(out):
            merged,lists[j]=align(q,fill(t),lists[j])
            roots.append((q,merged))
        projected=time.monotonic()
        judges=max(1,min(8,12//min(len(roots),n)))
        for c,ts in zip(pool.imap(issue_pair,[(q,t,judges) for q,t in roots]),lists):
            ready.append((c,ts))
    require(len(ready)==len(items),'lost root')
    print('SHARED_PROJECTIONS',sum(map(len,lists))-len(entries),'of',sum(map(len,lists)),flush=True)
    print('PROJECTED',len(roots),len(entries),n,round(projected-start,3),round(time.monotonic()-projected,3),flush=True)
    return ready
def compare(h):
    f,qs=baseline()
    target=read(D74/'claims'/(h+'.json'))
    ts=read(D74/'markers'/(h+'.json'))
    # Compare parallel and serial reconstructions on the original ordered token prefixes.
    cases=[(bytes.fromhex(d['reached']),Short(d['token'])) for d in ts[:24]]
    with mp.get_context('fork').Pool(4) as pool:
        expected=pool.map(signed,cases)
    got=batchsign(cases,4)
    require(expected==got,'different witnesses or order')
    print('EXACT',h,len(got),sum(q[0]['nodes'] for q in got),flush=True)
if __name__=='__main__':compare(sys.argv[1])

"""Generate exact terminal counts and conserved flow for the first boards.
All other levels can be reconstructed from the same compact DAG in JS.
Counts distinguish move order. A virtual white pass is never a real ply.
"""
from array import array
from pathlib import Path
from struct import unpack_from
import hashlib, json, gzip, time

def compute(cache):
    raw=(cache/'policy.bin').read_bytes()
    meta=json.loads((cache/'meta.json').read_bytes())
    assert hashlib.sha256(raw).hexdigest()==meta['digest']
    off=array('I')
    k=0
    while k<len(raw):
        off.append(k)
        k+=7+5*raw[k+2]
    assert k==len(raw) and len(off)==meta['count']
    def length(i):
        return raw[off[i]+1]
    def edges(i,n):
        k=off[i]
        size=raw[k+2]
        assert size<225-n
        for j in range(k+3,k+7+5*size,5):
            x=unpack_from('<I',raw,j)[0]
            assert x<i
            yield x,(225-n-size if j==k+3 else 1)
    # Independent forward path multiplicity. A real child gets one path
    # for each allowed white point. The unique black response copies it.
    current={}
    for rep,k,b,avail in meta['physical'].values():
        column=meta['first'][str(rep)]
        assert len(column)==225 and sum(i!=0 for i in column)==avail==222
        for i in column:
            if i:current[i]=current.get(i,0)+1
    assert sum(current.values())==49728
    reached={}
    totals=[0]*36
    rows=[(1,1,0),(2,224,0),(3,224,0)]
    for n in range(5,36,2):
        reached[n]=list(current)
        total=sum(current.values())
        pending={}
        for i,ways in current.items():
            assert n+length(i)-1<=35
            if length(i)==1:
                totals[n]+=ways
            else:
                for x,m in edges(i,n):
                    pending[x]=pending.get(x,0)+m*ways
        assert sum(pending.values())==(total-totals[n])*(225-n)
        rows.extend([(n-1,total,0),(n,total,totals[n])])
        current=pending
    assert not current and max(row[1]for row in rows)<2**53
    table='ply,positions,black_wins\n'+''.join('%d,%d,%d\n'%r for r in rows)
    (cache/'layers.csv').write_text(table)
    # Independent bottom-up recurrence. A common id is allowed at several
    # plies, so retain the ply in each key. All nondefault overrides in
    # a verified record denote physical, unoccupied intersections.
    base=([1],[1.],[0])
    def combine(children,d):
        counts=[0]*(d//2+1)
        weight=0
        spine=None
        for (child,_,cuts),m,identity in children:
            if spine is None or (len(child),-identity)>spine[0]:
                spine=((len(child),-identity),child,cuts)
            # One thread per ordered terminal, including every real reply.
            weight+=m*sum(child)
            for j,c in enumerate(child):
                counts[j+1]+=m*c
        assert counts[-1]>0 and weight==sum(counts) and 0<weight<2**53
        # Relative number of pairs shared by a representative for each
        # terminal cohort and the principal (longest, minimum-ID) route.
        _,child,cuts=spine
        common=[0]+[1+cuts[j] if child[j] else 0 for j in range(len(child))]
        assert len(common)==len(counts)
        return counts,[v/weight for v in counts],common
    index={};layer={}
    for n in range(35,3,-2):
        next_layer=layer
        layer={}
        for i in reached[n]:
            d=length(i)
            layer[i]=base if d==1 else combine(((next_layer[k],m,k)for k,m in edges(i,n)),d)
        if n==5:index['5']=layer
    three={}
    for rep,ids in meta['first'].items():
        v=[(layer[i],1,i)for i in ids if i]
        three[rep]=combine(v,max(len(x)for (x,_,_),m,i in v)*2+1)
    index['3']=three
    origin=combine(((three[str(rep)],1,rep)for rep,k,b,avail in meta['physical'].values()),35)
    assert origin[0]==totals[1::2]
    assert sum(origin[0])==7376459620884 and origin[0][-1]==884633856
    index['1']=origin
    # Do not round counts. Flux is used to set fractions of a CSS pixel.
    data=json.dumps(index,separators=(',',':')).encode()
    packed=gzip.compress(data,7,mtime=0)
    packed=packed[:9]+b'\xff'+packed[10:]
    (cache/'layers.gz').write_bytes(packed)
    print('PASS forward = backward',sum(origin[0]),'terminal histories,',len(packed),'bytes')
    return packed

if __name__=='__main__':
    start=time.perf_counter()
    compute(Path(__file__).resolve().parent/'cache')
    print('seconds',round(time.perf_counter()-start,2))

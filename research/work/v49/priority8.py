"""Pick the next bounded batch by the number of AND ancestors that a single verified answer can complete."""
from trunk8 import *
from collections import defaultdict
def restart3():
    f=restore2()
    g=json.loads(gzip.decompress((J8/'rerouted/0.json.gz').read_bytes()))['items'][0]['proofs'][0]['graph']
    delta=read(J8/'fold3/delta.json')
    require(validate8(g,required(V,g),bytes.fromhex(ident8()),35).hex()==delta['digest'],'changed certificate')
    f.trees[rt(PATH[:6])]=V.from_json(g)[3][PATH[5]]
    f.propagate()
    require(V.plan_json(PATH[:4],f.ready[rt(PATH[:4])])==g and report8(f)['rows']==read(J8/'fold3/pressure.json')['rows'],'checkpoint mismatch')
    return f
def schedule(f):
    deps=defaultdict(set);cost={};sample={};paths={}
    for k,p in f.paths.items():
        if k not in f.gaps:continue
        a=p+bytes([f.actions[k]])
        cost[k]=len(f.gaps[k])
        for w in f.gaps[k]:
            q=a+bytes([w]);j=rt(q);deps[j].add(k)
            if j not in f.paths:sample[j]=q
    result=[]
    for k,q in sample.items():
        # Simulate exactly one success. No solver state or verdict is changed.
        stack=[k];affected=set();remain={}
        while stack:
            j=stack.pop()
            for parent in deps[j]:
                count=remain.get(parent,cost[parent])-1;remain[parent]=count
                if not count:
                    require(parent not in affected,'dependency cycle');affected.add(parent);stack.append(parent)
        result.append(dict(path=q.hex(),closure=len(affected),parents=len(deps[k]),earliest=min([len(f.paths[x]) for x in affected] or [len(q)])))
    require(len(result)==len(f.frontier())==1719,'frontier')
    return sorted(result,key=lambda r:(-r['closure'],-r['parents'],r['earliest'],-len(r['path']),r['path']))
def main():
    f=restart3();schedule8=schedule(f)
    top=schedule8[:144];require(top[0]['closure']>0,'no completable ancestors')
    atomic(J8/'priority-order.json',dict(profile=ident8(),snapshot=read(J8/'fold3/delta.json'),selected=len(top),rows=schedule8))
    print('IMPACT',Counter(x['closure'] for x in top),seq(bytes.fromhex(top[0]['path'])),flush=True)
    work8(f,[bytes.fromhex(x['path']) for x in top],'priority',12,12,1250,2)
if __name__=='__main__':main()

"""Expand and check one folded leaf independently of the displayed counts."""
from fold74 import *
from short70 import reopen
from independent70 import verify as verify10
from seal73 import restore
def position(doc,k):
    seen=set();g=doc['nodes']
    def find(i,p):
        if str(i)==k:return p
        if i in seen:return
        seen.add(i);z=g[str(i)]
        if 'white' in z:
            for w in z['order']:
                result=find(z['white'][str(w)],p+bytes((z['black'],w)))
                if result is not None:return result
    p=find(0,bytes(doc['path']));require(p is not None,'missing node')
    return p
def native_vcf(z,q):
    a=Board();lib.board_init(C.byref(a));area=0
    for m in q:
        area=put(a,m,area);require(not a.reason,'terminal prefix')
    line=z['vcf'] if 'vcf' in z else [z['black']]
    skip=z['foldFrom']
    require(skip==max(0,z['d']-9),'wrong cutoff')
    origin=q;steps=[]
    for j,b in enumerate(line):
        remaining=z['d']-2*j
        area=put(a,b,area)
        if a.reason:
            wins=[];f=-2;require(remaining==1,'wrong distance')
        else:
            wins=[u for u,x in enumerate(mask(a,BLACK)) if x]
            require(wins and not any(mask(a,WHITE)),'invalid VCF attack')
            f=wins[0] if len(wins)==1 else -1
            if f==-1:require(remaining==3,'wrong two-ended finish')
        require((f<0)==(j+1==len(line)),'unfinished VCF')
        if 2*j>=skip:steps.append(dict(b=b,d=remaining,wins=wins,f=f,w={}))
        if f>=0:
            area=put(a,f,area)
            if 2*j<skip:q+=bytes((b,f))
    require(len(q)-len(origin)==skip and steps,'wrong VCF fold')
    for parent,child in zip(steps,steps[1:]):
        parent['w'][str(parent['f'])]=child
    return dict(p=q.hex(),b=steps[0]['b'],d=steps[0]['d'],proof=steps[0],limit=min(10,35-len(q)),status='WIN')
def expand(doc,k):
    require(doc['version']==VERSION and doc['profile']==PROFILE.hex() and doc['checker']==RULE,'version')
    q=position(doc,k);node=doc['nodes'][k]
    if 'short' in node:
        t=node['short']
        require(t['p']==q.hex() and t['b']==t['locked'] and t['limit']==min(10,35-len(q)),'prefix')
        full=reopen(q,t)
    elif 'vcf' in node or 'terminal' in node:full=native_vcf(node,q)
    else:raise ValueError('not a folded leaf')
    cert=verify10(full,ROOT/'libmate10.so')
    return full,dict(id=k,source=doc['source'],original_node=node['digest'],path=q.hex(),
                     short_start=full['p'],b=full['b'],witness=sha(encoded(full['proof'])).hex(),**cert)
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('receipt',type=Path)
    ap.add_argument('node',help='original node ID, or first short / vcf / suffix')
    ap.add_argument('-o','--output',type=Path)
    a=ap.parse_args();doc=read(a.receipt);k=a.node
    if k in ('short','vcf','suffix'):
        k=next(i for i,n in doc['nodes'].items() if k=='short' and 'short' in n
               or 'vcf' in n and ((k=='vcf' and not n['foldFrom']) or (k=='suffix' and n['foldFrom'])))
    full,cert=expand(doc,k)
    if a.output:atomic(a.output,encoded(full))
    print(json.dumps(cert))
if __name__=='__main__':main()

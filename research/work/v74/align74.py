"""Resolve competing transposed strategies before submitting a graph to the unchanged referee."""
from drive74 import *
def align(p,t,tokens):
    if not tokens:return t,tokens
    chosen={}
    for m in tokens:
        q=bytes.fromhex(m['reached']);x=t
        require(q.startswith(p) and len(q)%2==0,'invalid marker position')
        for n in range(len(p),len(q),2):
            require(x[0]=='g' and x[1]==q[n],'pre-merge marker changed')
            x=x[3][q[n+1]]
        token=m['token'];k=rt(q)
        require(rt(bytes.fromhex(token['p']))==k and token['b']==(x[1][0] if x[0]=='v' else x[1]),'unmatched unmerged token')
        require(k not in chosen,'multiple marker roots')
        chosen[k]=(x,token)
    seen={};out=[];changed=[]
    def walk(q,x):
        k=rt(q)
        if k in seen:return seen[k]
        if k in chosen:
            prefer,token=chosen[k]
            if (x[1][0] if x[0]=='v' else x[1])!=token['b']:
                changed.append([q.hex(),token['b']])
            x=prefer
            out.append(dict(reached=q.hex(),token=token))
        if x[0]=='g':
            a=q+bytes([x[1]])
            x=('g',x[1],x[2],{w:walk(a+bytes([w]),x[3][w])for w in x[2]})
        seen[k]=x
        return x
    tree=walk(p,t)
    require(len(tokens)==len(out),'unreachable short marker')
    if changed:print('UNIFIED_MOVES',p.hex(),len(changed),changed[:2],flush=True)
    return tree,out
def serial(item):
    p,t=item
    with local70() as u:
        raw,markers=export(u,p,t)
        tree,markers=align(p,raw,markers)
        return u.issue(p,tree),markers

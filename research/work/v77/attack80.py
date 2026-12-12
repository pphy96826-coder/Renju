from net80 import *
def order(x):
    a=x.a
    m=legal(a)
    if m is not None and m.bit_count()<=1:return (0,len(x.holes))
    if len(a)==5:
        return ((1 if name(a[-1])in ('G9','J6')else 2 if name(a[-1])in ('F10','K5')else 4),len(x.holes))
    return (3,len(x.holes))
def run():
    g=Graph().load()
    for f in sorted(P.glob('addon*.json.gz')):g.update(read(f))
    g.refresh()
    need(not g.open,'missing')
    selected=Counter();prior=Counter()
    lookup=profiles(DATA/'complete80')
    todo=[]
    for u,q in g.roots.items():
        opts=[a for a in g.edges.get(u,{}).values() if all(k in g.reach for k in a.holes)]
        if not opts:continue
        x=min(opts,key=order)
        if order(x)[0]>2:continue
        g.reach[u]=x
    for q in g.d:
        src=lookup[name(q[1])][name(q[3])]['black5']
        v=g.reach[code(q)]
        dst=name(T[rot(v.a[:-1],q)][v.a[-1]])if isinstance(v,Arc)else src
        selected[dst]+=1;prior[src]+=1
        if src!=dst and dst in ('G9','J6','F10','K5'):todo.append(q)
    print('prior',prior,'new',selected,'switch',len(todo),flush=True)
    if todo:g.export('attack',todo)
if __name__=='__main__':
    from library79 import profiles
    run()

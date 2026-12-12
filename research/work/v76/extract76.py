from graph import *
def select_graph(g):
    d=g.original();need(not any(d.values()),'gaps')
    selected={};kinds=Counter();root_id=set();reports={}
    def use(q):
        k=key(q)
        if k in selected:return
        p,t,tag=g.won[k]
        if t:
            need(key(p)==k,'token order')
            selected[k]=[p.hex(),t,tag]
        else:
            need(key(p[:-1])==k,'action')
            selected[k]=[p.hex(),None,tag]
            for w in bits(required(p)):use(p+bytes([w]))
        kinds[tag]+=1
    for w in bits(E[39504][1]):use(BASE+bytes([w]))
    root_id=set(selected)
    print('root',len(root_id),dict(kinds),flush=True)
    print('old',[(j,seq(p),m.bit_count())for j,(p,m)in E.items() if key(p[:-1])in root_id and g.won[key(p[:-1])][0]==p],flush=True)
    for j,(p,m)in E.items():
        for w in bits(m):use(p+bytes([w]))
    print('all',len(selected),dict(kinds),flush=True)
    print('parents',Counter(len(bytes.fromhex(h))for h,t,tag in selected.values()if not t))
    print('depths',Counter(t[-1][1]for h,t,tag in selected.values()if t))
    write(OUT/'cert.json.gz',{'format':'E11-all-76','proofs':list(selected.values())})
if __name__=='__main__':select_graph(load())

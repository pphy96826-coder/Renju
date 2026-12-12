from cohort78 import *
def save(g,q,name):
    saved={}
    def visit(q):
        k=colored(q)
        if k in saved:return
        a,t,tag=g.proof(q)
        if t:saved[k]=[q.hex(),t,tag];return
        a=q+bytes([a[-1]])
        saved[k]=[a.hex(),None,tag]
        for w in bits(reply_mask(a)):visit(a+bytes([w]))
    visit(q)
    dump(OUT/(name+'.json.gz'),list(saved.values()))
    print('EXTRACT',len(saved),[seq(bytes.fromhex(h)) for h,t,_ in saved.values()if not t][:14],flush=True)
install();g=Flow();g.load()
for key in ['t78','t78b','t78c','t78d','t78e','t78f','solg11i8','solg11j9']:load_add(g,key)
for path in sorted(OUT.glob('incoming*.json.gz')):
    name=path.name.split('.')[0]
    if name.startswith('incomingdoc'):import_doc(g,name)
    else:load_add(g,name)
g.solve()
save(g,pos('H8 H9 I9 G7 I7 F7'),'xg7')

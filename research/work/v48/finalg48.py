from tight48 import *
def last():
    rules();todo={X9:['I7','G11']};todo2={};ps=[]
    opts,keys=prepare((X9,todo[X9]))
    for q in keys:
        x=seq(q)
        if x==X9+' I7 H6':todo2[x]=['H7']
        elif x==X9+' G11 F12':todo2[x]=['I7']
        else:ps.append(q)
    for x,bs in todo2.items():
        opts2,keys2=prepare((x,bs))
        if opts2:todo[x]=opts2;ps.extend(keys2)
        else:ps.append(moves(x))
    atomic(J/'actions-l.json',todo);ps=list(dict.fromkeys(ps))
    print(todo,list(map(seq,ps)),flush=True)
    if ps:batch('l',ps,min(len(ps),12),72,1.8)
    a={**todo,U9+' J9':['H10'],P+' K11':['K9'],K7:['J10'],R6+' I8':['J8'],Q9+' F6':['I9']}
    with unit(moves('H8 G9'),Forge) as u:
        for p in sorted(a,key=lambda x:-len(x.split())):
            if not u.already(moves(p)):join(u,p,a[p])
        p=moves('H8 G9')
        row=attach(u,p,moves('G7')[0])
        if 'tree' not in row:print('OPEN',row,flush=True);return
        g=V.plan_json(p,row['tree']);ids=required(V,g);h=validate(g,ids,u.g.id,35).hex()
        atomic(J/'third.json',dict(graph=g,ranks=ids,digest=h,nodes=len(g['nodes']),path=seq(p),profile=u.g.id.hex()))
        print('ASSEMBLED',len(g['nodes']),h,flush=True)
if __name__=='__main__':last()


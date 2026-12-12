"""Bounded campaigns with exact-rank parallelism and durable commit at independently verified ancestors."""
from join48 import *
F='H8 G10 H7 F9'
H='H8 G9 G7 I9 F7 H7 F8'
G='H8 G9 G7 I9 F7 I8'
T='H8 H10 G7'
Y9='H8 H9 I9'
B={F+' G7 E8':['H11'],F+' G7 H9':['I8'],F+' G7 H11':['E8'],
   H+' G6':['E9'],H+' F9':['E9'],
   Y9+' I7 J10 K11':['H10'],Y9+' I7 J10 G7':['J8'],
   T+' F6':['G8'],T+' J8':['F8'],G:['F8','F9'],Y9+' J10':['G8'],Y9+' I8':['G10']}
def extras(name):
    p=J/('actions-'+name+'.json')
    return read(p) if p.exists() else {}
def gather(names):
    a=collect()
    for n in names:
        for x,bs in extras(n).items():a[x]=list(dict.fromkeys(a.get(x,[])+bs))
    return a
def prepare(pair):
    path,bs=pair;p=moves(path);jobs=[];row=[]
    with unit(p,Forge) as u:
        require(u.admissible(p),'unranked '+path)
        if u.already(p):return [],[]
        if not bs:
            v,t=u.e.step(p,4500,3)
            bs=[co(z['move']) for z in v[:1]]
        for x in bs:
            b=moves(x)[0];ws=u.expand(p,b)
            if not ws:continue
            row.append(x);a=p+bytes([b])
            for w in ws:
                q=a+bytes([w])
                t=u.already(q) or u.direct(q)
                if not t:jobs.append(q)
    return row,jobs
def play(name,sites,num,secs,scale=1,also=()):
    rules();f=J/('actions-'+name+'.json')
    if f.exists():raise ValueError('existing wave')
    ps=[];book={}
    with mp.get_context('fork').Pool(min(len(sites),8),maxtasksperchild=2) as pool:
        for x,(opts,keys) in zip(sites,pool.map(prepare,sites.items(),chunksize=1),strict=True):
            if opts:book[x]=opts
            ps.extend(keys)
    atomic(f,book)
    keys=list(dict.fromkeys(ps))
    atomic(J/('jobs-'+name+'.json'),[seq(q) for q in keys])
    print('NEW',name,len(keys),flush=True)
    batch(name,keys,min(num,len(keys) or 1),secs,scale)
    main(name,gather([*also,name]))
if __name__=='__main__':play('b',B,17,75,1.35)



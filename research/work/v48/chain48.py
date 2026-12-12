"""Expand independent black alternatives only under unresolved, ranked white obligations."""
from east48 import *
Z=H6+' I7 I9';Z2=E8+' F9 K9';V1=GP+' K9 F9 J9';V2=GQ+' G8 I6';V3=GQ+' G8 I7 H7'
L={Z:['K7','G11'],Z+' K7 J7':['J6'],E8:['I7'],Z2:['I7','G5'],
   V1:['H9'],V2+' H6':['H5'],V2+' E10':['D11'],V3:['E10'],Q9+' H6 F6 E5':[],Q9+' I8 H6 H9 I9 F6':[],Q9+' I8 H6 I9 F8 E9':[]}
def check_join(name,sites):
    top={};done={}
    for h in ['7052','7060','7061','7051']:
        keys=[p for p in sites if not len(moves(p))%2 and moves(p)[:2].hex()==h]
        if not keys:continue
        with unit(bytes.fromhex(h),Forge) as u:
            for p in sorted(keys,key=lambda x:-len(x.split())):
                if u.already(moves(p)):continue
                done[p]=join(u,p,sites[p])
        if len(moves(keys[0])) and h in ('7052','7060','7061'):
            d=J/('root-'+name);d.mkdir(exist_ok=True)
            x=export(bytes.fromhex(h),d)
            if x:top[h]=x['digest']
        atomic(J/('join-'+name+'.json'),done)
def wave(name,book,anc,w=18,s=77,g=1.6):
    rules();ps=[];acts={}
    with mp.get_context('fork').Pool(min(7,len(book)),maxtasksperchild=2) as pool:
        for x,(opts,keys) in zip(book,pool.map(prepare,book.items(),chunksize=1),strict=True):
            if opts:acts[x]=opts
            ps.extend(keys)
    atomic(J/('actions-'+name+'.json'),acts)
    jobs=list(dict.fromkeys(ps));atomic(J/('jobs-'+name+'.json'),[seq(q) for q in jobs])
    print('JOBS',len(jobs),flush=True)
    if jobs:batch(name,jobs,min(w,len(jobs)),s,g)
    a=extra(anc+[name]);a['H8 G9']=['G7']
    check_join(name,{x:b for x,b in a.items() if x.startswith(('H8 G9','H8 H9'))})
if __name__=='__main__':
    b=L.pop(Z+' K7 J7');wave('f',L,['b','c','d','e'],19,72,1.5)



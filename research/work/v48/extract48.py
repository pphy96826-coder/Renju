"""Independent replay against the active driver, after a private full calculation."""
from wave48 import *
def export(p,folder):
    h=p[:2].hex()
    with unit(p,Forge) as u:
        require(u.admissible(p),'start '+seq(p))
        plan=u.already(p)
        if not plan:
            print('OPEN',seq(p),flush=True);return
        doc=V.plan_json(p,plan);keys=required(V,doc)
        size=verify(u.r,p,doc,4,u.ranks,u.pins,35)
        base=read(MAIN/(h+'-progress.json'))['ranks']
        current=[];conflict=[]
        for k,ws in keys.items():
            s=base.get(k,[])[:4]
            if s!=ws[:len(s)]:conflict.append(dict(board=k,old=s,new=ws))
            elif len(s)<len(ws):current.append(k)
        d=validate(doc,keys,u.g.id,35).hex()
        z=dict(path=seq(p),nodes=size,digest=d,profile=u.g.id.hex(),referee=sha(Path('course-proof').read_bytes()).hex(),
          width=4,cap=35,extensions=len(current),conflict=conflict,graph=doc,ranks=keys,actual=seq([plan[1]]) if plan[0]!='v' else 'vcf',
          order=list(map(co,plan[2])) if plan[0]=='g' else [],utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()))
        atomic(folder/(p.hex()+'.json'),z)
        print('REVIEW',seq(p),size,z['actual'],z['order'],len(current),len(conflict),d[:12],flush=True)
        return z
def quick(name):
    rules();folder=J/name;folder.mkdir(exist_ok=True)
    for q in ['H8 G10',F,H[:-3],'H8 G9 G7 I9 F7 E7',T+' G8',Y9+' I7',G]:
        export(moves(q.strip()),folder)
if __name__=='__main__':quick(sys.argv[1])


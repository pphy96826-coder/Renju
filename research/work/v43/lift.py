"""Rebuild a wider proof from replayed children. Never upgrade a source certificate by label."""
from graph43 import *
from source_h8_width_spine_v33 import active

def widen(db,r,p,source,ranks):
    covered={};required_count=0
    def walk(q,i):
        nonlocal required_count
        n=source['nodes'][i]
        if 'white' not in n:
            try:verify(r,q,dict(path=list(q),nodes=[n]),db.width,ranks,db.pins,db.cap)
            except ValueError:return
            return V.from_json(dict(nodes=[n]))
        b=n['black'];a=q+bytes([b]);ak=board(a).hex()
        order=ranks.get(ak,[])[:db.width]
        if len(order)!=db.width or order[:len(n['order'])]!=n['order']:return
        required_count+=len(order)
        sub={};zone=db.zone(a)
        for w in order:
            child=a+bytes([w])
            t=None
            if str(w) in n['white']:t=walk(child,n['white'][str(w)])
            if not t:
                for line,m in zone:
                    if not (m>>w)&1:continue
                    g=dict(path=list(child),nodes=[dict(vcf=list(line))])
                    try:verify(r,child,g,db.width,ranks,db.pins,db.cap)
                    except ValueError:continue
                    t=('v',line);break
            if not t:t,_=db.fetch(r,child,ranks,False,False)
            if t:sub[w]=t
        covered[ak]=dict(needed=list(order),verified=list(sub),missing=[w for w in order if w not in sub])
        if len(sub)==len(order):return ('g',b,tuple(order),sub)
    t=walk(p,0)
    if t:verify(r,p,V.plan_json(p,t),db.width,ranks,db.pins,db.cap)
    return t,covered

def main():
    src=Graph(2,35);dst=Graph(4,35);long=Graph(4,39)
    r=Referee();tot=collections.Counter();examples=[]
    try:
        for h in ROOTS[:2]:
            ranks=read(V.RUN/(h+'-progress.json'))['ranks']
            rows=src.db.execute("""SELECT w.id,p.sample FROM witness w JOIN position p ON w.pos=p.id
                  WHERE w.profile=? AND w.kind='and' AND w.size<=16 AND substr(p.sample,1,2)=? ORDER BY w.size""",(src.id,bytes.fromhex(h))).fetchall()
            for hid,p in rows:
                g=src.unpack(hid,p)
                t,details=widen(dst,r,p,g,ranks)
                if not details:tot['no_compatible_prefix']+=1;continue
                tot['tested']+=1
                if t:
                    tot['replayed']+=1
                    if not dst.options(p):
                        dst.put(r,p,V.plan_json(p,t),ranks,'width2-rebuilt')
                        tot['added']+=1
                    if len(examples)<4:examples.append(dict(path=seq(p),obligations=details))
                else:tot['unresolved']+=1
        longrows=[]
        for p,h in long.db.execute("SELECT path,result FROM task WHERE profile=? AND status='verified'",(long.id,)).fetchall():
            g=long.unpack(h,p)
            verify(r,p,g,4,required(V,g),long.pins,39)
            ok=V.graph_within(r,g,p,35)
            longrows.append(dict(path=seq(p),nodes=len(g['nodes']),same_graph_within_35=bool(ok)))
        result=dict(transition='2 to 4',stats=dict(tot),examples=examples,long_only_queue=longrows)
        atomic(Y/'lift.json',result);print(dict(tot),longrows,flush=True)
    finally:r.close();src.close();dst.close();long.close()
if __name__=='__main__':main()

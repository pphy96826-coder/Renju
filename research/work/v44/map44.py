"""Export independent child certificates. Missing subtrees are data, never terminal nodes."""
from schedule44 import *
import gzip
SITES=[
 ('7052','H8 H10 G7 I9 H6 J8 K7'),
 ('7052','H8 H10 G7 I9 H6'),
 ('7061','H8 H9 I9 G7 J10 I8 J7 J9 K10 I10 K8 K9 L9'),
 ('7060','H8 G9 G7 I9 F7 F9 H9'),
 ('7051','H8 G10 H7 H9 I8 G8 F7'),
 ('7061','H8 H9 I9 G7 J10 I8 J7 J9 K10 I10 K8'),
 ('7051','H8 G10 H7 H9 I8')]
def site(arg):
    h,line=arg
    g=Graph();r=Referee();rr=Replay(r,load_table(h));z=read(MAIN/(h+'-progress.json'))
    ranks={k:v[:] for k,v in z['ranks'].items()}
    try:
        a=moves(line);p=a[:-1];order=ranks[board(a).hex()][:4]
        require(reachable(p,r,g.pins) and len(order)==4 and check_action(r,p,a[-1]),'base')
        pin=g.pins.get(board(p))
        require(not pin or pin[0]==a[-1],'pin')
        children={};counts={};shared={}
        for w in order:
            q=a+bytes([w])
            t,_=g.fetch(rr,q,ranks,False,True)
            if not t:
                vc=r.ask(q,lines=[],search=True).get('vcf')
                if vc:
                    try:verify(r,q,dict(path=list(q),nodes=[{'vcf':vc}]),4,ranks,g.pins,35)
                    except ValueError:pass
                    else:t=('v',tuple(vc))
            if not t:counts[co(w)]=0;continue
            obj=V.plan_json(q,t);required_ranks=required(V,obj)
            n=verify(r,q,obj,4,ranks,g.pins,35)
            for k,v in required_ranks.items():
                require(k not in shared or shared[k]==v,'disjoint frozen orders')
                shared[k]=v
            counts[co(w)]=n
            children[str(w)]=dict(graph=obj,hash=sha(js(obj).encode()).hex(),checks=n)
        here=read(MAIN/(h+'-progress.json'))['ranks']
        require(here[board(a).hex()][:4]==order,'rank changed')
        missing={k:v for k,v in shared.items() if len(here.get(k,[]))<len(v)}
        for k,v in shared.items():require(here.get(k,[])[:len(v)]==v[:len(here.get(k,[]))],'rank conflict')
        result=dict(tag=h,path=list(a),prefix=line,order=order,counts=counts,children=children,
               ranks=shared,extensions=len(missing),scope='ranked width 4 / 35 plies / no pass')
        print(line,counts,len(missing),flush=True)
        return result
    finally:g.close();r.close()
if __name__=='__main__':
    with (D/'map.lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        with mp.get_context('fork').Pool(3) as pool:rows=pool.map(site,SITES)
        raw=gzip.compress(js(rows).encode(),mtime=0)
        tmp=D/'map.partial';tmp.write_bytes(raw);tmp.replace(D/'map.json.gz')
        atomic(D/'map.json',dict(sha256=sha(raw).hex(),scope=spec(4,35),utc=time.strftime('%Y-%m-%d %H:%M:%S UTC',time.gmtime()),
             cases=[dict(prefix=t['prefix'],counts=t['counts'],extensions=t['extensions']) for t in rows]))
        print('DONE',len(rows))

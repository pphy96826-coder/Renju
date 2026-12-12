"""Exercise the same live rollback handler on two archived, hard branches. No changes to the candidate or worker databases."""
from risk63 import *
def run():
    f=init63()
    with tempfile.TemporaryDirectory(dir=HOME63) as td:
        tmp=Path(td)/'test.sqlite';copy_db(SEARCH,tmp);use(f,tmp);supplements(f)
        u=DeepBlack(td);u.counts=Counter();u.scores={};u.bans={};u.edges={};u.events=[]
        out=[]
        try:
            for row in read(HOME63/'review.json')['rows']:
                if not row['confirmed'] or row['delta2']<.9 and row['p']!=P[:26].hex():continue
                p=bytes.fromhex(row['p']);b=row['b'];w=row['w']
                d=step(u,p,b)
                require(d and w in d['miss'] and d['ws'][0]==w,'bad stress case')
                x=u.query_one(p,1200)
                opts=u.monitor(p,b,d,x,time.monotonic()+30,0)
                require(opts and all(o['move']!=b for o in opts) and u.tryaction(p,b,0) is None,'did not backtrack')
                checked=[]
                for o in opts:
                    z=u.tryaction(p,o['move'],score(o))
                    require(z and z['ws']==o['ws'] and len(z['ws'])==8,'bad re-expansion')
                    checked.append(o['move'])
                print('HANDLER',len(p)+1,seq([b]),seq([w]),u.events[-1]['delta2'],seq(checked),flush=True)
                out.append(u.events[-1])
            require(len(out)==2,'wrong sample')
            # White forces a unique defense after the H9 branch. Use the actual search orders on each board.
            p=H[:-2];b,w=H[-2:]
            require((b,w)==(86,156) and reachable8(p,u.r,u.pins),'wrong route')
            s=step(u,p,b);z=step(u,H,111)
            require(s and w in s['ws'] and z and 171 in z['ws'],'not a ranked threat')
            hit=counter63.cut(p,b,s['ws'],lambda q,m:f.rank.get(rt(q+bytes([m])),[])[:8])
            require(hit and hit['w']==w and hit['next']['w']==171,'wrong cutoff')
            counts=[]
            for q,only in [(H,111),(H+bytes([111,171]),186)]:
                bs=[m for m in range(225) if m not in q and m!=only]
                replies=V.ask_many(u.r,[(q,dict(black=m)) for m in bs])
                require(len(bs)==len(replies) and all(V.extends_white_five(q+bytes([m,only])) and x in ({'error':'White can win or draw immediately'},{'terminal':2}) for m,x in zip(bs,replies)),'other reply')
                counts.append([q.hex(),only,bs,replies])
            a=H+bytes([111,171,186])
            require(not defense.scan(defense.bits(a[::2]),defense.bits(a[1::2]))[2] and not defense._runs(defense.bits(a[::2]))[1],'winning point')
            print('RANKED',hit,len(counts[0][2]),len(counts[1][2]),flush=True)
            atomic(HOME63/'stress.json',dict(base=HASH62,profile=ident8(),events=out,h9=dict(hit=hit,attacks=[s['ws'],z['ws']],responses=counts)))
        finally:u.close()
if __name__=='__main__':run()


"""Expand historical Black 5 even with high remaining fanout; retry primary engine moves at depth."""
from cohort78 import *
def run(snapshot,tag,n):
    d=report(snapshot);start=time.monotonic()
    original5=original()
    desired=[pos("H8 H9 I9 "+line)for line in [
        'J10 G8 I8 G7 G10 J7 H10 F10 F6 F8','J10 G8 I8 G7 G10 J7 H10 F10 F6 E9',
        'J10 G8 I8 G7 G10 J7 H10 I10','J10 G8 I8 G7 G10 J7 H10 F6',
        'J8 J10 K11 G7 F6 G9 F10 I10','J8 J10 K11 G7 F6 G9 F10 F8','J8 J10 K11 G7 F6 G9 I7 G10','J8 J10 K11 G7 F6 G10',
        'G7 J10 I8 K11 L12 I10','G7 J10 I8 K11 L12 G10','I8 G10 I10 G7 F6 G9','I8 G10 I10 G7 J10 F6']]
    out=[];pending=[];hints={}
    with mp.get_context('fork').Pool(n)as pool,mp.get_context('fork').Pool(26)as evalpool:
        for a in desired:
            m=reply_mask(a)
            if m is None:continue
            if a.hex()not in d['gaps']:
                out.append([a.hex(),None,tag])
                items=[a+bytes([w])for w in bits(m)]
                ws=[]
                for h,t,c in pool.imap_unordered(weak,items):
                    if t:out.append([h,t,tag])
                    else:ws.append(bytes.fromhex(h)[-1])
            else:ws=d['gaps'][a.hex()]
            print('INITIAL',seq(a),len(ws),seq(ws[:15]),flush=True)
            pending.extend(a+bytes([w])for w in ws)
        pending=set(pending)
        def save(i):
            dump(OUT/('incomingdoc'+tag+str(i)+'.json.gz'),dict(claims=[],proofs=out))
            print('PENDING',i,len(pending),[(seq(a[3:]),sum(q[:-1]==a for q in pending))for a in desired],round(time.monotonic()-start,1),flush=True)
        save(0)
        hints.update(dict(evalpool.imap_unordered(start_worker,[(p,5,2500,390000)for p in pending if must(p)<0])))
        dump(OUT/('rank'+tag+'.json.gz'),hints)
        for i,(idx,depth,cap,mode) in enumerate([(0,25,2600000,9),(1,25,2600000,9),(0,29,6000000,1),(2,27,3100000,1),(-1,27,3700000,11)]):
            tasks=[]
            for q in sorted(pending):
                bs=grades(hints,q)
                b=must(q) if must(q)>=0 or idx<0 or len(bs)<=idx else bs[idx]
                tasks.append((q,b,depth,mode,cap,3))
            for h,t,r in pool.imap_unordered(search,tasks):
                if t:
                    out.append([h,t,tag]);pending.remove(bytes.fromhex(h))
            save(i+1)
        dump(OUT/('pending'+tag+'.json.gz'),[q.hex()for q in sorted(pending)])
        evalpool.close();evalpool.join()
if __name__=='__main__':run(*sys.argv[1:3],int(sys.argv[3]))

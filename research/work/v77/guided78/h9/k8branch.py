from weave import *
from pv import single
def probe(q):
    t,c=query(q,min(19,35-len(q)),32000,10)
    if t:return q.hex(),t,c
    t,c=query(q,min(19,35-len(q)),380000,14)
    if t:return q.hex(),t,c
    return single(q)
def play(name):
    q=start('G7 J10 I8 I10 K11 J7 J9 K10 L10 K7 L6')
    b,e,d,pv=report('rh9mirror')[q.hex()][0]
    rows={};active=[];wins=None
    with mp.get_context('fork').Pool(3)as pool:
        for i in range(1,len(pv)+1,2):
            a=q+bytes(pv[:i]);m=physical(a)
            print('try',seq(a[7:]),m.bit_count()if m is not None else 'skip',flush=True)
            if m is None:break
            active.append(a)
            obs=[a+bytes([w])for w in bits(m)]
            for h,t,c in pool.imap_unordered(probe,obs,chunksize=2):
                if t:rows[bytes.fromhex(h)]=t
            gaps=[z for z in obs if z not in rows]
            print('open',len(gaps),seq(z[-1]for z in gaps)[:120],flush=True)
            dump(BASE/(name+'-children.json.gz'),[[k.hex(),v,0]for k,v in rows.items()])
            if not gaps:break
            if len(gaps)>8:break
    for a in active[::-1]:
        sub={w:rows.get(a+bytes([w]))for w in bits(physical(a))}
        if all(sub.values()):
            t=combine(a,sub)
            if t:
                print('closed',seq(a[7:]),len(t),t[-1][:3],flush=True);rows[a[:-1]]=t
    if q in rows:
        t=rows[q];print('cut verified',check(q.hex(),t));dump(BASE/'follow.json.gz',[[q.hex(),t,0]])
        weave('activeK11','pinch','follow')
if __name__=='__main__':play('directK8')

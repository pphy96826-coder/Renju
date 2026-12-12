"""Audit the two trial arms against the destination's frozen White ranks. Do not change any existing rank."""
from base54 import *
def main():
    f=restore54()
    initial={rt(p):p for p in f.frontier()}
    claims={};rejected={};logs=[];hits=Counter()
    with tempfile.TemporaryDirectory(dir=HOME54) as td:
        u=Local8(td);u.counts=Counter()
        try:
            for i,n in enumerate(['plain','guided','guided','plain']):
                label='bench-%d-'%i+n
                db=sqlite3.connect((HOME54/('order-trial%d.sqlite'%i)).as_uri()+'?mode=ro',uri=True)
                require(db.execute('select * from profile').fetchall()==[(ident8(),)],'cache profile')
                for x in pack(str(HOME53/label)):
                    p=bytes.fromhex(x['path']);k=rt(p)
                    if not x['closed'] or k not in initial:continue
                    require(p==initial[k] and len(x['proofs'])==1,'unmatched')
                    a=x['proofs'][0];g=a['graph']
                    require(g['path']==list(p) and validate8(g,required(V,g),repair8.profile,35).hex()==a['digest'],'digest')
                    seen=set()
                    def match(q,j):
                        if j in seen:return True
                        seen.add(j);z=g['nodes'][j]
                        if not z.get('white'):return True
                        b=z['black'];m=q+bytes([b]);key=rt(m)
                        if key not in f.rank or len(f.rank[key])<8:
                            r=db.execute('select ord,path,method from extra where h=? and a=?',key).fetchone()
                            if r and rt(r[1])==key and list(r[0])==z['order']:
                                u.db.execute('insert or ignore into extra values(?,?,?,?,?)',(*key,*r));hits['prior']+=1
                            else:hits['regenerated']+=1
                        if u.rank8(q,b)!=z['order']:return False
                        return all(match(m+bytes([int(w)]),v) for w,v in z['white'].items())
                    if not match(p,0):
                        rejected.setdefault(label,[]).append(p.hex());continue
                    checked=u.issue(p,V.from_json(g));require(checked['digest']==a['digest'],'replay')
                    logs.append([label,p.hex(),a['digest']])
                    if k not in claims or checked['nodes']<claims[k]['nodes']:claims[k]=checked
                db.close()
            repair51.receipt(claims,'joint-issued')
            atomic(HOME54/'joint.json',dict(profile=ident8(),base=HASH53,sources=logs,rejected=rejected,counters=hits,labels=['joint-issued']))
            print('JOINT',len(claims),len(logs),sum(map(len,rejected.values())),dict(hits),flush=True)
        finally:u.close()
if __name__=='__main__':main()

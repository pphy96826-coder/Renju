"""Export a small replayable witness for each group of retired jobs. Immutable result paths."""
from back11 import *
from index45 import corekey
def export(h):
    obj=read(PUB/('front-'+h+'.json'))
    ranks=read(E11/'checkpoint'/'width-v21'/(h+'-progress.json'))['ranks']
    ranks.update(read(PUB/('candidates-'+h+'.json'))['pending'])
    g=IndexedGraph.__new__(IndexedGraph);g.id=corekey()
    g.db=sqlite3.connect((Y/'graph.sqlite3').as_uri()+'?mode=ro',uri=True)
    r=Referee()
    try:
        unique={};pins=V.proof_pins(True)
        for x in obj['skipped']:
            p=moves(x['anchor']);q=moves(x['after']+' '+x['missing']);i=x['id']
            require(q[:len(p)]==p,'different path')
            if i in unique:
                require(board(p)==board(bytes(unique[i]['path'])),'wrong board')
                continue
            doc=g.unpack(bytes.fromhex(i),p)
            keys=required(V,doc)
            require(validate(doc,keys,g.id,35).hex()==i and reachable(p,r,pins),'witness mismatch')
            n=verify(r,p,doc,4,ranks,pins,35)
            unique[i]=doc
            print(h,n,seq(p),flush=True)
        atomic(PUB/('covered-'+h+'.json'),unique)
    finally:r.close();g.db.close()
if __name__=='__main__':
    with mp.get_context('fork').Pool(4,maxtasksperchild=1) as pool:pool.map(export,ROOTS)


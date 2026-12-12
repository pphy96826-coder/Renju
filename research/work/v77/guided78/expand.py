"""Create additional ranking hints from an updated seven-opening snapshot."""
from hints import *
def expand(name):
    original=read(D/'hints.json.gz')
    doc=report(name)
    qs={bytes.fromhex(h)for h in doc['frontier']}|{bytes.fromhex(h)[:-1]for h in doc['plan'].values()}
    new=[q for q in sorted(qs)if group(q)in TAG and q.hex()not in original]
    model=Model();data=voters(new,set());z={}
    for q in new:
        logits=model(q);bias,_=votes(q,data)
        for b,w in bias.items():logits[b]+=w
        row=rank(q,logits)
        assert all(reply_mask(q+bytes([b]))is not None and guard(q,b)for b in row)
        z[q.hex()]=row
    dump(D/'plus.json.gz',z)
    print(name,len(qs),len(new),sum(map(len,z.values())))
if __name__=='__main__':expand(sys.argv[1])

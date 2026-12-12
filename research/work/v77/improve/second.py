from improve import *
def sec(q):
    t,r=search(q,19,1600000,10)
    print(q.hex(),r['first'],r['refute'],r['ticks'],r['reused'],bool(t),flush=True)
    return q.hex(),t,r
if __name__=='__main__':
    failed=[bytes.fromhex(h) for h,t,s in read(BASE/'checked.json.gz')if not t]
    with mp.get_context('fork').Pool(3)as pool:r=list(pool.imap_unordered(sec,failed))
    dump(BASE/'second.json.gz',r)

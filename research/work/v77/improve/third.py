from improve import *
def third(q):
    t,s=search(q,19,1800000,40)
    print(q.hex(),s['first'],s['refute'],s['ticks'],s.get('rescues'),s['reused'],bool(t),flush=True)
    return [q.hex(),t,s]
if __name__=='__main__':
    rows=[bytes.fromhex(h)for h,t,s in read(BASE/'second.json.gz')if not t]
    with mp.get_context('fork').Pool(3)as pool:z=list(pool.imap_unordered(third,rows))
    dump(BASE/'third.json.gz',z)

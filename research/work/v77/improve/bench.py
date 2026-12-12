from improve import *
def one(z):
    j,w,t,s=z
    q=bytes.fromhex(t['p'])
    nodes,r=search(q,19,2000000,8,t['b'])
    return [j,cell(w),s['ticks'],r['ticks'],r['reused'],bool(nodes),r.get('replay',{}).get('nodes')]
if __name__=='__main__':
    eg=read(V/'fast/extra4.json.gz')+read(V/'fast/extra5.json.gz')
    with mp.get_context('fork').Pool(4)as pool:
        for z in pool.imap_unordered(one,eg):print(*z,flush=True)

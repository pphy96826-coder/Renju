from improve import *
def inputs(g):
    f=OUT/('pass-'+g+'.json.gz')
    if f.is_file():return [bytes.fromhex(h)for h,t,c in read(f)if not t]
    out=[]
    for q,opts in original().items():
        if len(q)<=4 or opts or group(q)!=g:continue
        W=mask(q[1::2]);B=mask(q[::2]);w=q[-1]
        if any((v&W).bit_count()==4 and not v&B for v,_ in FIVE_AT[w]):out.append(q)
    return out

def run(q):
    r,z=search(q,19,300000,8,width=5)
    return [q.hex(),r,z]

if __name__=='__main__':
    start=time.monotonic();items=[]
    for g in sys.argv[2:]:items.extend(inputs(g))
    items.sort(key=lambda q:-len(q))
    print('batch',len(items),flush=True)
    rows=[]
    with mp.get_context('fork').Pool(int(sys.argv[1]))as pool:
        for h,t,s in pool.imap_unordered(run,items):
            rows.append([h,t,s])
            print('checked',h,s['ticks'],s['reused'],bool(t),flush=True)
            if len(rows)%50==0:dump(BASE/'checked.json.gz',rows)
    dump(BASE/'checked.json.gz',rows)
    print('done',len(rows),sum(bool(t)for h,t,s in rows),time.monotonic()-start)

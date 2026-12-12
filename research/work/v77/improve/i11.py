from improve.remaining import *
def parse(job):
    q=job
    out=[]
    for cap,s in [(430000,8),(590000,40)]:
        t,r=raw(q,19,cap,s,pt('I11'))
        out.append(r['ticks'])
        if t:break
        if pt('I11')in q:break
    return [q.hex(),t,sum(out)]
if __name__=='__main__':
    qs=index()[3][2]
    out=[]
    with mp.get_context('fork').Pool(3)as pool:
        for h,t,ticks in pool.imap_unordered(parse,qs):
            print(seq(bytes.fromhex(h)[-1:]),bool(t),ticks,flush=True);out.append([h,t,ticks])
    dump(BASE/'i11.json.gz',out)

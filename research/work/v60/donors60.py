from load60 import *
def main():
    f=restore60();warm(f);out={}
    for p,i in targets():
        if i<4:continue
        group=[]
        for rank,w,t in sources(f,p):
            if not t:continue
            q=p[:-1]+bytes([w])
            g=V.plan_json(q,t)
            r=required(V,g)
            require(all(f.rank[(p[:2].hex(),bytes.fromhex(k))][:8]==v for k,v in r.items()),'order')
            group.append(dict(rank=rank+1,graph=g,digest=validate8(g,r,repair8.profile,35).hex()))
        out[p.hex()]=group
    raw=gzip.compress(js(out).encode(),compresslevel=5,mtime=0)
    (HOME60/'donors.json.gz').write_bytes(raw)
    print('DONORS',len(out),sum(map(len,out.values())),len(raw),sha(raw).hex(),flush=True)
if __name__=='__main__':main()

from load60 import *
from transfer50 import move
p=bytes.fromhex('7061627e546f535142718152')
f=restore60();warm(f);out={}
for j,v,t in sources(f,p):
    if not t:continue
    a=t
    for w in [96,65]:
        if a[0]!='g' or w not in a[3]:break
        a=a[3][w]
    else:
        if a[0]=='g':print(j+1,[(w,move(a[3][w])) for w in a[2]],flush=True)
    out[str(j+1)]=t
blob=gzip.compress(js(out).encode(),mtime=0)
(HOME60/'raw-one.json.gz').write_bytes(blob)
print(len(blob),flush=True)

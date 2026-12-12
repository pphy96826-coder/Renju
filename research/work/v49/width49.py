"""Portable certificate-to-hash replay. --judge additionally requires the original puyue-i7-stage."""
import sys,json,gzip,sqlite3,hashlib
from pathlib import Path
import closure43 as A
D=A.D
def read(f):return json.loads((D/f).read_bytes())
need=A.demand
def raw(q):return bytes(sorted(q[::2]))+b'\xff'+bytes(sorted(q[1::2]))
def validate8(graph,rank,profile,cap):
    seen={};ids={};used={}
    def walk(q,i):
        k=A.pos(q)
        need(type(i)==int and 0<=i<len(graph['nodes']) and len(q)%2==0 and len(q)<cap and len(set(q))==len(q) and max(q)<225,'node or position')
        if i in seen:
            need(seen[i]==k and i in ids,'transposition or cycle');return ids[i]
        seen[i]=k;z=graph['nodes'][i];data=z
        if 'white' in z:
            b=z['black'];a=q+bytes([b]);key=raw(a).hex();ws=z['order']
            need(set(z)=={'black','order','white'} and b not in q and b<225,'black')
            need(rank[key]==ws and len(ws)==len(set(ws))==8 and all(type(w)==int and 0<=w<225 and w not in a for w in ws) and set(z['white'])==set(map(str,ws)),'incomplete prefix')
            used[key]=ws
            data=dict(black=b,order=ws,children={str(w):walk(a+bytes([w]),z['white'][str(w)]).hex() for w in ws})
        elif 'vcf' in z:
            need(set(z)=={'vcf'} and len(q)+2*len(z['vcf'])-1<=cap and z['vcf'],'length')
            for b in z['vcf']:
                need(b not in q and 0<=b<225,'occupied attack');q+=bytes([b])
        else:need(set(z)=={'terminal','black'} and 0<=z['black']<225 and z.get('terminal')=='B five' and z['black'] not in q,'not self-contained')
        ids[i]=A.digest(profile+k+A.js(data))
        return ids[i]
    h=walk(bytes(graph['path']),0)
    need(len(seen)==len(graph['nodes']) and used==rank,'unreachable or extraneous rank')
    return h


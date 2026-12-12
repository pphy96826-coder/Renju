"""Offline lossless round-trip for all strategy templates in a self-contained page.
Uses only the Python standard library; restores the exact canonical JSON, including virtual White passes.
"""
import argparse,json,hashlib,gzip,base64,re
from pathlib import Path
from collections import Counter
from functools import lru_cache
HERE=Path(__file__).resolve().parent

def need(c): 
    if not c:raise ValueError('page or proof mismatch')
def sha(raw):return hashlib.sha256(raw).hexdigest()
def inspect(folder):
    raw=(folder/'Tree-v74.html').read_bytes();info=json.loads((folder/'viewer74.json').read_bytes())
    need(sha(raw)==info['html'])
    data=json.loads(gzip.decompress(base64.b64decode(re.search(rb"atob\('([^']+)'",raw).group(1))))
    need(data['meta']==info['meta'])
    db=data['strategies'];order=sorted(range(226),key=str);marks=[b'"%d":'%i for i in range(226)]
    seen=set();stats=Counter()
    @lru_cache(maxsize=None)
    def fixed(i):
        seen.add(i)
        b,d,f,*sub=db[i]
        if f in (-1,-2):
            doc=dict(b=b,d=d,f=f,w={},wins=sub)
            return json.dumps(doc,sort_keys=True,separators=(',',':')).encode(),1
        if f==-3:return None
        need(len(sub)==1 and sub[0]<i)
        after=fixed(sub[0])
        if after is None:return None
        tail,cnt=after
        return b'{"b":%d,"d":%d,"f":%d,"w":{"%d":'%(b,d,f,f)+tail+b'},"wins":[%d]}'%f,cnt+1
    def unpack(i,p):
        b,d,f,*sub=db[i];need(b not in p)
        cached=fixed(i)
        if cached:return cached
        q=p|{b};seq=[];cnt=1
        if f==-3:
            default=sub[0];edges=dict(zip(sub[1::2],sub[2::2]))
            need(len(sub)==1+2*len(edges) and not q.intersection(edges) and 225 not in edges)
            need(0<=default<i and all(0<=k<225 and 0<=v<i for k,v in edges.items()))
            for k in order:
                if k in q:continue
                child=edges.get(k,default)
                obj=fixed(child)
                if not obj:obj=unpack(child,q if k==225 else q|{k})
                tail,n=obj
                cnt+=n;seq.append(marks[k]+tail)
            end=b'[]'
        else:
            need(0<=f<225 and f not in q)
            tail,n=unpack(sub[0],q|{f});cnt+=n;seq=[marks[f]+tail];end=b'[%d]'%f
        return b'{"b":%d,"d":%d,"f":%d,"w":{'%(b,d,f)+b','.join(seq)+b'},"wins":'+end+b'}',cnt
    for row in data['rows']:
        if row[0]!=3:continue
        _,b,d,h,p,j=row;need(db[j][:2]==[b,d])
        payload,n=unpack(j,set(bytes.fromhex(p)))
        need(sha(payload)==h)
        stats['leaves']+=1;stats['nodes']+=n;stats['raw_bytes']+=len(payload)
    need(len(seen)==len(db))
    sums=data['meta']['statistics']
    need(stats['leaves']==sums['short'] and stats['nodes']==sums['proof_nodes'])
    results=dict(stats,templates=len(db),html_bytes=len(raw),sha256=info['html'])
    print(results,flush=True)
    (folder/'checked_full74.json').write_text(json.dumps(results,indent=2)+'\n')
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--dir',type=Path,default=HERE/'full')
    inspect(parser.parse_args().dir)

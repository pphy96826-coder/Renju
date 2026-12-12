"""Exact board lookups over a compact strategy. Results are candidates until a fresh replay.
An implicit leaf is located by removing one White stone. At most 17 possible parents exist.
Never materialize a map of all 8.8 million terminal actions."""
from collections import defaultdict
def key(q):
    return bytes(sorted(q[::2]))+b'\xff'+bytes(sorted(q[1::2]))
def moves(s):
    ms=s.upper().split()
    if not all(m[0] in 'ABCDEFGHIJKLMNO' and m[1:] in map(str,range(1,16)) for m in ms):raise ValueError('invalid coordinate')
    p=bytes((15-int(m[1:]))*15+ord(m[0])-65 for m in ms)
    if len(set(p))!=len(p) or len(p)%2 or not 2<=len(p)<=34:raise ValueError('need unique placements with Black to play')
    return p
def seq(q):return ' '.join(chr(65+m%15)+str(15-m//15) for m in q)
class Lookup:
    def __init__(self,anchor,t):
        self.root=anchor;self.direct=defaultdict(list);self.masks=defaultdict(list);self.groups=0;self.covered=0;self.branches=0
        self.b=set(anchor[::2]);self.w=set(anchor[1::2])
        def visit(p,u):
            self.direct[key(p)].append((p,u))
            if 'subs' not in u:return
            a=p+bytes([u['black']]);self.branches+=1
            if u['groups']:
                gs=tuple((int(h,16),line) for line,h in u['groups'])
                self.groups+=len(gs)
                self.covered+=sum(b.bit_count() for b,_ in gs)
                self.masks[key(a)].append((a,gs))
            for w,v in u['subs'].items():visit(a+bytes([int(w)]),v)
        visit(anchor,t)
    def stats(self):
        n=sum(map(len,self.direct.values()))
        return dict(explicit=n,unique_explicit=len(self.direct),branches=self.branches,mask_keys=len(self.masks),
            groups=self.groups,implicit=self.covered,total=n+self.covered)
    def find(self,p):
        p=bytes(p)
        if len(p)%2 or not 2<=len(p)<=34 or len(set(p))!=len(p) or max(p)>=225:raise ValueError('invalid path')
        yield from self.find_key(key(p))
    def find_key(self,k):
        x,y=k.split(b'\xff')
        if not self.b.issubset(x) or not self.w.issubset(y):return
        yield from self.direct.get(k,())
        for j,w in enumerate(y):
            if w in self.w:continue
            prev=x+b'\xff'+y[:j]+y[j+1:]
            for a,items in self.masks.get(prev,()):
                for bits,line in items:
                    if bits>>w&1:
                        yield (a+bytes([w]),dict(vcf=line))
                        break
def describe(src,t):
    result=dict(source=seq(src),type='branch' if 'subs' in t else 'immediate' if 'terminal' in t else 'vcf')
    result['black']=seq(t['vcf'] if 'vcf' in t else [t['black']])
    return result
if __name__=='__main__':
    from pathlib import Path
    import sys,json,gzip,hashlib
    root=bytes.fromhex('70607e627d5f')
    s=Path(__file__).resolve().parents[1]
    f=s/'library'/(root.hex()+'.json.gz')
    data=f.read_bytes()
    if hashlib.sha256(data).hexdigest()!='27ccde3c911f0d272540e2f73d1d7bc798fe1e61a240ef08e4a777c4a7120cea':raise ValueError('wrong source')
    idx=Lookup(root,json.loads(gzip.decompress(data)));print(idx.stats())
    def query(line):
        p=moves(line);return dict(input=seq(p),candidates=[describe(q,u) for q,u in idx.find(p)],needs_replay=True)
    if sys.argv[1:]:print(json.dumps(query(' '.join(sys.argv[1:]))))
    else:
        for line in sys.stdin:
            try:print(json.dumps(query(line)))
            except ValueError as e:print(str(e))


"""Move proposals on a 15x15 board. No method here can return a proof for a target."""
from collections import defaultdict,Counter
def transform(i,s):
    y,x=divmod(i,15)
    if s>=4:x=14-x
    for _ in range(s%4):x,y=14-y,x
    return y*15+x
D4=tuple(bytes(transform(i,s) if i<225 else i for i in range(256)) for s in range(8))
REV=tuple(next(j for j,b in enumerate(D4) if t.translate(b)==bytes(range(256))) for t in D4)
def bits(stones):
    a=0
    for b in stones:a|=1<<b
    return a
def sorted_bytes(a):return bytes(sorted(a))
def move(t):return t[1][0] if t[0]=='v' else t[1]
class Library:
    def __init__(self,trees):
        self.table=defaultdict(list);self.seen=set()
        for (h,key),t in trees.items():self.put(h,key,t)
    def put(self,h,key,t):
        if t[0] not in ('g','t','v'):return
        b,w=key.split(b'\xff')
        code=(h,key)
        if code in self.seen:return
        self.seen.add(code)
        self.table[b].append((bits(w),h,t))
    def proposals(self,q,order,limit=5):
        """Compare exact oriented Black sets and at most one substituted White.
        Stronger is defined only by the target's frozen sibling order."""
        entries=[];
        wpos=order.index(q[-1]) if q[-1] in order else -1
        for i,t in enumerate(D4):
            bucket=self.table.get(sorted_bytes(q[::2].translate(t)))
            if not bucket:continue
            mask=bits(q[1::2].translate(t));inv=D4[REV[i]]
            for alt,h,tree in bucket:
                if alt==mask:
                    if not i and h==q[:2].hex():continue
                    mode='sym' if i else 'other_root';rank=-1;source=-1;diff=0
                else:
                    rest=alt&~mask
                    if not rest or rest&(rest-1):continue
                    gone=mask&~alt
                    if not gone or gone&(gone-1):continue
                    old=inv[gone.bit_length()-1];source=inv[rest.bit_length()-1]
                    rank=order.index(source) if old==q[-1] and source in order else 9
                    mode='strong' if rank<wpos else 'near'
                    diff=1
                b=inv[move(tree)]
                if b in q:continue
                # Prefer proved siblings, then other one-reply edits.
                cost=(diff,mode=='near',rank,tree[0]=='g',i!=0,b,i,h)
                entries.append((cost,mode,i,b,source,tree))
        entries.sort(key=lambda x:x[0]);seen=set();result=[]
        for _,mode,i,b,src,tree in entries:
            line=bytes(tree[1]).translate(D4[REV[i]]) if tree[0]=='v' else b''
            sig=(b,line)
            if sig in seen:continue
            seen.add(sig);result.append((mode,i,b,src,tree))
            if len(result)==limit:break
        return result
def rankpath(q,rank,scope,rt):
    seq=[scope.index(q[1])]
    for i in range(3,len(q),2):
        ws=rank[rt(q[:i])][:8];seq.append(ws.index(q[i]))
    return tuple(seq)

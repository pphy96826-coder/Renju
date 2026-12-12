"""Audit all three recovered tactical suffixes and their upper physical edges."""
from quiet78.g11.audit import *
PROBES=(
  ('g11i8','I8 H9 G9','H7'),
  ('g11j9i7','J9 I8 I7','J8'),
  ('g11j9i10','J9 I8 I10','K8'),
)
def check(row):
 h,t,c=row
 q=bytes.fromhex(h)
 need(len(q)+t[-1][1]<=35 and guard(q,t),'bounds or lock')
 parts=cut({'proofs':[[h,t,'G11']]})['proofs']
 known={colored(bytes.fromhex(k) if rows else bytes.fromhex(k)[:-1])for k,rows,_ in parts}
 need(len(parts)==len(known),'duplicate physical obligation')
 cnt=Counter()
 for k,rows,_ in parts:
  p=bytes.fromhex(k)
  if rows:
   need(guard(p,rows),'frozen black')
   r=verify(p,token(p,rows),19,must(p))
   cnt['cuts']+=1;cnt['replayed']+=r['nodes']
  else:
   need(guard(p[:-1],p[-1]) and reply_mask(p)is not None,'illegal upper Black action')
   B,W=mask(p[::2]),mask(p[1::2])
   need(not completions(W,B,False),'unchecked white win')
   ends=completions(B,W)
   m=ALL&~(B|W)
   if ends:m=ends if ends.bit_count()==1 else 0
   for w in bits(m):
    need(colored(p+bytes([w]))in known,'missing physical white reply')
   cnt['parents']+=1
 return h,cnt
if __name__=='__main__':
 data=[];groups=defaultdict(list)
 for name,v,b in PROBES:
  q=pos('H8 G11 I9 '+v)
  row,=read(BASE/(name+'.json.gz'))
  h,t,c=row
  need(q.hex()==h and t[-1][0]==pt(b),'wrong suffix')
  data.append(row)
  groups[q[:-1]].append(q[-1])
 for a,ws in groups.items():
  need(sorted(ws)==sorted(doc['gaps'][a.hex()]),'not the exact apply782 remainder')
 totals=Counter();stats={}
 with mp.get_context('fork').Pool(3)as pool:
  for h,cnt in pool.imap_unordered(check,data):
   print(seq(bytes.fromhex(h)),cnt,flush=True)
   totals+=cnt;stats[h]=cnt
 dump(BASE/'g11patch.json.gz',data)
 dump(BASE/'g11receipts.json',dict(stats=stats,total=totals))
 print('verified',totals)

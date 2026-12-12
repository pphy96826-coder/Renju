from quiet78.g11.merge import *
def audit(h,t):
 q=bytes.fromhex(h)
 need(guard(q,t) and len(q)+t[-1][1]<=35,'guard')
 parts=cut({'proofs':[[h,t,'G11']]})['proofs']
 cnt=Counter()
 for v,n,_ in parts:
  p=bytes.fromhex(v)
  if n:
   need(guard(p,n),'lock')
   s=verify(p,token(p,n),19,must(p))
   cnt['replayed']+=s['nodes'];cnt['cuts']+=1
  else:
   need(guard(p[:-1],p[-1]) and reply_mask(p)is not None,'parent')
   cnt['parents']+=1
 return cnt
if __name__=='__main__':
 h,t,c=next(x for x in read(BASE/'bundle.json.gz')if len(x[0])==12)
 print(h,t[-1][:3],audit(h,t))
 dump(BASE/'g11i8.json.gz',[[h,t,c]])

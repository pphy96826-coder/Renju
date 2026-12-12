"""Scan all nonterminal White nodes in a frozen graph. Results are lower bounds."""
import json,ctypes as c,hashlib,sys,collections,time,base64
from pathlib import Path
ROOT=Path(__file__).resolve().parent
src=ROOT.parent/'bundle60/v70/tight/claims/7040.json'
digest='c075d0feb79730602208a9f437ea92ad0bc916918bfdede04e3857d7b4f3625d'
lib=c.CDLL(str(ROOT/'libcover.so'))
lib.scan.argtypes=[c.c_char_p,c.c_int,c.c_char_p,c.c_int,c.c_char_p,c.c_char_p,c.c_char_p]
lib.scan.restype=c.c_int
def check(v,m):
 if not v:raise ValueError(m)
def point(i):
 return 'pass' if i==225 else chr(i%15+65)+str(15-i//15)
def area_data(p,pool):
 outs=[c.create_string_buffer(226) for i in range(3)]
 check(all(0<len(line)<=20 and max(line)<225 for line in pool),'vcf')
 a=b''.join(bytes(line).ljust(20,b'\xff') for line in pool)
 check(lib.scan(p,len(p),a,len(pool),*outs),'prefix '+p.hex())
 return tuple(buf.raw for buf in outs)
def scan():
 start=time.monotonic()
 check(hashlib.sha256(src.read_bytes()).hexdigest()==digest,'reference graph changed')
 g=json.loads(src.read_bytes())['graph'];nodes=g['nodes'];seen={};done={};rows={};results=collections.Counter()
 def walk(q,i):
  k=(bytes(sorted(q[::2])),bytes(sorted(q[1::2])))
  if i in seen:
   check(seen[i]==k and i in done,'cycle or wrong board');return done[i]
  seen[i]=k;z=nodes[i]
  if 'vcf' in z:
   # A leaf is never accepted unconditionally. Its moves are checked in scan().
   done[i]=0;return 0
  p=q+bytes([z['black']]);ws=z['order'];kids={int(w):j for w,j in z['white'].items()}
  check(len(ws)==len(kids)==8 and set(kids)==set(ws) and not set(ws)&set(p),'width')
  child={w:walk(p+bytes([w]),j) for w,j in kids.items()}
  donors=[w for w in ws if 'vcf' in nodes[kids[w]]]
  pool=list(dict.fromkeys(tuple(nodes[kids[w]]['vcf']) for w in donors))
  a,d,r=area_data(p,pool);a=bytearray(a);d=bytearray(d)
  check(all(d[w] for w in donors),'source witness did not replay')
  for w,j in kids.items():
   if child[w] and (not d[w] or d[w]>child[w]):
    a[w]=253;d[w]=child[w]
  inside=[w for w in range(225) if r[w]]
  outside=[w for w in range(225) if not r[w] and w not in p]
  check(set(ws)<=set(inside),'old rank outside area')
  missing=[w for w in range(225) if a[w]==255]
  check(len(inside)+len(outside)+len(p)==225,'bad partition')
  vals=dict(nodes=1,all_vcf=int(len(donors)==8),donor_nodes=int(bool(donors)),outside=len(outside),
   outside_verified=sum(bool(d[w]) for w in outside),inside=len(inside),inside_verified=sum(bool(d[w]) for w in inside),
   pass_verified=int(bool(d[225])),source8_verified=sum(bool(d[w]) for w in ws),
   outside_complete=int(all(d[w] for w in outside)),inside_complete=int(all(d[w] for w in inside)),
   complete=int(not missing),complete_with_pass=int(not missing and bool(d[225])),nonleaf_complete=int(not missing and len(donors)<8))
  results.update(vals)
  done[i]=max(d)+2 if not missing else 0
  check(not done[i] or done[i]+len(q)<=35,'horizon')
  rows[i]=dict(p=p.hex(),pool=pool,frozen=ws,which=base64.b64encode(a).decode(),depth=base64.b64encode(d).decode(),
    uncovered=len(missing),outer_left=vals['outside']-vals['outside_verified'],inner_left=vals['inside']-vals['inside_verified'],plies=done[i])
  if len(rows)%2000==0:print(len(rows),round(time.monotonic()-start,1),flush=True)
  return done[i]
 walk(bytes(g['path']),0)
 check(len(seen)==len(nodes),'reachability')
 out=dict(source=digest,stats=results,rows=rows)
 data=json.dumps(out,separators=(',',':'),sort_keys=True).encode()
 f=ROOT/'coverage.json'
 if f.exists():check(data==f.read_bytes(),'reproduction differs from frozen coverage')
 else:f.write_bytes(data)
 print(results,round(time.monotonic()-start,1),flush=True)
if __name__=='__main__':scan()

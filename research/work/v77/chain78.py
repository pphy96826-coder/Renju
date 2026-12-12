from distribute import *
z=report(sys.argv[1]);o=original();by=defaultdict(dict)
for h,g in z['gaps'].items():
 a=bytes.fromhex(h)
 if a[1]==pt('H9'):by[colored(a[:-1])][a[-1]]=g
rk={}
for path in sorted(OUT.glob("rank*.json.gz")):
 r=read(path)
 if type(r)is dict:rk.update(r)
def val(q):
 return ' '.join(cell(b)+':'+str(v)for b,v,*_ in rk.get(q.hex(),[])[:2])
for l in sys.argv[2:]:
 q=pos('H8 H9 I9 '+l)
 print(l)
 while True:
    choices=sorted((len(ws),b,ws)for b,ws in by[colored(q)].items())
    print(' ',len(q),seq(q[-2:]),val(q),' '.join(f'{cell(b)}({n}/{seq(w[:2])})'for n,b,w in choices[:3]))
    if not choices or choices[0][0]!=1:break
    n,b,ws=choices[0];q+=bytes([b,ws[0]])

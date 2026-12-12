from distribute import *
z=report(sys.argv[1]);o=original();by=defaultdict(list)
for h,g in z['gaps'].items():
 a=bytes.fromhex(h)
 if a[1]==pt('H9'):by[colored(a[:-1])].append((len(g),a[-1],g))
for l in sys.argv[2:]:
 q=pos('H8 H9 I9 '+l)
 if len(q)%2:
    s=z['gaps'].get(q.hex(),[]);print(l,'→',seq(s))
    qs=[q+bytes([w])for w in s]
 else:qs=[q]
 for q in qs:
    print(' ',cell(q[-1]),' '.join(f'{cell(b)}({c} {seq(ws[:3])})'for c,b,ws in sorted(by[colored(q)])[:4]))

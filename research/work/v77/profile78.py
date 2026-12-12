from cascade import *
def profile(tag):
 s=report(tag)
 d=dependencies(s)
 by=defaultdict(list)
 for h,ws in s['gaps'].items():
    a=bytes.fromhex(h)
    if len(a)==5:by[a[:-1]].append((len(ws),a[-1]))
 for g in TAG:
    z=[q for q in d if group(q)==g]
    print(g,len(z),seq(q[-1]for q in z))
    for q in sorted(z,key=lambda q:-len(d[q]))[:6]:
        print(cell(q[-1]),len(d[q]),' '.join(f'{cell(b)}:{n}'for n,b in sorted(by[q])[:8]))
if __name__=='__main__':profile(sys.argv[1])

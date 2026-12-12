from distribute import *
def show(d):
 o=original();dep=dependencies(d)
 adj=defaultdict(list)
 for h,ws in d['gaps'].items():
    a=bytes.fromhex(h)
    if a[:4]in dep:adj[a[:-1]].append((len(ws),cell(a[-1]),ws))
 for q in dep:
    for b in o[q]:
        a=q+bytes([b])
        ws=d['gaps'].get(a.hex(),[])
        print(seq(a[3:]),seq(ws))
        for w in ws:
            p=a+bytes([w])
            print(cell(w),' '.join(f'{b}({n})'for n,b,_ in sorted(adj[p])[:3]))
if __name__=='__main__':show(report(sys.argv[1]))

from cascade import *
from explore import screen
def select(doc,targets,limit):
    tried=set()
    for h in doc['gaps']:
        a=bytes.fromhex(h)
        tried.add(canon(a[:-1])[0])
    dep=dependencies(doc)
    smalls={k for q,ks in dep.items() if len(ks)<=limit for k in ks}
    choices=queue(doc,8)
    return [q for q in choices if canon(q)[0] in smalls and (not targets or group(q) in targets) and len(q)<=30 and canon(q)[0] not in tried]
if __name__=='__main__':
    d=report(sys.argv[1]);n=int(sys.argv[2]);name=sys.argv[3];qs=select(d,sys.argv[5:],int(sys.argv[4]))
    print('select',len(qs),Counter(map(group,qs)),flush=True)
    acts=screen(qs,n,name,6)
    wave(acts,n,name)

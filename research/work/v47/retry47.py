from map47 import *
if __name__=='__main__':
    p=HOME47;seen=set()
    for name in sys.argv[4:]:
        for d in read(p/name/'batch.json'):seen.add(moves(d['p']))
    data=[]
    for f in sorted((p/sys.argv[3]).glob('*.json')):
        t=read(f)
        if t['n']:continue
        q=moves(t['q'])
        if q in seen or load47(q):continue
        data.append((q,'',46,1))
    run47(sys.argv[1],data,int(sys.argv[2]))

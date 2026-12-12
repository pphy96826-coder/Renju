from publish27 import *
from snapshot78 import *
from collections import Counter
def make():
    tag,ps,left=snapshot()
    require(not left,'source')
    depths={}
    for a,b in ps:depths.update(readfile(DATA/(b+'.json'))['depths'])
    black=readfile(DATA/'b5index.json')
    require(black.keys()==depths.keys(),'Black 5')
    group={}
    def put(q,b,d,count=0):
        require(len(set(q))==len(q)==4 and (not d or b not in q and d<=35),'line')
        rec=group.setdefault(q[1],dict(w=q[1],b=q[2],orbit=sorted(set(images(q[1]))),moves={}))
        require(q[2]==rec['b'] and q[3]not in rec['moves'],'ambiguous')
        rec['moves'][q[3]]=[b,d,count]
    for h,d in depths.items():put(bytes.fromhex(h),black[h],d)
    with (PUB/'Lines-v76.csv').open(encoding='utf-8-sig')as f:
        for a,b,d,_,line in list(csv.reader(f))[1:]:
            q=bytes(map(pt,['H8','E11','I7',a]))
            require(line.startswith('H8 E11 I7 '+a+' '+b+' '),'E11 Black 5')
            put(q,pt(b),int(d))
    require(len(group)==8,'missing')
    if (PUB/'Targets-v78.csv').exists():
        with (PUB/'Targets-v78.csv').open(encoding='utf-8-sig')as f:
            for w,b,w4,b5,status,d,n in list(csv.reader(f))[1:]:
                put(bytes(map(pt,['H8',w,b,w4])),pt(b5)if b5 else None,int(d)if d else None,int(n))
    ordered=[group[w]for w in REPS if w in group]
    require(len(ordered)in (8,35) and all(len(r['moves'])==222 for r in ordered),'scope')
    rows=[]
    for r in ordered:
        for w,(b5,d,n) in sorted(r['moves'].items()):
            rows.append(['H8',name(r['w']),name(r['b']),name(w),name(b5)if b5!=None else '',d,'已复验' if d else '待补',n])
    sheet('All-v78.csv',['黑一','白二','黑三','白四','黑五或候选','第几手前黑胜（含）','进度','未解末端数'],rows)
    (PUB/'All-v78.html').write_text((HERE/'atlas78.html').read_text().replace('PAYLOAD',json.dumps(ordered,separators=(',',':'))))
    print(len(rows),sum(bool(r[-3]) for r in rows))
if __name__=='__main__':make()

"""Replan the two ancestor attacks. Keep all changed rankings separate from the proof tree."""
from pair62 import *
import cutback62
def run():
    f=init();locked62()
    path=HOME62/'turn29.sqlite'
    if not path.exists():copy_db(HOME62/'alternative.sqlite',path)
    bind62(f,path);warm(f)
    rows=read(HOME62/'horizon.json')['rows']
    old=[bytes.fromhex(row['path']) for row in rows if row['cut']]
    rejects={(rt(p[:i]),p[i]) for p in old for i in [28,30]}
    cutback62.rejected=rejects;solve50.Adaptive=cutback62.Alternate
    candidates=sorted(set(p[:28] for p in old))
    require(len(candidates)==2,'cohort')
    dest=HOME62/'move29'
    if not (dest/'summary.json').exists():work(f,str(dest),candidates,{},15,450,2)
    for x in pack(str(dest)):
        p=bytes.fromhex(x['path']);bs=[]
        for g in x['gaps']:
            a=bytes.fromhex(g['a'])
            if a[:-1]==p:bs.append(a[-1])
            require((rt(a[:-1]),a[-1]) not in rejects,'old move')
        print('CHANGES',seq(p[-4:]),seq(bs),len(x['gaps']),x['counts'],flush=True)
    print('END TURN',flush=True)
if __name__=='__main__':run()

"""Real ranks and board positions. Search outputs stay in a temporary root."""
import elastic74 as e, split74 as s
from drive74 import *
import resident74 as R,reuse74,rapid74,os
def check():
    f,qs=baseline()
    rapid74.Rapid=reuse74.Reuse
    e.CAP=6
    rows=read(D74/'deep2/scores.json')['rows']
    tasks=[]
    for r in rows:
        for o in r['opts'][:1]:
            for w in o['ws']:
                q=bytes.fromhex(r['p'])+bytes([o['b'],w])
                if rt(q) not in f.trees and rt(q) not in set(rt(a) for a,b in tasks):tasks.append((q,.7))
    with tempfile.TemporaryDirectory(dir=D74) as td:
        e.D74=Path(td);s.S=e.D74/'alternatives';e.spills=e.D74/'spares'
        (e.D74/'src').symlink_to(D74/'src',target_is_directory=True)
        R.start(2)
        existing=set(R.pool)
        book=defaultdict(dict);counter=Counter()
        for i in range(3):
            row=rows[i]
            jobs=tasks[i*26:i*26+6];more=tasks[i*26+6:i*26+26]
            plan=[[row['p'],o['b'],1,False] for o in row['opts'][:3]]
            e.batchplan[i]=(plan,{row['p']:[row['p'],[a[1]for a in plan]]},more,{})
            folder=e.D74/('wave%03d'%i)
            e.batch(folder,jobs,46)
            require(existing<=R.pool.keys() and len(R.pool)==6,'lost resident')
            existing=set(R.pool)
            absorb74(f,book,counter,folder);s.collect(f,book);e.collect(f,book,counter)
        for c in list(e.tail)+list(e.ahead):
            ok,z=c.recv()
            require(ok=='ok','spare failed')
        e.tail.clear();e.ahead.clear()
        e.collect(f,book,counter)
        require(len(e.merged)==len(s.loaded)==3,'partial replay')
        R.close()
    print('CAPACITY_CHECK_OK',len(counter))
if __name__=='__main__':check()

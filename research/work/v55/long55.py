"""Higher budget, paired validation on the frozen tail, selected without looking at successes."""
from fast55 import *
from bench55 import Follow,copy_db
def run():
    f=restore55();active55(f);rank=ranks55()
    tasks=sorted([p for p in f.frontier() if rank[rt(p)][0]>=4],key=lambda p:sha(b'v55-long-replies'+p))[:48]
    require(len(tasks)==48,'sample')
    atomic(HOME55/'long.json',dict(profile=ident8(),base=HASH54,paths=[q.hex() for q in tasks]))
    for _ in range(80):
        guard55()
        if all((HOME55/n/'summary.json').exists() and read(HOME55/n/'summary.json')['complete'] for n in ['prior1','sprint0']):break
        time.sleep(2)
    else:raise RuntimeError('short runs not complete')
    before=f.trees;f.trees=dict(before)
    prepare(f);indexed=f.trees
    for i,(arm,typ) in enumerate([('follow',Follow),('quick',Sprint),('quick',Sprint),('follow',Follow)]):
        guard55();tag='long-'+str(i)+'-'+arm;db=HOME55/(tag+'.sqlite')
        copy_db(DB55,db);repair8.STORE=seed50.stitch8.STORE=db
        f.trees=before if typ==Follow else indexed;solve50.Adaptive=typ
        work(f,str(HOME55/tag),tasks[i//2::2],{},16,2900,12)
        require(read(HOME55/tag/'summary.json')['complete'],'incomplete')
    print('END LONG',flush=True)
if __name__=='__main__':run()

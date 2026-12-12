"""Paired comparison on exactly the initial 96 tasks. Deliberately use the pre-merge v52 forest."""
from quick53 import *
import quick53,random
class Plain(Quick):
    def play(self,p,end,pv,donor,depth,first=None):
        return super().play(p,end,pv,None,depth,first)
    def task50(self,p,sec,ms):
        doc=super().task50(p,sec,ms)
        doc.pop('sibling',None)
        # The common instrumentation also sees coincidental repeats.
        for k in ('retained_move','same_parent_trial'):doc['counts'].pop(k,None)
        return doc
def main():
    guard53();f=warm53(False)
    orig=read(HOME53/'quick/plan.json')
    p=[bytes.fromhex(v) for v in orig['tasks']]
    require(len(p)==96 and orig['secs']==7 and orig['ms']==450,'wrong baseline')
    quick53.seeds={rt(bytes.fromhex(x['p'])):pick(x) for x in read(HOME53/'six.json')['rows'] if x['options']}
    rng=random.Random(53);rng.shuffle(p)
    with tempfile.TemporaryDirectory(dir=HOME53) as td:
        base=Path(td)/'base.sqlite'
        with sqlite3.connect(DB53.as_uri()+'?mode=ro',uri=True) as src,sqlite3.connect(base) as dst:src.backup(dst)
        src.close();dst.close()
        for i,(name,typ) in enumerate((('plain',Plain),('guided',Quick),('guided',Quick),('plain',Plain))):
            guard53();db=Path(td)/('bench'+str(i)+'.sqlite')
            with sqlite3.connect(base.as_uri()+'?mode=ro',uri=True) as src,sqlite3.connect(db) as dst:src.backup(dst)
            src.close();dst.close()
            repair8.STORE=seed50.stitch8.STORE=db
            solve50.Adaptive=typ
            label=str(HOME53/('bench-'+str(i)+'-'+name))
            work(f,label,p[i//2::2],{},7,450,12)
            require(read(Path(label)/'summary.json')['complete'],'incomplete')
    print('END BENCH',flush=True)
if __name__=='__main__':main()

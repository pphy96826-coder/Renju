"""Escalate six white-four candidates requiring only two new white-six continuations."""
from stitch8 import *
from pressure8 import report8
def restored():
    f=load_forest()
    supplements(f)
    attach8(f,['probe','sweep']);f.propagate()
    report=report8(f)
    require(report['rows']==read(J8/'fold1/pressure.json')['rows'],'changed parent set')
    return f
def pilot():
    f=restored();points=[]
    for k,p in f.paths.items():
        if len(p)!=4 or len(f.gaps.get(k,()))!=2:continue
        a=p+bytes([f.actions[k]]);targets=[a+bytes([w]) for w in f.gaps[k]]
        if any(rt(q) in f.paths for q in targets):continue
        print('PAIR',seq(a),seq(f.gaps[k]),flush=True)
        points.extend(targets)
    prior={rt(bytes.fromhex(a)) for a in read(J8/'fold1/frontier.json')['paths']}
    require(len(points)==len(set(map(rt,points)))==12 and set(map(rt,points))<=prior,'wrong escalation')
    work8(f,points,'pairs',12,52,2200,1)
if __name__=='__main__':pilot()

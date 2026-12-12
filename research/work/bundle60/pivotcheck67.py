"""Offline v67 matched-budget maximin audit, including immediate exact-five receipts."""
from check67 import BASE, D, PROFILE, read, require, point, seq, validate8
from maximin66 import evaluate,ranked
REFS=['70616281716f5380828b725299','70616281716f5380828b72','70616281716f538082',
      '7040802462324e','7040801390a072']

def terminal(q,z):
    c=z['certificate'];g=c['graph'];b=z['move'];x,y=b%15,b//15
    require(z['source']=='referee-win' and z['raw'] is None and z['eval']=='+M1' and
            z['rate']==1 and c['nodes']==1 and g==dict(path=list(q),nodes=[dict(vcf=[b])])
            and c['digest']==validate8(g,{},bytes.fromhex(PROFILE),35).hex(),'bad instant win receipt')
    lengths=[]
    for dx,dy in [(0,1),(1,0),(1,1),(1,-1)]:
        size=1
        for sign in (1,-1):
            u,v=x,y
            while True:
                u+=sign*dx;v+=sign*dy
                if not (0<=u<15 and 0<=v<15 and u+15*v in q[::2]):break
                size+=1
        lengths.append(size)
    require(max(lengths)==5,'missing exact five or overline')

def check(doc,groups):
    require(doc['base']==BASE and doc['ms']==2100 and doc['criterion']=='maximin' and
            len(groups)==len(doc['rows'])==len(REFS),'wrong pivot sample')
    first={};seen={};wins=set();results=[]
    for h,r,src in zip(REFS,doc['rows'],groups):
        q=bytes.fromhex(h);p=q[:-1];old=q[-1]
        require(r['p']==src['p']==p.hex() and r['old']==src['old']==src['options'][0]['b']==old,
                'changed reference move')
        opts={z['b']:z for z in r['options']}
        require(len(src['options'])==len(r['options'])==len(opts)==4 and
                set(opts)=={z['b'] for z in src['options']},'candidate mismatch')
        ledger={}
        for o in src['options']:
            b=o['b'];a=opts[b]
            require(a['shadow'] is o['shadow'] is False,'shadow option')
            ledger[b]=evaluate(dict(a,probe=None),dict(o,probe=None),p,first,seen)
            for e in a['after']:
                z=e['value']
                require('multiPV' not in z or z['multiPV'] in (1,2,3),'invalid measurement')
                if any(k in z for k in ('source','raw','certificate')):
                    terminal(bytes.fromhex(e['q']),z);wins.add(e['q'])
        order=sorted(ledger,key=lambda b:ranked(ledger[b]));best=order[0]
        require(order==list(opts) and best==r['best'],'maximin order')
        start=ledger[old];end=ledger[best];results.append((p,start,end))
        print(seq(p),point(old),'->',point(best),'floor',round(start['floor'],6),'->',
              round(end['floor'],6),'mean',round(start['mean'],6),'->',round(end['mean'],6),
              'worst reply',end['worst'])
    require(doc['unique']==len(seen)==len(first)==160,'wrong unique count')
    print('160 scores including',len(wins),'exact-five receipts, switches',
          sum(a['b']!=b['b'] for _,a,b in results))
    print('multiPV not recorded',sum('multiPV' not in entry['value'] for entry in seen.values()))
    return results

if __name__=='__main__':
    check(read(D/'pivot.json'),read(D/'candidates.json'))

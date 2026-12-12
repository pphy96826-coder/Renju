from pv import *
def roots():
    choices=[];d=report('coh002');providers=[report(n)for n in ['rankst78f','ranks78c','ranks78b','ranks78']]
    for z in ['G7 I7','J10 J8']:
        p=start(z)
        for w in d['gaps'][p.hex()]:
            q=p+bytes([w])
            scores=next((r[q.hex()]for r in providers if q.hex()in r),[])
            bs=list(dict.fromkeys([x[0] for x in scores]+gate(q,4)))[:2]
            for b in bs:
                if b not in q:choices.append(q+bytes([b]))
    return choices
if __name__=='__main__':run(roots(),'pairs7')

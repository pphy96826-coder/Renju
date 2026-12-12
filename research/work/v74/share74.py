from drive74 import *
from itertools import islice
from donor74 import DonorIndex,LABELS
bank=None
base=0
def advise(f,paths,i):
    global bank,base
    start=time.monotonic()
    try:
        if bank is None:bank=DonorIndex(f.trees,ranks=f.rank,reserve=2400000)
        else:bank.extend(islice(f.trees.items(),base,None))
        base=len(f.trees)
        rows=bank._run(paths,4,True,True)
        out={};counts=Counter();history=[]
        for p,hits in zip(paths,rows):
            if not hits:continue
            out[rt(p)]=[hit.b for hit in hits]
            counts[LABELS[hits[0].type]]+=1
            history.append([p.hex(),[[z.b,LABELS[z.type],z.score,z.sym,z.donor_rank,z.target_rank] for z in hits]])
        atomic(D74/('donors%03d.json'%i),history)
        print('SHARE',len(bank),len(out),dict(counts),round(time.monotonic()-start,3),flush=True)
        return out
    except Exception as exc:
        print('DONOR_SKIPPED',repr(exc),flush=True)
        return {}

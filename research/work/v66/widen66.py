"""Score remaining open White-4 routes under the same matched budgets."""
from open66 import *
def run():
    init66();lst=read(HOME66/'list.json');require(lst==cases(),'different starting obligations')
    dest=HOME66/'remaining-choices.json'
    if not dest.exists():
        with mp.get_context('fork').Pool(4) as pool:group=pool.map(options,lst[17:],chunksize=1)
        atomic(dest,group)
    else:group=read(dest)
    for _ in range(180):
        if (HOME66/'final.json').exists():break
        check66()
        if 'Traceback' in (HOME66/'resume66.log').read_text():raise RuntimeError('initial run failed')
        time.sleep(2)
    else:raise RuntimeError('first set unavailable')
    path=HOME66/'remaining-initial.json'
    if not path.exists():atomic(path,score66(group,800,10))
    group=read(path)['rows']
    finalists=[]
    for r in group:
        top={o['b'] for o in r['options'][:2]}|{r['old'],r['best']}
        finalists.append(dict(r,options=[dict(o) for o in r['options'] if o['b'] in top]))
    final=score66(finalists,2100,10);check66();atomic(HOME66/'remaining-final.json',final)
    print('END WIDEN',len(lst),len(group),flush=True)
if __name__=='__main__':run()


"""Summarize search state without touching the active ranking store."""
import json,os,sys
from pathlib import Path
D=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent.parent
def load(p):
    return json.loads((D/p).read_bytes())
from collections import Counter
if (D/'focus.json').is_file():
    doc=load('focus.json');idx=len(doc['inputs'])
    batches=[load(f'{x}/summary.json') for x in doc['inputs']]
    assert all(x['complete'] for x in batches)
    print('batches',idx,'jobs',sum((Counter(x['stats']) for x in batches),Counter()),'seconds',round(sum(x['seconds'] for x in batches),3))
    print('changes',sum(map(Counter,doc['summary']),Counter()))
    rows=load('../solver-v58/result/next.json')['groups']
    rank={h:i+1 for g in rows for h,i in zip(g['paths'],g['indices'])}
    assert len(rank)==162 and set(doc['todo'])<=set(rank)
    new=Counter(i for h,i in rank.items() if h not in doc['todo'])
    print('provisional',sum(new.values()),'late',sum(v for i,v in new.items() if i>=5),'by rank',sorted(new.items()),'remaining',len(doc['todo']))
for f in ['joint.json','sealed-result.json','current.json']:
    if (D/f).exists():print(f,load(f) if f!='joint.json' else 'issued')
for path in ['fold59.log','seal59.log','reload59.log']:
    if (D/path).exists():
        s=(D/path).read_text()
        print(path,'ERROR' if 'Traceback (most recent call last)' in s else '',s.splitlines()[-1][:154] if s else 'waiting')

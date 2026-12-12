"""Recheck saved positive bundles using only the C replay and v73 rules."""
from pathlib import Path
import json
from collections import Counter
from .verify import verify,need

def check(file):
    totals=Counter()
    ids=set()
    for row in json.loads(file.read_bytes()):
        q=bytes.fromhex(row['q'])
        need(row['id'] not in ids and q[-1] in row['token']['covered'],'wrong sample')
        ids.add(row['id'])
        result=verify(q[:-1],row['token'],9)
        totals.update(result['stats'])
        totals['groups']+=1
        totals['covered']+=len(result['covered'])
    need(len(ids)==8 and totals['covered']==1520,'sample count')
    print(dict(totals))
if __name__=='__main__':check(Path(__file__).with_name('samples.json'))

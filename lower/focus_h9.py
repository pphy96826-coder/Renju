"""Recover the eight H8 H9 Black thirds in the last remote snapshot.
A status line is not a certificate. This module separates the old frontier
and the missing bytes in the locally available 33-ply proof archives.
SPDX-License-Identifier: GPL-3.0-only
"""
import json
from pathlib import Path
from collections import defaultdict,Counter
from defense import parsed,encode,cell,need,atomic
from queue33 import rows,ident
from harvest import legal

OPEN=frozenset('K8 J9 H10 I10 I8 H7 J8 I9'.split())

def targets(snapshot):
    curr={b:(parsed('H8 H9 '+b+' '+w),n)for b,w,n,state,_ in snapshot['roots']if state!='ok'}
    need(set(curr)==OPEN and len(snapshot['roots'])==118,'expected the last H9 snapshot')
    items=next(x for x in snapshot['deep']if x['end']==33)['items']
    live={ident(parsed(r['head'])):r for r in items}
    need(len(live)==len(items)==snapshot['remaining'],'unexpected 33-ply debt')
    owners=defaultdict(list)
    for b,(q,n) in curr.items():
        moves=[q+(i,) for i in range(225) if i not in q and ident(q+(i,))in live]
        need(len({ident(h)for h in moves})==n and all(legal(h) for h in moves),'unresolved move count '+b+' '+str(len(moves))+' vs '+str(n))
        for h in moves:owners[ident(h)].append(encode(h))
    need(set(owners)==set(live) and sum(len({s.split()[2]for s in z}) for z in owners.values())==snapshot['refs'],'lost a shared dependency')
    return curr,live,owners

def main(d=Path('build/short33'),source=Path('live/current.json')):
    x=json.loads(source.read_text())
    curr,live,owners=targets(x)
    local={};path=d/'cache33'
    for f in sorted(path.glob('*.zst.jsonl')):
        for r in rows(f):
            if r['through']==33:local[ident(parsed(r['head']))]=r['sha256']
    for sub in ('h9others1','h9others2'):
        for r in rows(d/sub/'trials.jsonl'):
            if r.get('through')==33 and r['result']=='SAFE' and r['verified_nodes']>0:
                local[ident(parsed(r['head']))]=r['sha256']
    schedule=[]; todo={}
    for b,(q,n) in curr.items():
        if b=='I9':
            # The old White 4 I8 is refuted. The White fourth move must change.
            continue
        missing=[q+(i,)for i in range(225)if i not in q and ident(q+(i,))not in local]
        need(all(legal(h)for h in missing),'invalid Black 5')
        print(b,cell(q[3]),'historical',n,'local',len(missing),'represented by',[cell(h[-1])for h in missing if ident(h) in live])
        for h in missing:
            k=ident(h)
            if k not in live:todo.setdefault(k,encode(h))
        schedule.append(dict(head=encode(q),missing=list(map(encode,missing)),historical=n))
    for k,refs in owners.items():
        if len(refs)>1:print('shared',refs)
    active=[dict(item,owners=owners[k])for k,item in live.items()]
    order=sorted(active,key=lambda r:(-len(r['owners']),r['leaves']))
    print('local recovery workload excluding historical gaps',len(todo))
    atomic(d/'h9-by-third.json',json.dumps(dict(snapshot=x['now'],roots=schedule,items=order),indent=2).encode())
    atomic(d/'h9-recovery.txt',''.join(row+'\n'for row in todo.values()).encode())
if __name__=='__main__':main()

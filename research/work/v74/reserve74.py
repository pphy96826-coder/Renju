"""Fill otherwise idle search slots with still-live siblings under the same gap."""
from drive74 import *
import branch74,longfeed74
from collections import deque
def fill(f,book,roots,pins,taken,warm,paused,extra,owners,cap,counts):
    if len(extra)>=cap:return
    queues=[];checked=set()
    for price,p,ts,n,age in roots:
        if not ts:continue
        pool=[]
        for q in ts[:32]:
            if not q.startswith(p):continue
            for l in range(min(24,len(q)),max(5,len(p)-1),-2):
                y=q[:l];k=rt(y)
                if k in checked or k in f.trees or not book.get(k):continue
                checked.add(k)
                pin=pins.get(board(y));forced=tactic.block(y)
                for b,d in book[k].items():
                    if pin and pin[0]!=b or forced is not None and forced!=b:continue
                    a=y+bytes([b]);ws=f.rank.get(rt(a),[])[:8]
                    if len(ws)!=8 or d.get('ws') and d['ws']!=ws:continue
                    floor=branch74.floors.get(k,{}).get(b,(None,))[0]
                    if floor is not None and floor<.5:continue
                    if tactic.refutes(y,b,ws) is not None:continue
                    todo=[]
                    for j,w in enumerate(ws):
                        x=a+bytes([w]);key=rt(x)
                        if key in f.trees or key in taken or key in warm or key in paused or tactic.exclude(x):continue
                        todo.append((counts.get(key,0),j,x))
                    for t,j,x in todo:
                        pool.append((-(floor or .5),len(todo),t,j,x))
                if len(pool)>=cap:break
            if len(pool)>=cap:break
        if pool:queues.append((p.hex(),deque(sorted(pool))))
        if len(checked)>1200:break
    while queues and len(extra)<cap:
        next_queues=[]
        for h,queue in queues:
            if len(extra)>=cap:break
            while queue:
                _,__,t,j,x=queue.popleft()
                k=rt(x)
                if k in taken:continue
                owners[k]=h;taken.add(k)
                extra.append((x,8 if t else 5))
                break
            if queue:next_queues.append((h,queue))
        queues=next_queues

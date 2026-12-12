"""Recover untried advertised mates behind active gaps. No score is a positive proof."""
from drive74 import *
import re
from collections import defaultdict
seen=None
tips=defaultdict(dict)
attempted={}
def advance(i):
    global seen
    if seen is None:seen=max(0,i-26)
    while seen<i:
        folder=D74/('wave%03d'%seen)
        if not (folder/'complete.json').exists():break
        for doc in packrapid(folder):
            for h,b,v,pv in doc.get('ratings',()):
                if not re.fullmatch(r'\+M[0-9]+',str(v)):continue
                p=bytes.fromhex(h);n=int(str(v)[2:])
                if len(p)<8 or len(p)%2 or len(p)+n>35 or b in p:continue
                k=rt(p)
                tips[k][b]=min((n,-seen),tips[k].get(b,(36,0)))
        seen+=1
    if not i%10:
        for k in list(tips):
            if all(-j+50<i for n,j in tips[k].values()):del tips[k]

def proposals(f,book,ordered,pins,i):
    advance(i)
    pts=Counter();raw={}
    for cost,p,ts,nclose,age in ordered:
        for q in ts:
            for l in range(max(8,len(p)-len(p)%2),len(q)+1,2):
                a=q[:l];k=rt(a)
                if k not in tips or k in f.trees:continue
                pts[k]+=(nclose+1)/(len(ts)**.5)
                raw[k]=a
    choose=[]
    for k,gain in pts.items():
        p=raw[k]
        if board(p) in pins:continue
        block=tactic.block(p)
        for b,(d,j) in sorted(tips[k].items(),key=lambda z:z[1]):
            if block is not None and block!=b or b in book.get(k,{}) or (k,b) in attempted:continue
            if not V.in_area(b,p):continue
            choose.append(((-gain,0 if d<=9 else d,j),k,p,b,d));break
    selected={}
    for cost,k,p,b,d in sorted(choose)[:18]:
        selected[k]=(p,b,d);attempted[k,b]=i
    print('MATE_HINTS',len(tips),len(raw),len(selected),flush=True)
    return selected

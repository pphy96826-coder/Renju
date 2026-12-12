"""Only scheduling penalties. No failed search removes an AND child from the certificate."""
from drive74 import *
seen=0
totals=Counter();cold=Counter();last={};empty=Counter();losing=Counter()
def recent(i):
    global seen
    while seen<i:
        folder=D74/('wave%03d'%seen)
        if not (folder/'complete.json').exists():break
        for d in packrapid(folder):
            p=bytes.fromhex(d['p']);k=rt(p)
            if d['closed']:
                last.pop(k,None);continue
            last[k]=seen;totals[k]+=1
            if not d['records'] and not d['edges']:empty[k]+=1
            if d['counts'].get('low',0)>0 and len(d['edges'])<2:losing[k]+=1
        seen+=1
    paused={k for k,j in last.items() if ((empty[k]>=2 or losing[k]>=2 or totals[k]>=3) and i-j<=5) or (empty[k] and losing[k] and i-j<=2)}
    return paused

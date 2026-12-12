"""Age active upper routes separately from the cost of their best current tactics."""
from drive74 import *
last={};start=0
def aged(rows,i):
    global start
    while start<i:
        file=D74/('q%03d.json'%start)
        if file.exists():
            for item in read(file)['chosen']:last[item[0]]=start
        start+=1
    wait=lambda p:i-last.get(p.hex(),-1)
    targets=[(p,ts,n,s,age) for s,p,ts,n,age in rows if not len(p)%2 and wait(p)>=4]
    targets.sort(key=lambda row:(-wait(row[0]),-row[2],row[3]))
    return targets

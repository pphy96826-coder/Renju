"""Forecast the completion of this finite budget round, not the mathematical proof.
Use only observations available by the indicated wall time and the latest completed
round. Survivors are conditioned on the work they have already completed.
SPDX-License-Identifier: GPL-3.0-only
"""
import heapq,random,statistics as st
from bisect import bisect_left
def remaining(records,began,now,j,previous,rate,draws=72):
    if not previous or previous.get('cap',0)<=0 or rate<=0 or len(previous['events'])<12:return {}
    n=j['n'];jobs=j['jobs'];cap=j['cap'];pending=n-len(records)
    if n<=0 or pending<0 or jobs<=0 or cap<=0 or jobs>512:return {}
    ended=sum(what=='done'for what,m,t in records.values())
    if ended>=n:return {}
    past=sorted((min(1,v/previous['cap']),s) for _,s,v,*_ in previous['events'] if v>0)
    if not past:return {}
    profiles=[f for f,s in past];rng=random.Random(290031)
    # Estimate each active worker's throughput with a short prior at the measured rate.
    active=[];checking=0
    for i,(what,m,t)in sorted(records.items()):
        if what=='done':continue
        if what=='return':checking+=1;continue
        seconds=max(0,t-began[i])
        speed=(m+rate*36)/(seconds+36)
        speed=max(.3*rate,min(2*rate,speed))
        # Progress during the unfinished interval only affects scheduling. Never
        # add any of these estimates to the measured visit count.
        projected=min(.999999,max(0,(m+max(0,now-t)*speed)/cap))
        active.append((projected,speed,bisect_left(profiles,projected)))
    if not active or pending>10000:return {}
    finishes=[];hits=[];samples=[]
    for trial in range(draws):
        times=[];ok=0
        for fraction,speed,lo in active:
            f,s=past[rng.randrange(lo,len(past))] if lo<len(past) else (1,0)
            times.append(max(0,(f-fraction)*cap/speed))
            ok+=s
        heap=times[:]+[0.] * max(0,jobs-len(times));heapq.heapify(heap)
        for item in range(pending):
            f,s=past[rng.randrange(len(past))]
            end=heap[0]+f*cap/rate
            heapq.heapreplace(heap,end);times.append(end);ok+=s
        finishes.append(max(times));hits.append(ok)
        samples.extend(times)
    finishes.sort();samples.sort()
    count=len(samples)
    xs=[(round(now+samples[min(count-1,round(count*f/10))]),round(f*count/(10*draws),1))for f in range(1,10)]
    return dict(eta_model=round(now+st.median(finishes)),eta_low=round(now+finishes[draws//10]),
              eta_high=round(now+finishes[9*draws//10]),estimated_more=round(st.mean(hits)),
              basis=previous['name'],reference_n=len(past),predicted_curve=xs)


def calibrated(report,completed,now):
    """Expand an unrealistically tight simulation using past prefix errors.
    The result is a descriptive error band, never a confidence statement."""
    if not report.get('eta_model') or not report.get('basis'):return {}
    earlier=[r for r in completed if r.get('round','')<=report['basis'] and r.get('rows')][-4:]
    errors=[]
    if len(earlier)<2:return {}
    duration=max(1,report['eta_model']-now)
    for r in earlier:
        comparable=sorted((abs(z['simulated']-duration),abs(z['simulated']-z['work']))for z in r['rows']if z.get('simulated')is not None)
        errors.extend(delta for _,delta in comparable[:5])
    if len(errors)<8:return {}
    errors.sort()
    radius=errors[min(len(errors)-1,int(.8*len(errors)))]
    return dict(eta_low=max(round(now),min(report['eta_low'],report['eta_model']-radius)),
                eta_high=max(report['eta_high'],report['eta_model']+radius),
                error_window=len(earlier),error_radius=radius)

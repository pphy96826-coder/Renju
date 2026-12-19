"""Bounded two-policy search. A retry can import only complete positive fragments.
The final certificate still goes to standalone replay. SPDX-License-Identifier: GPL-3.0-only
"""
from bisect import bisect_right
from defense import need

def trial(q,first,second,caps,seed,pulse):
    """Run one capped job with optional mid-budget substitution. Never restart a success."""
    cap=caps[-1];half=cap//2
    if second:need(first.cap==second.cap and first.cap<half,'initial cap is too large')
    def budget(offset,stop):
        def resume(old,k,size):
            total=offset+old
            pulse(total)
            if total>=stop:return 0
            i=bisect_right(caps,total)
            return min(stop,caps[i])-offset
        return resume
    r,d=first.search(q,resume=budget(0,half if second else cap),seed=seed)
    if d is not None or second is None:return r,d,first
    seed=first.journal()
    consumed=r['visits']
    need(consumed<=half+1 and consumed+second.cap<=cap,'bad initial effort')
    if consumed:pulse(consumed)
    # If the first arm returns UNKNOWN early, the unused budget follows it.
    z,d=second.search(q,seed=seed,resume=budget(consumed,cap))
    for name in ['visits','cpu','wall','replay_seconds','old_edges','old_work','old_bytes','edge_hits','attack_cuts',
                 'survivor_hits','black_hints','route_queries','route_rejected','route_steps','hints','bank','expanded','absorbed',
                 'attempts','excluded','loaded','pauses','top_visits','shallow_visits','probe_visits','deferred','fork','pair']:
        if name in r or name in z:z[name]=r.get(name,0)+z.get(name,0)
    for name in ['pivots','delays']:
        if name in r or name in z:z[name]=r.get(name,[])+z.get(name,[])
    z.update(restarted=True,first_visits=consumed,first_result=r['result'],first_cpu=r['cpu'],
             first_limit=r['limit'],second_limit=z['limit'],limit=consumed+z['limit'])
    for key in ['extensions','last_limit']:
        if key in z:z['second_'+key]=z.pop(key)
        if key in r:z['first_'+key]=r[key]
    need(z['visits']<=cap+1,'over budget')
    return z,d,second

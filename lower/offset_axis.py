"""White-policy hints across displaced reflections at H8 and I9.
All full-board changes of frame are exact D4 transforms. The displaced
reflection is a partial map, never a transposition or a proof certificate.
SPDX-License-Identifier: GPL-3.0-only
"""
from check import symmetry
from defense import need,parsed
from harvest import legal
from mirror_trials import ROOT,reflect
from attack_keys import address

def mate(q):
    """Reflect the complete occupied sets and retain H8 as the opening.
    Preserve prefix compatibility for any following white and black moves.
    The generated history still has to be checked for fouls and terminals.
    """
    if not q or q[0]!=ROOT[0] or ROOT[2] not in q[::2]:return None
    h=[reflect(p) for p in q]
    if None in h:return None
    j=q.index(ROOT[2])
    h[0],h[j]=h[j],h[0]
    return tuple(h)

def frames(q):
    """Yield each distinct pair of full board keys once in board orientation.
    Several anchors are possible when multiple black stones neighbor H8.
    """
    if len(q)<5 or not legal(q):return
    original=address(q)
    found=set()
    for i in range(8):
        z=tuple(symmetry(p,i)for p in q)
        s=mate(z)
        if s is None:continue
        a=address(s)
        if a==original or a in found or not legal(s):continue
        need(mate(s)==z,'not an involution')
        found.add(a)
        yield z,s

def proposals(records,t,whites=None,skip_first=False):
    out={}
    for r in records:
        if whites and r['white'] not in whites:continue
        root=parsed(r['head'])
        if skip_first and root==ROOT:continue
        for h in r['leaves']:
            q=parsed(h)
            if t-len(q)<8:continue
            for z,s in frames(q):out.setdefault((address(z),address(s)),(z,s))
    return out


def complements(records,t,whites,depth,first=None):
    """Map every goal (including reordered children) to its legal plates.
    A pair can be discovered through either of several diagonal anchors.
    """
    results={}
    for r in records:
        root=parsed(r['head'])
        if first and root[-1] not in first:continue
        if 5 in depth:
            for z,src in frames(root):
                results.setdefault(address(src),set()).add(address(z))
        if whites and r['white']not in whites:continue
        for h in r['leaves']:
            q=parsed(h)
            if len(q) not in depth or t-len(q)<8:continue
            for z,src in frames(q):
                results.setdefault(address(src),set()).add(address(z))
    return results

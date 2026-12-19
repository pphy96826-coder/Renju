"""Exact key for the counterexample graph. No hashing or approximate cuts.
SPDX-License-Identifier: GPL-3.0-only
"""
from bisect import bisect_left
from check import symmetry

VIEWS=tuple(bytes(symmetry(i,t)for i in range(225))+bytes(31)for t in range(8))

def address(q):
    black,white=bytes(q[::2]),bytes(q[1::2])
    return b'\0'+min(bytes(sorted(black.translate(v))+sorted(white.translate(v)))for v in VIEWS)

def children(q):
    """Build keys for q + one WHITE stone, for all unoccupied coordinates."""
    if len(q)%2!=1:raise ValueError('a White turn is required')
    black,white=bytes(q[::2]),bytes(q[1::2])
    variants=[bytes(sorted(black.translate(v)))for v in VIEWS]
    lowest=min(variants);prefix=b'\0'+lowest
    # The White move cannot change the ordering of unequal Black sets.
    # All tied Black orientations still compete on the *complete* White set.
    entries=[(v,bytes(sorted(white.translate(v))))for v,b in zip(VIEWS,variants)if b==lowest]
    def placed(v,w,p):
        x=v[p];i=bisect_left(w,x)
        return w[:i]+bytes((x,))+w[i:]
    if len(entries)==1:
        v,w=entries[0]
        return lambda p:prefix+placed(v,w,p)
    return lambda p:prefix+min(placed(v,w,p)for v,w in entries)

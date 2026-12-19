"""Per-parent incremental widening and exact shared-obligation scheduling.
Only an independently verified sibling may decrement a proof obligation.
No horizon, colour or orientation is guessed by this scheduler.
SPDX-License-Identifier: GPL-3.0-only
"""
from collections import defaultdict,Counter
from defense import parsed,encode,need
from queue33 import ident,rows
from bank import canonical
from pathlib import Path
import json
def signature(q,end):
    need(len(q)==5 and end in (27,29,31,33)and len(set(q))==5,'B5 job required')
    return bytes([(end-len(q))//2])+ident(q)[1:]
def ranks_from(path):
    return {parsed(h):{b:i for i,b in enumerate(order)}
            for h,order in json.loads(Path(path).read_text())['ranking'].items()}
def history_from(path):
    prior=Counter()
    for r in rows(Path(path)):
        q=parsed(r['head'])
        if len(q)!=5 or r['through']!=27:continue
        k=ident(q)
        prior[k]=max(prior[k],r['visits']+10**9*int(r['result']in('UNKNOWN','LIMIT')))
    return prior
def order_by(q,ranks,prior,mode='best8prior'):
    rank=ranks[q]
    need(len(rank)==221 and set(rank)==set(range(225))-set(q) and set(rank.values())==set(range(221)),'incomplete ranking')
    if mode=='v74':return sorted(rank,key=rank.get)
    if mode=='coordinate':return sorted(rank)
    cost={b:prior.get(ident(q+(b,)),0)for b in rank}
    if mode=='expensive27':return sorted(rank,key=lambda b:(-cost[b],b))
    need(mode=='best8prior','unknown policy')
    return sorted(rank,key=lambda b:(rank[b]//8,-cost[b],rank[b],b))
def graph(parents,ranks,prior,through=33,verified=(),mode='best8prior'):
    '''The caller supplies exact board keys checked at the same horizon.'''
    done=set(verified);seq={};owners={};work=Counter()
    for q in parents:
        todo={}
        for b in order_by(q,ranks,prior,mode):
            child=q+(b,);k=signature(child,through)
            if k in done:continue
            if k not in owners:
                owners[k]=child
                work[k]=prior.get(ident(child),0)
            todo[k]=None
        if todo:seq[q]=tuple(todo)
    return seq,owners,work
class Frontier:
    '''Frozen child order per parent. Each key can run at most once in a round.
    2,4,8,... are cumulative windows. A miss changes priority, never proof status.
    Finish small groups without throttling to avoid keeping most workers idle.
    '''
    def __init__(self,seq,available,prior=None,*,windows=(2,4,8),small=8,rule='cluster',focus=False,fill=False):
        self.fill=fill;self.loans=0
        self.pending=set(available);self.busy=set();self.users=defaultdict(set)
        self.left={q:len(s)for q,s in seq.items()}
        self.viable=set();self.closed=set();self.blocked=set()
        self.prior=prior or {};self.rule=rule;self.focus=focus
        need(tuple(windows)==tuple(sorted(set(windows)))and all(i>0 for i in windows),'bad windows')
        self.queue={};self.head=Counter();self.running=Counter();self.stage={}
        self.windows={};self.allowed={};self.full={};self.ranked={}
        for q,s in seq.items():
            need(len(s)==len(set(s)) and s,'duplicate or empty dependencies')
            keys=[v for v in s if v in self.pending]
            if not keys:continue
            if len(keys)==len(s):self.viable.add(q)
            for v in keys:self.users[v].add(q)
            self.queue[q]=keys
            self.full[q]=len(s)
            self.windows[q]=([i for i in windows if i<len(keys)]if len(s)>small else [])+[len(keys)]
            self.stage[q]=0;self.allowed[q]=self.windows[q][0]
            self.ranked[q]=sum(self.prior.get(k,0)for k in keys)
        need(self.pending==self.users.keys(),'orphan job')
    def _choice(self,q):
        seq=self.queue[q]
        i=self.head[q]
        while i<len(seq) and seq[i]not in self.pending:i+=1
        self.head[q]=i
        if i==len(seq):return None
        while i>=self.allowed[q]:
            if any(k in self.busy for k in seq[:self.allowed[q]]):return None
            self.stage[q]+=1;self.allowed[q]=self.windows[q][self.stage[q]]
        return seq[i]
    def next(self):
        if not self.pending:return None
        offer=None;best=None
        for q in self.queue:
            if self.focus and q not in self.viable:continue
            k=self._choice(q)
            if k is None:continue
            n=self.left[q]
            # No future outcome, duration or cost from this round is used.
            fresh=q in self.viable
            users=len(self.users[k])
            if self.rule=='cluster':
                key=(not fresh,n,-self.running[q],-users,q,k)
            elif self.rule=='history':
                key=(not fresh,n,self.ranked[q],-self.running[q],-users,q,k)
            elif self.rule=='spread':
                key=(not fresh,self.stage[q],self.running[q],n,-users,q,k)
            else:raise ValueError('bad rule')
            if best is None or key<best:best=key;offer=k
        if offer is None and self.fill:
            # Only when every normal offer is waiting at a window boundary.
            # Borrow the first unsent job in a group. Never mutate its window,
            # credit an unanswered job or issue the same transposition twice.
            idle=[]
            for q,ks in self.queue.items():
                if self.focus and q not in self.viable:continue
                i=self.head[q]
                if i>=len(ks):continue
                k=ks[i]
                need(k in self.pending and i>=self.allowed[q],'invalid spare job')
                idle.append(((q not in self.viable,i-self.allowed[q],self.left[q],-len(self.users[k]),self.ranked[q],q),k))
            if idle:
                offer=min(idle)[1];self.loans+=1
        if offer is None:
            need(self.busy or (self.focus and not any(self.users[k]&self.viable for k in self.pending)),'stuck queue')
            return None
        self.pending.remove(offer);self.busy.add(offer)
        for q in self.users[offer]:self.running[q]+=1
        return offer
    def observe(self,k,verified):
        need(type(verified)is bool and k in self.busy,'untracked result')
        self.busy.remove(k)
        for q in self.users[k]:
            self.running[q]-=1
            if verified:
                self.left[q]-=1
                self.ranked[q]-=self.prior.get(k,0)
                if self.left[q]==0:self.closed.add(q)
            else:
                self.viable.discard(q);self.blocked.add(q)
    def done(self):
        return not self.pending and not self.busy

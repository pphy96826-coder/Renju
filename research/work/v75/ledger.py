"""Compute all-reply closure from verified evidence, propagating children before parents."""
from reach import *
from collections import defaultdict,Counter
import csv
def white_edge(p,w):return colored(p+bytes([w]))
def decode(f,j,pairs):
    h=f.order[j];p=f.parents[h];seen=0
    for groups in pairs:
        for i,d,m in groups:
            need(0<m<=ALL and not m&(mask(p)|seen) and 0<d<=34-len(p) and d%2,'bad edge')
            seen|=m
    return seen
def base(f):
    data=read(OUT/'vcf.json.gz')
    need(data['source']==SOURCE and len(data['groups'])==len(f.order),'vcf binding')
    return data['groups']
def cases(f):
    baseline=HERE.parent/'v73/remaining.csv'
    out=defaultdict(list)
    with baseline.open(encoding='utf-8-sig')as file:
        for r in list(csv.reader(file))[1:]:
            p=bytes.fromhex(r[-1]);h=colored(p);j=f.ids[h]
            for name in r[5].split():
                w=(15-int(name[1:]))*15+ord(name[0])-65
                need(not area(p)>>w&1 and w not in p,'regression input')
                out[j].append(w)
    need(len(out)==48 and sum(map(len,out.values()))==3997,'E11 inputs')
    return out
def inventory(f,v,bonus=None,record=False):
    """Only certify a child if it has zero missing physical replies and fits the cap."""
    bonus=bonus or {}
    stats=Counter();bystep=defaultdict(Counter);byroot=defaultdict(Counter)
    open_masks={};won={};active={};trace={}
    for j,h in enumerate(f.order):
        p=f.parents[h];free=ALL^mask(p);eight=mask(f.ranks[h]);inside=area(p)
        need(not eight&~inside,'ranking outside area')
        direct=decode(f,j,v[j]);left=free^direct;dmax=max([d for group in v[j]for i,d,m in group]or[0])
        provided=bonus.get(j,{})
        if provided:
            for w,d in provided.items():
                need(type(w)==int and 0<=w<225 and free>>w&1 and type(d)==int and 0<d<=34-len(p) and d%2,'incorrect depth')
                if left>>w&1:
                    left^=1<<w;dmax=max(dmax,d)
        diff=left;use=0
        for w in bits(left):
            k=white_edge(p,w)
            leaf=f.leaf.get(k);d=f.rows[leaf][2] if leaf is not None else None
            if not d:
                child=next((t for t in f.choices.get(k,{}).values()if t in won),None)
                if child is not None:d=won[child];use+=1
            if d:
                need(d%2 and 0<d<=34-len(p),'bad transposition')
                dmax=max(dmax,d);diff^=1<<w
        if not diff:
            need(dmax>0,'empty')
            won[h]=2+dmax
        else:open_masks[j]=diff
        if record:trace[j]=[p.hex(),format(diff,'x'),won.get(h,0)]
        x=dict(parents=1,closed=int(not diff),open=int(bool(diff)),
            edges=free.bit_count(),vcf=direct.bit_count(),vcf_extra=(direct&~eight).bit_count(),
            extra=(free&~eight).bit_count(),remaining=diff.bit_count(),unproven8=(diff&eight).bit_count(),
            missing_inner_extra=(diff&inside&~eight).bit_count(),missing_outer=(diff&~inside).bit_count(),
            inner_extra=(inside&~eight).bit_count(),outer=(free&~inside).bit_count(),child_edges=use,
            outer_complete=int(not diff&~inside),extra_complete=int(not diff&~eight),one=int(diff.bit_count()==1))
        stats.update(x);bystep[len(p)+1].update(x);byroot[cells(p[1])].update(x)
    def opens(d):return [(f.ids[h],b)for b,h in d.items() if h in won]
    for root in f.data['roots']:
        p=bytes(root['p']);active[cells(p[1])]=opens(f.choices[colored(p)])
    out=dict(total=stats,by_white=bystep,by_opening=byroot,roots=active,source=SOURCE)
    if record:out['nodes']=trace
    return out,open_masks,won
if __name__=='__main__':
    f=Origin();v=base(f);res,holes,won=inventory(f,v)
    print(dict(res['total']),res['roots'])
    print('E11',dict(res['by_opening']['E11']))
    print('old E11 uncovered',sum(bool(holes.get(j,0)>>w&1)for j,ws in cases(f).items()for w in ws))
    print('remaining w/ templates',sum(bool(f.short[f.order[j]])for j in holes),sum(len(f.short[f.order[j]])for j in holes))
    write(OUT/'baseline.json',res)

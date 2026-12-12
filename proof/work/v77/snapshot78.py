"""Check every published group and the E11 source before using any reductions."""
import sys,json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
DATA=HERE/'results'
INITIAL=[('clean77','verified77'),('add77','extra77'),('end77','last77'),('focus77','done77'),('h1177','root77'),('g1177','gdone77'),('live77','live-verified77')]
INITIAL += [('proof78'+k,'audit78'+k) for k in ['a','b','c','d','e','job0','job1','job2','job3','job4','job6','job7','f10a','job8']]
def readfile(p):return json.loads(p.read_bytes())
def require(condition,label):
    if not condition:raise ValueError(label)
def snapshot():
    s=readfile(DATA/'status78.json');snap=s['snapshot']
    pairs=INITIAL[:]
    pairs.extend(('proof78'+p.stem[7:],p.stem) for p in sorted(DATA.glob('audit78coh*.json')) if p.stem[7:]<=snap and p.stem[10:].isdigit())
    seen={};expected={bytes([112,w,b,r]).hex() for w,b in ((97,98),(96,126),(82,126),(81,127),(80,114),(66,98),(67,142)) for r in range(225) if r not in (112,w,b)}
    for a,b in pairs:
        d=readfile(DATA/(b+'.json'))
        require(not d['unused'] and d['sha256']==hashlib.sha256((DATA/(a+'.json.gz')).read_bytes()).hexdigest(),a+' digest')
        require(len(d['depths'])==d['claims'] and not (seen.keys() & d['depths'].keys()),'incorrect or repeated claims')
        require(all(k in expected and type(v) is int and 5<=v<=35 and v%2 for k,v in d['depths'].items()),'scope or depth')
        seen.update(d['depths'])
    missing=expected-seen.keys()
    require(len(expected)==1554 and len(seen)==s['verified'] and len(missing)==s['remaining'] and s['complete']==(not missing),'coverage')
    e=HERE.parent/'v76/results';d=readfile(e/'verified.json')
    require(d['opening']=='H8 E11 I7' and d['white4']==222 and d['absolute_bound']<=35 and d['sha256']==hashlib.sha256((e/'proof76.json.gz').read_bytes()).hexdigest()=='9442fd7955c3226c9e11635ea222d9a68f1205517497c1711ffd1cf6cf8b3cc1','E11 input')
    return snap,pairs,missing
if __name__=='__main__':
    tag,ps,missing=snapshot()
    print(tag,len(ps),'volumes',1776-len(missing),'of 1776',len(missing),'remaining')

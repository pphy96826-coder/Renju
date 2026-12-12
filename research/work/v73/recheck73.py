"""Reproduce the positive outside leaves and the 90 compact A800 projections."""
import gzip,hashlib,json,multiprocessing as mp
from collections import Counter
from short70 import ROOT,VERSION,encoded,reopen
from independent70 import verify,require
from seal73 import restore
from outside73 import tasks
def sha(data):return hashlib.sha256(data).hexdigest()
def check(pair):
    p,t,independent=pair
    require(t['p']==p.hex() and t['limit']==min(10,35-len(p)) and
            t['budget']==100000 and t['mode']==2 and t['locked']==t['hint']==-1,'settings')
    checked=restore(t)
    if independent:
        d=reopen(p,t)
        counts=verify(d,ROOT/'libmate10.so')
        require(all(checked[k]==counts[k] for k in ('nodes','white')),'counter difference')
        if type(independent) is int:
            doc=json.loads((ROOT/f'{independent}.json').read_bytes())
            require(doc['proof']==d['proof'] and verify(doc,ROOT/'libmate10.so')==counts,'example')
    return checked['white']
def main():
    work=ROOT.parent
    c=(work/'math_proof/coverage.json').read_bytes()
    tree=work/'bundle60/v70/tight/claims/7040.json'
    src=json.loads(c);extra=json.loads((ROOT/'outside.json').read_bytes())
    require(sha(c)==extra['source']=='1e1a2c16e59682961cf336dd4a854363bc2402fd8d1163f61f9487e51ce9d068' and
            sha(tree.read_bytes())==extra['root']==src['source'] and extra['version']==VERSION,'source')
    todo=tasks(src);rows=extra['rows'];require(len(todo)==len(rows)==6800,'rows')
    jobs=[];missing=Counter();white=[];examples={};depths=Counter()
    for (i,p),(idx,w,t,cut,n) in zip(todo,rows):
        require((i,p[-1])==(idx,w) and not cut,'input order')
        if t is None:
            missing[i]+=1;require(n==0,'missing');continue
        if i in [12427,30913]:examples[i]=[w,t['b'],t['d']]
        jobs.append((p,t,i if i in examples else False));white.append(n);depths[str(t['d'])]+=1
    require(examples=={12427:[166,124,5],30913:[25,130,5]},'replacement proof')
    sts=dict(base=src['stats']['outside_verified'],total=src['stats']['outside'],tested=len(rows),added=len(jobs),
             left=sum(missing.values()),cutoffs=0,unresolved_nodes=len(missing),nodes=len(src['rows']),white=sum(white),worst_plies=dict(depths))
    sts['verified']=sts['base']+len(jobs)
    require(all(v==extra['stats'][k] for k,v in sts.items()),'summary')
    remote=work/'bundle60/v73'
    seal=(ROOT/'sealed.json').read_bytes()
    def stable(raw):
        d=json.loads(raw)
        for name in ('sealed_us','verify_us'):d['summary'].pop(name)
        for r in d['results']:
            r.pop('wall')
            r['stats'].pop('us',None)
            if 'checked' in r:r['checked'].pop('us')
        return d
    require(stable(seal)==stable((remote/'src/sealed.json').read_bytes()),'A800 semantic difference')
    by={r['p']:r['token'] for r in json.loads(seal)['results'] if 'token' in r}
    targets={r['p'] for r in json.loads((ROOT/'sample-extra.json').read_bytes())}
    files=list((remote/'verified73').glob('*.json.gz'))
    require(len(files)==len(targets)==90,'sample')
    prof=set()
    for f in sorted(files):
        d=json.loads(gzip.decompress(f.read_bytes()))
        p=d['path'];targets.remove(p);t=by[p];prof.add(d['profile'])
        require(f.name==p+'.json.gz' and d['version']==VERSION and d['closed'] and not d['gaps']
                and d['short']==[t] and d['exports'][0]['tokens']==[dict(reached=p,token=t)],'export')
        z=d['counts']
        require(z['short_calls']==z['short_hits']==z['short_root']==1 and
                all(k.startswith('short_') or k in ('export_us','sealed_us') for k in z),'ordinary search')
        jobs.append((bytes.fromhex(p),t,True))
    require(len(prof)==1 and not targets,'profile')
    with mp.get_context('fork').Pool(5) as pool:actual=list(pool.imap(check,jobs,chunksize=8))
    require(actual[:len(white)]==white,'white coverage')
    result=dict(graph=src['source'],version=VERSION,outside=sts,examples=examples,
                outside_complete=len(src['rows'])-len(missing),missing_by_node=missing,
                a800=dict(profile=next(iter(prof)),verified=90,white=sum(actual[len(white):])))
    (ROOT/'rechecked.json').write_bytes(encoded(result));print(result)
if __name__=='__main__':main()

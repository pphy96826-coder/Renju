"""Move one finished subset of the fixed H8 H9 defense between the two solvers.
Copy only proof data and the corresponding manifest. No search configuration,
user data or working directory is needed. Recheck before importing a result.
SPDX-License-Identifier: GPL-3.0-only
"""
from pathlib import Path
import json,gzip,shutil,hashlib,argparse
from collections import Counter
from queue33 import rows
from defense import Replay,digest,atomic,need,header,encode,parsed,cell
from harvest import legal
from focus_h9 import OPEN

def valid(q):
    return len(q)>4 and q[:2]==(112,97)and cell(q[2])in OPEN and legal(q)

def fileid(f):
    m=hashlib.sha256()
    with f.open('rb')as src:
        for b in iter(lambda:src.read(1<<18),b''):m.update(b)
    return m.hexdigest()

def make(dest,paths,scope):
    prefixes=[parsed(x)for x in scope]
    need(all(valid(q)for q in prefixes),'invalid H9 subset')
    dest.mkdir(exist_ok=False,parents=True)
    (dest/'proofs').mkdir();(dest/'partial').mkdir()
    roots={};accepted={};name_by_q={}
    for d in paths:
        for r in rows(d/'roots.jsonl'):
            if r.get('through')!=33:continue
            q=parsed(r['head'])
            if not any(q[:len(t)]==t for t in prefixes):continue
            need(valid(q),'different board')
            if r.get('partial'):
                need(r['partial']==Path(r['partial']).name and r.get('failures'),'missing obligations')
                if q not in roots or len(roots[q][1]['failures'])>len(r['failures']):roots[q]=(d,r)
        for f in ['trials.jsonl','roots.jsonl']:
            for r in rows(d/f):
                if r.get('through')!=33 or r.get('result')!='SAFE' or r.get('verified_nodes',0)<=0:continue
                q=parsed(r['head'])
                if len(q)%2:q+=parsed(r['reply'])
                if not any(q[:len(t)]==t for t in prefixes):continue
                need(valid(q)and len(q)%2==0,'invalid history')
                sha=r['sha256'];need(len(sha)==64 and set(sha)<=set('0123456789abcdef'),'bad digest')
                f0=d/'proofs'/(sha+'.bin.gz')
                need(f0.is_file(),'missing witness '+str(f0))
                if q not in accepted or accepted[q][0].stat().st_size>f0.stat().st_size:
                    accepted[q]=(f0,sha)
    base={};entries=[];jobs=[];proofs=[]
    for q,(d,r)in roots.items():
        if q in accepted:continue
        fp=d/'partial'/r['partial'];fn='-'.join(encode(q).split())+'.gz'
        shutil.copyfile(fp,dest/'partial'/fn)
        base[q]=d
        entries.append(dict(head=encode(q),partial=fn,through=33,result=r['result'],failures=r['failures'],
                   exceptions=r['exceptions'],sha_gz=fileid(fp)))
    for d in set(base.values()):
        for r in rows(d/'jobs.jsonl'):
            if r.get('through')!=33 or r.get('branch',-1)<0 or r.get('result')!='CANDIDATE':continue
            q=parsed(r['head'])
            if base.get(q[:-1])!=d:continue
            need(q[-1]==r['branch'],'wrong branch')
            jobs.append({k:r[k]for k in ['head','through','result','branch','reply','sha256']})
    for h,(f,sha)in accepted.items():
        shutil.copyfile(f,dest/'proofs'/(sha+'.bin.gz'))
        proofs.append(dict(head=encode(h),sha256=sha))
    need(entries or proofs,'no matching H9 records')
    for name,records in [('heads',proofs),('plans',entries),('jobs',jobs)]:
        atomic(dest/('pending_'+name+'.jsonl'),''.join(json.dumps(r)+'\n'for r in records).encode())
    print('packed',len(proofs),'complete',len(entries),'partial',len(jobs),'pieces')

def restore(dest):
    need(not(dest/'summary.json').exists(),'already imported')
    roots=[];jobs=[];done=[];checked=0
    for r in rows(dest/'pending_plans.jsonl'):
        q=parsed(r['head']);need(valid(q)and len(q)%2==0 and r['through']==33,'different root')
        need(r['partial']=='-'.join(encode(q).split())+'.gz','wrong path')
        f=dest/'partial'/r['partial'];need(fileid(f)==r['sha_gz'],'different fragment')
        with gzip.open(f,'rb')as z:
            meta=json.loads(z.readline(262144))
        need(tuple(meta['q'])==q and meta['through']==33 and r['failures']==meta['failures'],'different metadata')
        miss={v['black'] for v in r['failures']};have={int(s) for s in meta['parts']if s!='-1'}
        need(miss and '-1'in meta['parts']and len(miss)==len(r['failures'])and not have&miss
             and (have|miss)==set(meta['todo'])and len(meta['todo'])==r['exceptions'],'unaccounted moves')
        roots.append(r)
    for r in rows(dest/'pending_jobs.jsonl'):
        need(r['through']==33 and valid(parsed(r['head'])),'bad piece')
        jobs.append(r)
    with Replay()as judge:
        for r in rows(dest/'pending_heads.jsonl'):
            h=parsed(r['head']);need(valid(h)and len(h)%2==0,'invalid head')
            sha=r['sha256'];need(len(sha)==64 and set(sha)<=set('0123456789abcdef'),'bad hash')
            f=dest/'proofs'/(sha+'.bin.gz');buf=gzip.decompress(f.read_bytes())
            need(digest(buf)==sha and header(buf)[:3]==(b'H35c',33,h),'different certificate')
            result=judge.check(buf,h,33);checked+=result['verified_nodes']
            done.append(dict(head=encode(h[:-1]),reply=cell(h[-1]),through=33,sha256=sha,certificate=str(f),
                         body_bytes=len(header(buf)[3]),result='SAFE',**result))
    for name,records in [('trials',done),('roots',roots),('jobs',jobs)]:
        atomic(dest/(name+'.jsonl'),''.join(json.dumps(r)+'\n'for r in records).encode())
    need(roots or done,'empty input')
    summary=dict(through=33,positions=len(roots)+len(done),verified_nodes=checked,safe=len(done),partial=len(roots))
    atomic(dest/'summary.json',json.dumps(summary).encode())
    print('imported',summary)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('path',type=Path)
    p.add_argument('--from-dirs',nargs='+',type=Path);p.add_argument('--heads',nargs='+')
    a=p.parse_args()
    if a.from_dirs:make(a.path,a.from_dirs,a.heads)
    else:restore(a.path)

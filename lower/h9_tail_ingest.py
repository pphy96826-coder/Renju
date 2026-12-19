"""Receive solved H8 H9 selected deep branches over the solver output stream.
Validate the exact scope, digest, history and entire game certificate locally.
SPDX-License-Identifier: GPL-3.0-only
"""
import sys,hashlib,time,tempfile,json,gzip,shutil,os,argparse
from h9_inventory import *
from h9_bridge import valid
def attempts(label):
    view,have=inventory()
    if not any(not x['left']and not x['verified'] for x in view['groups']):return
    try:seal(label+str(time.time_ns()))
    except Exception as exc:
        print('parent needs attention',type(exc).__name__,str(exc)[:245],flush=True)
def receive(inp,out,scope,skip_seal=False,reserve=2**30):
    out.mkdir(exist_ok=True,parents=True)
    dest=out/'proofs';dest.mkdir(exist_ok=True)
    allowed=set(parsed(q)for q in scope.read_text().splitlines() if q.strip())
    need(allowed and all(7<=len(q)<=21 and len(q)%2 and valid(q)for q in allowed),'invalid expected roots')
    seen={parsed(r['head'])for r in rows(out/'trials.jsonl')if r.get('result')=='SAFE' and (dest/(r['sha256']+'.bin.gz')).is_file()}
    need(seen<=allowed,'unexpected previous entry')
    with Replay()as judge,(out/'trials.jsonl').open('a',buffering=1)as log:
        while True:
            line=inp.readline(2048)
            if not line:break
            need(line.endswith(b'\n'),'incomplete frame')
            m=json.loads(line);q=parsed(m['head']);n=m['size'];w=parsed(m['reply'])
            need(q in allowed and len(w)==1 and legal(q+w) and isinstance(n,int)and 0<n<=2**34,'unexpected position')
            sha=m['sha256']
            need(len(sha)==64 and set(sha)<=set('0123456789abcdef'),'bad digest')
            keep=shutil.disk_usage(dest).free>n+reserve
            with tempfile.NamedTemporaryFile(dir=dest,delete=False)as f:
                path=Path(f.name)
                try:
                    while n:
                        block=inp.read(min(n,524288));need(block,'truncated frame');n-=len(block)
                        if keep:f.write(block)
                    if not keep:
                        print('local copy deferred for space',encode(q),flush=True);continue
                    f.flush()
                    if q in seen:continue
                    with gzip.open(path,'rb')as z:
                        prefix=z.readline(220)
                        need(header(prefix)[:3]==(b'H35c',33,q+w),'certificate history')
                        count=len(prefix);h=hashlib.sha256(prefix)
                        while True:
                            block=z.read(1048576)
                            if not block:break
                            count+=len(block);h.update(block)
                        need(h.hexdigest()==sha,'remote certificate changed')
                        z.seek(0)
                        def chunks():
                            while True:
                                data=z.read(1048576)
                                if not data:break
                                yield data
                        start=time.monotonic()
                        summary=judge.frames(count,chunks(),prefix[:-1])
                    need(summary[0]>0 and summary[0]==m['verified_nodes'],'replay mismatch')
                    final=dest/(sha+'.bin.gz')
                    os.replace(path,final)
                    r=dict(head=encode(q),reply=cell(w[0]),result='SAFE',through=33,sha256=sha,certificate=str(final),
                           body_bytes=count-len(prefix),verified_nodes=summary[0],returned=time.time(),replay_seconds=time.monotonic()-start)
                    print(json.dumps(r),file=log,flush=True);os.fsync(log.fileno());seen.add(q)
                    name=Path('mainH9Cloud'+sha)
                    name.mkdir(exist_ok=True)
                    atomic(name/'trials.jsonl',(json.dumps(r)+chr(10)).encode())
                    atomic(name/'summary.json',json.dumps(dict(through=33,positions=1,source='A800')).encode())
                    print('ACCEPT',len(seen),encode(q+w),summary[0],flush=True)
                finally:path.unlink(missing_ok=True)
            need(skip_seal,'tail import cannot seal a main root')
    atomic(out/'status.json',json.dumps(dict(received=len(seen),expected=len(allowed))).encode())
    print('checked',len(seen),'of',len(allowed),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('out',type=Path);p.add_argument('scope',type=Path)
    p.add_argument('--reserve',type=int,default=2**30)
    p.add_argument('--skip-seal',action='store_true')
    a=p.parse_args()
    receive(sys.stdin.buffer,a.out,a.scope,a.skip_seal,a.reserve)

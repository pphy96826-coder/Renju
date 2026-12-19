"""Check a partition of a White strategy into settlements after move 4.
No pruning by move strength. Either 223 Black thirds or all their orbits
under the reflection preserving H8 and H9 must be present exactly once.
Each part declares its own White reply, verified as part of its prefix.
SPDX-License-Identifier: GPL-3.0-only
"""
import argparse, sys, json, hashlib, time, gzip, os, subprocess
from functools import partial
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from check import Verify, need, unpack, cell, xy
from reference import ALL, bits, judge, OK, LINES, OPEN_AT, SIX_AT, FIVE_AT

def symmetry(w):
    need(w in ['H9','G9'],'unsupported axis')
    def ref(p):
        x,y=p%15,p//15
        return (14-x)+15*y if w=='H9' else 15*x+y
    def sym(mask):return sum(1<<ref(i) for i in bits(mask))
    # Validate the board action on every set used in the reference
    # judge. It respects exact fives, overlines, all extension shapes,
    # equality of stone sets and each recursive extension.
    need(all(ref(ref(x))==x for x in range(225)) and ref(112)==112 and ref(xy(w))==xy(w),'bad reflection')
    for p in range(225):
        need({sym(s) for s in SIX_AT[p]}==set(SIX_AT[ref(p)]),'bad six')
        for tables in (FIVE_AT,OPEN_AT):
            need({tuple(map(sym,row))for row in tables[p]}==set(tables[ref(p)]),'bad pattern image')
    B,W=1<<112,1<<xy(w)
    orbit={}
    for p in bits(ALL&~(B|W)):
        need(judge(B,W,p)[0]==OK,'unexpected Black foul or win at third move')
        orbit[min(p,ref(p))]=tuple(sorted({p,ref(p)}))
    need(len(orbit)==118 and sum(map(len,orbit.values()))==223,'bad number of Black thirds')
    return orbit,ref

def pack(src,dst):
    dst=Path(dst)
    dst.mkdir(parents=True,exist_ok=True)
    paths=sorted(Path(src).glob('part-*.bin'))
    need(len(paths)==118,'expected precisely 118 binary files')
    for f in paths:
        data=unpack(f)
        q=list(map(int,data.split(b'\n',1)[0].split()[3:]))
        need(len(q)==4 and all(0<=x<225 for x in q),'unexpected part header')
        name=dst/(cell(q[2])+'.bin.gz')
        blob=gzip.compress(data,compresslevel=2,mtime=0)
        if name.exists():need(unpack(name)==data,'file exists with different contents')
        else:name.write_bytes(blob)
    print('packed',len(paths),flush=True)

def one(path,exe=None):
    t=time.monotonic()
    data=unpack(path)
    if exe is None:
        v=Verify(data)
        history,end=v.run()
    else:
        result=subprocess.run([str(exe)],input=data,capture_output=True)
        need(result.returncode==0,'native rejection for '+path.name+' '+result.stderr.decode())
        line=result.stdout.decode().strip().split()
        need(line[0]=='PASS' and line[6:]==data.split(b'\n',1)[0].decode().split(),'wrong native check header')
        v=Verify(b'')
        v.nodes,v.exception,v.group,v.force,v.foul=map(int,line[1:6])
        end=int(line[7])
        history=' '.join(cell(int(s))for s in line[9:])
    return dict(history=history,end=end,sha256=hashlib.sha256(data).hexdigest(),
        file=path.name,bytes=path.stat().st_size,raw=len(data),nodes=v.nodes,
        explicit=v.exception,grouped=v.group,white=v.force,foul=v.foul,
        seconds=round(time.monotonic()-t,3))
def combine(rows,white,end):
    orbits,ref=symmetry(white)
    seen=set()
    answers={}
    for a in rows:
        q=a['history'].split()
        need(len(q)==4 and q[:2]==['H8',white] and a['end']==end,'wrong prefix or horizon')
        b,z=map(xy,q[2:])
        i=min(b,ref(b))
        need(i in orbits and i not in seen,'invalid or duplicate orbit')
        seen.add(i)
        for p in orbits[i]:
            reply=z if p==b else ref(z)
            need(reply not in (112,xy(white),p),'illegal White fourth')
            answers[cell(p)]=cell(reply)
    need(set(orbits)==seen and len(answers)==223,'incomplete coverage')
    return answers
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    p.add_argument('end',type=int)
    p.add_argument('--pack',metavar='DIR')
    p.add_argument('--opening',choices=['H9','G9'],default='H9')
    p.add_argument('--jobs',type=int,default=2)
    p.add_argument('--report',type=Path)
    p.add_argument('--native',type=Path,help='Path to compiled src/replay.cpp')
    p.add_argument('--compare',type=Path,help='Check every count and digest against this earlier report')
    a=p.parse_args()
    if a.pack:pack(a.pack,a.directory)
    files=sorted(a.directory.glob('*.bin.gz'))
    need(len(files)==118,'incomplete set of certificates')
    t=time.monotonic()
    rows=[]
    with ProcessPoolExecutor(max_workers=a.jobs)as pool:
        for row in pool.map(partial(one,exe=a.native),files):
            rows.append(row)
            if len(rows)%10==0:print('verified',len(rows),'of',len(files),'elapsed',round(time.monotonic()-t,1),flush=True)
    answers=combine(rows,a.opening,a.end)
    result=dict(white=a.opening,through=a.end,black_thirds=len(answers),subproofs=len(rows),
                white_fourth=answers,parts=rows,wall=round(time.monotonic()-t,3))
    for key in ['nodes','explicit','grouped','white','foul','raw','bytes']:result['sum_'+key]=sum(r[key]for r in rows)
    result['checker']=str(a.native) if a.native else 'check.py'
    if a.compare:
        before=json.loads(a.compare.read_text())
        need(before['white_fourth']==answers,'strategy mismatch')
        old={row['sha256']:row for row in before['parts']}
        need(len(old)==len(rows),'different number of checks')
        for row in rows:
            earlier=old[row['sha256']]
            for k,v in row.items():
                if k not in ('seconds','file','bytes'):need(earlier[k]==v,'mismatched '+k+' on '+row['file'])
        print('PASS cross-check of all counts and digests',flush=True)
    if a.report:a.report.write_text(json.dumps(result,indent=1,sort_keys=True)+'\n')
    print('PASS', {k:v for k,v in result.items() if k not in ('white_fourth','parts')})
if __name__=='__main__':main()

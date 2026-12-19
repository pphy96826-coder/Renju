"""Stream a solved White AND/OR plan, including transpositions, to the checker.

Intermediate joins have no independent proof status. Emit a root record only
after the independent replay of the complete, exact history has passed.
SPDX-License-Identifier: GPL-3.0-only
"""
import gzip, hashlib, json, tempfile
from split import Assembly
from join33 import read_partial, terminal_payload
from share_moves import transfer, ordered_even
from defense import header, raw, need, accept_blocks, encode
from check import cell

BLOCK=1<<18

def take(file,n):
    while n:
        data=file.read(min(n,BLOCK))
        need(data,'short proof block')
        n-=len(data)
        yield data

def mapped(h,first,q,end):
    _,_,z,body=header(transfer(raw(end,h,first),q,end))
    need(z[:-1]==q,'transformed root mismatch')
    return bytes((z[-1],))+body

def emit(g,plan,q,work):
    """Yield white move byte followed by proof payload, at actual q."""
    need(not plan.price and plan.possible,'open child')
    k=g.k(q);t=g.t
    if k in g.true:
        size,kind,h,info=g.true[k]
        if h!=q:g.counts['mapped']+=1
        if kind in ('saved','exchange'):
            if kind=='exchange':m,source,rec=info
            else:rec=info
            digest=hashlib.sha256()
            with gzip.open(rec['certificate'],'rb')as f:
                line=f.readline(256)
                need(line.endswith(b'\n'),'bad saved header')
                v,e,path,_=header(line)
                need(v==b'H35c'and e==t,'wrong saved horizon')
                start=f.read(16);digest.update(line+start)
                if kind=='exchange':
                    need(path==source,'wrong reassignment source')
                    _,_,path,first=header(ordered_even(line+start,h+(m,),t))
                    g.counts['reassigned']+=1
                else:first=start
                need(path[:-1]==h,'wrong saved history')
                yield mapped(path,first,q,t)
                seen=len(start)
                for data in iter(lambda:f.read(BLOCK),b''):
                    seen+=len(data)
                    digest.update(data)
                    yield data
                need(seen==size and digest.hexdigest()==rec['sha256'],'saved size or digest mismatch')
            return
        need(kind=='fragment','unexpected proof source')
        f,offset,n=info
        with gzip.open(f,'rb')as z:
            z.seek(offset);piece=z.read(min(17,n))
            need(len(piece)==min(17,n) and piece and piece[0]<225 and piece[0]not in h,'bad fragment')
            start=terminal_payload(h[:-1],t,h[-1],piece)
            yield mapped(h+(start[0],),start[1:],q,t)
            yield from take(z,n-len(piece))
        g.counts['fragment_reads']+=1
        return
    need(plan.kind=='join','expected a closed join')
    h,path,children=plan.source
    job=Assembly(h,t)
    # /tmp is a memory-backed volume on some hosts. Only one partial per
    # nesting level is opened, never a second copy of an entire subtree.
    job.spool=tempfile.TemporaryFile(dir=work)
    try:
        todo=read_partial(path,job)
        need(sorted(todo)==sorted(x[-1]for x in children) and
             len(children)==len(plan.parts)==len(set(todo)),'lost or duplicate child')
        missing={x[-1]:(x,p) for x,p in zip(children,plan.parts)}
        def raw_blocks():
            start,n=job.parts[-1]
            job.spool.seek(start)
            yield from take(job.spool,n)
            for b in job.todo:
                if b in missing:
                    x,p=missing[b]
                    need(x==h+(b,),'wrong child path')
                    yield from emit(g,p,x,work)
                else:
                    start,count=job.parts[b];job.spool.seek(start)
                    yield from take(job.spool,count)
        # An explicit plan can have an empty generic block. Rotation must
        # apply to the first bytes of the concatenated payload, irrespective
        # of which block supplied them. A truly empty terminal stays empty.
        blocks=raw_blocks();prefix=b'';tail=b''
        for block in blocks:
            cut=16-len(prefix)
            prefix+=block[:cut]
            if len(prefix)==16:
                tail=block[cut:]
                break
        yield mapped(h,prefix,q,t)
        if tail:yield tail
        yield from blocks
        g.counts['embedded']+=1
    finally:job.close()

def replay_plan(g,plan,q,judge,dest,log):
    need(not judge.cross and hasattr(g,'after_check') and not plan.price,
         'streaming requires an independent root checker')
    with tempfile.TemporaryFile(dir=dest)as spool:
        chunks=emit(g,plan,q,dest)
        first=next(chunks)
        need(first and first[0]<225 and first[0]not in q,'invalid root move')
        h=q+(first[0],)
        spool.write(first[1:])
        for data in chunks:spool.write(data)
        n=spool.tell();spool.seek(0)
        rec=dict(head=encode(q),reply=cell(h[-1]),through=g.t,restored=len(plan.parts),
                 spooled=True,split=plan.kind=='join',failures=[])
        rec=accept_blocks(rec,h,n,take(spool,n),judge,dest/'proofs')
    need(rec['result']=='SAFE' and rec['verified_nodes']>0 and rec['body_bytes']==n,'bad root replay')
    print(json.dumps(rec,separators=(',',':')),file=log,flush=True)
    print('checked',encode(h),rec['verified_nodes'],n,flush=True)
    g.known(q,rec);g.counts['joins']+=1
    g.after_check(rec)

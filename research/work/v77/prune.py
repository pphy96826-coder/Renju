"""Drop unreachable decisions, then require full proof verification separately."""
from verify77 import key,close
import sys,json,gzip,gc,time,os
from pathlib import Path
gc.disable()
def to_key(h,t,tag):
    p=bytes.fromhex(h)
    return key(p if t else p[:-1])
def run(path,dest):
    now=time.monotonic()
    doc=json.loads(gzip.decompress(path.read_bytes()))
    rows=doc.pop('proofs')
    table={to_key(h,t,tag):(t[-1][1] if t else 32+int(h[-2:],16)) for h,t,tag in rows}
    assert len(table)==len(rows)
    r=close(doc,table)
    doc['proofs']=[row for row in rows if table[to_key(*row)]<0]
    print('kept',len(doc['proofs']),'removed',r['unused'],time.monotonic()-now,flush=True)
    tmp=dest.with_suffix('.part')
    tmp.write_bytes(gzip.compress(json.dumps(doc,separators=(',',':')).encode(),3,mtime=0))
    tmp.replace(dest)
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))

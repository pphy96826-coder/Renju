"""One-time address-to-offset cache for a replayed Black attack index.
No moves are inferred from a cache hit. Read and compare the underlying row.
SPDX-License-Identifier: GPL-3.0-only
"""
import argparse,sqlite3,os,time,json,hashlib
from pathlib import Path
from attack_keys import address
from check import cell
from defense import need
COORD={cell(i):i for i in range(225)}
def decode(row):
    r=json.loads(row)
    return tuple(map(COORD.__getitem__,r['head'].split())),COORD[r['attack']],r['token'],r['through']

def create(path):
    src=path/'index.jsonl';dest=path/'offsets.db'
    temporary=path/('offsets-'+str(os.getpid())+'.building')
    need(not temporary.exists()and not dest.exists(),'index exists')
    count=0;offset=0;h=hashlib.sha256();start=time.monotonic()
    db=sqlite3.connect(temporary)
    try:
        for key,value in [('journal_mode','OFF'),('synchronous','OFF'),('temp_store','MEMORY'),('cache_size','-900000')]:
            db.execute('PRAGMA '+key+'='+value)
        db.executescript('CREATE TABLE cards(k BLOB PRIMARY KEY, pos INTEGER) WITHOUT ROWID;CREATE TABLE meta(size INTEGER,sha TEXT);')
        with src.open('rb')as f:
            buf=[]
            for line in f:
                q,_,_,_=decode(line)
                h.update(line)
                buf.append((address(q),offset));offset+=len(line);count+=1
                if len(buf)==10000:
                    db.executemany('INSERT INTO cards VALUES (?,?)',buf);buf.clear()
                    if count%500000==0:print('indexed',count,round(time.monotonic()-start,2),flush=True)
            if buf:db.executemany('INSERT INTO cards VALUES (?,?)',buf)
        db.execute('INSERT INTO meta VALUES (?,?)',(offset,h.hexdigest()));db.commit()
    finally:db.close()
    need(offset==src.stat().st_size,'source changed')
    temporary.replace(dest)
    print('indexed',count,offset,h.hexdigest(),round(time.monotonic()-start,2),flush=True)

class Lookup:
    def __init__(self,folder):
        self.db=sqlite3.connect((folder/'offsets.db').resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
        self.db.execute('PRAGMA mmap_size=900000000')
        self.src=(folder/'index.jsonl').open('rb')
        size,self.sha=self.db.execute('SELECT size,sha FROM meta').fetchone()
        need(size==os.fstat(self.src.fileno()).st_size,'different index size')
    def get(self,k):
        row=self.db.execute('SELECT pos FROM cards WHERE k=?',(k,)).fetchone()
        if row is None:return None
        self.src.seek(row[0]);v=decode(self.src.readline())
        need(address(v[0])==k,'stale address cache')
        return v
    def close(self):
        self.src.close();self.db.close()
    def __enter__(self):return self
    def __exit__(self,*args):self.close()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('graph',type=Path)
    create(p.parse_args().graph)

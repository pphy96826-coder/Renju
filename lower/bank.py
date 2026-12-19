"""Verified proof library and advisory-only move history.
SQLite WAL coordinates writers. Workers memory-map an immutable snapshot
for each batch. Bank hits always embed the full proof in the new witness.
SPDX-License-Identifier: GPL-3.0-only
"""
import argparse, sqlite3, time, gzip, json, os, struct, tempfile
from pathlib import Path
from check import need, symmetry, unpack
from defense import Replay, digest, header, raw, parsed, atomic
from harvest import legal

def canonical(q,k):
    # Exact colour sets plus the remaining Black turns, never just a hash.
    return bytes((k,))+min(bytes(sorted(symmetry(p,t)for p in q[::2])+
                                sorted(symmetry(p,t)for p in q[1::2]))for t in range(8))
class Bank:
    def __init__(self,p):
        self.path=Path(p)
        self.path.parent.mkdir(exist_ok=True,parents=True)
        self.db=sqlite3.connect(self.path,timeout=60)
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS verified_v1(
          key BLOB PRIMARY KEY, hash TEXT NOT NULL, stem BLOB NOT NULL,
          k INTEGER NOT NULL, length INTEGER NOT NULL, proof BLOB NOT NULL);
        CREATE TABLE IF NOT EXISTS votes_v1(
          stem BLOB NOT NULL, k INTEGER NOT NULL, move INTEGER NOT NULL,
          plus INTEGER NOT NULL, minus INTEGER NOT NULL, PRIMARY KEY(stem,k,move));
        """)
    def __enter__(self):return self
    def __exit__(self,*exc):
        if exc[0]:self.db.rollback()
        else:self.db.commit()
        self.db.close()
    def vote(self,q,k,w,good):
        if not (q and len(q)%2 and 0<=w<225 and w not in q and 1<=k and len(q)+2*k<=35):return
        self.db.execute("""INSERT INTO votes_v1 VALUES(?,?,?,?,?) ON CONFLICT(stem,k,move)
            DO UPDATE SET plus=plus+excluded.plus, minus=minus+excluded.minus""",
            (bytes(q),k,w,int(good),int(not good)))
    def delay(self,row):
        k,w,*q=map(int,row.split())
        if 0<=w<225 and legal(q):self.vote(q,k,w,False)
    def add(self,data,verify):
        tag,end,q,body=header(data)
        if tag not in (b'H35b',b'H35c'):return False
        k=(end-len(q)+1)//2
        if k<4 or not body or body[0]==250:return False
        ident=canonical(q,k)
        cost=self.db.execute('SELECT length FROM verified_v1 WHERE key=?',(ident,)).fetchone()
        if cost is not None and cost[0]<=len(body):return False
        # H35b is the same grammar without the new optional reductions.
        # Recheck under the exact dialect used when the payload is embedded.
        current=raw(end,q,body)
        verify.check(current,q,end)
        self.db.execute("""INSERT INTO verified_v1 VALUES(?,?,?,?,?,?) ON CONFLICT(key)
            DO UPDATE SET hash=excluded.hash, stem=excluded.stem, length=excluded.length,
            proof=excluded.proof WHERE excluded.length<length""",
            (ident,digest(current),bytes(q),k,len(body),gzip.compress(body,compresslevel=1,mtime=0)))
        self.vote(q[:-1],k,q[-1],True)
        return True
    def save(self,dest,verify=None):
        """Never replace an inode under a reader. Check data before indexing."""
        dest=Path(dest);dest.parent.mkdir(exist_ok=True,parents=True)
        self.db.commit()
        n=total=0
        with tempfile.NamedTemporaryFile(dir=dest.parent,delete=False)as out:
            p=Path(out.name)
            try:
                out.write(b'H35LIB01')
                for key,sha,stem,k,size,zipped in self.db.execute('SELECT * FROM verified_v1 ORDER BY key'):
                    body=gzip.decompress(zipped);d=raw(len(stem)+2*k-1,stem,body)
                    need(len(body)==size and digest(d)==sha and canonical(stem,k)==key,'library corruption')
                    if verify is not None:verify.check(d,stem)
                    out.write(struct.pack('<BBI',k,len(stem),size));out.write(stem);out.write(body)
                    n+=1;total+=size
                out.flush();os.fsync(out.fileno())
            except BaseException:p.unlink(missing_ok=True);raise
        p.replace(dest)
        votes=[]
        # Repeated deferrals can alter priority. They never rule out a move.
        for s,k,w,good,bad in self.db.execute('SELECT * FROM votes_v1 ORDER BY plus-minus,stem,k,move'):
            if bad<2 and not good:continue
            sign=1 if good>0 else -1
            votes.append(' '.join(map(str,(k,sign,w,*s)))+'\n')
        atomic(dest.with_suffix('.advice'),''.join(votes).encode())
        return dict(records=n,bytes=total,recommendations=len(votes))

def indexed(folder,path):
    source=None
    for line in Path(path).read_text().splitlines():
        row=json.loads(line);file=row['file']
        need(Path(file).name==file,'invalid filename')
        if source!=file:
            source=file;tag,t,q,body=header(unpack(Path(folder)/file))
            need(tag in (b'H35b',b'H35c'),'use the current dialect')
        start,stop=row['start'],row['stop']
        prefix=parsed(row['head'])
        need(t==row['through'] and prefix[:len(q)]==q and 0<=start<=stop<=len(body),'wrong indexed range')
        yield raw(t,prefix,body[start:stop])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('db',type=Path)
    p.add_argument('dest',type=Path)
    p.add_argument('--index',type=Path)
    p.add_argument('--folder',type=Path,default=Path('cert/H9-25'))
    p.add_argument('--import-proofs',type=Path,nargs='+')
    p.add_argument('--cross',action='store_true')
    p.add_argument('--audit',action='store_true')
    args=p.parse_args()
    count=0;seen=0
    with Replay(cross=args.cross)as replay, Bank(args.db)as cache:
        if args.index:
            for d in indexed(args.folder,args.index):
                count+=cache.add(d,replay);seen+=1
        if args.import_proofs:
            for f in args.import_proofs:
                count+=cache.add(unpack(f),replay);seen+=1
        print(json.dumps(dict(input=seen,added=count,**cache.save(args.dest,replay if args.audit else None))))
if __name__=='__main__':main()

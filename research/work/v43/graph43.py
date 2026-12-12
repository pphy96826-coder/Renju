"""Content addressed, scoped Renju proof DAG. Only replayable positive proofs are shared."""
from pathlib import Path
import hashlib,sqlite3,os,time,json,sys,collections,zlib,tempfile,contextlib
from types import SimpleNamespace
sys.path.insert(0,str(Path.cwd()))
import source_h8_rapfi_width_v21 as V
import source_h8_rapfi_cert_v20 as N
from positions import MAPS
from stage import board,co,moves,check_action,Referee
from focus_v1 import seq
from source_h8_width_guard_v24 import scoped_room
from source_h8_verify_v5 import ask_many
Y=V.W/'graph-v43'
X=V.W/'advance-v41'
T=V.W/'coverage-v40'
sys.path[0:0]=[str(X/'src'),str(T/'src')]
from coverage import require,atomic,scope,GATE
from focus import required
import transfer,finish,ledger
from recover import RecoveryNative
ROOTS=('7061','7060','7052','7051')
CAPS=(35,39,43,49)
WIDTHS=(2,4,8,16,32,64,128,225)
def js(z):return json.dumps(z,separators=(',',':'),sort_keys=True,ensure_ascii=False)
def sha(b):return hashlib.sha256(b).digest()
def bits(it):return sum(1<<m for m in set(it))
def mask(x):return x.to_bytes(32,'little')
def integer(x):return int.from_bytes(x,'little')
def points(n):
    while n:
        t=n&-n;yield t.bit_length()-1;n^=t
def read(p):return json.loads(p.read_text())
def room():
    return scoped_room() and not (Y/'STOP').exists()
def spec(width,cap):
    require(width in WIDTHS and cap in CAPS,'profile')
    return dict(scope=scope(),rule='Renju/black-forbidden/15x15/no-pass',black='pu-author-main-fixed-v36',
        area='square3_line4',mode='ranked',policy=V.POLICY,width=width,cap=cap,format=43,
        verifier=sha(Path(V.__file__).read_bytes()).hex())
def canonical(p):return min(board(p.translate(t)) for t in MAPS)
def verify(r,p,g,width,ranks,pins,cap):
    require(V.valid(p) and len(p)%2==0 and len(p)<cap,'invalid proof root')
    n=V.verify_phase(r,g,p,width,ranks,pins,max_ply=cap)
    require(n==len(g['nodes']),'unreachable node')
    return n
SCHEMA="""
CREATE TABLE IF NOT EXISTS profile(id BLOB PRIMARY KEY, spec TEXT NOT NULL) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS position(id BLOB PRIMARY KEY, board BLOB NOT NULL, orbit BLOB NOT NULL,
 black BLOB NOT NULL, white BLOB NOT NULL, turn INTEGER NOT NULL, sample BLOB NOT NULL) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS orbit_idx ON position(orbit);
CREATE TABLE IF NOT EXISTS witness(id BLOB PRIMARY KEY, profile BLOB NOT NULL, pos BLOB NOT NULL,
 move INTEGER, kind TEXT NOT NULL, data BLOB NOT NULL, distance INTEGER NOT NULL, size INTEGER NOT NULL,
 source TEXT NOT NULL, verified INTEGER NOT NULL, FOREIGN KEY(pos) REFERENCES position(id)) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS by_position ON witness(profile,pos,distance,size);
CREATE INDEX IF NOT EXISTS by_board ON witness(pos,profile);
CREATE TABLE IF NOT EXISTS edge(parent BLOB,white INTEGER,child BLOB, PRIMARY KEY(parent,white),
 FOREIGN KEY(parent) REFERENCES witness(id), FOREIGN KEY(child) REFERENCES witness(id)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS metadata(profile BLOB,pos BLOB,remaining INTEGER,pn INTEGER,dn INTEGER,
 state TEXT,effort INTEGER,stamp REAL, PRIMARY KEY(profile,pos)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS coverage(profile BLOB,pos BLOB,ord BLOB,covered BLOB,missing BLOB,
 witness BLOB,PRIMARY KEY(profile,pos,ord,witness)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS zone(profile BLOB,pos BLOB,inside BLOB,outside BLOB,exclude BLOB,hits BLOB,
 missing BLOB,lines BLOB,stamp REAL,PRIMARY KEY(profile,pos)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS task(profile BLOB,path BLOB,priority REAL,status TEXT,owner TEXT,expiry REAL,attempts INTEGER,
 result BLOB,last TEXT,PRIMARY KEY(profile,path)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS hint(profile BLOB,pos BLOB,move INTEGER,cost REAL,pn INTEGER,dn INTEGER,
 detail TEXT,PRIMARY KEY(profile,pos,move)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS backlog(profile BLOB, pos BLOB, path BLOB, status TEXT, PRIMARY KEY(profile,pos)) WITHOUT ROWID;
"""
def position(p):
    k=board(p)
    return (sha(k),k,canonical(p),mask(bits(p[::2])),mask(bits(p[1::2])),len(p)%2,p)
def capdist(r,p,z,cap):
    if 'terminal' in z:return 1
    if 'vcf' in z:
        a=z['vcf']
        # A valid n-attack VCF wins by 2n+1 at the latest, or two plies sooner.
        return min(cap-len(p),2*len(a)+1)
    return cap-len(p)
class Graph:
    def __init__(self,width=4,cap=35,path=None):
        self.path=Path(path or Y/'graph.sqlite3')
        self.width=width;self.cap=cap;self.spec=spec(width,cap)
        self.id=sha(js(self.spec).encode())
        self.db=sqlite3.connect(str(self.path),timeout=25,isolation_level=None)
        self.db.execute('PRAGMA busy_timeout=25000')
        self.db.execute('PRAGMA foreign_keys=ON')
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.execute('PRAGMA synchronous=FULL')
        self.db.execute('PRAGMA cache_size=-12288')
        self.db.execute('PRAGMA max_page_count=196608')
        self.db.executescript(SCHEMA)
        self.db.execute('INSERT OR IGNORE INTO profile VALUES(?,?)',(self.id,js(self.spec)))
        self.pins=V.proof_pins(True)
    @contextlib.contextmanager
    def transaction(self):
        require(room(),'STOP or disk')
        self.db.execute('BEGIN IMMEDIATE')
        try:yield self.db
        except BaseException:self.db.rollback();raise
        else:self.db.commit()
    def close(self):self.db.close()
    def put(self,r,p,g,ranks,source,queue=True):
        verify(r,p,g,self.width,ranks,self.pins,self.cap)
        records={};links=[];pos={};meta={};covers=[];pending={}
        def reg(q):
            key=sha(board(q))
            if key not in pos:pos[key]=position(q)
            return key
        def walk(q,i):
            if i in records:return records[i][0],records[i][6],records[i][7]
            z=g['nodes'][i];k=reg(q);b=V.rootmove(z)
            if 'white' in z:
                a=q+bytes([b]);ak=reg(a)
                children={m:walk(a+bytes([m]),z['white'][str(m)]) for m in z['order']}
                data=dict(black=b,order=z['order'],children={str(w):h.hex() for w,(h,_,_) in children.items()})
                kind='and';dist=2+max(v[1] for v in children.values());size=1+sum(v[2] for v in children.values())
                if queue:pending[ak]=(self.id,ak,a,'ready')
            else:
                kind=next(k for k in ('vcf','terminal','full') if k in z)
                data=z;dist=capdist(r,q,z,self.cap);size=1
            require(len(q)+dist<=self.cap,'distance')
            raw=js(data).encode();hid=sha(self.id+k+raw)
            if kind=='and':
                links.extend((hid,w,line[0]) for w,line in children.items())
                covers.append((self.id,ak,bytes(z['order']),mask(bits(z['order'])),mask(0),hid))
            records[i]=(hid,self.id,k,b,kind,raw,dist,min(size,2**60),source,1)
            meta[k]=(self.id,k,self.cap-len(q),0,1000000000,'verified',1,time.time())
            return hid,dist,size
        result=walk(p,0)[0]
        with self.transaction() as db:
            db.executemany('INSERT OR IGNORE INTO position VALUES(?,?,?,?,?,?,?)',pos.values())
            db.executemany('INSERT OR IGNORE INTO witness VALUES(?,?,?,?,?,?,?,?,?,?)',records.values())
            db.executemany('INSERT OR IGNORE INTO edge VALUES(?,?,?)',links)
            db.executemany('INSERT OR IGNORE INTO coverage VALUES(?,?,?,?,?,?)',covers)
            db.executemany('INSERT OR REPLACE INTO metadata VALUES(?,?,?,?,?,?,?,?)',meta.values())
            db.executemany('INSERT OR IGNORE INTO backlog VALUES(?,?,?,?)',pending.values())
        return result
    def unpack(self,h,p):
        nodes=[];seen={}
        def walk(i,q):
            pid=sha(board(q))
            if i in seen:
                require(seen[i][1]==pid,'inconsistent transposition')
                return seen[i][0]
            rec=self.db.execute('SELECT profile,pos,kind,data FROM witness WHERE id=? AND verified=1',(i,)).fetchone()
            require(rec and rec[0]==self.id and rec[1]==pid and sha(self.id+pid+rec[3])==i,'profile or hash mismatch')
            z=json.loads(rec[3]);j=len(nodes);nodes.append(None);seen[i]=(j,pid)
            if rec[2]=='and':
                edges={str(m):ref.hex() for m,ref in self.db.execute('SELECT white,child FROM edge WHERE parent=?',(i,))}
                require(z['children']==edges,'missing edge')
                b=z['black'];order=z['order']
                z=dict(black=b,order=order,white={str(m):walk(bytes.fromhex(edges[str(m)]),q+bytes([b,m])) for m in order})
            nodes[j]=z;return j
        walk(h,p)
        return dict(path=list(p),nodes=nodes)
    def options(self,p,n=4):
        return self.db.execute('SELECT id,move,distance,size FROM witness WHERE profile=? AND pos=? AND verified=1 ORDER BY distance,size LIMIT ?',(self.id,sha(board(p)),n)).fetchall()
    def fetch(self,r,p,ranks,rotations=True,accept_extensions=False):
        for h,_,_,_ in self.options(p):
            g=self.unpack(h,p)
            patch={}
            if accept_extensions:
                for k,order in required(V,g).items():
                    old=ranks.get(k,[])
                    if len(old)<len(order) and order[:len(old)]==old:patch[k]=order
            try:verify(r,p,g,self.width,collections.ChainMap(patch,ranks),self.pins,self.cap)
            except ValueError:continue
            ranks.update(patch)
            return V.from_json(g),'exact'
        if rotations:
            k=canonical(p)
            for h,q in self.db.execute('SELECT w.id,p.sample FROM position p JOIN witness w ON w.pos=p.id WHERE p.orbit=? AND w.profile=? AND w.verified=1 ORDER BY w.size LIMIT 8',(k,self.id)):
                if board(q)==board(p):continue
                source=self.unpack(h,q)
                for t in MAPS[1:]:
                    if board(q.translate(t))!=board(p):continue
                    g=rotate(source,t,p,ranks)
                    if g is None:continue
                    try:verify(r,p,g,self.width,ranks,self.pins,self.cap)
                    except ValueError:continue
                    return V.from_json(g),'symmetry'
        return None,None
    def set_zone(self,a,inside,outside,exclude,groups):
        require(len(a)%2==1 and not inside&outside,'domain')
        available=((1<<225)-1)^bits(a)
        require((inside|outside|exclude)==available and not (inside|outside)&exclude,'zone partition')
        hit=0
        for line,m in groups:
            require(line and m and not m&hit and not m&~(inside|outside),'zone overlap')
            hit|=m
        row=position(a);ak=row[0]
        with self.transaction() as db:
            db.execute('INSERT OR IGNORE INTO position VALUES(?,?,?,?,?,?,?)',row)
            db.execute('INSERT OR REPLACE INTO zone VALUES(?,?,?,?,?,?,?,?,?)',(self.id,ak,mask(inside),mask(outside),mask(exclude),mask(hit),mask((inside|outside)^hit),zlib.compress(js([(list(t),hex(m)) for t,m in groups]).encode()),time.time()))
            db.execute("UPDATE backlog SET status='done' WHERE profile=? AND pos=?",(self.id,ak))
    def zone(self,a):
        row=self.db.execute('SELECT lines FROM zone WHERE profile=? AND pos=?',(self.id,sha(board(a)))).fetchone()
        return [] if not row else [(tuple(t),int(m,16)) for t,m in json.loads(zlib.decompress(row[0]))]
    def summary(self):
        return {t:self.db.execute('SELECT count(*) FROM '+t+' WHERE profile=?',(self.id,)).fetchone()[0] for t in ('witness','metadata','coverage','zone','task','hint','backlog')}

def rotate(source,table,p,ranks):
    nodes=[]
    for z in source['nodes']:
        if 'full' in z:return
        if 'vcf' in z:nodes.append(dict(vcf=[table[m] for m in z['vcf']]))
        elif 'terminal' in z:nodes.append(dict(black=table[z['black']],terminal=z['terminal']))
        else:nodes.append(dict(black=table[z['black']],order=[table[w] for w in z['order']],white={str(table[int(w)]):i for w,i in z['white'].items()}))
    seen=set()
    def visit(q,i):
        if i in seen:return True
        seen.add(i);node=nodes[i]
        if 'white' not in node:return True
        a=q+bytes([node['black']])
        expected=ranks.get(board(a).hex(),[])[:len(node['order'])]
        if set(expected)!=set(node['order']):return False
        node['order']=list(expected)
        return all(visit(a+bytes([w]),node['white'][str(w)]) for w in expected)
    if visit(p,0):return dict(path=list(p),nodes=nodes)


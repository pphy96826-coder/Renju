"""Materialize verified positive additions only. Do not reinterpret unclassified replies."""
from region44 import *
import region44,zlib
from coverage import admissible
def merge():
    ref=Referee();db=Graph();stats=collections.Counter();result=[]
    try:
        info=read(D/'region.json')
        require(info['source']==sha(Path(region44.__file__).read_bytes()).hex(),'source')
        require(info['snapshot']==sha((Y/'end-5'/'snapshot.sqlite3').read_bytes()).hex(),'snapshot')
        prepared=[]
        for a,exclude,hit,gap,groups in samples():
            if not gap:continue
            add=[];added=0
            for line,mask0 in groups:
                m=family(a,line,gap^added,35,db.pins)
                if not m:continue
                for v in points(m):
                    q=a+bytes([v])
                    require(admissible(q,line,db.pins) and ref.ask(q,lines=[line]).get('vcf')==line and V.vcf_within(ref,q,line,35),'not confirmed')
                add.append([line,hex(m)]);added|=m
            if not added:continue
            require(added&gap==added,'not a gap')
            prepared.append((a,exclude,hit,gap,add,added))
        require(sum(row[-1].bit_count() for row in prepared)==info['stats']['extra'],'mismatch')
        with db.transaction() as con:
            for a,exclude,old_hit,old_gap,add,added in prepared:
                k=sha(board(a))
                row=con.execute('select exclude,hits,missing,lines from zone where profile=? and pos=?',(db.id,k)).fetchone()
                require(row is not None and integer(row[0])==exclude,'scope')
                hit,gap=integer(row[1]),integer(row[2]);lines=json.loads(zlib.decompress(row[3]))
                require(hit&old_hit==old_hit and hit|gap==old_hit|old_gap and not hit&gap,'prior changed')
                new=added&gap
                if not new:continue
                result.append(dict(path=seq(a),new=hex(new),groups=add))
                for line,group in add:
                    m=new&int(group,16)
                    if m:lines.append([line,hex(m)])
                joined=0
                for line,group in lines:
                    m=int(group,16);require(not joined&m,'overlap');joined|=m
                require(joined==hit|new,'incomplete')
                con.execute('update zone set hits=?,missing=?,lines=?,stamp=? where profile=? and pos=?',
                    (mask(joined),mask(gap^new),zlib.compress(js(lines).encode()),time.time(),db.id,k))
                stats.update(replies=new.bit_count(),boards=1,completed=int(new==gap))
        atomic(D/'merged.json',dict(stats=dict(stats),additions=result))
        print('MERGED',dict(stats))
    finally:db.close();ref.close()
if __name__=='__main__':
    with (Y/'zones.lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        require(ok() and not (D/'merged.json').exists(),'stopped or done')
        merge()

"""Rebuild live graph from immutable receipts, snapshots and v40/42 archives."""
from graph43 import *
import gzip,multiprocessing as mp,fcntl
from coverage import roots
def ingest(h):
    r=Referee();db=Graph();z=read(V.RUN/(h+'-progress.json'))
    require(z['width']==4 and z['max_ply']==35 and z['policy']==V.POLICY,'snapshot')
    ranks=z['ranks'];cnt=collections.Counter()
    def add(g,tag):
        p=bytes(g['path']);require(p.startswith(bytes.fromhex(h)),'wrong root')
        if db.options(p):cnt['known']+=1;return
        try:db.put(r,p,g,ranks,tag)
        except ValueError as e:
            if 'rank' in str(e) or 'width' in str(e):cnt['rank_skipped']+=1;return
            raise
        cnt[tag]+=1
    try:
        for tag in ['shallow','partials']:
            for g in sorted(z[tag].values(),key=lambda g:len(g['path'])):add(g,tag)
        f=V.RUN/'backward-v27'/(h+'.json')
        if f.exists():
            d=read(f)
            if d['width']==4:
                for g in d['entries'].values():add(g,'reverse')
        for f in sorted(X.glob('saved-'+h+'-*.json.gz')):
            raw=f.read_bytes()
            require(sha(raw).hex()==f.name[:-8].split('-')[-1],'digest')
            for g in json.loads(gzip.decompress(raw))['graphs'].values():add(g,'saved')
        raw=(X/('library-'+h+'.json.gz')).read_bytes()
        require(sha(raw).hex()==read(X/('library-'+h+'.json'))['sha256'],'library')
        for g,_ in sorted(json.loads(gzip.decompress(raw))['pool'].values(),key=lambda row:len(row[0]['path'])):add(g,'library')
        obj=read(T/('seeds-'+h+'.json'))
        require(obj['scope']==scope() and obj['root']==h and obj['width']==4,'seeds')
        for k,row in sorted(obj['edges'].items(),key=lambda kv:len(kv[1]['p'])):
            p=bytes.fromhex(row['p'])
            if db.options(p):cnt['known']+=1;continue
            try:t=transfer.decode(V,obj['edges'],p,ranks)
            except ValueError:cnt['rank_skipped']+=1;continue
            add(V.plan_json(p,t),'seed')
        print('IMPORTED',h,cnt,flush=True)
        atomic(Y/('import-'+h+'.json'),dict(cnt))
    finally:r.close();db.close()
def legacy():
    r=Referee();g=Graph(2,35)
    try:
        for p,obj in roots(r):g.put(r,p,obj['graph'],obj['ranks'],'verified-width2',False)
        raw=(T/'extended.json').read_bytes()
        require(read(T/'verified.json')['sha256']==sha(raw).hex(),'bad bitmap')
        doc=json.loads(raw);require(doc['scope']==scope(),'rules')
        for row in doc['rows']:
            a=bytes.fromhex(row['path'])
            g.set_zone(a,int(row['inside'],16),int(row['outside'],16),bits(row['order']),[(t,int(m,16)) for t,m in row['hits']])
        print('WIDTH2',g.summary(),flush=True)
    finally:r.close();g.close()
if __name__=='__main__':
    with (Y/'ingest.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        with mp.get_context('fork').Pool(5) as pool:
            first=pool.apply_async(legacy)
            pool.map(ingest,ROOTS);first.get()
        g=Graph();print('WIDTH4',g.summary(),flush=True);g.close()

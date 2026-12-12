"""Seal the rank state and the exact graph at the successful end of one bounded search."""
from next47 import *
import status47
def main():
    with (V.L.W/'supervisor.lock').open('a+') as supervisor,(V.L.W/'run.lock').open('a+') as driver:
        for lock in (supervisor,driver):fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        z=status47.status()
        require(not z['errors'] and z['state']=='paused' and not z['active'] and z['round']==11,'not paused')
        summary=read(R11/'completed.json')
        require(summary==read(Y/'round-11.json') and not summary['after']['error'],'bad checkpoint')
        require(sum(row['ranks'] for row in z['roots'].values())==summary['after']['ranks'],'counts')
        end=HOME47/'end-11';end.mkdir(exist_ok=True)
        dest=end/'checkpoint'
        if not dest.exists():snapshot(dest)
        for key,digest in read(dest/'hashes.json').items():require(sha((dest/key).read_bytes()).hex()==digest,'hash')
        atomic(end/'audit.json',z)
        source=IndexedGraph()
        try:
            if not (end/'graph.sqlite3').exists():
                db=sqlite3.connect(end/'backup.tmp')
                try:
                    source.db.backup(db);db.execute('PRAGMA journal_mode=DELETE')
                    require(db.execute('pragma integrity_check').fetchone()==('ok',),'snapshot')
                finally:db.close()
                (end/'backup.tmp').replace(end/'graph.sqlite3')
        finally:source.close()
        print('OK',z['utc'],summary['after']['ranks'],summary['after']['plans'])
if __name__=='__main__':main()


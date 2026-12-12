"""Stream the committed certificate set. Exit 3 after the last snapshot, 4 on no change."""
import fcntl,hashlib,io,json,sys,tarfile
from pathlib import Path
def digest(data):
    return hashlib.sha256(data).hexdigest()
def send(previous):
    with open('schedule.lock','rb') as schedule, open('commit.lock','rb') as commit:
        try:
            fcntl.flock(schedule, fcntl.LOCK_SH|fcntl.LOCK_NB)
            idle=True
        except BlockingIOError:
            idle=False
        fcntl.flock(commit, fcntl.LOCK_SH)
        status=Path('status.json').read_bytes()
        if not idle and previous==digest(status):return 4
        manifest=json.loads(status)
        files={'status.json':status,'ranks.json':Path('ranks.json').read_bytes()}
        if digest(files['ranks.json'])!=manifest['sha']:raise ValueError('rank snapshot changed')
        for h in manifest['claims']:
            if bytes.fromhex(h).hex()!=h:raise ValueError('bad path')
            for name in ('claims','markers'):
                p=Path(name)/(h+'.json')
                if name=='claims' or p.exists():files[str(p)]=p.read_bytes()
    with tarfile.open(mode='w|gz',fileobj=sys.stdout.buffer) as tar:
        for name,data in files.items():
            item=tarfile.TarInfo(name)
            item.size=len(data)
            tar.addfile(item,io.BytesIO(data))
    return 3 if idle else 0
if __name__=='__main__':sys.exit(send(sys.argv[1]))

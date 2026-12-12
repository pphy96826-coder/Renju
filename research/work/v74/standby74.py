"""Keep the signed width-eight run resident when no more proof work is ready."""
import os, time

def listen(E,root,idx,live,store,sleep=time.sleep):
    R=E.R
    status=root/'status.json'
    wake=root/'WAKE'
    flag=root/'standby.json'
    def version():
        st=status.stat()
        return st.st_ino,st.st_size,st.st_mtime_ns
    frozen=version()
    last=None
    try:
        while live():
            if wake.exists() or frozen!=version():
                wake.unlink(missing_ok=True)
                print('POOL_RECHECK',idx,flush=True)
                return True
            for c,p in list(R.pool.items()):
                if not p.is_alive():
                    E.ext.discard(c)
                    E.tail.pop(c,None);E.ahead.pop(c,None)
                    p.join(0);R.pool.pop(c);c.close()
            E.grow()
            for c in list(E.tail):
                if not c.poll(0):continue
                _,task=E.tail[c]
                try:
                    s,z=c.recv()
                    if s!='ok' or z[0]!=task[0].hex():
                        print('STALE_SPARE',idx,task[0].hex(),flush=True)
                except (EOFError,OSError):
                    continue
                if c in E.ahead:E.tail[c]=E.ahead.pop(c)
                else:E.tail.pop(c)
            current=sorted(p.pid for p in R.pool.values()),len(E.tail)+len(E.ahead)
            if current!=last:
                store(flag,dict(pid=os.getpid(),wave=idx,workers=current[0],draining=current[1],time=time.time()))
                print('POOL_STANDBY',idx,len(R.pool),'draining',current[1],flush=True)
                last=current
            sleep(1 if E.tail else 10)
        return False
    finally:
        flag.unlink(missing_ok=True)

def park(args):
    import elastic74 as E,commit74
    from drive74 import D74,live74,atomic
    commit74.finish(args[0],args[1])
    return listen(E,D74,args[-1],live74,atomic)

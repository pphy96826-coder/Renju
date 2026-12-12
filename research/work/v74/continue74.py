"""Continue the active in-memory run through all remaining obligations."""
from drive74 import *
import drive74,rapid74,elastic74,commit74
def run_until_complete(args,jobs):
    f,qs,book,counter,alt,i=args
    while jobs:
        if not live74():
            print('SUSPENDED',i,'stop file or headroom',flush=True)
            return []
        folder=D74/('wave%03d'%i)
        if not (folder/'complete.json').exists():drive74.rapidbatch(folder,jobs,46)
        absorb74(f,book,counter,folder)
        print('ROUND',i,len(f.trees),len(book),flush=True)
        i+=1
        folder=D74/('wave%03d'%i)
        if (folder/'jobs.json').is_file():
            jobs=[(bytes.fromhex(h),t)for h,t in read(folder/'jobs.json')]
        else:
            jobs=drive74.plan(f,qs,book,counter,alt,i)
    commit74.finish(f,qs)
    return []

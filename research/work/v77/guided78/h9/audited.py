"""Recheck the three White 8 branches on the destination board for G7."""
import hashlib
from compact import *

def report_patch():
    rows=[];audit={}
    for name in ['J7','G10','K11']:
        filename='active'+name+'.json.gz'
        path=BASE/filename
        data=read(path)
        need(len(data)==1,'single decision expected')
        h,t,_=data[0];q=start('G7 J10 I8 I10 '+name)
        need(q.hex()==h,'bad physical path')
        info={'path':seq(q),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
              'first':cell(t[-1][0]),'depth':t[-1][1],'total_bound':len(q)+t[-1][1],
              'compact_rows':len(t),'nodes_after_cut':check(h,t)}
        audit[name]=info
        print(name,info,flush=True)
        rows+=data
    dump(BASE/'h9mirror.json.gz',rows)
    dump(BASE/'h9mirror.audit.json',audit)
if __name__=='__main__':report_patch()

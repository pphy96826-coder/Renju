"""Per-wave headroom check for the shared A800 host.
No root settings, background resource service or changes to other jobs.
SPDX-License-Identifier: GPL-3.0-only
"""
from pathlib import Path
import shutil
GIB=1<<30

def limits(jobs,avail,capacity,full10,full60,room,reserve):
    # A severe host-wide stall is a reason to checkpoint even if free
    # memory appears high. Do not change the set of proof obligations.
    if room<reserve+3*GIB or avail<capacity/8 or full10>=5 or full60>=2:
        return 0,False
    if avail<capacity/4 or full10>=1 or full60>=0.5:
        return max(1,jobs//3),False
    if avail<capacity*3/8 or full10>=0.1 or full60>=0.08:
        return max(1,jobs//2),False
    return jobs,room>reserve+80*GIB

def safe_jobs(jobs,reserve):
    fields={x.split(':')[0]:int(x.split()[1])*1024 for x in Path('/proc/meminfo').read_text().splitlines()
            if x.startswith(('MemTotal:','MemAvailable:'))}
    full=next(x for x in Path('/proc/pressure/memory').read_text().splitlines()if x.startswith('full '))
    psi={k:float(v)for k,v in (p.split('=')for p in full.split()[1:])}
    return limits(jobs,fields['MemAvailable'],fields['MemTotal'],psi['avg10'],psi['avg60'],
                  shutil.disk_usage('.').free,reserve)

if __name__=='__main__':
    f=lambda a=570,t=0,m=0,r=122:limits(90,a*GIB,1008*GIB,t,m,r*GIB,60*GIB)
    assert f()==(90,False) and f(r=145)==(90,True)
    assert f(a=84)==(0,False) and f(t=5)==(0,False) and f(m=2)==(0,False)
    assert f(r=61)==(0,False) and f(a=201)==(30,False) and f(t=.15)==(45,False)
    assert f(a=378)==(90,False)
    print('headroom tests ok',safe_jobs(89,62000000000))

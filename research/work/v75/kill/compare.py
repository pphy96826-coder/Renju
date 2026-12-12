"""Compare deterministic work counts. Same engine and caps, different move order."""
import ctypes as C
import json
import os
from pathlib import Path
import platform
import subprocess
from tempfile import TemporaryDirectory

if __package__:
    from .examples import CASES
    from .api import search
else:
    from examples import CASES
    from api import search

def compare():
    here=Path(__file__).resolve().parent
    src=here.parents[1]/'v73'
    sdk='/Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk'
    if platform.system()=='Darwin' and Path(sdk).is_dir():
        os.environ['SDKROOT']=sdk
    with TemporaryDirectory(dir=here) as name:
        tmp=Path(name)
        old=(src/'mate10.cpp').read_text()
        assert old.count('bound>10')==1
        (tmp/'baseline.cpp').write_text(old.replace('bound>10','bound>19'))
        for stem in ('rules','forbidden'):
            subprocess.run([os.getenv('CC','cc'),'-O3','-std=c11','-fPIC','-c',src/f'{stem}.c','-o',tmp/f'{stem}.o'],check=True)
        libpath=tmp/'baseline.so'
        subprocess.run([os.getenv('CXX','c++'),'-O3','-std=c++17','-fPIC','-shared','-I',src,tmp/'baseline.cpp',
            tmp/'rules.o',tmp/'forbidden.o','-o',libpath],check=True)
        lib=C.CDLL(str(libpath))
        lib.probe10.argtypes=[C.c_char_p,C.c_int,C.c_int,C.c_uint64,C.c_int,C.c_int,C.c_int,C.c_int]
        lib.probe10.restype=C.c_char_p
        results=[]
        for lim,h,b in CASES:
            p=bytes.fromhex(h)
            before=json.loads(lib.probe10(p,len(p),lim,100000,2,b,0,b))
            after=search(p,lim,100000,b)
            assert before['status']==after['status']=='WIN' and before['d']==after['d']==lim
            results.append(dict(p=h,b=b,limit=lim,baseline=before['stats']['ticks'],current=after['stats']['ticks']))
        return results
if __name__=='__main__':
    results=compare()
    print(json.dumps(results,indent=2))
    Path(__file__).with_suffix('.json').write_text(json.dumps(results,indent=2)+'\n')

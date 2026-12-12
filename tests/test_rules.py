"""Differentiate the C window classifier against the Python set referee."""
import ctypes as C
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT / 'proof/work/math_proof'))
import reference as ref

def main():
    base=ROOT / 'proof/work/v73'
    rnd=random.Random(25858)
    with tempfile.TemporaryDirectory() as tmp:
        filename=Path(tmp)/'windows.so'
        env=dict(os.environ)
        sdk=Path('/Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk')
        if sys.platform=='darwin' and sdk.exists():
            env.setdefault('SDKROOT',str(sdk))
        subprocess.run([os.environ.get('CC','cc'),'-std=c11','-fPIC','-shared','-O3',
                        '-Wall','-Wextra','-Werror','forbidden.c','-o',str(filename)],
                       cwd=base,env=env,check=True)
        lib=C.CDLL(str(filename))
        byte=C.c_uint8
        lib.point_foul.argtypes=[C.POINTER(byte),C.c_int]
        lib.point_foul.restype=C.c_int
        lib.foul_map.argtypes=[C.POINTER(byte),C.POINTER(byte)]
        lib.foul_map.restype=None
        counts=[0]*5
        def compare(B,W,p,expected=None):
            board=(byte*225)()
            for x in ref.bits(B):board[x]=1
            for x in ref.bits(W):board[x]=2
            before=bytes(board)
            rc=ref.judge(B,W,p)[0]
            counts[rc]+=1
            if expected is not None and expected!=rc:raise ValueError((p,expected,rc))
            seen=lib.point_foul(board,p)
            if seen!=int(rc not in (ref.OK,ref.FIVE)) or bytes(board)!=before:
                raise ValueError((p,rc,seen,hex(B),hex(W)))
        for offsets,result in [
            ([],ref.OK),([-1,1,-15,15],ref.THREES),([-1,1,2,-15,15,30],ref.FOURS),
            ([-3,-2,-1,1,2],ref.LONG),([-2,-1,1,2,-45,-30,-15,15,30],ref.FIVE),
            ([-1,1,2],ref.OK),([-2,1,-30,15],ref.THREES)]:
            compare(sum(1<<(112+i)for i in offsets),0,112,result)
        cells=list(range(225))
        for case in range(800):
            rnd.shuffle(cells)
            k=rnd.randint(1,124)
            B=sum(1<<x for x in cells[:k])
            W=sum(1<<x for x in cells[k:k+rnd.randint(0,70)])
            board=(byte*225)(*(1 if B>>x&1 else 2 if W>>x&1 else 0 for x in range(225)))
            result=(byte*225)()
            lib.foul_map(board,result)
            for x in range(225):
                if board[x]:
                    if result[x]:raise ValueError('occupied square')
                    continue
                rc=ref.judge(B,W,x)[0]
                counts[rc]+=1
                if result[x]!=int(rc not in (ref.OK,ref.FIVE)):
                    raise ValueError((case,x,rc,result[x],hex(B),hex(W)))
        if min(counts)<1:raise ValueError('missing test category')
        print('PASS',sum(counts),'black trials, legal/five/overline/4×4/3×3',counts)
if __name__=='__main__':main()

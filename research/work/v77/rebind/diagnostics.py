"""Explain only previously rejected samples. This diagnostic C++ never approves an edge."""
from sample import *
import os, subprocess, ctypes as C, tempfile
from array import array

def compile_probe():
    src=WORK/'v75/kill/replay.cpp'
    data=src.read_text()
    rules=WORK/'v73'
    edits={
    '#include "../../v73/rules.h"':'#include "rules.h"',
    'struct Replay75 {':'struct Replay75 { int reason=0,index0=-1;bool fail(int why){reason=why;return false;}',
    'if(d>limit || !area(a,b) || !board_play(&a,b))return false;':'if(d>limit)return fail(10);if(a.stones[b])return fail(1);if(!area(a,b))return fail(2);if(!board_play(&a,b))return fail(3);',
    'if(a.reason) return a.reason==FIVE && a.winner==BLACK && f==-2 && d==1;':'if(a.reason) return (a.reason==FIVE && a.winner==BLACK && f==-2 && d==1)||fail(4);',
    'if(!completions(a,mask))return false;':'if(!completions(a,mask))return fail(5);',
    'return f==-1 && d==3;':'index0=index;return (f==-1 && d==3)||fail(6);',
    'return f==end && board_play':'if(f!=end)return fail(f==-1?7:8);return f==end && board_play',
    'if(f!=-3)return false;':'if(f!=-3)return fail(9);',
    'return j==m && d==worst+2;':'return (j==m && d==worst+2)||fail(j!=m?11:10);',
    'if(!r.check(a,int(r.rows.size())-1,std::min(35-n,bound)))return 0;':'if(!r.check(a,int(r.rows.size())-1,std::min(35-n,bound))){counters[0]=r.index0;return -r.reason;}',
    }
    for k,v in edits.items():
        assert data.count(k)==1
        data=data.replace(k,v)
    env=dict(os.environ)
    sdk=Path('/Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk')
    if sdk.is_dir():env['SDKROOT']=str(sdk)
    with tempfile.TemporaryDirectory(dir=HERE)as d:
        d=Path(d);(d/'probe.cpp').write_text(data)
        for s in ('rules','forbidden'):
            subprocess.run(['cc','-O3','-fPIC','-std=c11','-c',rules/(s+'.c'),'-o',d/(s+'.o')],env=env,check=True)
        subprocess.run(['c++','-O3','-fPIC','-std=c++17','-shared','-I'+str(rules),d/'probe.cpp',d/'rules.o',d/'forbidden.o','-o',d/'x.so'],env=env,check=True)
        c=C.CDLL(str(d/'x.so'))
    c.replay75.argtypes=[C.c_char_p,C.c_int,C.c_int,C.c_int,C.POINTER(C.c_int),C.c_int,C.POINTER(C.c_uint64)]
    return c

if __name__=='__main__':
    obs=json.loads(gzip.decompress((HERE/'observations.json.gz').read_bytes()))
    tab={tuple(t[:3]):t[3]for t in json.loads(gzip.decompress(MATRIX.read_bytes()))}
    words=['unknown','occupied_black','outside','illegal','terminal_change','white_counterwin','more_winning_points','fork_lost_one_end','wrong_block','no_immediate_win','depth','invalid_override']
    c=compile_probe();count=Counter();details=[]
    for w,i,why,dt,win,sec,d in obs['rows']:
        if why in ('win','occupied'):continue
        x,b,y=obs['samples'][i];t=tab[x,b,y]
        q=bytes([112,w,128,x,b,y])
        a=array('i')
        for r in t:a.append(len(r));a.extend(r)
        reason=-c.replay75(q,len(q),19,-1,(C.c_int*len(a)).from_buffer(a),len(a),(C.c_uint64*6)())
        assert reason>=0
        count[words[reason]]+=1
        details.append([coord(w),coord(x),coord(y),words[reason],win])
    print(count)
    (HERE/'diagnostics.json').write_text(json.dumps(dict(count=count,rejections=details),indent=1)+'\n')

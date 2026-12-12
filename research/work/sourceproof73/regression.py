"""Check both primary records, the Renju shortcut and the exact 9-ply upper bound."""
import json,sys,hashlib,ctypes as C
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'v73'))
from short70 import solve,leaf
from seal73 import checked,restore
from independent70 import verify,require,near
from common import INDEX,ALL,lib,start,moves,play,reason,BLACK,WHITE,MOVES
def read(p):return json.loads(p.read_bytes())
def immediate(b,side):
    a=(C.c_uint8*225)()
    lib.winning_points(b.stones,side,a)
    return [ALL[i] for i,x in enumerate(a) if x]
def open4(b):
    b=type(b).from_buffer_copy(b)
    b.next=BLACK  # hypothetical Black pattern before the block
    out={}
    for m in moves(b):
        after=play(b,m)
        if after.reason:continue
        win=immediate(after,BLACK)
        if len(win)<2:continue
        # The two end squares must belong to the same straight four through m.
        for l in win:
            for r in win:
                a,z=INDEX[l],INDEX[r]
                dx=z%15-a%15;dy=z//15-a//15
                if a>=z or max(abs(dx),abs(dy))!=5 or min(abs(dx),abs(dy)) not in (0,5):continue
                line=[a+i*((z-a)//5) for i in range(1,5)]
                if INDEX[m] in line and all(after.stones[n]==BLACK for n in line):out[m]=[l,r]
    return out
def analyze():
    p0=bytes(INDEX[m] for m in MOVES)
    p1=bytes(INDEX[m] for m in read(ROOT/'cap/proof.json')['history'])
    require(len(p0)==22 and len(p1)==28 and all(near(m,p1[:k]) for k,m in enumerate(p1) if k),'cap region')
    result={}
    b=start()
    for m in ['E7','I4']:b=play(b,m)
    require(reason(b,'G7')=='四四','G7 status')
    attack=play(b,'I7');defense=play(attack,'I9')
    result['shortcut']=dict(block=immediate(attack,BLACK),before=open4(attack),after=open4(defense))
    require(result['shortcut']['block']==['I9'] and list(result['shortcut']['before'])==['G7']
            and not result['shortcut']['after'],'geometry')
    for p in [p0,p1]:
        z=checked(p,mode=3,budget=0,limit=7)
        m=checked(p,mode=2,budget=100000,limit=7,locked=INDEX['E7'])
        require(z['status']=='NO_WIN' and 'token' not in m,'false mate')
        result[len(p)]=dict(full=z['status'],locked=m['status'])
    d=read(ROOT/'plus9.json')
    require(bytes.fromhex(d['p'])==p0 and d['b']==INDEX['E7'] and d['d']==9,'plus9 root')
    result['upper']=verify(d,ROOT.parent/'v73/libmate10.so')
    require(restore(leaf(d))['white']==result['upper']['white'],'regenerated upper')
    data=ROOT.parent/'bundle60/v73'
    for filename,want,first in [('trap73','+M7',9),('rollout-test/trap73','+M7',9),('window/normal/trap73','+M7',9),('window/skip/trap73','+M9',9),('window/guard/trap73','+M9',9),('cap73','+M7',7),('window/guard/cap73','0',None)]:
        r=read(data/(filename+'.json'))
        if isinstance(r,list):rows=r;expect=p1.hex()
        else:rows=[dict(x,engine=r['engine']) for x in r['results'] if x['p']==p0.hex()];expect=p0.hex()
        engines=set(x['engine'] for x in rows)
        require(len(engines)==(2 if filename=='cap73' else 1),'build')
        require(Counter((x['engine'],x['unrestricted'],x['ms']) for x in rows)==Counter((e,a,n) for e in engines for a in (True,False) for n in (100,500,2000)),'pair count')
        require(all(x['p']==expect and x['final']['move']==INDEX['E7'] and x['final']['eval']==want
                and (x['first'] or {}).get('d')==first for x in rows),'report mismatch')
        result[filename]=dict(final=want,first=first,count=len(rows))
    trace=Counter((data/'window/normal/window.txt').read_text().splitlines())
    require(trace and all(x.endswith('return=29993 attack=128 defend=98') for x in trace),'trace')
    result['trace']=dict(trace)
    print(result)
    (ROOT/'regression.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':analyze()

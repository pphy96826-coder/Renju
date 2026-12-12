"""Regression and executable examples. Run from work/v75/kill with python3 -B test_kill.py."""
import copy
import json
from pathlib import Path
if __package__:
    from .api import search,verify,_digest,FORMAT
    from .examples import CASES
    from .setcheck import check
else:
    from api import search,verify,_digest,FORMAT
    from examples import CASES
    from setcheck import check

HERE=Path(__file__).resolve().parent
def seq(s):
    return bytes((15-int(t[1:]))*15+ord(t[0])-65 for t in s.split())
def setup(black,white):
    return bytes(a for pair in zip(seq(black),seq(white))for a in pair)
def reject(func,*args):
    try:
        func(*args)
    except ValueError:
        return
    raise AssertionError((func.__name__,args))
def failing(p,token,h=19,b=-1):
    for validator in (verify,check):
        reject(validator,p,token,h,b)
def forge(p,rows):
    t=dict(format=FORMAT,p=p.hex(),b=rows[-1][0],d=rows[-1][1],nodes=rows)
    t['sha256']=_digest(t)
    return t
def run(save=True):
    if not __debug__:
        raise RuntimeError('run tests with assertions enabled')
    results=[];proofs=[]
    root=bytes.fromhex('7040802462324e2f7e8c6e5e817f311608907271524254465664555365574563')
    known=seq('H8 I3 F6 D8 H4 C5 F4 C7 G5 K1 I5 N13 E5 O9 I6 M11 D7 G9 H7 F8 I8 D6')
    cap=seq('H8 D8 I5 I3 H4 F1 E5 D6 B10 F8 F4 C5 J12 K1 I8 G9 F6 C7 N2 B4 G5 M11 D7 O9 I6 O11 H7 N13')
    assert search(known,7,50000)['status']=='UNKNOWN'
    assert search(cap,19,50000)['status']=='UNKNOWN'
    more=[(1,(root+bytes([53,37])).hex(),117),(3,root.hex(),53),
          (5,'704080327e4e5c1624627f8151728ca6',124),
          (7,'7061627151507e8c7282425f447d6e8b544652325355366045631827',38),
          (9,known.hex(),124)]
    for n,h,b in more+CASES:
        p=bytes.fromhex(h)
        o=search(p,n,100000,b)
        assert o['status']=='WIN' and o['b']==b and o['d']==n,(n,o)
        token=json.loads(json.dumps(o['token']))
        proofs.append(token)
        receipt=verify(p,token,19,b)
        direct=check(p,token,19,b)
        assert all(receipt[k]==v for k,v in direct.items())
        results.append(dict(d=n,p=h,b=b,packed=len(json.dumps(token,separators=(',',':'))),
                            replay=receipt,ticks=o['stats']['ticks']))
        if n>1:
            failing(p,token,n-1,b)
        failing(p,token,n,(b+1)%225)
        changed=dict(token,sha256='0'*64)
        failing(p,changed)
        assert search(p,n,100000,112)['status']=='UNKNOWN'
        assert search(p,n,1,b)['status']=='UNKNOWN' or n==1
    p=bytes.fromhex(CASES[-1][1])
    x=search(p,19,100000)
    assert x['status']=='WIN' and x['b']!=CASES[-1][2]
    assert verify(p,x['token'],19,x['b'])==x['replay']
    # Recompute the digest too. The semantic checker must independently reject.
    for mode in ('deeper','fewer','loop','wrong','occupied','unused','fake-win'):
        rows=copy.deepcopy(proofs[6]['nodes'])
        p=bytes.fromhex(proofs[6]['p'])
        if mode=='deeper':rows[-1][1]+=2
        if mode=='fewer':del rows[-1][-2:]
        if mode=='loop':rows[-1][3]=len(rows)-1
        if mode=='wrong':rows[-1][3]=6
        if mode=='occupied':rows[-1][0]=112
        if mode=='unused':rows.insert(-1,[0,1,-2])
        if mode=='fake-win':rows[-1]=[rows[-1][0],1,-2]
        failing(p,forge(p,rows))
    # Terminal white win, earlier out-of-area Black move and illegal prefixes.
    terminal=setup('H8 H7 G8 G6 F6','A1 B1 C1 D1 E1')
    for p in (terminal,seq('H8 H9 A1 B1'),seq('H8 H8'),seq('H8 H9 G8'),seq('H9 G9')):
        reject(search,p,19,50000)
        failing(p,forge(p,[[111,1,-2]]))
    # A white overline wins immediately even against a claimed Black open four.
    p=setup('H8 G8 F8 K10 G11','A1 B1 C1 D1 F1')
    x=seq('I8')[0]
    assert search(p,3,5000,x)['status']=='UNKNOWN'
    failing(p,forge(p,[[x,3,-1]]))
    # Double-four and overline, with simultaneous exact-five priority.
    for p in (setup('H8 G8 F8 I5 I6 I7','A1 C1 E1 G1 I1 K1'),
              setup('H8 G8 F8 I5 I6 I7 I9 I10','A1 C1 E1 G1 I1 K1 M1 O1')):
        assert search(p,7,10000,x)['status']=='UNKNOWN'
        failing(p,forge(p,[[x,3,-1]]))
    p+=seq('J8 A3')
    assert search(p,1,10,x)['status']=='WIN'
    assert check(p,forge(p,[[x,1,-2]]))['d']==1
    # Forced counterwin cannot be skipped.
    p=setup('H8 G8 F8 G11','E8 J7 J6 J5')
    failing(p,forge(p,[[123,3,-1],[x,5,114,0]]))
    assert search(p,5,10000,x)['status']=='UNKNOWN'
    assert search(root,2,5000)['status']=='UNKNOWN'
    assert search(root,3,1)['stats']['cutoff']
    assert search(root,19,5000)['d']==3
    for d,t in [(0,1000),(20,1000),(True,1000),(5,-1),(5,True)]:
        reject(search,root,d,t)
    if save:
        (HERE/'proofs.json').write_text(json.dumps(proofs,separators=(',',':'))+'\n')
        (HERE/'checked.json').write_text(json.dumps(results,indent=2)+'\n')
    print('PASS',len(results),'verified, plies',[r['d'] for r in results])
def test_tactical_cases():
    run(save=False)

if __name__=='__main__':run()

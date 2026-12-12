"""Extra rule regressions and a fail-closed scope test after independent certificate replay.

python3 -B test_sound80.py -d results/checked79
python3 -B test_sound80.py -d results/checked80 --require-complete

No files are written. The scope test consumes replay receipts. The regression
tests deliberately exercise two distinct implementations on selected positions.
"""
import argparse
from collections import Counter
import ctypes as C
import hashlib
import json
from pathlib import Path
import unittest

from fastverify78.run import library, replay
from kill.api import verify, FORMAT, _digest
from reference import judge, FIVE, LONG, THREES, FOURS, OK
from validate_orbits78 import audit, choose, FROZEN, PINS
from verify77 import blocks, guard, must
from snapshot78 import DATA, readfile, require, snapshot
from sym.symmetry import pt, name, D4, REPS

def coords(s):
    return bytes(pt(c) for c in s.split())

def policy(t, g):
    result = []
    for b,d,f,*args in t:
        row = [g[b],d,g[f] if f>=0 else f]
        if f == -3:
            row.append(args[0])
            for point,child in sorted((g[x],y) for x,y in zip(args[1::2],args[2::2])):
                row.extend((point,child))
        else:
            row.extend(args)
        result.append(row)
    return result

def slow(q,t):
    doc = dict(format=FORMAT,p=q.hex(),b=t[-1][0],d=t[-1][1],nodes=t)
    doc['sha256'] = _digest(doc)
    return verify(q,doc,19,must(q))

def chain(s):
    moves = coords(s)
    out = [[moves[-1],3,-1]]
    for i in range(len(moves)-3,-1,-2):
        out.append([moves[i],out[-1][1]+2,moves[i+1],len(out)-1])
    return out

def check_sample(q,t):
    a,b = replay(q,t),slow(q,t)
    for k in ('nodes','white','passes','implicit','forced','full'):
        require(a[k]==b[k],('point-by-point comparison',q.hex(),k))
    return a

class Regression(unittest.TestCase):
    def reject(self,q,t):
        for fn in (slow,replay):
            with self.assertRaises(ValueError):
                fn(q,t)

    def test_moved_white(self):
        # Changing one distant White stone changes the outcome after seven
        # forced blocks. These are the physical cases from math_proof.
        cases = (
            ('704080327e4e5c1624627f8151728c','B4','E7 F7 E5 D4 G5 D8 H4 I3 H6 H5 E3 F4 E6 E4 G6'),
            ('704080317f5e4f137e7d6204228c018e52','K14','G11 F12 H11 H9 K11 J10 I11 J11 I10 I8 I12 I13 G10 F10 J13'))
        for h,bad,line in cases:
            src=bytes.fromhex(h)
            for g in D4:
                q=bytes(g[x] for x in src)
                t=policy(chain(line),g)
                check_sample(q+bytes([g[pt('A15')]]),t)
                self.reject(q+bytes([g[pt(bad)]]),t)

    def test_immediate_win(self):
        for g in D4:
            a=bytes(g[x] for x in coords('H8 A15 I8 B15 J8 C15'))
            fork=[[g[pt('K8')],3,-1]]
            check_sample(a+bytes([g[pt('H9')],g[pt('D14')]]),fork)
            self.reject(a+bytes([g[pt('H9')],g[pt('D15')]]),fork)
            check_sample(a+bytes([g[pt('K8')],g[pt('D15')]]),[[g[pt('L8')],1,-2]])

    def test_black_moves_first(self):
        # White could win next, but Black is to move and can finish now.
        for g in D4:
            p=bytes(g[x]for x in coords('H8 A1 I8 B1 J8 C1 K8 D1'))
            check_sample(p,[[g[pt('L8')],1,-2]])
            # White's open three cannot defeat Black's immediate open four.
            p=bytes(g[x]for x in coords('H8 E15 I7 F15 J6 D15'))
            check_sample(p,[[g[pt('K5')],3,-1]])

    def test_fouls_and_five_priority(self):
        trials=library().trial78
        trials.argtypes=[C.c_char_p,C.c_int,C.POINTER(C.c_uint8)]
        trials.restype=C.c_int
        def inspect(black,white,b,result):
            for g in D4:
                s=bytearray(225)
                for c in black:s[g[c]]=1
                for c in white:s[g[c]]=2
                result1=judge(sum(1<<g[c]for c in black),sum(1<<g[c]for c in white),g[b])[0]
                result2=trials(bytes(s),g[b],(C.c_uint8*676)())
                self.assertEqual((result1,result2),(result,result))
        inspect(coords('E8 F8 G8 I8 J8'),b'',112,LONG)
        inspect(coords('E8 F8 G8 I8 J8 H6 H7 H9 H10'),b'',112,FIVE)
        inspect(coords('E8 F8 G8 H5 H6 H7'),b'',112,FOURS)
        p=coords('H8 A1 K8 C3 I7 E2 I10 F4 J6 O15 J7 J5 J9')
        inspect(p[::2],p[1::2],pt('I8'),OK)
        inspect(p[::2],p[1::2]+coords('J10'),pt('I8'),THREES)

    def test_physical_pins(self):
        self.assertEqual(len(PINS),18)
        for (B,W),move in PINS.items():
            for g in D4:
                for reverse in (False,True):
                    b=[112]+sorted((g[x]for x in B if x!=112),reverse=reverse)
                    w=sorted((g[x]for x in W),reverse=reverse)
                    q=bytes(c for pair in zip(b,w) for c in pair)
                    desired=PINS.get((frozenset(b),frozenset(w)),-1)
                    self.assertEqual(desired,must(q))
                    self.assertEqual(guard(q,g[move]),desired in (-1,g[move]))
                    if desired>=0:
                        bad=next(i for i in range(225)if i not in q and i!=desired)
                        self.assertFalse(guard(q,bad))
                        self.assertFalse(guard(q,[[bad,1,-2]]))

def sample(directory):
    # No trusted status is inferred from a sample. Run automatically on the
    # new 27 opening volumes, selecting one shallow default branch per root.
    tested=Counter()
    for f in sorted(directory.glob('H8-*.proof.json.gz')):
        batches=blocks(f,{},hashlib.sha256(),64)
        try:
            for batch in batches:
                for h,t,_ in batch:
                    if not t or t[-1][2]!=-3 or len(t)>80:continue
                    q=bytes.fromhex(h)
                    a=replay(q,t)
                    if not a['grouped'] or a['nodes']>2000:continue
                    for g in D4:
                        dest=bytes(g[x]for x in q)
                        p=policy(t,g)
                        if not guard(dest,p):continue
                        z=check_sample(dest,p)
                        tested['nodes']+=z['nodes']
                        tested['physical_white_or_pass']+=z['white']
                        tested['transforms']+=1
                    tested['samples']+=1
                    break
                else:continue
                break
            else:raise ValueError('no small grouped strategy in '+f.name)
        finally:
            batches.close()
    require(tested['samples']==27,'sample scope')
    print('Cross-check sample',dict(tested),flush=True)

def coverage(directory,strict):
    _,volumes,missing=snapshot()
    require(not missing,'unverified initial group')
    roots=dict(FROZEN)
    claimed={w:set() for w in REPS}
    for _,receipt in volumes:
        for h in readfile(DATA/(receipt+'.json'))['depths']:
            _,w,b,x=bytes.fromhex(h)
            require(roots[w]==b and x not in claimed[w],'repeated initial claim')
            claimed[w].add(x)
    # The separate E11 preflight checks its digest and the full 222-branch
    # replay. It uses a different representation without per-claim receipts.
    claimed[pt('E11')]=set(range(225))-{112,pt('E11'),pt('I7')}
    for w in set(REPS)-set(FROZEN):
        files=list(directory.glob('H8-'+name(w)+'-*.verified.json'))
        require(len(files)==1,('missing or duplicate receipt',name(w)))
        receipt=readfile(files[0])
        p=bytes.fromhex(receipt['roots'][name(w)]['prefix'])
        require(len(p)==3 and p[:2]==bytes([112,w]),'different opening')
        roots[w]=p[2]
        for h in receipt['depths']:
            q=bytes.fromhex(h)
            require(q[:3]==p and len(q)==4 and q[-1]not in claimed[w],'repeated target claim')
            claimed[w].add(q[-1])
        require(not receipt['unused'] and len(claimed[w])==receipt['claims'],'invalid receipt')
    # Independent lookup from physical White 2 and White 4. The direction
    # is selected once per White 2. Each counted direction must be bijective.
    mapped={}
    covered=set()
    for w,b in roots.items():
        for y in {g[w]for g in D4}:
            k,_=choose(w,b,y);g=D4[k]
            require(y not in mapped and y==g[w],'orbit overlap')
            mapped[y]=g[b]
            for x in claimed[w]:
                pair=(y,g[x])
                require(g[x]not in (y,112,g[b]) and pair not in covered,'invalid mapped claim')
                covered.add(pair)
    require(set(mapped)==set(range(225))-{112},'White-2 scope')
    all_pairs={(y,x) for y,b in mapped.items() for x in range(225)if x not in (112,y,b)}
    require(len(all_pairs)==49728 and covered<=all_pairs,'physical White-4 scope')
    n=sum(map(len,claimed.values()))
    print('Representatives',n,'/ 7770, physical pairs',len(covered),'/ 49728',flush=True)
    if strict:
        require(n==7770 and covered==all_pairs,'incomplete proof')
        _,s=audit(directory)
        require((s['verified_representatives'],s['representative_routes'],s['physical_complete'],
                 s['physical_routes'],s['physical_pending'])==(35,7770,224,49728,0),'orbit audit')
        print('All representative and physical claims covered, fixed-move checks passed.')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('-d','--directory',type=Path,default=DATA/'checked79')
    ap.add_argument('--require-complete',action='store_true')
    ap.add_argument('--sample',action='store_true')
    args=ap.parse_args()
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Regression)
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():raise SystemExit(1)
    coverage(args.directory,args.require_complete)
    if args.sample:sample(args.directory)

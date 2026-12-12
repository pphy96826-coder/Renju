"""Independent point-set differentials, tamper checks and same-board reuse."""
import ctypes as C
from collections import Counter
import json
import random
import unittest

if __package__:
    from .run import HERE, Session, audit, library, replay, reader
else:
    from run import HERE, Session, audit, library, replay, reader
from tempfile import TemporaryDirectory
from reference import ALL, bits, judge, completions, LINES, FIVE, OK

P = bytes.fromhex('70607e627d5f617f6f8b6e6d5e8e438d8c507b7c9aa83363717241515d4f4e3e6c3f8a')
T = [[79,3,-1],[108,3,-1],[78,5,62,1],[93,7,-3,0,37,2,79,2,107,2]]


def mask(xs):
    return sum(1<<x for x in xs)


def differential(n=1500):
    lib=library()
    lib.trial78.argtypes=[C.c_char_p,C.c_int,C.POINTER(C.c_uint8)]
    lib.trial78.restype=C.c_int
    rng=random.Random(178852)
    cases=[([111,113,97,127],[],112),([109,110,111,82,97,127],[],112),
           ([109,110,111,113,114,82,97,127,142],[],112),
           ([109,110,111,113,114],[],112)]
    central=[15*y+x for y in range(3,12) for x in range(3,12)]
    for i in range(n):
        pool=central if i%2 else range(225)
        packed=rng.sample(pool,rng.randrange(1,42))
        cases.append((packed[1::2],packed[2::2],packed[0]))
    dep_trials=0
    kinds=[0]*5
    for black,white,b in cases:
        B,W=mask(black),mask(white)
        state=bytearray(225)
        for v in black:state[v]=1
        for v in white:state[v]=2
        out=(C.c_uint8*676)()
        r=lib.trial78(bytes(state),b,out)
        want=judge(B,W,b)[0]
        if r!=want:
            raise AssertionError(('judge',r,want,B,W,b))
        kinds[r]+=1
        D=mask(i for i in range(225) if out[i])
        ends=mask(i for i in range(225) if out[i+225])
        if ends!=completions(B,W):
            raise AssertionError(('exact win',B,W))
        bad=0
        instant=False
        for s,_ in LINES:
            if s&B:continue
            gaps=s&~W
            if gaps.bit_count()<=1:
                instant=True
                bad=ALL
                break
            if gaps.bit_count()==2:
                bad|=gaps
        actual=mask(i for i in range(225)if out[i+451])
        if actual!=(bad&~(B|W)) or int(instant)!=out[450]:
            raise AssertionError(('White counter',B,W,instant,actual,bad))
        free=ALL&~(B|W|D)
        pts=list(bits(free))
        for e in (pts if i_or_full(r,D) else rng.sample(pts,min(3,len(pts)))):
            if judge(B,W|(1<<e),b)[0]!=want:
                raise AssertionError(('dependency',B,W,b,e))
            dep_trials+=1
    return dict(local_boards=len(cases), classifications=kinds, dependency_rechecks=dep_trials,
                white_counter_masks=len(cases),completion_masks=len(cases))


def i_or_full(r,D):
    return r not in (OK,FIVE) or D.bit_count()>1


class Fast(unittest.TestCase):
    def test_point_set(self):
        differential()

    def test_reject_mutations(self):
        sample=P[:28]
        self.assertGreater(replay(sample,T)['grouped'],0)
        for rows in ([[93,3,-1]],[[93,1,-2]], T[:-1]+[[93,7,-3,0,37,2,107,2]],
                     T[:-1]+[[93,7,-3,0,37,2,79,2,107,2,93,2]], T[:-1]+[[93,9,-3,0,37,2,79,2,107,2]]):
            with self.assertRaises(ValueError):
                replay(sample,rows)
        altered=[r[:] for r in T]
        altered[2][2]=63
        with self.assertRaises(ValueError):
            replay(sample,altered)
        with self.assertRaises(ValueError):
            replay(P[:32],[[108,3,-1],[108,3,-1]])
        with self.assertRaises(ValueError):
            replay(P[:34],[[138,1,-1]])

    def test_exact_reuse(self):
        s=Session()
        q=P[:28]
        r=bytearray(q)
        r[1],r[3]=r[3],r[1]
        self.assertEqual(s.replay(q,T),s.replay(bytes(r),T))
        self.assertEqual(s.hits,1)
        illegal=bytearray(q)
        i,j=illegal.index(168),illegal.index(51)
        illegal[1],illegal[i]=illegal[i],illegal[1]
        illegal[2],illegal[j]=illegal[j],illegal[2]
        for bad_q, bad_rows in [(q,[[93,3,-1]]),(P[:30],T),(bytes(illegal),T)]:
            with self.assertRaises(ValueError):
                s.replay(bad_q,bad_rows)
        self.assertEqual(s.hits,1)

    def test_precedence_and_lock(self):
        self.assertEqual(replay(P[:34], [[138,1,-2]])['nodes'],1)
        with self.assertRaises(ValueError):
            replay(P[:34], [[63,1,-2]])
        with self.assertRaises(ValueError):
            replay(P[:32], [[108,3,63,0]])

    def test_real_white_perturbation(self):
        checked=Counter()
        for w in range(225):
            if w in P[:27]:continue
            p=P[:27]+bytes([w])
            try:
                old=reader.replay_batch([[p.hex(),T,'mutation']])[3]
            except ValueError:
                with self.assertRaises(ValueError):
                    replay(p,T)
                checked['reject']+=1
            else:
                new=replay(p,T)
                self.assertEqual({k:new[k]for k in ('nodes','white','passes','implicit','forced','full')},
                                 {k:old[k]for k in ('nodes','white','passes','implicit','forced','full')})
                checked['pass']+=1
        self.assertEqual(sum(checked.values()),198)
        self.assertTrue(checked['pass']and checked['reject'])

    def test_upper_defects(self):
        base=dict(format='seven-v77',roots=['70527e'],claims=['70527e63'])
        defects=[
            [['70527e636e',None,'missing children']],
            [['70607e627c',None,'wrong pin']],
            [['70607e627d',None,'one'],['70627e607d',None,'duplicate']],
            [['70527e63',[[110,1,-2]],'false terminal']],
        ]
        with TemporaryDirectory(dir=HERE) as tmp:
            path=HERE/tmp/'bad.json'
            for v in defects:
                path.write_text(json.dumps(dict(base,proofs=v)))
                with self.assertRaises(ValueError):
                    audit(1,path)

    def test_full_example(self):
        path=HERE.parent/'inherit/claim-H10-J9.json.gz'
        result=audit(1,path,strict=False)
        self.assertEqual(result['depths'],{'70527e63':29})
        self.assertEqual(result['tactical']['nodes'],419841)
        self.assertEqual(result['tactical']['white'],89197529)
        self.assertEqual(result['tactical']['passes'],419203)


if __name__=='__main__':
    unittest.main()

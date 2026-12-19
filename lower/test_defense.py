"""Adversarial replay, independent tactical checks and scheduler tests.
Run after ./build.sh with python3 -m unittest -v test_defense.
SPDX-License-Identifier: GPL-3.0-only
"""
import io, json, os, random, subprocess, tempfile, unittest, contextlib
from pathlib import Path
from defense import Worker,Replay,accept,point,parsed,encode,header,raw
from check import (Verify,bits,symmetry,transform,three_safe,one_extra,protected,inc,put,remove,
                   ALL,open4,interval,defenses,cover)
from reference import FIVE_AT,OPEN_AT,SIX_AT,judge,OK,FIVE,THREES,completions
from bank import Bank,canonical
from split import Assembly
from ordering import load_plan,replace
from harvest import legal

FORK=parsed('H8 H9 A2 I9 N2 J9')
PAIR=parsed('H8 A1 I12 B1 M6 C1 K4 D1')
DANGER=parsed('H8 K4 I8 K5 J8 K6 K3 K7')
THREE=parsed('H8 A1 I8 B3 J8 M12')
DOUBLE=parsed('H8 A1 I8 A2 J8 A3 K8 B1')
PENDING=parsed('H8 A1 B3 B1 M11 C1 K13 D1 A9')
ILLEGAL=parsed('H8 H9 I9 L10 I7 J10 J8 N10 I8 A11')
def state(q):
    return transform(sum(1<<p for p in q[::2]),sum(1<<p for p in q[1::2]),0)

def build(q,t,settings=None,cap=100000):
    flags=dict(TAIL=127,CACHE=0,POLICY=9,ORDER=5,DROP=1)
    if settings:flags.update(settings)
    with Worker(t,cap,settings=flags)as w:
        return w.search(q)

class Checks(unittest.TestCase):
    def good(self,d,q=None,t=None):
        with Replay(cross=True)as r:return r.check(d,q,t)
    def bad(self,d):
        p=subprocess.run(['build/replay'],input=d,capture_output=True)
        self.assertEqual(p.returncode,2,(d[:80],p.stdout[:100],p.stderr[:80]))
        with self.assertRaises((ValueError,IndexError,OverflowError)):Verify(d).run()
    def test_prefix_and_history(self):
        self.assertFalse(legal(ILLEGAL))
        self.assertEqual(judge(*state(ILLEGAL[:8])[:2],ILLEGAL[8])[0],THREES)
        self.bad(raw(11,ILLEGAL,b''))
        self.bad(raw(9,DOUBLE,b''))
        self.bad(b'H35c 9 2 0 1\n')
        self.bad(b'H35c 7 2 112 112\n')
        self.bad(b'H35c 7 2 112 -1\n')
        self.bad(b'H35a 11 2 112 222 211\n')
        self.bad(b'H35p 11 2 112 222\n\x00')
        self.bad(b'H35x 11 2 112 222\n')
        self.bad(raw(5,parsed('H8 H9'),b'X'))
        self.good(raw(3,parsed('H8 H9'),b''))
    def test_forced_and_foul(self):
        self.good(raw(11,PAIR,bytes([251])))
        self.bad(raw(11,DANGER,bytes([251])))
        self.bad(raw(11,PAIR,bytes([254])))
        self.bad(raw(11,PAIR,bytes([point('H8')])))
        self.bad(raw(11,PAIR,bytes([point('E1')])))
        self.bad(raw(11,THREE,bytes([253])))
        self.bad(raw(11,THREE,bytes([252])))
        self.bad(raw(11,THREE,bytes([248])))
        self.bad(raw(17,FORK,bytes([252])))
        for q,t in ((DOUBLE,9),(THREE,15),(DANGER,11)):
            r,d=build(q,t)
            self.assertIsNone(d);self.assertEqual(r['result'],'UNKNOWN')
    def test_white_turn(self):
        r,d=build(PENDING,19)
        self.assertEqual(r['reply'],'E1')
        self.assertEqual(header(d)[0],b'H35w')
        self.good(d,PENDING,19)
        self.bad(d.replace(b'H35w',b'H35c'))
        self.bad(raw(19,PENDING+(point('A2'),),b'').replace(b'H35c',b'H35w'))
        r,d=build(FORK[:-1],15)
        self.good(d,FORK[:-1],15)
        self.assertEqual(len(header(d)[2]),6)
        with self.assertRaises(ValueError):self.good(d,FORK[:-1],13)
        with self.assertRaises(ValueError):self.good(d,THREE[:-1],15)
    def test_terminal_reductions_and_tamper(self):
        r,d=build(FORK,15)
        self.assertEqual(header(d)[3][0],252)
        self.good(d,FORK,15)
        self.bad(d[:-1]);self.bad(d+b'X')
        self.bad(d.replace(bytes([252]),bytes([249]),1))
        self.bad(d.replace(b'H35c',b'H35b'))
        r,e=build(PAIR,17)
        self.assertIn(248,header(e)[3])
        self.good(e,PAIR,17)
        self.bad(e.replace(bytes([248]),bytes([253]),1))
    def test_orientations_and_permutations(self):
        with tempfile.TemporaryDirectory()as td,Replay(cross=True)as check:
            dest=Path(td)/'tiny.bank'
            r,d=build(FORK,15)
            with Bank(Path(td)/'db')as store:
                self.assertTrue(store.add(d,check))
                self.assertFalse(store.add(d,check))
                self.assertEqual(store.save(dest,check)['records'],1)
            with Worker(15,1,settings=dict(BANK=dest,CACHE=0))as w:
                for t in range(8):
                    q=tuple(symmetry(p,t)for p in FORK)
                    self.assertEqual(canonical(q,5),canonical(FORK,5))
                    r,a=w.search(q)
                    self.assertEqual((r['bank'],r['visits']),(1,0))
                    accept(r,a,check,q)
                    if t:
                        body=header(a)[3]
                        self.assertEqual(body[0],250)
                        self.bad(raw(15,q,bytes([250,8])+body[2:]))
                        self.bad(raw(15,q,bytes([250,0])+body))
                q=(*FORK[:2],FORK[4],FORK[5],FORK[2],FORK[3])
                r,a=w.search(q);accept(r,a,check,q);self.assertEqual(r['bank'],1)
                r,a=w.search(FORK[:-1]+(point('M9'),));self.assertEqual(r['bank'],0)
            r,a=build(FORK,13,dict(BANK=dest),cap=1)
            self.assertEqual(r['bank'],0)
    def test_d4_referee(self):
        for t in range(8):
            image=[symmetry(p,t)for p in range(225)]
            self.assertEqual(sorted(image),list(range(225)))
            self.assertEqual(image[112],112)
            def move(m):return sum(1<<image[p]for p in bits(m))
            for p in range(225):
                self.assertEqual({move(s)for s in SIX_AT[p]},set(SIX_AT[image[p]]))
                for tab in (FIVE_AT,OPEN_AT):
                    self.assertEqual({tuple(map(move,v))for v in tab[p]},set(tab[image[p]]))
    def test_advice_preserves_shortlist(self):
        # Earlier local-only ranking displaced an otherwise passing White
        # reply on these two rotated prefixes. Exercise the same worker.
        q=parsed('H8 H9 N6 G9 J8 I9 J9 E9 F9 I8 J7 J10 I7 H7 K3')
        flags=dict(CBITS=12,TAIL=127,FOLD=4,NEAR=5,SLICE=1200,SLICE_K=6)
        with Worker(25,1000000,settings=flags)as w,Replay(cross=True)as verify:
            for t in (0,5,6):
                h=tuple(symmetry(x,t) for x in q)
                r,d=w.search(h)
                self.assertIsNotNone(d)
                accept(r,d,verify,h)
                if t:self.assertEqual((r['symmetry'],r['visits']),(1,0))
        # Train only a neighbourhood on a different remote corner.
        h=tuple(symmetry(x,5)for x in q)
        origin=h[:-3]+(point('O15'),)+h[-2:]
        self.assertTrue(legal(origin))
        with tempfile.TemporaryDirectory()as tmp:
            path=Path(tmp)/'advice'
            path.write_text('5 1 '+str(point('B5'))+' '+' '.join(map(str,origin))+'\n')
            r,d=build(h,25,dict(ADVICE=path,NEAR=5))
            self.assertIsNotNone(d)
            self.good(d,h,25)
    def test_alternative_fourths(self):
        base=parsed('H8 H9 I9 G8');active=load_plan('logs/alternates.jsonl')
        self.assertEqual(len(active),118)
        self.assertEqual(len(active[base]),20)
        picked=replace(base,active,{point('G8')})
        self.assertEqual(picked[:3],base[:3])
        self.assertNotEqual(picked[-1],base[-1]);self.assertTrue(legal(picked))
        self.assertEqual(replace(base,active,set(active[base])),base)
    def test_nonempty_budget(self):
        r,d=build(FORK,15,cap=1)
        self.assertIsNone(d);self.assertEqual(r['result'],'LIMIT')
        # A high priority suggestion on an occupied point conveys no proof.
        with tempfile.TemporaryDirectory()as td:
            p=Path(td)/'bad'
            p.write_text('5 1 112 '+' '.join(map(str,FORK[:-1]))+'\n')
            r,d=build(FORK[:-1],15,dict(ADVICE=p,NEAR=4))
            self.good(d,FORK[:-1],15)
            self.assertNotEqual(r['reply'],'H8')
    def test_split_recombine(self):
        q=parsed('H8 H9 I9 G8');t=15
        r,d=build(q,t,dict(PLAN_ROOT=1))
        self.assertEqual(r['result'],'SPLIT')
        self.bad(d)
        obj=Assembly(q,t);todo=list(obj.init(d))
        self.assertGreater(len(todo),3)
        with Worker(t,100000,settings=dict(CACHE=4,CBITS=12,TAIL=127,FOLD=4))as w,Replay(cross=True)as check:
            for b in todo:
                r,ch=w.search(q+(b,))
                self.assertIsNotNone(ch);obj.append(b,ch)
            self.assertTrue(obj.ready())
            self.assertEqual(obj.finalize(check,None)['result'],'SAFE')
            obj.parts.pop(todo[0])
            with self.assertRaises(ValueError):obj.finalize(check,None)
    def test_rollbacks_do_not_leak_moves(self):
        q=parsed('H8 H9 I9 G8')
        settings=dict(CACHE=4,CBITS=13,SLICE=10,SLICE_K=5,FOLD=4,NEAR=5,DEFER_LOG=1)
        r,d=build(q,17,settings,1000000)
        self.assertGreater(r['deferred'],0)
        self.good(d,q,17)
        self.assertTrue(all(len(s.split())%2 for s in r['delays']))

class TacticalChecks(unittest.TestCase):
    @staticmethod
    def samples():
        rng=random.Random(1217)
        for i in range(110):
            size=rng.randrange(3,9)
            pool=[p for p in range(225)if 3<=p%15<=11 and 3<=p//15<=11 and p!=112]
            q=[112]+rng.sample(pool,2*size-1)
            if not legal(q):continue
            b,w,p,a=state(q)
            if not completions(b,w):yield b,w,p,a
    def test_hidden_single_reduction(self):
        count=0;examined=0
        for b,w,p,q in self.samples():
            if not three_safe(p,b,w):continue
            blocked=protected(p[3],b)|one_extra(p,b,w)
            for u in bits(ALL&~(blocked|b|w)):
                bb=b|(1<<u);pp=put(p,inc[u])
                self.assertTrue(all(interval[i][1]&bb for i in bits(pp[4])))
                self.assertTrue(three_safe(pp,bb,w))
                count+=1
            examined+=1
        self.assertGreater(examined,20);self.assertGreater(count,4000)
    def test_two_turn_rule(self):
        checked=0
        for b,w,p,q in self.samples():
            if open4(p[3],b,w):continue
            for x in bits(ALL&~(b|w)):
                bb=b|(1<<x);pp=put(p,inc[x]);gaps=0
                for i in bits(pp[4]):
                    s,e,*_=interval[i]
                    if not e&bb:gaps|=s&~bb
                if gaps.bit_count()>1:self.assertGreater(judge(b,w,x)[0],FIVE)
                checked+=1
        self.assertGreater(checked,10000)
    def test_fork_witness_for_every_remainder(self):
        total=0
        for b,w,p,q in [state(FORK),*self.samples()]:
            if q[4]or not q[3]:continue
            direct={}
            for j in bits(cover(q[3])&~(b|w)):
                m=completions(w|1<<j,b,False)
                if m.bit_count()>=2:direct[j]=m
            if not direct:continue
            for rank in (0,1,2,3):
                g=[0]*4
                other=defenses(p,q,b,w,rank,g)|b|w
                if rank:g[0]|=protected(p[3],b)
                for v in bits(ALL&~other):
                    self.assertFalse(completions(b|1<<v,w))
                    self.assertTrue(any(j!=v and (m&~(1<<v)).bit_count()>=2 for j,m in direct.items()))
                    if rank:
                        allowed=ALL&~(other|g[0]|1<<v)
                        if allowed:
                            u=allowed&-allowed
                            self.assertFalse(completions(b|u|1<<v,w))
                            self.assertTrue(any(not (1<<j)&(u|1<<v)and
                                (m&~(u|1<<v)).bit_count()>=2 for j,m in direct.items()))
                    total+=1
        self.assertGreater(total,600)
if __name__=='__main__':unittest.main(verbosity=2)

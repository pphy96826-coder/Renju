"""Exchange, witness bank, and live detail checks. SPDX-License-Identifier: GPL-3.0-only"""
import unittest,tempfile,json,io,gzip
from pathlib import Path
from collections import Counter
from contextlib import redirect_stdout
from test_incremental import Q,engine
from child_exchange import extract,query,options
from branch_library import normalize,pack,parts
from defense import accept,Replay,Worker,header,raw,encode
from join33 import img
from deep_status import snapshot
from forest import Forest,selected_attacks
from bank import canonical

class BranchTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d=Path(tmp.name)
        with engine(3500)as w,Replay()as judge:
            rec,self.data=w.search(Q)
            accept(rec,self.data,judge,Q,self.d/'proofs')
        self.assertEqual(rec['result'],'SAFE')
        self.rec=rec
    def test_fragment_exchange(self):
        h,b=next((h,b)for h,b in extract(self.data)if b)
        # Exchange the two latest White moves and transform the entire board.
        target=h[:-3]+(h[-1],h[-2])
        with Replay(cross=True)as judge:
            for t in range(8):
                q=img(target,t);counts=Counter()
                moves=list(options([(h,b)],query([q]),21,counts))
                self.assertTrue(moves)
                z,source,data=moves[0]
                self.assertEqual(z[:-1],q)
                self.assertEqual(source,h)
                self.assertGreater(judge.check(data,q,21)['verified_nodes'],0)
        changed=target[:-1]+(0,)
        self.assertEqual(list(options([(h,b)],query([changed]),21,Counter())),[])
    def assemble(self,one_pass,damage=False):
        graph=Forest(21)
        def part(q,base,children):
            path=self.d/('partial'+str(q[-2])+'.gz')
            meta=dict(q=q,through=21,todo=[h[-1] for h in children],parts={'-1':(0,len(base))})
            path.write_bytes(gzip.compress(json.dumps(meta).encode()+b'\n'+base))
            graph.plans[graph.k(q[:-1])].append((q,path,children))
        _,_,root,body=header(self.data)
        children=list(extract(self.data))
        tail=b''.join(bytes([h[-1]])+b for h,b in children)
        self.assertTrue(tail and body.endswith(tail))
        part(root,body[:-len(tail)],tuple(h[:-1] for h,b in children))
        for h,b in children:part(h,b+(b'\xff'if damage and b else b''),())
        plan=graph.choose(Q)
        self.assertEqual(plan.price,0)
        self.outlog=io.StringIO()
        with Replay(cross=True)as judge,redirect_stdout(io.StringIO()):
            data=graph.witness(plan,Q,judge,self.d,self.outlog,one_pass)
            self.assertGreater(judge.check(data,Q,21)['verified_nodes'],0)
        return data,[json.loads(line)for line in self.outlog.getvalue().splitlines()]
    def test_replay_complete_assembly(self):
        a,steps=self.assemble(False)
        b,last=self.assemble(True)
        self.assertEqual(a,b)
        self.assertEqual(b,self.data)
        self.assertGreater(len(steps),1)
        self.assertEqual(len(last),1)
        self.assertEqual(last[0]['sha256'],steps[-1]['sha256'])
    def test_reject_corrupted_inner(self):
        with self.assertRaises(ValueError):self.assemble(True,True)
        self.assertEqual(self.outlog.getvalue(),'')
    def test_full_position_match_after_white(self):
        h=header(self.data)[2]
        u=h[:-3]+(h[-1],h[-2])
        (self.d/'trials.jsonl').write_text(json.dumps(self.rec)+'\n')
        with Replay(cross=True)as judge:
            for k in range(8):
                q=img(u,k)
                graph=Forest(21)
                graph.collect([], [self.d], [q], [], False)
                plan=graph.choose(q)
                self.assertEqual(plan.kind,'exchange')
                data=graph.witness(plan,q,judge,self.d,None)
                self.assertEqual(header(data)[2],img(u+(h[-3],),k))
                judge.check(data,q,21)
            no=u[:-1]+(0,)
            other=Forest(21)
            other.collect([], [self.d], [no], [], False)
            self.assertNotEqual(other.choose(no).price,0)

    def test_only_exact_refutations(self):
        h=header(self.data)[2]
        swap=h[:-3]+(h[-1],h[-2],h[-3])
        (self.d/'index.jsonl').write_text(json.dumps(dict(head=encode(swap),through=31))+'\n')
        for m in range(8):
            q=img(h,m)
            self.assertEqual(selected_attacks([self.d],31,[q]),{canonical(h,0):31})
            self.assertFalse(selected_attacks([self.d],29,[q]))
        self.assertFalse(selected_attacks([self.d],33,[h[:-1]+(0,)]))

    def test_wrong_layer(self):
        with self.assertRaises(ValueError):normalize(self.data,23)
        _,t,h,b=header(self.data)
        for marker in (bytes([250]),bytes([250,9]),bytes([250,0,250,1])):
            with self.assertRaises(ValueError):normalize(raw(t,h,marker+b),t)
    def test_bank_replay_and_fingerprint(self):
        p=self.d/'trials.jsonl'
        p.write_text((json.dumps(self.rec)+'\n')*2)
        bank=self.d/'bank'
        with redirect_stdout(io.StringIO()):pack([self.d],21,bank,2)
        summary=json.loads((bank/'summary.json').read_text())
        self.assertEqual((summary['records'],summary['hints']),(1,1))
        _,t,h,b=header(self.data)
        with Worker(t,50,3,'build/mapped',dict(BANK=bank/'front.lib'))as w,Replay()as judge:
            r,x=w.search(h)
            self.assertTrue(r['bank'])
            self.assertEqual(accept(r,x,judge,h)['result'],'SAFE')
        p.write_text(json.dumps({**self.rec,'sha256':'0'*64})+'\n')
        with self.assertRaises(ValueError):pack([self.d],21,self.d/'bad',1)
        self.assertFalse((self.d/'bad/front.lib').exists())
    def test_multiple_segments_and_legacy_bank(self):
        p=self.d/'trials.jsonl';p.write_text(json.dumps(self.rec)+'\n')
        x=self.d/'plain';y=self.d/'two';z=self.d/'three';m=self.d/'flat'
        with redirect_stdout(io.StringIO()):
            pack([self.d],21,x,1)
            pack([self.d],21,y,1,x/'front.lib',True)
            pack([],21,z,1,y/'front.lib',True)
            pack([],21,m,1,z/'front.lib')
        self.assertEqual(len(parts(z/'front.lib')),3)
        self.assertEqual((z/'added.lib').stat().st_size,8)
        payload=(x/'front.lib').read_bytes()
        self.assertEqual((m/'front.lib').read_bytes(),payload+payload[8:])
        _,t,h,_=header(self.data)
        with Replay()as judge:
            for u in [x,y,z,m]:
                with Worker(t,50,3,'build/planes',dict(BANK=u/'front.lib'))as w:
                    for v in range(8):
                        q=img(h,v);r,data=w.search(q)
                        self.assertTrue(r['bank'])
                        self.assertEqual(accept(r,data,judge,q)['result'],'SAFE')
        malformed=self.d/'nested'
        malformed.write_bytes(b'H35LIST1\nthree/front.lib\n')
        with self.assertRaises(ValueError):parts(malformed)
        malformed.write_bytes(b'H35LIST1\n')
        with self.assertRaises(ValueError):parts(malformed)
    def test_dashboard(self):
        self.assertIsNone(snapshot(self.d,31))
        (self.d/'gaps-31.txt').write_text('H8 H9 I9 G8 J10\nH8 H9 I9 G8 I10\n')
        plan=self.d/'forest31a';plan.mkdir()
        (plan/'plan.json').write_text(json.dumps([dict(head='H8 H9 I9 G8 I10',plan='join',white='I8',leaves=['H8 H9 I9 G8 I10 I8 J10']),dict(head=encode(Q),plan='unknown')]))
        p=self.d/'r31x/pieces';p.mkdir(parents=True)
        (p.parent/'queued.txt').write_text('a\nb\nc\n')
        (p/'trials.jsonl').write_text('{"result":"SAFE","verified_nodes":42}\n{"result":"SAFE","verified_nodes":0}\n')
        s=snapshot(self.d,31)
        self.assertEqual([r['leaves']for r in s['items']],[1,None])
        self.assertEqual([s['recent'][k] for k in ('done','accepted','total')],[2,1,3])
if __name__=='__main__':unittest.main()

"""Regression tests for the read-only attack index. SPDX-License-Identifier: GPL-3.0-only"""
from pathlib import Path
from tempfile import TemporaryDirectory
import gzip,hashlib,json,subprocess,unittest
from defense import Worker,parsed
from check import symmetry
from attack_proof import tag
from widen33 import file_digest

class MappingTests(unittest.TestCase):
    solver='build/mapped'
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.src=Path(tmp.name)/'attacks.txt'
        self.tbl=self.src.with_suffix('.h35')
        self.q=parsed(Path('live/counter12.txt').read_text().splitlines()[0])
        proof=json.loads(gzip.decompress(Path('release/H9-counter12.json.gz').read_bytes()))
        b=proof['nodes'][tag(self.q)]['black']
        self.row=' '.join(map(str,(9,b,*self.q)))+'\n'
        self.src.write_text(self.row*9)
        self.assertEqual(self.freeze().returncode,0)
    def freeze(self,source=None,target=None):
        return subprocess.run([self.solver,'--freeze-losses',source or self.src,target or self.tbl],
                              capture_output=True,timeout=12)
    def test_immutable(self):
        for path in [self.tbl,self.src]:
            old=path.read_bytes()
            self.assertNotEqual(self.freeze(target=path).returncode,0)
            self.assertEqual(path.read_bytes(),old)
            self.assertEqual(file_digest(path),hashlib.sha256(old).hexdigest())
    def test_reject_header(self):
        raw=self.tbl.read_bytes()
        for data in (raw[:8],raw[:-1],raw+b'0',raw[:24]+bytes(8)+raw[32:],
                     raw[:48]+b'\xff'*8+raw[56:]):
            self.tbl.write_bytes(data)
            p=self.freeze(self.tbl,self.tbl.with_suffix('.out'))
            self.assertEqual(p.returncode,2)
            self.assertFalse(self.tbl.with_suffix('.out').exists())
    def test_empty(self):
        self.src.write_bytes(b'')
        out=self.src.with_suffix('.empty')
        self.assertEqual(self.freeze(target=out).returncode,0)
        with Worker(29,20000,6,self.solver,{'LOSSES':out})as w:
            self.assertEqual(w.search(self.q)[0]['attack_cuts'],0)
    def test_budget_symmetry_and_identity(self):
        q=self.q
        for level in (27,29,31):
            jobs=[tuple(symmetry(p,m)for p in q)for m in range(8)]
            jobs.append(q[:-1]+(0,))
            pairs=[]
            for path in [self.src,self.tbl]:
                with Worker(level,20000,6,self.solver,{'LOSSES':path}) as w:
                    cases=[]
                    for i,h in enumerate(jobs):
                        r,d=w.search(h)
                        self.assertEqual(r['attack_cuts'],int(level>=29 and i<8))
                        cases.append((r['result'],r['visits'],d))
                pairs.append(cases)
            self.assertEqual(*pairs)

if __name__=='__main__':unittest.main()

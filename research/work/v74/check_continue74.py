"""Exercise the live continuation across both old bounds in a temporary directory."""
import tempfile
from pathlib import Path
import continue74 as c
from unittest.mock import patch
def test(start):
    calls=[]
    def batch(d,jobs,n):
        calls.append(int(d.name[4:]))
        assert jobs==[calls[-1]]
        d.mkdir()
    def absorb(f,book,counter,d):
        assert int(d.name[4:])==calls[-1]
    def plan(f,qs,b,counter,alt,i):return [i] if i<start+3 else []
    from types import SimpleNamespace
    f=SimpleNamespace(trees={})
    with tempfile.TemporaryDirectory() as td, patch.object(c,'D74',Path(td)),patch.object(c,'live74',lambda:True),patch.object(c,'absorb74',absorb),patch.object(c.drive74,'rapidbatch',batch),patch.object(c.drive74,'plan',plan),patch.object(c.commit74,'finish') as final:
        assert c.run_until_complete((f,[],{},None,None,start),[start])==[]
        final.assert_called_once_with(f,[])
    assert calls==[start,start+1,start+2]
    print('CONTINUE_OK',calls)
if __name__=='__main__':
    test(350);test(999)

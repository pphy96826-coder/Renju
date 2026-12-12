"""Small local fixtures for batch identity, receipt binding and contiguous releases."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from actual63 import HERE,releases
from bridge63 import _summary


def check():
    rejected=[]
    def reject(name,fn):
        try:
            fn()
        except ValueError:
            rejected.append(name)
        else:
            raise AssertionError(name)
    with TemporaryDirectory(dir=HERE) as folder:
        tmp=Path(folder)
        def snapshot(n,label='current'):
            base=tmp/f'v{n}'
            base.mkdir(exist_ok=True)
            (base/f'{label}.json').write_text('{}')
            return base
        snapshot(62)
        snapshot(62,'sealed-result')
        assert releases(tmp)==[(62,'current.json')]
        reject('absent active target',lambda:releases(tmp,63))
        reject('absent sealed target',lambda:releases(tmp,sealed=True))
        snapshot(64)
        snapshot(64,'sealed-result')
        reject('skipped release',lambda:releases(tmp))
        snapshot(63,'sealed-result')
        reject('sealed-only predecessor',lambda:releases(tmp))
        base=snapshot(63)
        assert releases(tmp)==[(63,'current.json'),(64,'current.json')]
        assert releases(tmp,63)==[(63,'current.json')]
        snapshot(65,'sealed-result')
        assert releases(tmp,sealed=True)==[(63,'current.json'),(64,'current.json'),(65,'sealed-result.json')]
        a='mixed label'
        b='实验-β'
        stats=dict(tasks=2,solved=1,nodes=33,queries=18)
        row=dict(stats,seconds=1.25)
        raw=dict(stats=stats,seconds=1.25,complete=True)
        for name in (a,b,'joint-issued'):
            (base/name).mkdir()
            (base/name/'summary.json').write_text(json.dumps(raw))
        assert _summary(base,[a,b],[row,row])['tasks']==4
        reject('duplicated batch',lambda:_summary(base,[a,a],[row,row]))
        reject('missing receipt',lambda:_summary(base,['absent'],[row]))
        reject('unequal counts',lambda:_summary(base,[a,b],[row]))
        reject('issued as work',lambda:_summary(base,['joint-issued'],[row]))
        reject('outside release',lambda:_summary(base,['../v63/'+a],[row]))
        reject('altered elapsed time',lambda:_summary(base,[a],[dict(row,seconds=0)]))
        reject('altered solved',lambda:_summary(base,[a],[dict(row,solved=0)]))
        reject('boolean count',lambda:_summary(base,[a],[dict(row,solved=True)]))
        (base/'alias').symlink_to(base/a,target_is_directory=True)
        reject('aliased receipt',lambda:_summary(base,[a,'alias'],[row,row]))
        (base/b/'summary.json').write_text(json.dumps(dict(raw,complete=False)))
        reject('incomplete batch',lambda:_summary(base,[b],[row]))
    print('Rejected',len(rejected),'mutations',rejected)


if __name__=='__main__':
    check()

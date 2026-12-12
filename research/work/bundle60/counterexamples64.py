"""Exercise stale substitutions and a shared descendant. All mutations stay in memory."""
from copy import deepcopy
from unittest.mock import patch
from actual64 import BUNDLE
from batches53 import _read
from verify64 import key,key51,demand
import bridge64 as audit


def shared():
    r=bytes([112,97])
    a=r+bytes([98,80])
    b=r+bytes([98,81])
    shared=a+bytes([99,81])
    assert key(shared)==key(b+bytes([99,80]))
    leaf=shared+bytes([100,82])
    rows={key(p):dict(path=p.hex(),b=move,need=need) for p,move,need in
          [(r,98,[80,81]),(a,99,[81]),(b,99,[80]),(shared,100,[82])]}
    frontier={key(leaf):leaf.hex()}
    skip,retired,gain,gaps,left=audit.project(rows,frontier,{}, {key(a):101})
    demand(not skip and not retired and gain=={key(a)} and key(shared) in gaps and
           left==set(frontier), 'shared branch incorrectly retired')
    skip,retired,gain,gaps,left=audit.project(rows,frontier,{}, {key(a):101,key(b):102})
    demand(skip=={key(shared)} and retired==set(frontier) and gain=={key(a),key(b),key(r)}
           and not gaps and not left,'shared branch never retired')


def check():
    shared()
    base=BUNDLE/'v64'
    root=base/'result'
    stage=_read(base/'stage.json')
    meta=_read(root/'delta.json')
    profile=bytes.fromhex(meta['profile'])
    state=audit.reconstruct(base,profile)
    prior=state[5]
    bad=[]
    def reject(name,call):
        try:
            call()
        except ValueError:
            bad.append(name)
        else:
            raise AssertionError('accepted '+name)
    with patch.object(audit,'reconstruct',return_value=state):
        audit.prepare(root,meta,profile,dict(prior))
        for field,value in [('switches',{}),('discarded',[]),('bypassed',0),
                            ('closed',meta['replaced']),('replaced',meta['closed']),
                            ('attached',['other']),('stage',['other'])]:
            reject(field,lambda:audit.prepare(root,dict(meta,**{field:value}),profile,dict(prior)))
    def edit(name,fn):
        obj=deepcopy(stage)
        fn(obj)
        with patch.object(audit,'_read',side_effect=lambda p:obj if p==base/'stage.json' else _read(p)):
            reject(name,lambda:audit.reconstruct(base,profile))
    direct=next(i for i,e in enumerate(stage['attached']) if e['kind']=='direct')
    switch=next(i for i,e in enumerate(stage['attached']) if e['kind']=='replace')
    edit('digest',lambda s:s['attached'][direct]['claim'].update(digest='0'*64))
    edit('duplicate',lambda s:s['attached'].append(s['attached'][direct]))
    edit('old action',lambda s:s['attached'][switch].update(old=255))
    edit('wrong kind',lambda s:s['attached'][switch].update(kind='direct'))
    edit('cross-source forgery',lambda s:s['attached'][switch].update(source=s['attached'][direct]['source']))
    edit('fabricated frontier closure',lambda s:s['frontier'].pop())
    edit('retired counted as solved',lambda s:s['stats']['direct'].extend(s['stats']['superseded']))
    print('Shared-position tests passed. Rejected',len(bad),'mutations',bad,flush=True)


if __name__=='__main__':
    check()

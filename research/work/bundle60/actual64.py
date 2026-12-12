"""Replay v64 from authenticated v63. --stage checks the prepublication projection.
--sealed checks an unactivated final snapshot. --chain also replays v61 through v63.
With no version argument, verify the newest release. v66 is a scoring study.
"""
from pathlib import Path
import argparse
import hashlib
import json
import sys

HERE=Path(__file__).resolve().parent
BUNDLE=HERE if (HERE/'width8').is_dir() else HERE.parent/'bundle60'
sys.path.insert(1,str(BUNDLE))
from actual import prior_ranks,prior_state
from batches53 import _read
from bridge62 import baseline
from verify64 import D,digest,demand,expect_paths

from bridge64 import BASE,FRONT,reconstruct
from actual63 import BASE as SHA62, FRONT as FRONT62


def latest(bundle,sealed):
    selected='sealed-result.json' if sealed else 'current.json'
    return max([64]+[int(d.name[1:]) for d in bundle.glob('v[0-9]*')
                     if d.name[1:].isdigit() and (d/selected).is_file()])


def releases(bundle,version=None,chain=False,sealed=False):
    selected='sealed-result.json' if sealed else 'current.json'
    if version is None:
        version=latest(bundle,sealed)
    demand(version>=63,'--version must be at least 63')
    start=61 if chain else min(64,version)
    result=[]
    for v in range(start,version+1):
        mode=selected if v==version else 'current.json'
        base=bundle/f'v{v}'
        demand((base/mode).is_file() and (base/'sealed-result.json').is_file(),
               f'missing v{v} snapshot for {mode}')
        result.append((v,mode))
    return result


def check(version=None,chain=False,sealed=False,judge=False):
    if version is None:
        version=latest(BUNDLE,sealed)
    demand(version!=66,'v66 contains opening evaluations only. Run maximin66.py.')
    if version==67:
        from switch67 import BASE as previous, check as verify_patch
        from check67 import check as verify_children
        _,base,_=check(65,chain,judge=judge)
        demand(base==previous,'wrong v65 base')
        verify_children(judge=judge)
        verify_patch(sealed=sealed)
        folder=BUNDLE/'v67/patch'
        return 67,digest(folder/'delta.json'),digest(folder/'frontier.json')
    sequence=releases(BUNDLE,version,chain,sealed)
    start=sequence[0][0]
    prior=BUNDLE/f'v{start-1}/result'
    b,f=(BASE,FRONT) if start==64 else (SHA62,FRONT62) if start==63 else baseline(start)
    demand(D.resolve()==BUNDLE.resolve() and digest(prior/'delta.json')==b
           and digest(prior/'frontier.json')==f, 'unrecognized baseline')
    scope=_read(BUNDLE/'width8/scope.json')
    profile=bytes.fromhex(scope['id'])
    spec=json.dumps(scope['spec'],sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
    demand(hashlib.sha256(spec).digest()==profile and scope['spec']['width']==8
           and scope['spec']['cap']==35, 'scope changed')
    frozen,earlier=prior_ranks(scope,prior)
    parents,certified,active,receipts=prior_state(prior,profile)
    print(f'Checking v{start-1} through v{sequence[-1][0]}',sequence[-1][1],'from',
          len(certified),'prior parents',len(active),'receipts',flush=True)
    V=ref=pins=None
    try:
        if judge:
            driver=Path.cwd()/'source_h8_rapfi_width_v21.py'
            referee=Path.cwd()/'course-proof'
            demand(driver.is_file() and referee.is_file() and
                   digest(driver)==scope['spec']['verifier'] and
                   digest(referee)==scope['spec']['scope']['referee'], 'missing or changed original referee')
            sys.path.insert(0,str(driver.parent))
            import source_h8_rapfi_width_v21 as V
            demand(Path(V.__file__).resolve()==driver.resolve(),'mixed referee driver')
            ref=V.Referee()
            pins=V.proof_pins(True)
        for v,mode in sequence:
            certified,active,receipts,b,f,parents=expect_paths(
                profile,scope,parents,earlier,frozen,certified,active,receipts,
                V,ref,pins,v,mode,b,f)
            if v==63:
                demand((b,f)==(BASE,FRONT),'unrecognized v63 reference')
        return sequence[-1][0],b,f
    finally:
        if ref is not None:
            ref.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version',type=int,metavar='N')
    parser.add_argument('--chain',action='store_true')
    parser.add_argument('--sealed',action='store_true')
    parser.add_argument('--judge',action='store_true')
    parser.add_argument('--stage',action='store_true')
    args=parser.parse_args()
    if args.stage:
        reconstruct(BUNDLE/'v64',bytes.fromhex(_read(BUNDLE/'width8/scope.json')['id']))
        raise SystemExit(0)
    check(args.version,args.chain,args.sealed,args.judge)

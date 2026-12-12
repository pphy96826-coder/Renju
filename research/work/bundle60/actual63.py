"""Incremental ranked proof audit from v62, with no hard-coded upper version.

With no arguments, replay activated releases from v62 onward. If none has
been activated, recheck v62 and keep its result. --version N selects the
last version. --sealed uses its sealed snapshot, checking current snapshots
on every intermediate release. --chain additionally rechecks v61 and v62.
--judge requires the pinned driver and referee in the working directory.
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
from verify63 import D,digest,demand,expect_paths

BASE='49b55fd195f86a3d0f8df9b376d544ece98781918c8a9099f161a5e01a615942'
FRONT='9ba9c83c2f1975e0a4a5f001e6779be347333f35d19829cf41ad0cd428a18369'


def releases(bundle,version=None,chain=False,sealed=False):
    selected='sealed-result.json' if sealed else 'current.json'
    if version is None:
        available={int(d.name[1:]) for d in bundle.glob('v[0-9]*')
                   if d.name[1:].isdigit() and (d/selected).is_file()}
        version=max(available|{62})
        if sealed:
            demand(version>62,'no new sealed release')
    demand(version>=62,'--version must be at least 62')
    start=61 if chain else min(63,version)
    result=[]
    for v in range(start,version+1):
        mode=selected if v==version else 'current.json'
        base=bundle/f'v{v}'
        demand((base/mode).is_file() and (base/'sealed-result.json').is_file(),
               f'missing v{v} snapshot for {mode}')
        result.append((v,mode))
    return result


def check(version=None,chain=False,sealed=False,judge=False):
    sequence=releases(BUNDLE,version,chain,sealed)
    start=sequence[0][0]
    prior=BUNDLE/f'v{start-1}/result'
    b,f=(BASE,FRONT) if start==63 else baseline(start)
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
            certified,active,receipts,b,f=expect_paths(
                profile,scope,parents,earlier,frozen,certified,active,receipts,
                V,ref,pins,v,mode,b,f)
            if v==62:
                demand((b,f)==(BASE,FRONT),'unrecognized v62 reference')
        if version is None and sequence[-1][0]==62:
            print('No newer activated release. Retaining verified v62.',flush=True)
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
    args=parser.parse_args()
    check(args.version,args.chain,args.sealed,args.judge)

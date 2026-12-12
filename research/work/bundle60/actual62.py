"""Independent structural replay from the authenticated previous release.

Default verifies v61 to v62. --chain starts from an authenticated v60 and
also checks v61. --test61 and --test60 run regression checks against the
single-proof and multiple-proof fixtures. --judge additionally requires
the original binaries and driver in the working directory.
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
from verify62 import D,digest,demand,expect_paths


def check(start=62,end=62,sealed=False,judge=False,regression=False):
    prior=BUNDLE/f'v{start-1}/result'
    b,f=baseline(start)
    demand(D.resolve()==BUNDLE.resolve() and digest(prior/'delta.json')==b
           and digest(prior/'frontier.json')==f, 'unrecognized baseline')
    scope=_read(BUNDLE/'width8/scope.json')
    profile=bytes.fromhex(scope['id'])
    spec=json.dumps(scope['spec'],sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
    demand(hashlib.sha256(spec).digest()==profile and scope['spec']['width']==8
           and scope['spec']['cap']==35, 'scope changed')
    selected='sealed-result.json' if sealed else 'current.json'
    demand((BUNDLE/f'v{end}'/selected).is_file(),f'missing v{end} {selected}')
    frozen,earlier=prior_ranks(scope,prior)
    parents,certified,active,receipts=prior_state(prior,profile)
    print(f'Checking v{start-1} through v{end}',selected,'from',len(certified),
          'prior parents',len(active),'receipts',flush=True)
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
        expect_paths(profile,scope,parents,earlier,frozen,certified,active,receipts,
                     V,ref,pins,start,snapshot=selected,until=end,regression=regression)
    finally:
        if ref is not None:
            ref.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group()
    for flag in ('chain','sealed','test61','test60'):
        mode.add_argument('--'+flag,action='store_true')
    parser.add_argument('--judge',action='store_true')
    args=parser.parse_args()
    end=60 if args.test60 else 61 if args.test61 else 62
    check(61 if args.chain else end,end,args.sealed,args.judge,args.test60 or args.test61)

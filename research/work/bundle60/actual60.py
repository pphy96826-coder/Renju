"""Incremental replay from an authenticated v59 archive.

Run python3 -B actual60.py for the current release or pass --sealed to
check the candidate before activation. Full historical replay and the
optional external referee remain in verify8.py.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
BUNDLE=HERE if (HERE/'width8').is_dir() else HERE.parent/'bundle60'
sys.path.insert(1,str(BUNDLE))
from actual import prior_ranks, prior_state
from batches53 import _read
from batches60 import BASE, FRONT
from verify51 import D, digest, demand, expect_paths


def check(sealed=False):
    prior=BUNDLE/'v59/result'
    demand(D.resolve()==BUNDLE.resolve() and digest(prior/'delta.json')==BASE
           and digest(prior/'frontier.json')==FRONT, 'unrecognized v59 baseline')
    scope=_read(BUNDLE/'width8/scope.json')
    profile=bytes.fromhex(scope['id'])
    spec=json.dumps(scope['spec'],sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
    demand(hashlib.sha256(spec).digest()==profile and scope['spec']['width']==8
           and scope['spec']['cap']==35, 'scope changed')
    selected='sealed-result.json' if sealed else 'current.json'
    demand((BUNDLE/'v60'/selected).is_file(), 'missing v60 '+selected)
    frozen,earlier=prior_ranks(scope,prior)
    parents,certified,active,receipts=prior_state(prior,profile)
    print('Checking',selected,'from',len(certified),'prior parents',len(active),'receipts',flush=True)
    expect_paths(profile,scope,parents,earlier,frozen,certified,active,receipts,
                 None,None,None,60,snapshot=selected)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sealed',action='store_true')
    check(parser.parse_args().sealed)

"""Search a bounded black win. Export JSON or independently replay a saved certificate."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from integrity import PROOF, check

sys.path.insert(0, str(PROOF / 'work/v75'))
from kill import api

def square(word):
    word = word.upper()
    if not re.fullmatch(r'[A-O](?:[1-9]|1[0-5])', word):
        raise ValueError('bad cell: '+word)
    return ord(word[0])-65+15*(15-int(word[1:]))

def label(i):
    return chr(65+i%15)+str(15-i//15)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--line', default='H8 G15 I7 I15 G9 H15', help='even number of stones')
    parser.add_argument('--lock', help='optional first black move')
    parser.add_argument('--limit', type=int, default=10, help='1–19 plies including Black')
    parser.add_argument('--budget', type=int, default=300000, help='work ticks, 0 = unlimited')
    files = parser.add_mutually_exclusive_group()
    files.add_argument('--save', type=Path)
    files.add_argument('--verify', type=Path)
    args = parser.parse_args()
    check()
    p = bytes(map(square,args.line.split()))
    lock = square(args.lock) if args.lock else -1
    subprocess.run(['sh','build.sh'],cwd=api.HERE,check=True)
    if args.verify:
        token = json.loads(args.verify.read_bytes())
    else:
        result = api.search(p,args.limit,args.budget,lock)
        if result['status'] != 'WIN':
            print('UNKNOWN: no verified win found within this search')
            return 2
        token = result['token']
    receipt = api.verify(p,token,args.limit,lock)
    if args.save:
        # Avoid quietly overwriting an existing certificate.
        with args.save.open('x',encoding='utf-8') as out:
            json.dump(token,out,separators=(',',':'))
            out.write('\n')
    print('PASS',args.line,'->',label(receipt['b']), 'in',receipt['d'],'plies')
    print('certificate',token['sha256'])
    print(json.dumps(receipt,sort_keys=True))
    return 0

if __name__ == '__main__':
    sys.exit(main())

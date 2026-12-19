"""Verify whether White can survive the last <=10 plies (five Black turns).
One prefix per line. Odd prefixes ask for the first White move. SAFE and
WHITE_WIN have replayable witnesses. LIMIT and UNKNOWN are inconclusive.
SPDX-License-Identifier: GPL-3.0-only
"""
import argparse, sys, json
from pathlib import Path
from defense import Worker, Replay, accept, parsed, need

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--through',type=int,required=True,help='absolute odd final Black ply, at most 35')
    p.add_argument('--cap',type=int,default=200000)
    p.add_argument('--width',type=int,default=10)
    p.add_argument('--out',type=Path,default=Path('build/tail10'))
    p.add_argument('--bank',type=Path)
    p.add_argument('--advice',type=Path)
    p.add_argument('--cross',action='store_true',help='also run the independent Python checker')
    p.add_argument('--file',default='-')
    args=p.parse_args()
    need(3<=args.through<=35 and args.through%2 and args.cap>0 and 1<=args.width<=225,'invalid bounds')
    settings=dict(FOLD=5,CACHE=4,CBITS=13)
    if args.bank:settings.update(BANK=str(args.bank))
    if args.advice:settings.update(ADVICE=str(args.advice),NEAR=4)
    with Worker(args.through,args.cap,args.width,settings=settings)as search, Replay(cross=args.cross)as check:
        for line in sys.stdin if args.file=='-' else Path(args.file).read_text().splitlines():
            if not line.strip():continue
            q=parsed(line)
            need(1<=args.through-len(q)<=10,'not a final-ten-ply position')
            rec,d=search.search(q)
            accept(rec,d,check,q,args.out)
            print(json.dumps(rec),flush=True)
if __name__=='__main__':main()

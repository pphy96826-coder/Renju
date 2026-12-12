"""Negative evidence only. Check every alternative Black placement against the original referee."""
from load60 import *
import fastdead59 as defense
def audit():
    locked60()
    data=read(HOME59/'joint.json')['todo'];r=Referee();rows=[];stats=Counter()
    try:
        for h in (h for vs in data.values() for h in vs):
            p=bytes.fromhex(h);why,white,black=defense.inspect(p)
            if black or not white:continue
            require(not V.fives(p) and all(w not in p for w in white),'geometry')
            remain=[b for b in range(225) if b not in p and (len(white)>1 or b!=white[0])]
            out=V.ask_many(r,[(p,dict(black=b)) for b in remain])
            require(len(out)==len(remain),'truncated')
            counter=Counter()
            for b,o in zip(remain,out):
                w=next(v for v in white if v!=b)
                require(V.extends_white_five(p+bytes([b,w])),'no white win')
                require(o in ({'error':'White can win or draw immediately'},{'terminal':2}),(h,b,w,str(o)[:170]))
                counter[o.get('error','nonblack_terminal')]+=1
            stats.update(counter);rows.append(dict(p=h,white=white,rejected=counter))
    finally:r.close()
    stat=Counter(len(r['white']) for r in rows)
    require(len(rows)==280 and stat[1]==241,'cohort')
    atomic(HOME60/'defense.json',dict(base=HASH59,source=sha((HOME59/'joint.json').read_bytes()).hex(),referee=sha(Path('course-proof').read_bytes()).hex(),stats=stats,rows=rows))
    print('DEFENSE',stat,stats,flush=True)
if __name__=='__main__':audit()



"""Regression for last-move-dependent fouls in a shared H9 proof index."""
import gzip, json, tempfile
from pathlib import Path as P
from check import symmetry
from defense import parsed, encode, need
from reference import OK, THREES, judge
from forest import Forest, reusable_reply
from h9_catalog import Catalog, position

BAD=parsed('H8 H9 K8 I8 J7 I6 I9 J6 L7 K6 H6 J9 J10 K11 M7 M6 L6 K7 L8')
GOOD=parsed('H8 H9 K8 I8 J7 I6 I9 J6 J10 K11 L7 K6 H6 J9 M7 K7 L8 M6 L6')
WIN=parsed('H8 H9 A1 I9 C2 J9 E3 K9 G4')

def verdict(q):
    return judge(sum(1<<x for x in q[:-1:2]),sum(1<<x for x in q[1::2]),q[-1])[0]
def write(parent,h,token):
    path=parent/'partial'/'item.gz'
    data={'q':h[:-1],'through':33,'parts':{'-1':(0,1),str(h[-1]):(1,len(token))},'todo':[h[-1]]}
    body=(json.dumps(data)+'\n').encode()
    path.write_bytes(gzip.compress(body+bytes([255])+token))
    (parent/'summary.json').write_text('{}')
    (parent/'roots.jsonl').write_text(json.dumps({'head':encode(h[:-1]),'result':'LIMIT','partial':'item.gz','failures':[],'through':33})+'\n')
    return path,len(body)+1
def run():
    with tempfile.TemporaryDirectory() as tmp:
        d=P(tmp);(d/'partial').mkdir()
        for t in range(8):
            src,dst=(tuple(symmetry(x,t)for x in q)for q in (BAD,GOOD))
            need(position(src)==position(dst) and verdict(src)==THREES and verdict(dst)==OK,'failed to reproduce history')
            path,_=write(d,src,b'\xfe')
            index=Catalog();index.add_parts(src[:-1],path)
            need(index.lookup(dst,position(dst))is None,'reused foul as a reply')
            # The prior lookup must not shadow a real move when a later
            # candidate for the same post-move position arrives.
            backup=d/'actual.gz'
            path.rename(backup)
            index.headers[0]=(src[:-1],backup)
            path,_=write(d,dst,b'\x01\x02')
            index.add_parts(dst[:-1],path)
            match=index.lookup(dst,position(dst))
            need(match and match[2]==dst and match[0]==2,'lost an alternative fragment')
        write(d,BAD,b'\xfe')
        g=Forest(33)
        g.collect([d],[],[GOOD],[],True)
        need(g.k(GOOD)not in g.true and g.choose(GOOD).price>0,'legacy collector reused a foul')
        f,off=write(d,WIN,bytes(parsed('L9')))
        need(reusable_reply(WIN[:-1],WIN[-1],f,off,1),'lost terminal White response')
        f,off=write(d,GOOD,b'\xfe')
        try:reusable_reply(GOOD[:-1],GOOD[-1],f,off,1)
        except ValueError as exc:need('incorrect foul marker' in str(exc),'wrong reason')
        else:raise AssertionError('invalid marker accepted')
    print('PASS source L8 double-three / target L6 legal, 8 symmetries, fallback and invalid marker checks')
if __name__=='__main__':run()

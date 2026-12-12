"""Independently replay positive VCF edges and recompute the paired counts."""
from pathlib import Path
import json,sys,hashlib
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]
sys.path.insert(0,str(WORK/'math_proof'))
from reference import ALL,bits,completions,judge,OK,FIVE
from transfer import prefix,ZONE

def require(condition, message):
    if not condition:raise ValueError(message)

def replay(a, groups):
    B0,W0,A0=prefix(a)
    legal=ALL&~(B0|W0)
    covered={}
    used=0
    for encoded,d,h in groups:
        m=int(h,16)
        require(m>0 and not m&~legal and not m&used,'overlap, occupied or outside')
        used|=m
        line=bytes.fromhex(encoded)
        require(type(d) is int and d>0 and d%2 and len(a)+1+d<=35,'horizon')
        for w in bits(m):
            B,W,A=prefix(a+bytes([w]))
            for j,b in enumerate(line):
                require(b<225 and A & (1<<b),'Black outside area')
                result=judge(B,W,b)[0]
                if result==FIVE:
                    require(2*j+1==d,'wrong immediate depth')
                    break
                require(result==OK,'forbidden move')
                B|=1<<b;A|=ZONE[b]
                require(not completions(W,B,False),'White counter')
                ends=completions(B,W)
                require(ends,'not forcing')
                if ends&(ends-1):
                    require(2*j+3==d,'wrong fork depth')
                    break
                W|=ends;A|=ZONE[ends.bit_length()-1]
            else:raise ValueError('incomplete witness')
            covered[w]=d
    return covered

def run():
    data=json.loads((HERE/'ranked.json').read_bytes())
    witness=json.loads((HERE/'witnesses.json').read_bytes())
    pairs=json.loads((HERE/'pairs.json').read_bytes())
    done=set()
    summary={}
    total=0
    for key,sha in data['inputs'].items():
        f=WORK/'bundle60/v74'/key/'scores.json'
        require(hashlib.sha256(f.read_bytes()).hexdigest()==sha,'input digest')
    for row in data['rows']:
        p=row['p']
        for opt in row['choices']:
            q=p+bytes([opt['b']]).hex()
            actual=replay(bytes.fromhex(q),witness[q])
            require(len(actual)==opt['covered'] and len(actual)+opt['missing']==224-len(p)//2,
                    'coverage mismatch')
            require(max(actual.values(),default=0)==opt['known_depth'],'depth mismatch')
            total+=len(actual);done.add(q)
    require(done==set(witness) and total==data['summary']['covered'],'witness linkage')
    require(set(pairs)=={r['p'] for r in data['rows']},'unpaired result')
    for strategy in ('baseline','strict','cost'):
        results=summary[strategy]={}
        selected=0
        for row in data['rows']:
            x=next(s for s in row['choices'] if s['b']==row[strategy])
            selected+=x['missing']
            require(0<=pairs[row['p']][strategy]['unresolved_after_probe']<=x['missing'],'bad count')
        require(selected==data['summary']['left_'+strategy],'selection mismatch')
        results['before_probe']=selected
        for f in ('ticks','unresolved_after_probe'):
            results[f]=sum(x[strategy][f] for x in pairs.values())
    summary.update(boards=len(pairs),moves=len(witness),replayed=total)
    print(json.dumps(summary))
    (HERE/'checked.json').write_text(json.dumps(summary,indent=2)+'\n')
if __name__=='__main__':run()

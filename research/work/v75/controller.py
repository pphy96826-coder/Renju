"""A P0 decision node: require a certificate for each physical White reply.
The score selector controls work only. No heuristic can discharge an obligation.
"""
from ledger import *
from mass import verify as verify_vcf,probe
from kill.api import search,verify
from transfer.api import reduce_rows
from transfer.verify import verify as verify_tree
from cost.api import rank
from sweep import PINS,bind
import time,os,sys,math,multiprocessing as mp
def pin(p):return PINS.get(colored(p),-1)
def historical_candidates():
    """Create self-contained offers from previous 8-response evaluation runs."""
    bench=read(HERE/'cost/ranked.json');witnesses=read(HERE/'cost/witnesses.json')
    tables={}
    for name,hash_ in bench['inputs'].items():
        raw=(HERE.parent/'bundle60/v74'/name/'scores.json').read_bytes()
        need(hashlib.sha256(raw).hexdigest()==hash_,'reranked history')
        tables[name]={r['p']:r['opts']for r in json.loads(raw)['rows']}
    chosen=[]
    for item in bench['rows']:
        p=bytes.fromhex(item['p']);offers=[]
        permitted={r['b']for r in item['choices']}
        for o in tables[item['source']][p.hex()]:
            b=o['b']
            if b not in permitted:continue
            a=p+bytes([b])
            offers.append(dict(b=b,ws=o['ws'],scores=[s['rate']for s in o['scores']],length=o['length'],
                     lines=witnesses[a.hex()]))
        need(len(offers)==len(permitted),'lost alternatives')
        chosen.append(dict(p=p.hex(),offers=offers))
    return chosen
def load_candidates():
    write(OUT/'offers.json.gz',historical_candidates())
def coverage(p,o):
    a=p+bytes([o['b']]);seen=0;known={}
    for line,d,s in o.get('lines',[]):
        m=int(s,16);v=bytes.fromhex(line)
        need(not m&seen,'overlap')
        verify_vcf(a,[v],[[[0,d,m]],[]]);seen|=m
        known.update({w:d for w in bits(m)})
    for token in o.get('trees',[]):
        xs=verify_tree(a,token)['depths']
        for w,d in xs.items():known[w]=min(d,known.get(w,36))
    return {w:d for w,d in known.items() if pin(a+bytes([w]))<0}
def config(p,offers):
    inputs=[]
    for o in offers:
        row={k:o[k]for k in ('b','ws','scores','length')if k in o}
        row.update(covered=coverage(p,o),failures={})
        inputs.append(row)
    return inputs
_BUDGETS=((9,15000),(15,50000),(15,180000),(19,200000))
_FIELDS=('b','floor','missing','covered','decision','cost')

def _settings(rounds,width,slack):
    need(type(rounds) is int and rounds>=0 and type(width) is int and width>0
         and type(slack) in (int,float) and 0<=slack<=1,'invalid scheduling settings')

def decide(p,offers,rounds=4,width=4,floor_slack=0):
    """Default preserves maximin, followed by least estimated remaining work.
    Unknown is retriable. A stalled action may be bypassed but is kept available.
    """
    _settings(rounds,width,floor_slack)
    rows=config(p,offers)
    selected=-1;stalls=0;history=[];extra=[];ticks=0
    trace=dict(version=2,rounds=rounds,width=width,floor_slack=floor_slack,batches=[])
    for batch in range(rounds+1):
        order=rank(p,rows,locked=pin(p),current=selected,stalls=stalls,floor_slack=floor_slack if batch else 0)
        if not order:break
        best=order[0];b=best['b'];a=p+bytes([b])
        history.append({k:best[k]for k in _FIELDS})
        if best['terminal'] or not best['missing'] or batch==rounds:break
        if b!=selected:stalls=0
        selected=b
        row=next(r for r in rows if r['b']==b)
        events=[];trace['batches'].append(events)
        # A real physical White point, never pass as a substitute.
        for w in best['todo'][:width]:
            if w in row['covered']:continue
            q=a+bytes([w]);fails=row['failures'];attempt=fails.get(w,0)
            limit,budget=_BUDGETS[min(len(_BUDGETS)-1,attempt)]
            z=search(q,limit,budget,pin(q))
            need('ticks'in z['stats'],'probe failure');ticks+=z['stats']['ticks']
            need(z['status'] in ('WIN','UNKNOWN'),'invalid probe result')
            # Preserve positive witnesses for discarded choices as well. Negative
            # trials are telemetry only and cannot establish a loss or a win.
            events.append([w,limit,budget,z['stats']['ticks'],z.get('token')])
            if z['status']!='WIN':
                fails[w]=attempt+1
                continue
            token=z['token'];also=[w];row['covered'][w]=z['d']
            for v in best['todo']:
                if v in row['covered'] or token['b']==v:continue
                r=a+bytes([v])
                try:res=verify(r,bind(r,token),limit,pin(r))
                except ValueError:continue
                row['covered'][v]=res['d'];also.append(v)
            extra.append([b,token,also])
        # Measure progress at the parent, not number of generated leaf records.
        stalls+=1
    b=history[-1]['b'] if history else None
    evidence=[r for r in extra if r[0]==b]
    return dict(p=p.hex(),history=history,selected=b,records=evidence,ticks=ticks,trace=trace)
def _check_snapshot(h,expected):
    need(type(h) is dict and h.keys()==set(_FIELDS),'bad history row')
    for k in ('b','covered','missing'):
        need(type(h[k]) is int and h[k]==expected[k],'history '+k)
    need(h['decision']==expected['decision'],'decision label')
    need(h['floor']==expected['floor'] and (h['floor'] is None or type(h['floor']) in (int,float)),
         'minimum rate')
    need(type(h['cost']) in (float,int) and math.isclose(h['cost'],expected['cost'],
         rel_tol=1e-13,abs_tol=1e-13),'cost mismatch')

def _replay_trace(p,rows,record):
    """Recompute the exact work queue without starting the search engine."""
    trace=record['trace']
    need(type(trace) is dict and type(trace.get('version')) is int and trace['version']==2,
         'unsupported history version')
    rounds,width,slack=trace['rounds'],trace['width'],trace['floor_slack']
    _settings(rounds,width,slack)
    batches=trace['batches'];history=record['history']
    need(type(batches) is list and len(batches)==max(0,len(history)-1)<=rounds,'bad batch count')
    selected=-1;stalls=0;ticks=0;extras=[]
    by_b={r['b']:r for r in rows}
    for i in range(len(batches)+1):
        order=rank(p,rows,locked=pin(p),current=selected,stalls=stalls,
                   floor_slack=slack if i else 0)
        if not order:
            need(not history and not record['records'] and record['ticks']==0,'empty history')
            return False
        need(history,'lost first selection')
        best=order[0];b=best['b'];a=p+bytes([b])
        _check_snapshot(history[i],best)
        row=by_b[b];covered=row['covered'];fails=row['failures']
        if not best['missing'] or i==rounds:
            need(i==len(batches) and record['selected']==b,'premature or late stop')
            need(ticks==record['ticks'],'total work mismatch')
            evidence=[entry for entry in extras if entry[0]==b]
            # Type-sensitive comparison also rejects bool substituted for a point.
            encode=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)
            need(encode(evidence)==encode(record['records']),'unbound selected proof')
            return best['terminal'] or set(covered)==set(range(225))-set(a)
        need(i<len(batches) and type(batches[i]) is list,'lost trials')
        events=batches[i];cursor=0
        for w in best['todo'][:width]:
            if w in covered:continue
            need(cursor<len(events),'missing trial')
            step=events[cursor];cursor+=1
            need(type(step) is list and len(step)==5 and all(type(x) is int for x in step[:4]),
                 'bad trial fields')
            point,limit,budget,count,t=step
            attempt=fails.get(w,0)
            need(point==w and (limit,budget)==_BUDGETS[min(len(_BUDGETS)-1,attempt)],'wrong probe')
            need(0<=count<=budget+1,'bad tick count')
            ticks+=count
            if t is None:
                fails[w]=attempt+1
                continue
            q=a+bytes([w]);covered[w]=verify(q,t,limit,pin(q))['d']
            also=[w]
            # Derive the transfer set from the actual boards, including any pins.
            for v in best['todo']:
                if v in covered or t['b']==v:continue
                r=a+bytes([v])
                try:d=verify(r,bind(r,t),limit,pin(r))['d']
                except ValueError:continue
                covered[v]=d;also.append(v)
            extras.append([b,t,also])
        need(cursor==len(events),'extra trial')
        stalls=stalls+1 if selected==b else 1
        selected=b
    raise ValueError('incomplete history')

def _legacy(p,rows,record):
    """Old format has no discarded proofs or trial events. Verify the exact
    initial order and all surviving positive evidence. Check necessary
    invariants on intermediate rows, never treat their counts as evidence."""
    order=rank(p,rows,locked=pin(p),floor_slack=0)
    history=record['history']
    if not order:
        need(not history and not record['records'] and record['ticks']==0,'empty legacy claim')
        return False
    need(history,'missing selection')
    _check_snapshot(history[0],order[0])
    choices={r['b']:r for r in order};seen={};previous=None;stalls=0
    for i,h in enumerate(history):
        need(type(h) is dict and h.keys()==set(_FIELDS) and type(h['b']) is int and h['b'] in choices,
             'unavailable historical choice')
        b=h['b'];initial=choices[b];n=h['missing'];c=h['covered']
        need(type(n) is int and type(c) is int and n+c==initial['total'] and
             0<=n<=seen.get(b,initial['missing']),'inconsistent legacy coverage')
        need(h['floor']==initial['floor'] and (h['floor'] is None or type(h['floor']) in (float,int)),
             'wrong legacy floor')
        need(type(h['cost']) in (int,float) and math.isfinite(h['cost']) and h['cost']>=n and
             (n!=0 or h['cost']==0),'legacy cost')
        if not n:
            need(i==len(history)-1,'continued after proof')
            label='immediate' if initial['terminal'] else 'review'
        elif pin(p)>=0:label='locked'
        elif previous is None:label='start'
        elif b==previous:label='retry' if stalls>=2 else 'keep'
        elif stalls>=2 or (choices[previous]['floor'] is not None and choices[previous]['floor']<.5):
            label='backtrack'
        else:label='replace'
        need(h['decision']==label,'invalid legacy transition')
        if b not in seen:
            _check_snapshot(h,dict(initial,decision=label))
        seen[b]=n
        stalls=stalls+1 if b==previous else 1
        previous=b
    b=record['selected'];a=p+bytes([b])
    original=next(r['covered'] for r in rows if r['b']==b)
    for root,t,ws in record['records']:
        need(type(root) is int and b==root and type(ws) is list and ws and
             all(type(w) is int and 0<=w<225 for w in ws) and
             t['p']==(a+bytes([ws[0]])).hex(),'trial mismatch')
        for u,w in enumerate(ws):
            need(w not in original,'duplicate coverage')
            q=a+bytes([w]);original[w]=verify(q,bind(q,t) if u else t,19,pin(q))['d']
    result=rank(p,[dict(b=b,covered=original)],locked=pin(p),floor_slack=0)
    need(result and result[0]['missing']==history[-1]['missing'],'unverified action')
    return result[0]['terminal'] or set(original)==set(range(225))-set(a)

def check(offer,record):
    """Offers are trusted inputs. Neither rankings nor failed searches prove a win."""
    try:
        p=bytes.fromhex(offer['p'])
        need(p.hex()==record['p'],'source mismatch')
        h=record['history'];b=record['selected']
        need(type(h) is list and type(record['records']) is list and
             type(record['ticks']) is int and record['ticks']>=0,'bad history')
        need((not h and b is None) or (h and type(b) is int and b==h[-1]['b']),'selected mismatch')
        rows=config(p,offer['offers'])
        return (_replay_trace if 'trace' in record else _legacy)(p,rows,record)
    except (KeyError,TypeError,IndexError,AttributeError,OverflowError) as error:
        raise ValueError('invalid decision data') from error

def check_traced(offer,record):
    need(type(record) is dict and 'trace' in record,'trial history required')
    return check(offer,record)
def testone(item):
    p=bytes.fromhex(item['p'])
    z=decide(p,item['offers']);ok=check_traced(item,z)
    return z,ok
def run(n):
    data=read(OUT/'offers.json.gz');t=time.monotonic()
    # Initialise the native library before forking.
    from cost.api import _lib
    _lib()
    with mp.get_context('fork').Pool(n)as pool:results=pool.map(testone,data,chunksize=1)
    out=dict(source=SOURCE,results=results)
    write(OUT/'decisions.json.gz',out)
    print('LIVE_DECISIONS',len(results),sum(int(ok)for z,ok in results),
          sum(any(h['decision']=='backtrack' for h in z['history'])for z,ok in results),
          sum(z['ticks']for z,ok in results),round(time.monotonic()-t,2),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='offers':load_candidates()
    else:run(int(sys.argv[1]))

"""Recheck all certificates and report only direct first-pass misses as marginal gains."""
import donate as d
from donate import *
from checklocks import guard
def audit():
    gc.disable()
    d.PINMASKS=locks()
    base={h for g in TAG for h,t,_ in read(OUT/f'pass-{g}.json.gz') if not t}
    prior={q.hex()for q,bs in original().items()if len(q)>4 and bs and colored(q)not in PINS}
    trace={row[0]:row for row in read(D/'attempts.json.gz')}
    assert set(trace)==base|prior and base.isdisjoint(prior)
    reordered={row[0]:row for row in read(D/'flex_audit.json.gz')}
    direct=read(D/'results.json.gz')
    assert set(reordered)==base-{h for h,t,_ in direct}
    recovered=direct+read(D/'flex.json.gz')
    final=[];proofs=[]
    for h,t,src in recovered:
        q=bytes.fromhex(h)
        assert guard(q,t) and group(q)in TAG and len(q)>4 and h in trace
        verified(q,t)
        s=verify(q,token(q,t),19,PINS.get(colored(q),-1))
        _,hx,r,o,*extra=src.split('/')
        item=dict(target=seq(q),source=seq(bytes.fromhex(hx)),transform=int(r),origin=cell(int(o)),black=cell(s['b']),checked=s)
        proofs.append(item)
        final.append([h,t,trace[h][3]+(reordered[h][1]if h in reordered else 0)])
    def totals(keys):
        return dict(gaps=len(keys),matched=sum(int(trace[h][2]>0)for h in keys),eligible=sum(int(trace[h][3]>0)for h in keys),replays=sum(trace[h][3]for h in keys),verified=sum(h in keys for h,t,_ in recovered))
    report=dict(pass_misses=totals(base),prior_unpinned=totals(prior),per_opening={g:totals({h for h in base if group(bytes.fromhex(h))==g})for g in TAG},
                secondary=dict(gaps=len(reordered),replays=sum(v[1]for v in reordered.values()),verified=len(recovered)-len(direct)),proofs=proofs,
                note='Template candidates only. Mandatory exact verification and pinned descendants on the target. No fresh tactical search. Cost measures attempts, not engine ticks.')
    dump(D/'report.json',report)
    dump(OUT/'localpatch.json.gz',sorted(final))
    print(json.dumps(report,indent=2))
if __name__=='__main__':audit()

"""Offline E11 trial report. Run next to proof68.py with the unmodified v68 study files."""
from proof68 import *
ROOT=Path(__file__).resolve().parent
D=ROOT/'v68'
def audit():
    report=Audit(ROOT)
    result=report.run()
    doc=read(D/'session.json');end=doc['history'][-1];coverage=read(D/'coverage.json')
    def sha(name):return sha256((D/name).read_bytes()).hexdigest()
    need(coverage['base']==BASE and coverage['trial']==sha('session.json') and
         coverage['partial']==sha('partial.json.gz') and coverage['orders']==sha('trial-orders.json'),'support receipt')
    need(coverage['ranks']==len(read(D/'trial-orders.json')),'missing orders')
    want=set();left=[];decisions=[]
    for h in end['selected']:
        a=bytes.fromhex(h)
        r,=[v for v in end['choices'] if v['a']==h]
        decisions.append([co(a[3]),co(a[-1]),8-len(r['left']),[co(m) for m in r['left']]])
        if not r['left']:continue
        for w in r['ws']:
            q=a+bytes([w])
            if w in r['left']:left.append(raw(q))
            else:want.add(q)
    partial=read(D/'partial.json.gz')
    need(len(partial)==len(want)==coverage['graphs'],'inconsistent supplementary claims')
    for c in partial:
        g=Graph(c,report.reg)
        need(g.p in want,'unexpected supplementary claim')
        want.remove(g.p)
    need(not want and end['coverage']==coverage['coverage']==8*result['session']['verified_roots']+len(partial)
         and len(set(left))==end['missing'],'invalid coverage')
    need(doc['labels']==['target']+['close'+str(i) for i in range(len(doc['history'])-1)],'missing batch')
    runs=[];seen=set()
    for i,n in enumerate(doc['labels']):
        loc=D/n
        plan=read(loc/'plan.json');summary=read(loc/'summary.json');stats=Counter()
        need(plan['profile']==PROFILE and summary['complete'],'input profile')
        if i:need(sum(v[2] for v in doc['history'][i-1]['queued'])==len(plan['tasks']),'scheduled size')
        for h in plan['tasks']:
            q=hx(h);need(raw(q) not in seen,'duplicate board',h);seen.add(raw(q))
            z=read(loc/(h+'.json.gz'));need(z['path']==h and z['profile']==PROFILE,'foreign result')
            if z['closed']:need(len(z['proofs'])==1 and not z['gaps'] and bytes(z['proofs'][0]['graph']['path'])==q,'wrong root')
            for c in z['proofs']:
                g=Graph(c,report.reg);need(g.p.startswith(q),'wrong path')
            stats.update(tasks=1,solved=int(z['closed']),certificates=len(z['proofs']),nodes=sum(c['nodes'] for c in z['proofs']),queries=z['counts'].get('black',0))
        need(dict(stats)==summary['stats'],'bad batch statistics')
        stage=doc['history'][i]
        runs.append(dict(name=n,seconds=round(summary['seconds'],3),solved=stats['solved'],tasks=stats['tasks'],
            coverage=stage['coverage'],open=stage['missing'],closed=stage['closed'],planning=stage['plan_s'],issuing=stage['issue_s']))
    need(not (report.reg.used-report.reg.book),'unregistered positions')
    node_count=sum(v['nodes'] for v in result['claims'].values())
    return dict(source=BASE,study=sha('session.json'),runs=runs,choices=decisions,parents=len(result['claims']),nodes_by_parent_sum=node_count,
                extra_claims=len(partial),distinct_tasks=len(seen),session_init_seconds=doc['init_s'],session_loop_seconds=doc['loop_s'],
                adjudication_seconds=read(D/'verified.json')['s'],result=result)
if __name__=='__main__':print(json.dumps(audit(),ensure_ascii=False,indent=2))

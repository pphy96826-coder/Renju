"""Checked board-by-board timing comparisons for the v74 report."""
from pathlib import Path
import json,statistics
def read(p):return json.loads(p.read_bytes())
def ok(t):
    if not t:raise ValueError('unmatched worker measurements')
def measurements(d):
    bench=read(d/'splitbench.json')
    rows=bench['measurements']
    ok([r['workers'] for r in rows]==[1,4,4,1])
    ok(bench['matched']==48 and len(bench['cases'])==12)
    for case in bench['cases']:
        ok(len(case)==4 and len(set(c[0] for c in case))==1 and len(set(c[1] for c in case))==4)
    for row in rows:
        ok(row['candidates']==len(row['hashes'])==48 and row['hashes']==rows[0]['hashes'])
        ok(row['records']==35 and row['closed']==0)
    t1,t4=[statistics.mean(r['seconds'] for r in rows if r['workers']==n) for n in (1,4)]
    medians=[]
    common=None
    for first in [139,145]:
        dt=[]
        for i in range(first,first+6):
            folder=d/f'wave{i}'
            dt.append(read(folder/'complete.json')['seconds'])
            if first==145:
                x=read(folder/'capacity.json')
                ok(x['limit']==x['processes']==len(x['tasks'])==128)
                ok(min(x['tasks'].values())>0)
                ok(sum(x['tasks'].values())==len(read(folder/'jobs.json'))+x['spares']+x['split'])
                ok(len(x['targets'])==7 and sum(len(a[1])for a in x['targets'].values())==x['split'])
                common=set(x['tasks']) if common is None else common&set(x['tasks'])
        medians.append(statistics.median(dt))
    ok(len(common)==128 and len(common&set((d/'old-workers.txt').read_text().split()))==46)
    stable=d/'standby.json'
    idle=read(stable) if stable.exists() else None
    last=164
    final=''
    if idle and idle['wave']==212 and idle['draining']==0:
        ok(common==set(map(str,idle['workers'])))
        ok(not read(d/'q212.json')['frontier'])
        last=211
    assigned=jobs=split=spare=0
    for i in range(145,last+1):
        base=d/('wave%d'%i); x=read(base/'capacity.json')
        ok(set(x['tasks'])==common and all(c>0 for c in x['tasks'].values()))
        ok(x['processes']==x['limit']==128 and x['split']==sum(len(choices) for y,choices in x['targets'].values()))
        ok(len(read(base/'jobs.json'))+x['split']+x['spares']==sum(x['tasks'].values()))
        assigned+=sum(x['tasks'].values())
        jobs+=len(read(base/'jobs.json'))
        split+=x['split']
        spare+=x['spares']
    if last==211:
        ok(jobs+split+spare==assigned)
        final=f'第 212 批签发最后一组证书后，队列清空。同一批 128 个进程已转为待命，未关闭。'
    return f"""
## 同一缺口的并发搜索

从 12 个实际局面各取 4 个不同候选黑着，逐局等待 4 个候选完成再进入下一局。按单进程、4 进程、4 进程、单进程的顺序各跑一轮。单进程平均 {t1:.2f} 秒，4 进程平均 {t4:.2f} 秒，候选筛查快 {t1/t4:.2f} 倍。每轮 48 个动作的结果、候选子树和未解应手摘要逐项相同。该测试只做固定节点预算的首层搜索和短杀判断，产生了 35 条记录，没有直接闭合测试入口。

第 145 批保留原 46 个常驻进程并增加 82 个。第 145 至 {last} 批的进程编号集合一致，128 个搜索进程连续 {last-144} 批都领到了任务，共分派 {assigned:,} 项。其中主任务 {jobs:,} 项，固定候选黑着的任务 {split:,} 项，备用任务 {spare:,} 项。统计包含重试。{final}第 145 至 150 批的 7 个缺口每批都分到了不同黑着的并发试算。先给不同缺口分配工作，再根据父节点闭合收益和等待时间补充。普通任务、同一盘面的不同黑着与备用任务共用这批进程。复验在独立进程中运行。

第 139 至 144 批与第 145 至 150 批相比，主任务批次耗时中位数从 {medians[0]:.2f} 秒降至 {medians[1]:.2f} 秒。局面和任务数都有变化，计时不含排程、后续仍在运行的备用任务和最终复验。这两组数据不能推导整棵树的证明提速。
"""

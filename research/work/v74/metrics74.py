"""Read-only benchmark checks using committed local files."""
from pathlib import Path
import hashlib,json,ast
from collections import Counter
def read(f):return json.loads(f.read_bytes())
def check(cond):
    if not cond:raise ValueError("inconsistent benchmark data")
def metrics(d):
    gs=read(d/'src/scanbench.json')
    a,b=[read(d/('compare%03d.json'%i)) for i in (70,71)]
    for x in a,b:check(x['old']==x['new'] and len(x['old'])==64)
    long=read(d/'long/scores.json')
    opts=[o for r in long['rows'] for o in r['opts']]
    for o in opts:
        check(len(o['ws'])==len(set(o['ws']))==len(o['scores'])==8)
        check(o['floor']==min(x['rate']for x in o['scores'])and all(x['ms']==5100 for x in o['scores']))
    full=read(d/'projection-full.json')
    x,y=full
    hashes=['706162537e54','706162546f53']
    first,second=[read(d/'claims'/(h+'.json'))for h in hashes]
    check(first['graph']['nodes'][1:]==second['graph']['nodes'][1:])
    check(x['digests']==y['digests']==[first['digest'],second['digest']] and x['mode']=='shared'and y['mode']=='original')
    stream=[read(d/'markers'/(h+'.json'))for h in hashes]
    check(len(stream[0])==len(stream[1])==2040 and all(j['token']==k['token']for j,k in zip(*stream)))
    fast,slow=read(d/'judge-bench.json')
    check(fast['digest']==slow['digest']==first['digest'] and fast['n']==8 and slow['n']==1)
    record=next(x for x in (d/'judgepair.log').read_text().splitlines() if x.startswith('PAIR_OK '))
    _,elapsed,digests=record.split(' ',2)
    check(list(ast.literal_eval(digests))==x['digests'])
    check('REJECTED ValueError' in (d/'verify-compare.log').read_text())
    elapsed=float(elapsed)
    counts=Counter()
    for i in (92,93):
        wave=d/('wave%03d'%i)
        counts.update(read(wave/'complete.json')['counts'])
    return f"""
## 换序复用与实测速度

以下两条路线在黑七后到达同一棋盘。

- H8 H9 I9 I10 G7 J10 **G8**
- H8 H9 I9 J10 G8 I10 **G7**

两份历史补证分别保留入口，后续 {len(first['graph']['nodes'])-1:,} 个节点逐项相同。两入口共用的短杀还原任务从 4,080 个减到 2,040 个。只合并还原时，这对证书的复验耗时从 {y['seconds']:.2f} 秒降至 {x['seconds']:.2f} 秒。随后每个入口各用 6 个独立裁判进程预取结果，同一对证书复验用时 {elapsed:.2f} 秒。两个入口仍分别签发，两个摘要均与原来相同。对照在同一服务器先后执行，负载可能波动。

原裁判的批量接口保留每条完整棋序、检查动作及结果顺序。签发时，原验证程序仍逐点检查，未预取的请求直接调用原裁判。在 14,536 节点的单证书测试中，单路与 8 路结果逐项相同。把冲四首着改为已占位置的负例被拒绝。

|对照项目|原来|本次|校验方式|
|---|---:|---:|---|
|单份证书的裁判复验|{slow['seconds']:.2f} 秒|{fast['seconds']:.2f} 秒|8 路预取，单次对照快 {slow['seconds']/fast['seconds']:.2f} 倍|
|两份换序证书的还原和复验|{y['seconds']:.2f} 秒|{elapsed:.2f} 秒|共用短杀还原，两组裁判并行，单次对照快 {y['seconds']/elapsed:.2f} 倍|
|第 70 批首次缓存展开|{a['original_s']:.2f} 秒|{a['cached_s']:.2f} 秒|闭合入口、待证棋序与回退集合的摘要一致|
|第 71 批预热后展开|{b['original_s']:.2f} 秒|{b['cached_s']:.2f} 秒|结果摘要一致，展开步骤快 {b['original_s']/b['cached_s']:.2f} 倍|
|备选黑着后的白应几何排序|CPU 核对 {gs['verified']:,} 盘|GPU 用 {gs['elapsed_ms']:.1f} 毫秒评估 {gs['responses']:,} 盘|抽查的几何评分逐个相同，未作胜负裁决|

加时对照检查了 {len(long['rows'])} 个局面中的 {len(opts)} 个候选，每个候选含完整八应，每应预算 {long['ms']/1000:.1f} 秒。引擎报杀仅用于选点。第 92、93 批对强白应参考有 {counts['attempt_strong_sibling']} 次锁定首着试算，获得 {counts['proof_strong_sibling']} 个可重放短杀。局部相似及近似形合计 {counts['attempt_local']+counts['attempt_local_near']} 次试算，获得 {counts['proof_local']+counts['proof_local_near']} 个。以上是子任务命中数，不能累加到主树已闭合数。
"""

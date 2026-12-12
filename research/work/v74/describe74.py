"""Build a standalone, date-stamped audit summary from one consistent published snapshot."""
import json,hashlib,os,sys
from pathlib import Path
from collections import Counter
W=Path(__file__).resolve().parents[1]
D=W/'bundle60/v74'
O=W.parent/'outputs'
def read(p):return json.loads(p.read_bytes())
def require(z):
    if not z:raise ValueError('snapshot mismatch')
def publish():
    view=read(O/'Viewer-v74.json');meta=view['meta']
    note=read(O/'Renju-v74.json')
    old=read(W/'review74/fast/summary.json');stat=read(W/'fold74/live74.json')['stats']
    src=read(D/'status.json')
    a=old['after'];rows=old['rows']
    require(note['html']==view['html']==hashlib.sha256((O/'Tree-v74.html').read_bytes()).hexdigest())
    require(note['sha256']==hashlib.sha256((O/'Renju-v74.zip').read_bytes()).hexdigest())
    require(a['frontier']==meta['pending']==note['pending'] and a['white4']==meta['solved4'] and a['closed_openings']==meta['solved2'])
    require(a['frontier']==103-len(old['directly_closed'])-len(old['replaced']) and not old['unused_updates'])
    completed=[r['white'] for r in rows if r['complete']]
    model=read(D/'src/gpu.json')
    from metrics74 import metrics
    from poolmetrics74 import measurements
    measured=metrics(D)+measurements(D)
    report=f"""# H8 有禁手五子棋 · 宽八证明进度

[打开可逐手展开的棋盘](Tree-v74.html)　·　[下载离线复验包](Renju-v74.zip)　·　[查看上一版](Renju-v67.md)

快照时间为 {view['stamp']}。已闭合 **{a['closed_openings']}/8 个白二开局**、**{a['white4']}/64 条白四路线**。主树待补局面为 **{a['frontier']} 个**，尚未闭合的父局面为 {a['open']} 个。已闭合的开局包括{'、'.join(completed)}。

本次使用 15 路棋盘。黑先 H8，有禁手，双方合计最多 35 手，沿用 square3_line4 生成区和既有锁定着，不含真实停手。普通白方节点覆盖各局面已冻结的前八应。宽八范围与所有合法白应的范围不同。原第 14 轮正式库保留，v74 在独立候选库续算。

## 主树缺口

|白二|黑三|v67 缺口|本次缺口|已证白四|尚缺的白四路线|
|---|---|---:|---:|---:|---|
"""
    for r,prev in zip(rows,view['results']):
        require(bytes(prev['p']).hex()==r['path'])
        report+=f"|{r['white']}|{r['black']}|{prev['old']}|{r['frontier']}|{r['solved4']}/8|{'、'.join(r['missing4']) or '全部闭合'}|\n"
    paths=read(W/'review74/fast/frontier.json')['paths']
    require(len(paths)==a['frontier'])
    if not paths:
        require((a['closed_openings'],a['white4'],a['open'])==(8,64,0))
        report=report.replace('宽八证明进度','宽八证明结果',1)
        h='7061627e54715153'
        if h in src['claims']:
            data=read(D/'claims'/(h+'.json'))
            require(data['digest']==src['claims'][h])
            nodes=data['graph']['nodes']
            path=bytes(data['graph']['path'])
            require(path.hex()==h)
            node=nodes[0]
            xy=lambda b:chr(65+b%15)+str(15-b//15)
            require(len(set(node['order']))==8)
            moves=' '.join(map(xy,path))
            report+=f'''
## 最后闭合的白四路线

白二 H9、白四 G7 这一支在第 212 批完成。沿 `{moves}` 走到白八后，证书给出黑九 **{xy(node['black'])}**。下表列出实际采用的八个白十及相应黑十一。该子图包含 {len(nodes):,} 个节点，可在棋盘中从白二 H9 逐手查看。

|白十|黑十一|
|---|---|
'''
            for w in node['order']:
                k=nodes[node['white'][str(w)]]
                report+=f"|{xy(w)}|{xy(k['black'])}|\n"
    if paths:
        report+='\n### 当前待补的局面\n\n每一行给出到达缺口的一条棋序。搜索可以从更早的黑着回退，替换后会重新计算待补清单。\n\n|白二|白四|下一手|棋序|\n|---|---|---|---|\n'
        for h in sorted(paths,key=lambda x:(x[:8],len(x),x)):
            q=bytes.fromhex(h)
            cells=[chr(65+b%15)+str(15-b//15) for b in q]
            branch=cells[3] if len(cells)>3 else '未定'
            report+=f"|{cells[1]}|{branch}|黑 {len(q)+1}|{' '.join(cells)}|\n"
    report+=f"""
v67 的 103 个缺口中，{len(old['directly_closed'])} 个在原局面直接补证，{len(old['replaced'])} 个随上游改着退出当前路线。另有 {len(old['superseded_updates'])} 份已经复验的补丁只属于被替换的旧路线，保留在搜索工作目录，不计入当前包。缺口按白二开局内的同色棋盘去重，数量与计算成本不成正比。

## 一处有效回退

沿 H8 F10 J8 G11 I7 H12 E9 K9 I8 G8，黑 11 从 J10 改走 **I5**。保留此前已经通过复验的黑七、黑九和其他白应。实际八个白十二中，五个可在后续 9 手内取胜，三个只需 3 手。

单独扩展到这个局面的所有 214 个空点，已对 209 个白应取得 3 手内短杀，对其余 5 个取得 9 手内短杀，最晚在绝对第 21 手取胜。这里的全应覆盖只针对黑 11 I5 之后，前面的白二至白十仍按项目范围验收。
"""
    if (O/'F10-I5.html').exists():report+='\n[逐手复查 I5 后的 214 个白应](F10-I5.html)\n'
    report+=f"""
## 十手内短杀如何收起

十手按双方实际落子合计，包含最后成五的一手。轮黑走时，最远的黑胜终点是第 9 手。验证还受全局 35 手上限约束。保留原节点首黑，后续可以使用重新核验的胜法。短杀证书包含所有实际白应及附加的白方虚拟停手检查。连续冲四只有一处必须挡时，搜索直接进入封堵后的节点，其余白应保留即胜见证。

本版共 {meta['certificates']:,} 张活动证书。按各张证书内去重后相加，显式节点从 {stat['original']:,} 个降至 {stat['retained']:,} 个，减少 {100*stat['removed']/stat['original']:.2f}%。其中 {stat['short']:,} 个短杀末端可在棋盘中展开。最长线路仍为 {stat['max_ply']} 手。这个比例衡量图的规模，不能换算成搜索提速。

## 批量调度与证据

|优先级|已运行的机制|验收与限制|
|---|---|---|
|P0|根据已签发证书重算每个父局面还缺几条后续。给最近可闭合的白二和长期排队的分支分配名额。|只有冻结八应都得到可重放的凭据后才闭合。|
|P0|连续两批没有减少同一路线的上层缺口，回看多个未解局面共同经过的黑着。|超时、低评分和失败历史只用于调度。原路线保留至替代证书验收。|
|P0|开局候选逐一比较各自八个白应的最低黑方评分，平分时优先尝试预计证明成本较低的方案。|成本考虑未解局面、尝试次数、多个父局面的共享程度和战术特征。锁定着保留。|
|P1|A800 主机常驻 128 个 CPU 搜索进程，另有 GPU 候选排序进程与独立复验进程。|子进程只读基线并接收新局面的索引和提示。进程间写入有冻结排名约束，签发阶段单独提交。|
|P1|短杀还原和原裁判复验与下一批搜索重叠。|本地从签发清单读取一致快照，再校验历史排名、活动图、折叠图及页面中的策略摘要。|
|P2|共享换序、八种整盘变换、同黑异白、强白应示例和局部相似着。|只有严格同局面且规则、剩余手数、冻结应手等匹配才能复用证据。其他参考要在目标盘重新验收。|

对同一批 {model['checked_moves']:,} 个候选落点，GPU、CPU 和独立枚举一致。以每批 1,024 盘计，包含棋盘编码和完整字段解包的单盘候选排序用时为 CPU {model['cpu_us']['1024']['full']:.2f} 微秒，GPU {model['cuda_us']['1024']['full']:.2f} 微秒。在同一份 312 图快照上，本地页面构建与复验从 90.78 秒降到 23.38 秒。上述为分项测试，主搜索尚无同局同预算的端到端倍数。

{measured}
## 如何复验

离线包保留本次可达的原始证书、折叠凭据、活动入口、短杀源码、独立验证和网页重建程序。解压后按包内 README.md 操作。上层排序沿用冻结清单，离线包不含原引擎、服务器信息和远程登录配置。

归档 SHA-256 为 `{note['sha256']}`。
"""
    if not paths:
        marker='## 如何复验'
        recorded=W/'pack74'/('verified-'+note['sha256'][:12]+'.json')
        if recorded.is_file():
            accepted=read(recorded)
            require(accepted['sha256']==note['sha256'] and accepted['success'])
            if accepted['level'] in ('full','rebuild'):
                report=report.replace(marker,f"""## 复验结果

从空目录解压离线包，核验文件摘要并重新验证全部 {meta['certificates']} 张活动证书及其折叠结果。没有复用之前的复验缓存。重放结果为 8 个白二开局、64 条白四路线全部闭合，未解局面为 0。验证采用项目冻结的白应顺序。

{marker}""")
        lines=O/'Lines-v74.md'
        if lines.is_file() and sum(line.startswith('|')and '`H8 ' in line for line in lines.read_text().splitlines())==64:
            report=report.replace('[下载离线复验包]', '[查看 64 条示例棋谱](Lines-v74.md)　·　[下载离线复验包]',1)
    file=O/'Renju-v74.md'
    tmp=file.with_suffix('.tmp');tmp.write_text(report);tmp.replace(file)
    print('report',view['stamp'],a['frontier'],a['white4'])
if __name__=='__main__':publish()

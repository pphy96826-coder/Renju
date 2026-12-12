from distribute import *
def generate():
    d=snapshot();dep=dependencies(d);solved,total=gather();num=len(solved);gaps=len(dep)
    full=Counter(key for v in dep.values()for key in v)
    lengths=Counter(map(len,dep.values()))
    near=lambda i:max(abs(i%15-7),abs(i//15-7))<=3
    inside=sum(near(p[3])for p in dep);outside=gaps-inside
    by={g:{p:v for p,v in dep.items()if group(p)==g}for g in TAG}
    rows=[]
    for name,ks in sorted(by.items(),key=lambda item:(len(item[1]),item[0])):
        p=ROOTS[name];s=seq(q[-1]for q,v in ks.items()if len(v)==1)
        top='、'.join(f'{cell(q[-1])}（{len(v)}）'for q,v in sorted(ks.items(),key=lambda item:-len(item[1]))[:2])
        rows.append(f'| {name} → {cell(p[-1])} | {222-len(ks)} | {len(ks)} | {len(set().union(*ks.values()))} | {s or "无"} | {top or "无"} |')
    def distinct(g,b,w):
        return sum(any(cell(line[4])==b and cell(line[5])==w for line in rows_for(d,q).values())for q in by[g])
    table='\n'.join(rows)
    h9g9=len(by['H9'])+len(by['G9'])
    doubles=sum(n>1 for n in full.values())
    all_done='、'.join(g for g in TAG if not by[g])
    single='、'.join(group(q)+' / '+cell(q[-1]) for q,ks in dep.items()if len(ks)==1)
    route=f"优先补只差一个末端的 {lengths[1]} 条路线，再处理差两个的 {lengths[2]} 条。" if lengths[1] else f"优先补只差两个末端的 {lengths[2]} 条路线。"
    if single:route+=f"单缺口的白二与白四组合为 {single}。"
    files='、'.join(f'`{a}.json.gz`（{read(OUT/(b+".json"))["claims"]} 条）' for a,b in PAIRS)
    text=f"""# 七个开局的缺口分布与搜索顺序

**已独立复验 {num:,} / 1,554 条白四路线（{num/1554:.2%}），还差 {gaps} 条。** 统计单位是一个指定白二、黑三和白四下的完整后续策略。每个开局有 222 种白四。E11 已在 v76 单独复验，不计入分母。其余白二开局尚未纳入本轮。

**已完整复验的开局为 {all_done}。** H8、H11、H6 后，222 种白四的策略均已核对，其中有一条的最晚终结手数是 35。

## 优先补什么

1. **{route}** 每取得一个新证书，立即将受影响的路线重新排队。若短杀未命中，降低本轮其余兄弟分支的优先级，保留下一轮扩展机会。
2. **让需要同一末端的路线只派一次任务。** 当前选线中，{sum(full.values()):,} 次路线引用归并成 {len(full):,} 个不同末端，只有 {doubles} 个被多条路线引用。最值得保留的是同色换序与旋转、镜像复用。白子位置不同的相似局面需要重新验证。原七支 1,145 个短杀难点中，局部模板直接复用只新增 1 个，适合低预算尝试。
3. **对高成本分支先比较此前黑着。** H9 和 G9 共占剩余路线的 {h9g9} / {gaps}。优先检查 H9 的白四 I8、G9 的白四 I9 和 F6。先试原黑着，非锁定局面再比较替代黑着。用强反击做小样筛选，最后覆盖全体白应。任何失败样本都不能直接判负。
4. **看位置分配搜索量。** 以 H8 为中心的 7×7 区域内有 {inside} / 322 条白四仍缺证，区域外为 {outside} / 1,232。外围可先低预算扫描并复用已知策略，不能因为距离远就省略白应。

| 白二 → 黑三 | 已复验 | 缺白四 | 不同末端 | 只差一个末端的白四 | 待补末端最多的白四 |
|---|---:|---:|---:|---|---|
{table}

每个末端是一个轮到黑走的局面。去重按黑白双方的完整棋子集合和棋盘八种对称计算。当前只列出每条路线选择的一种补法，数字会随回退和扩展改变。几个开局也可能共享末端。棋盘显示的终结手数包含开局四手，是已证策略的上界。

## 哪些反击值得成组搜索

G9 开局中，黑五 I9、白六 J10 出现在 {distinct('G9','I9','J10')} 条待补白四路线里，黑五 I9、白六 F6 出现在 {distinct('G9','I9','F6')} 条。H9 开局中，黑五 G7、白六 F6 涉及 {distinct('H9','G7','F6')} 条。每组先挑出现白方强威胁的局面测试黑七，把命中的黑七放到同组其他盘面的候选首位，再逐盘复验。组内白四不同，不能直接认定同一个黑七适用于全部路线。分组可有交叠，详见 `Groups-v77.csv`。

## 两批等预算回放

固定每次搜索实际消耗的引擎工作量、是否找到通过复验的证书和当时的路线依赖，改变派发顺序。下表为预算用到 25% 时能完整闭合的白四路线，随机顺序取 512 次平均。每次只使用已返回的结果更新分数。

| 排序 | 第一批 614 个局面 | 第二批 631 个局面 |
|---|---:|---:|
| 优先补接近完成的路线，按实际返回结果重排 | **35** | **22** |
| 优先补接近完成的路线，只按已派发任务重排 | 35 | 20 |
| 按整条路线缺口数从少到多，固定顺序 | 32 | 21 |
| 只按共享次数 | 12 | 9 |
| 浅层优先 | 9 | 3 |
| 深层优先 | 1 | 9 |
| 随机 | 8.45 | 4.00 |

两批中，按返回结果重排在 50% 预算时分别拿到 41 条和 25 条，达到各自这批固定尝试能取得的全部闭合数。两批的路线可重叠。这里测量的是串行回放的提前闭合收益，无法直接推算并发总耗时或证明全局最优。真实并发中在途任务需要完成后才能参与重排。

调度器给一个末端的分数是所有可在本轮闭合、且依赖它的路线各自 1 / k² 之和。k 取该路线仍需补的不同末端数。同分时优先复用面更广的局面。遇到某个尝试返回未解，该路线退出本轮的闭合加分，并留在后续回退队列。两批回放均可在压缩包内运行 `python3 work/v77/replay_order.py` 复现。

## 当前调度

这份快照以 s22 的严格复验结果为界。G11 连续三轮没有减少白四缺口，优先比较较早的黑着。白二 G9、白四 I9 后的黑五 F7 为锁定着，该线从黑七或更深处比较替代方案。下一批搜索结果不计入本页。

## 复用实例与独立核验

白二 G9、黑三 G7 后，白四 K8、黑五 I9、白六 F6 与白四 H5、黑五 I9、白六 J10 在同色换序和镜像下等价。前者黑七 I10 映射为后者黑七 F7。两个目标局面逐个通过复验。该批 4 个新末端证书补完了 5 条白四路线。

独立复验文件为 {files}。合计 {total:,} 条决策记录，分卷之间的白四声明互不重复。核验器从实际三手开局检查每条声明，核对黑方禁手、生成区域、锁定黑着、全体合法白应和终局。连冲中不挡即输的白应由裁判核算，短杀还会核对虚拟停着。上层实战不允许停着。黑首 H8，15 路，总计不超过 35 手。

在 macOS 或 Linux 上解压后运行 `sh verify.sh` 可从源码编译并重放。可用 `JOBS=16 sh verify.sh` 设置并行度。复验器不读取搜索分数、旧覆盖掩码或旧版本结果。棋盘、清单与优先队列都是静态快照。队列中的同一规范键可出现在多条路线下，执行时只搜索一次。
"""
    (PUB/'Renju-v77.md').write_text(text)
if __name__=='__main__':generate()

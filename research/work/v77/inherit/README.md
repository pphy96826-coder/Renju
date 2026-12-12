# 从 v75 按盘面提取已覆盖的白应

在项目根目录可用以下代码。若已将 `work/v77` 加入导入路径，直接 `from inherit import Inherit` 即可。

```python
from work.v77.inherit import Inherit

src = Inherit()
p = bytes.fromhex('70607e627d716e5f616f8f8d9d7f9b8cabb98b7b9c9eac')
gap = src.missing(p)
table = src.edges(p)
one = src.edges(p, only=1 << 63)
proofs = src.export({p: 1 << 63})
```

- `p` 是从黑一 H8 到最近黑着的真实奇数长度棋序。按双方各自的落点集合索引。合法同色换序可直接传入，坐标以实际盘面为准。未知盘面抛出 `KeyError`。
- `missing(p)` 返回冻结缺口位图。默认导出全部空点扣掉缺口的部分。指定 `only` 可额外限制要取的白应，位号 0 至 224 为 A15 至 O1。所有掩码均为 Python 整数。
- `edges(p)` 返回以白应点号为键的字典。值为 v75/kill 紧凑 `nodes`，或闭合子盘的下一黑着整数。若要来源信息，可使用 `for w, t, tag in src.records(p)`。
- `iter_export` 接收一个盘面、盘面序列或 `{p: only}`。它递归展开被选用的闭合子盘，按 `colored(q)` 去重。每条是 `[棋序十六进制, nodes 或 None, 来源]`。若第二项为 `None`，棋序已含本次选择的黑着，其他记录以待决策的偶数长度前缀结束。可附带 `seen=set(...)` 排除上层已提供的决策，集合会被原地更新。大树推荐流式处理，`export` 只用于小规模选择。
- 默认通过 `kill.api.verify` 对提取的每份短杀独立复验，包含虚拟白停手，还检查当前与下游锁定黑着。若调用方已安排统一复验，可使用 `Inherit(verify=False)` 跳过这一次战术复验，锁盘检查仍执行。若已有 `reach.Origin()`，可作为构造函数首个参数传入复用。
- 输出只包含 v75 已覆盖的物理白应及选中的闭合后继。初始盘面的缺口、上游路径的锁着以及另行提供的 `seen` 决策仍由组装端补齐并独立复验。对称复用须额外把棋序和方案转向目标坐标，再校验目标盘面的锁。

## 转码细节

VCF 在接收盘重算恰五点与唯一防点，恢复强迫序列。转移模板从虚拟停手的默认子树起算，保留例外应手，并对可能改变后续黑着、恰五点或显式分支的实走白点重新生成对应子树。去掉已占用的例外，对真实盘上的双端立即胜和唯一防点重新分类，重新计算最坏距离。其余白点也由独立裁判逐点复验。短杀以逐盘复验为准。

## 本地检验

```sh
python3 -B -m unittest -v work.v77.inherit.test_inherit
python3 -B -m work.v77.inherit.check
python3 -B -m work.v77.inherit.check --replay-all
```

第二条核对原七支全部 941 个开放父盘的白应位图，并对每种战术来源抽验一条。第三条对这 941 个父盘直接提取的战术全部复验。递归后继由 `iter_export` 默认逐份复验。测试中的样例父盘选白 63 后应接黑 79，并产生一个上层决策与 200 个实走白应的战术证书。

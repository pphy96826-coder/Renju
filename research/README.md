# 研究记录与中间证书

这里保存从有限宽度向全白应扩展的项目源码、部分阶段结果和可重放快照。[最终复验入口](../README.md#复验证书)只读取 [proof](../proof/)。[路线说明](../guide/PROOF.md)将各次实验的适用范围分开列出。

## 复现三个中间阶段

从仓库根目录运行。每次在独立临时目录还原清单，逐项核对文件摘要，再编译并重放。只需 Python 3.10+、C11、C++17 以及各脚本使用的标准命令行工具。

```sh
python3 -B tools/stage.py 74 --verify -j 4
python3 -B tools/stage.py 75 --verify -j 4
python3 -B tools/stage.py 76 --verify -j 4
```

| 清单 | 可复现的结论 | 读图 |
| --- | --- | --- |
| [74](stages/74/SHA256SUMS) | 冻结八应下的闭合 | [八个代表](outputs/Renju-v74.md) |
| [75](stages/75/SHA256SUMS) | 对当时的父局面扩展白应，列出未解决部分 | [缺口分布](outputs/Remaining-v75.csv) |
| [76](stages/76/SHA256SUMS) | 白二 E11、黑三 I7 下的全部白方应手 | [222 条示例](outputs/Lines-v76.csv) |

运行 `python3 -B tools/stage.py 76 --out build/e11` 可保留指定快照。运行 `make stage` 可在 `build/history` 还原合并的源码目录。目标目录必须是新的，以免将两批运行的产物混在一起。阶段清单可引用 [work](work/)、[outputs](outputs/) 和最终证明包中的相同文件。恢复工具会按清单寻找这些文件。

## 从问题找到源码

| 问题 | 入口 |
| --- | --- |
| 有限宽度、换序和局部对称怎样试 | [倒搜](work/v40/)、[宽四整理](work/v47/)、[局部变换](work/v51/)、[相似着法](work/v60/)、[回退](work/v62/) |
| 为什么要独立验证引擎的报杀 | [两份构造反例](work/sourceproof73/REPORT.md)、[下界策略](work/sourceproof73/README.md)、[生成区与迁移条件](work/math_proof/REDUCTION.md)、[集合裁判](work/math_proof/SET_JUDGE.md) |
| 怎样调度并复验 | [v74 实现](work/v74/README.md)、[优先级](work/v74/priority74.py)、[常驻进程](work/v74/resident74.py)、[后台还原](work/v74/project74.py)、[提交](work/v74/commit74.py) |
| 如何扩展全白应 | [v75](work/v75/README.md)、[E11](work/v76/README.md)、[七支调度](work/v77/agenda.py)、[八支合并](work/v77/publish78.py) |
| 怎样选来源、修复冲突 | [落点分布](work/v77/density79.cpp)、[来源排序](work/v77/rank79.py)、[转移](work/v77/transfer78/)、[局部修补](work/v77/iterate80.py)、[黑七抢攻](work/v77/attack80.py)、[发布核对](work/v77/audit_release80.py) |

## 如何使用历史代码

历史搜索程序保留当时的数据接口和实验参数。部分程序需要另行准备引擎、模型、冻结排名、历史工作库或 GPU 环境。仓库不分发这些外部依赖，也不包含运行机器的配置、私有日志或账号资料。恢复目录后可以检查各阶段如何找解，不能保证按原次序逐次重现过去的并行搜索。重放中间快照和最终胜证均独立于这些依赖。

阶段报告中的数字是当时的进度。旧下载包由上面的清单还原命令替代。后续修订以 [v80 结果](../proof/Summary-v80.md) 和 [网页编译说明](../viewer/README.md) 为准。

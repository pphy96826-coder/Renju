# E11 局部换着与补证

使用 v75 的 `frontier.json.gz` 和 v76 的 trial、wave、speed、last 四批结果，按最终黑着后的完整同色棋盘识别父局面。E11 固定白二远离所有锁盘，搜索分支不可能到达未含白 E11 的锁盘。

## 复验证据

目录位于 `work/v76/switch`。先编译 v75 的规则库及短杀库。只读核验时不依赖搜索候选排序、不需要 fast 搜索库。

```sh
python3 -B -c "from complete import *; print(check_complete(read(ROOT/'extended.json.gz')))"
python3 -B test_complete.py
```

`extended.json.gz` 每行存放父盘编号 j、原缺口白应 w、此后黑着 b、分组子策略，以及含 b 在内的剩余手数上界。每组存一份短杀证据与一组应手。检查器要求各组不重复，共同恰好覆盖黑 b 后的全部实际空点。对每个白应 v，以父盘棋序加 w、b、v 重放这一组的策略，重算最远手数。组内每个 v 都单独复验。证据源本身也必须在该组，校验时不会忽略原绑定和原摘要。

本次对 28 个缺口试了 49 个黑着。证据中 26 个黑着完整覆盖，合并同一缺口的不同黑着后为 23 条。其余五个缺口为 39066 白 G6，37934 白 C13、D12、E14、E15。保留未知，不计入覆盖。此处的完整覆盖仅指对应黑着后每个物理白应都有实证，不能据此推断 E11 开局必胜。

## 复现实验

在本目录运行以下命令。参数 2 为本地并发数，可按可用 CPU 修改。需要 v76 的 fast 库和四批输入。

```sh
python3 -B project.py 2 4 150000 12 project.json.gz
python3 -B extra.py 2 850000 extra.json.gz
python3 -B complete.py
python3 -B quick.py 2 45000 quick.json.gz
python3 -B tight.py 2 3 720000 tight.json.gz
python3 -B complete.py quick.json.gz tight.json.gz
```

先对候选黑着后真实白 O1 查找可迁移的策略，再逐点重放。有限预算内复用失败的点会另搜，后续阶段对剩余点重新分配手数和预算。`first.json.gz` 和 `second.json.gz` 是在 v75 的 54 个父盘上回退一手的独立对照，不会计入 `extended.json.gz`。

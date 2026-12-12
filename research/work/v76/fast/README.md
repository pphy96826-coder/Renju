# E11 选择性短杀生成器

在 `work/v76` 运行。依赖同包的 `work/v73`、`work/v75` 源码和 v75 复验器。若从干净源码开始，先运行 `sh ../v75/build.sh`。

```sh
sh fast/build.sh
sh fast/build_quiet.sh
python3 -B fast/reproduce.py -j 4
```

给复验脚本加 `--regenerate` 可重算已保存的成功尝试，并要求证书和计算计数一致。文件名可单独给出，默认读取同目录中的 `extra*.json.gz`。每条记录为父盘编号、白点、可由 v75 复验的证书和生成参数。

## 调用与限制

```python
from fast import search
from fast.quiet import prepare
p = bytes.fromhex('704080317f4f228d')  # 示例前缀，实际调用时用目标棋盘
r = search(p, 17, 180000, strategy=9)
```

`search(p, limit, budget, locked=-1, strategy=6)` 先搜冲四，再按静手数逐层增加尝试。静手数上限为策略参数整除二。奇数参数在最后可用静手考虑更多候选。普通静手需要在白方虚拟停手后有连续冲四胜法。由这条胜法推导出易受白棋干扰的点，逐个尝试替代走法。剩余白应共享默认子策略，最终由 v75 独立逐点重放。可给 `locked` 传指定首黑，某些低排位首黑在独立预算下能更快得证。

`prepare(p, limit, budget, locked, strategy)` 先走一手指定非冲四黑着，再对所有实际白应及停手调用短杀搜索。可把防守白方冲四的黑着作为准备手。检查双方即时胜着、禁手、生成区与全局 35 手上限，输出仍是 v75 证书。

两种入口均只对通过 `kill.api.verify` 的证据返回 `WIN`。搜索失败仅表示未知，不能据此排除该黑着。未发现胜法时也可在该点显式展开新的白应层，以获得更长策略。计数不包括独立复验耗时。

## C11 后的完整展开

在父盘 39476 落白 C11、黑 G11，随后 218 个实际白应的证据保存在 `finish.json.gz`。对每个白应从实际前缀调用原 v75 复验器。首次遇到白 B11 或 D11 要求黑方先防守，再进行短杀。其余应手先搜索连续冲四与活三。运行 `python3 -B fast/verify_finish.py -j 4` 可单独检查。该展开最晚在绝对第 27 手取胜。只有短杀叶内部另验虚拟停手，黑 G11 下的普通白应层只验实际空点。

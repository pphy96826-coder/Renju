# H8 H9 · 白方守过黑 33

[下载证书分卷](https://github.com/pphy96826-coder/Renju/releases/tag/h9-b33-v1) · [223 个黑三及对应白四](data/black-thirds.csv) · [黑五与白六](data/white-six.csv) · [证明原理](PROOF.md) · [黑方上界](../guide/PROOF.md) · [English](VERIFY.en.md)

**固定黑一 H8，黑方保证取胜所需的最短总手数为 35。** 总手数从黑一开始，包含双方落子。在 15×15 棋盘上，黑方恰五优先，未成恰五时禁长连、四四、三三。活三的延伸点递归判定。白方五连或长连均胜。双方轮流在空点落子，不交换、不停着。结论限于这套棋规和初始条件。

| 方向 | 策略需要回答的问题 | 证据 |
| --- | --- | --- |
| 上界 | 白方怎样走，黑方都有办法在第 35 手或更早获胜吗？ | [v80 黑胜策略](../proof/Summary-v80.md)覆盖 224 个白二和全部合法后续 |
| 下界 | 给黑方自由选点，白方能否让黑方直到第 33 手走完都没有获胜？ | 本目录固定白二 H9，覆盖 223 个黑三和全部合法后续 |

上界构造还限制了自己的黑着，所选着法均须符合棋规。下界验证给黑方全盘合法落点，不依赖那些限制。黑方只能在奇数手获胜，排除 33 手及以前即可排除 34 手以内的保证胜。35 手是最坏情况下的最优保证，具体对局可以早得多结束。两侧均为计算机辅助证明，仍须信任规则建模、检查器和执行环境。没有使用形式化证明助手。

## 复验发布物

在仓库根目录执行。使用 Python 3.10 以上版本，需支持 `lzma`，以及支持 C++17 的 GCC 或 Clang。推荐 Linux 或 macOS。无需启动搜索、加载评分模型或连接原搜索服务器。

```sh
# 仅列出实际黑三与白四的对应关系，不读证书
python3 -B lower/verify.py --list

# 最小一支，适合先检查工具链和下载
python3 -B lower/verify.py --download --quick

# 只验黑三 I9，或指定其镜像 G9
python3 -B lower/verify.py --download --only G9

# 全部 118 支。首次下载后保留缓存，重复核验可去掉 --download
python3 -B lower/verify.py --download --jobs 4 --report lower/build/run.json

# 另验黑方上界
make verify JOBS=4
```

按清单顺序边解压边验证。默认缓存是 `lower/build/volumes/`，也可指定 `--cache /path/to/volumes`。离线复验只需把 Release 中的全部 `.xz` 放进同一目录。完整下载占 **8,201,847,564 字节**，共 **258 卷**。无需将 **111,356,764,586 字节**的原始流全写到磁盘。大分支会持续数十分钟甚至更久，机器、编译器和并发数都会影响时间。进度行只在一整支通过后才打印，不能按分支个数线性估时。

完整下界复验的最后一行应为

```text
PASS H8 H9 through Black 33 | 118/118 representatives | 223/223 Black thirds | 75106161192 nodes
```

这里的 **75,106,161,192** 是已存代表中检查器访问的证明节点总数。它不等于去重局面数、完整棋序数或构造期间的搜索访问数。单支检查只输出 `PARTIAL PASS`。校验和、清单、黑三表和抽查均不能单独确立结论。程序拒绝覆盖已有的报告文件，复跑请更换输出文件名。要重新导出黑五到白六的索引，可在完整核验命令中加 `--index-six lower/build/six.csv`。

- [manifest.json](data/manifest.json) 绑定 118 个实际前缀、截止、节点计数、分卷顺序及压缩前后的 SHA-256。每支只含一条完整的 H35c 流，分界可落在节点内部。
- [replay.json](data/replay.json) 是对全部发布分卷的复验报告。可比较每支的前缀、节点数、证书散列与全盘应手表。报告中的 `checker_sha256` 是本次原生可执行文件的散列，换编译器或平台后可能不同。
- [SHA256SUMS](data/SHA256SUMS) 便于在下载目录另行校验。实际复验还会核对每卷解压后的散列、整支散列、首行、末尾及每一条裁判义务。
- [black-thirds.csv](data/black-thirds.csv) 含 223 个黑三。带 `reflected=1` 的行共用同一代表的证书，表中的体积及节点数不得重复相加。
- [white-six.csv](data/white-six.csv) 有 26,078 条实际应对。每行的 `begin` 与 `end` 是完整解压流中白六之后子证明的字节区间，左闭右开，从含首行的第 0 字节算起。搜索可用它排序，正常复验完全不用读取这张表。

## 如何构造

### 1. 先把量词写对

固定 H8、H9 后，轮到黑方走。对每一个合法黑着，白方须给出一个可行应手，包括提前成五的应手。若黑方当手可恰五，这条防守失败。给定已走偶数手数 `n` 和奇数截止 `T`，还需防守 `(T−n+1)/2` 次黑着。白方应手枝之间取其一，黑方落点枝之间必须全部成立。未通过检查的候选、引擎评价、超时或搜索耗尽都不改变真值。

黑一和白二同在 H 线，左右镜像固定它们。223 个空点里有 13 个在中线上，其余两两配对，所以需核对 13 + 105 = 118 个代表。[cover.py](cover.py) 逐格检查镜像对五格窗口、六格结构和递归禁手的保持性，再检查每个轨道恰好出现一次。例如实战黑三 G9 使用黑三 I9 的镜像，白四从 G7 变换为 I7。

### 2. 借用短时限与旧谱，逐次增加防守深度

构造期间先后使用黑 25、27、29、31、33 等截止。较浅的证明可提供优先白着、已解残局和搜索顺序。白方能守完黑 31，仍须检查黑 33。反过来，有效的黑 31 反击也足以否定同一前缀下的黑 33 防守候选。若启用 Rapfi，它只负责建议和排序。只有完整复验的反击才能排除一个白着。黑方上界谱也可提示值得先查的黑着。最终证书不依赖这些启发式信息。

同一个黑三下先固定一个白四，在这个前缀下覆盖 221 个黑五。如果换白四，所有子证书都要适用于新前缀。比如黑三 I9 最终取白四 G7，黑三 K8 取白四 I8。把不同白四下各自补齐的黑五简单相加，会得到错误结论。

### 3. 给缺口排队，复用已通过的子树

[construct.py](construct.py) 读入 [118 个开局选择](data/openings.txt)，逐一生成并检查 118 × 221 个黑五前缀。对每个合法、未终局的前缀，按黑白棋子集合分别排序，对八种全盘对称取规范表示，并带上剩余黑着数。共得到 **21,414 个**不同任务。候选复用须先还原实际应手，最后在目标前缀重新验证。

[h9_advance.py](h9_advance.py) 和 [h9_catalog.py](h9_catalog.py) 记录证书、子任务和未决分支。优先补只差一个应手的父节点，再考虑能同时推进多条路线的共享局面。遇到难点时改选最近的白着，或把一个白着展开成若干黑七、黑九任务。较易的缺口直接交给常驻进程。搜索与已闭合分支的复验并行，两者只通过有完整证据的结果交接。历史失败、局部平移和近似棋型只能影响下一步先搜什么。

有一个容易忽略的例外。某个落点被标为黑禁手时，该判定依赖实际的最后一手。换序后即使落子后的棋子集合相同，也不能把禁手标记当作白方应手。构造期间，一次候选拼接因此被拒绝。修复保留了原检查标准，改为只复用真正的白应并重搜该处。见 [八种变换的回归样本](h9_test_foul_reuse.py)。

### 4. 以证书规约远处黑着和末段

[搜索器](src/hold.cpp)可尝试用同一个白着应对很多黑着。每个省略的黑子仍然在真实棋盘上存在。证书向上返回白方须保留的格子，以及每个五格区间最多容许多少枚暂时省略的黑子。落在例外集合内的黑着必须单独处理。若走到隐子可能改变的禁手，检查器会限制这条证据的适用范围，必要时退回逐点核验。

末十手还能用即时恰五检查、唯一应防点、阻挡集合求交和白方双胜点等规约。[PROOF.md](PROOF.md) 给出归纳条件、每个字节标记和适用前提。不能按规约结束的局面继续递归。候选区外的黑着同样要通过这些条件或显式展开。

### 5. 自底向上合并，再从根重放

[h9_spool.py](h9_spool.py) 按实际应答顺序拼接子树。[h9_fold_stream.py](h9_fold_stream.py) 把同一白四下的所有黑五合为一支。最后一处大型缺口的成功路线以 `H8 H9 K8 I8 J7 I6 I9 K7` 开始。整条 `K8 I8` 证书含 11,493,960,474 个重放节点，另一个较大的 `I9 G7` 含 18,831,609,137 个。只验证一条主变化无法得到这些父结论。

独立的 [src/replay.cpp](src/replay.cpp) 重新生成全盘 572 个五格区间，检查首行的合法性、每个黑方胜点、每个白应、禁手及规约条件，拒绝截断和多余字节。它不链接搜索器，不读取排序、缓存、搜索日志或棋力评分。上层再按镜像检查 223 个黑三。发布前对原始 gzip 文件重放一次，对 258 个 XZ 分卷拼出的流再完整核验一次，逐支比对前缀、节点数和 SHA-256。

两次全量核验使用同一原生裁判。Python 独立实现用于小例子和故障注入测试。另用 [test_rule_parity.py](test_rule_parity.py) 对照上界的 C 裁判、下界的 C++ 裁判和 Python 参考实现。三者对本次 81,100 个试落点的合法、获胜与禁手分类一致。样本包含全部黑三、代表支下的全部黑五、禁手边界例子和合成棋盘，不能据此推出三套实现对所有局面等价。

## 从源码做一次构造

在仓库根目录运行 `cd lower` 后执行下列命令。构造需要 Python 3.10 以上、C11 和 C++17。脚本用上一级目录的 `proof/work` 和 `docs/strategy.h8` 构建反击工具和旧谱索引。只做核验时不需要这些构造步骤。

```sh
sh build_all.sh
python3 -B -m unittest discover -q -p 'test_*.py'
python3 -B h9_test_foul_reuse.py
python3 -B construct.py demo
python3 -B construct.py plan --all
```

`demo` 仅从 `H8 H9 O15 G9 A1` 搜出白六及其后续，C++ 和 Python 分别重放到黑 33。`plan` 只列任务。运行末十手检查器可以向标准输入传入一条已走棋序，`--through` 是双方合计的绝对截止手数。

```sh
printf '%s\n' 'H8 H9 H1 G9 B15 I9 F9 J9 K9 I8 C14 I10 I11 I7 I6' | python3 -B tail10.py --through 25 --cross
```

### 刻意留一个缺口，再独立补上

以下实验只下载黑三 K15 的一个约 3.2 MB 分卷。`seed` 核对解压流，逐个提取并复验另外 220 个黑五，不把 A15 的子证书交给求解器。`--no-hints` 同时关闭发布谱的白六提示。

```sh
python3 -B construct.py seed --third K15 --omit A15 --download --dir build/hole
python3 -B construct.py solve --third K15 --no-hints --jobs 1 --rounds 3 --dir build/hole
python3 -B construct.py fold --third K15 --dir build/hole
```

本次测试为黑五 A15 重搜出白六 G9，重放该子树 73,121 个节点。重组后的 K15 整支通过 20,411,716 个节点，发布版原支是 20,370,978 个。不同防守选择、预算或并行次序可以产生不同的有效证书。若要逐字节复现原支，用全新的目录运行 `seed`，不加 `--omit`，再直接运行 `fold`。

### 重搜整支和全树

```sh
# 固定已公开的黑三、白四前缀，用白六位置提示排序，不读 XZ 证书
python3 -B construct.py solve --third K15 --jobs 2 --rounds 20 --seconds 1800 --dir build/k15
python3 -B construct.py fold --third K15 --dir build/k15

# 全部代表，按需分多轮运行同一个 solve 命令
python3 -B construct.py solve --all --jobs 4 --rounds 100 --seconds 7200 --dir build/all
python3 -B construct.py fold --all --dir build/all
```

这是有资源上限的构造入口。运行全树远比复验昂贵，需为检查点、工作日志和临时流另留大量磁盘空间。上面的参数仅供分批启动。默认输入含 [白四选择](data/openings.txt) 和白六候选，不需要原机器的私有日志或任何已证子树。`--no-hints` 可单独去掉白六提示。也可用 `--rapfi /path/to/pbrain-rapfi` 启用外部引擎排序，仓库不分发该引擎或其网络权重。求解与复验使用 CPU，A800 主机上的并行进程也不要求使用 CUDA。

- `--rounds` 和 `--seconds` 在两轮之间检查，当前一轮可能超过软预算。`--reserve-gib` 是轮次启动前的磁盘余量检查。一个工作目录同一时间只运行一个构造进程。
- 退出码 2 表示仍有缺口，重复同一命令会读取已完成的任务。可增加预算、引入排序或尝试新的白着。无法保证某个有限预算一定能重建全树。最终以 `fold` 的复验为准。单支、抽样或单个黑五不能产生全盘结论。
- 实测重构 K15 时，仅用白四的第一阶段完成了 220 个黑五。最后的 J8 分支给出白六 J9 的提示后，拆开两个未决黑七再搜索，重新组合并通过全部 221 个黑五。该次构造没有读取发布版的子证明，重放了 89,534,713 个节点。
- 修改 [openings.txt](data/openings.txt) 探索其他白四时，应另建实验副本并移出本版清单及白六索引。保留原清单时程序会拒绝与本版本不符的开局。要证明不同白二，需要重新确定对称群、代表集合和证书覆盖范围。

### 从复验通过的全树生成分卷

```sh
python3 -B tools/pack.py build/all/replayed.json build/export --jobs 2 --chunk-mib 640 --preset 9
python3 -B tools/make_manifest.py build/all/replayed.json build/export build/index
python3 -B verify.py --manifest build/index/manifest.json --cache build/export --jobs 4
```

原始证书由每个父节点一份 gzip 文件组成。分卷工具逐块解压，流式核对原始 SHA-256，再按 640 MiB 原始大小切分并用 XZ 编码。每卷独立校验，清单工具把每个归档绑定到复验过的前缀，去掉本机路径。新证书应使用自己生成的清单、文件名和摘要，不能把本版本的下载链接用于新结果。

## 代码导航与许可

| 用途 | 入口 |
| --- | --- |
| 正常复验 | [verify.py](verify.py)、[src/replay.cpp](src/replay.cpp)、[cover.py](cover.py) |
| 独立规则实现与交叉检查 | [reference.py](reference.py)、[check.py](check.py)、[test_defense.py](test_defense.py)、[test_rule_parity.py](test_rule_parity.py) |
| 重建与重组 | [construct.py](construct.py)、[defense.py](defense.py)、[h9_six.py](h9_six.py) |
| 排序、复用与并行 | [forest.py](forest.py)、[split_live.py](split_live.py)、[h9_advance.py](h9_advance.py)、[bank.py](bank.py) |
| 旧黑胜谱提示与反击 | [prepare_book.py](prepare_book.py)、[attack_proof.py](attack_proof.py)、[h9_refuted.py](h9_refuted.py) |

保留的分阶段实验和集群脚本记录了实际搜索过程，其中部分需要当时的队列、盘面日志、旧检查点和特定目录结构。独立复验和以上构造入口均不依赖那些运行现场。发布物不含私人机器状态、登录信息、失败搜索的全量缓存或外部引擎二进制。

源码适用 [GPL-3.0-only](../LICENSE)。棋谱、证书、结果和说明适用 [CC BY 4.0](../LICENSES/CC-BY-4.0.txt)。建议署名为「[pphy96826-coder / Renju](https://github.com/pphy96826-coder/Renju) · H8 H9 黑 33 防守证书 v1，CC BY 4.0」，改编时注明修改。

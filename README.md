# 连珠必胜树 · H8

[在线封面](https://pphy96826-coder.github.io/Renju/)　·　[直接选枝](https://pphy96826-coder.github.io/Renju/#play)　·　[证明过程](guide/PROOF.md)　·　[下载离线版](https://pphy96826-coder.github.io/Renju/Play-v81.html)　·　[证明与规则](proof/Summary-v80.md)　·　[全盘复验](#复验证书)

[![H8 连珠必胜树，224 个白二落点组成 35 个对称枝簇](docs/poster.webp)](https://pphy96826-coder.github.io/Renju/)

在 **15×15、黑一固定 H8、黑有禁手、双方不换色且不停着** 的规则下，这套策略覆盖白方全部实战应手，最迟第 **35 手**黑棋合法成五。总手数包含双方已下的棋子。这里给出的是一套可执行策略和经计算机复验的上界。最短必胜手数仍未确定。

白方可下任意空点，五连及长连均胜。黑方恰五优先，未成恰五时禁长连、四四、三三。活三的延伸点递归检查。证明还对黑方施加[生成区和 18 个固定着](proof/Summary-v80.md)约束。结论不涉及交换、指定开局等竞赛开局协议，也未经形式化证明助手核验。

| 证明范围 | 覆盖 |
| --- | ---: |
| [白二对称代表](proof/Openings-v80.csv) | 35 / 35 |
| [实际白二](proof/Physical-v80.csv) | 224 / 224 |
| [代表开局下的白四](proof/All-v80.csv) | 7,770 / 7,770 |
| 实际白二与白四组合 | 49,728 / 49,728 |
| 可重放证书 | 62 卷，共 12,335,744 条决策记录 |

末端也要成立。复验器逐层检查黑着合法、白方无先胜和每个白应均有后续。只读最初两轮的统计无法替代整树复验。

## 在棋盘上读证明

[打开立体树](https://pphy96826-coder.github.io/Renju/#play)，或下载 [Play-v81.html](https://github.com/pphy96826-coder/Renju/raw/refs/heads/main/docs/Play-v81.html) 后断网打开。需要支持 `DecompressionStream` 的现代浏览器。

1. 选择「俯视」，把鼠标移到 **I9**。左侧棋盘预览白 I9 和黑 G9。单击这一束，再点「进入下一层」，或者直接双击它。黑棋按谱应答后，选 **I7** 就会看到黑 G10。[试一下已选中 I7 的局面](https://pphy96826-coder.github.io/Renju/?moves=I9&select=I7#play)。也可以在棋盘上单击空点。触屏上轻点一束预览，再点同一束确认。
2. 选择「3D」或「侧视」看不同高度的分支。拖动旋转，按住 Shift 拖动平移，滚轮缩放。每一层对应一手。只有选中的白着层收紧，截面积占比等于这手保留的棋序比例。缩放、旋转与回看都不落子。「定位」回到当前分支，「悔棋」退回上一轮。
3. 全树有 **7,376,459,620,884** 条终局棋序。相同棋盘经不同顺序抵达分别计数。每条棋序在计数时权重相同。网页按缩放和像素预算合并显示细丝，[各手数的计数](viewer/layers.csv)独立于绘制精度。封面的「琉璃树」按开局对称归组，「逐手图」则拆开白着和黑应。
4. 「原谱最长」显示下在该点后，白方能把固定策略拖到的最晚终局手数，包含已经下过的棋子。试试[白 18 落 O10](https://pphy96826-coder.github.io/Renju/?case=o10#play)。原谱黑 K12 最晚第 31 手获胜，改走 E11 可缩短到第 27 手。[查看对照证据](examples/ply18/)。

## 从宽八走向全盘

[完整过程](guide/PROOF.md)记录强应优先、动态回退、短杀、局部迁移和逐批复验。先在八个白二开局下补完全部白应，再将已证子树尝试迁移到其余 27 个代表。最后 224 条代表白四逐条修复，见[修复表](proof/Repairs-v80.csv)。[研究目录](research/)包含各阶段的项目源码和三组可单独恢复的中间证书。

## 复验证书

Linux 或 macOS，Python 3.10+、C11 和 C++17 编译器、Make。验证无须 GPU、Rapfi、模型权重或网络。直接克隆即可获得全部分卷。

```sh
git clone https://github.com/pphy96826-coder/Renju.git
cd Renju
make test
make verify JOBS=4
```

`make test` 校验 198 个文件，演示短杀证书并对照两个禁手裁判。`make verify` 在临时目录重编译和重放所有分卷，完成后应输出

```text
PASS 35 / 35 representatives, 224 / 224 actual White 2, 49728 / 49728 actual White 4
```

内存紧张时可降低 `JOBS`。也可以直接运行 `cd proof && sh verify.sh`，它会在原目录生成复验结果。更推荐在仓库根目录用 `make verify` 保留原始数据。

### 生成一个短杀证明

```sh
python3 -B tools/short.py --line "H8 G15 I7 I15 G9 H15" --limit 10 --save example.json
python3 -B tools/short.py --line "H8 G15 I7 I15 G9 H15" --limit 10 --verify example.json
```

这个例子的黑七 F10 制造两个合法成五点。白八共 218 个空点，只能挡一处，黑九成五。压缩证书额外验证一次虚拟停手。`UNKNOWN` 表示在本次限制内没有得到经验证的胜证。

### 从证书构建网页

```sh
make site
make lines
make compare
make case
python3 -m http.server 8000 --bind 127.0.0.1 --directory docs
```

编译需要 zlib 开发文件，网页回归测试需要 Node.js 20+。打开 [本地网页](http://127.0.0.1:8000/)。[构建说明](viewer/README.md)介绍了有向无环图压缩、最长手数、边宽、分层绘制和测试。

## 使用许可

- 项目源码、网页程序和由绘图代码生成的光学素材采用 [GPL-3.0-only](LICENSE)。分发修改后的衍生程序时，应遵守该许可证及其对应源码要求。
- 棋谱、策略数据、证明证书、结果表和项目说明采用 [CC BY 4.0](LICENSES/CC-BY-4.0.txt)。建议署名为「[pphy96826-coder / Renju](https://github.com/pphy96826-coder/Renju)，H8 证明谱 v80，CC BY 4.0」，改编时注明修改。
- 打包网页同时含程序与数据，各部分适用各自的许可。外部引擎、神经网络权重、论文和课程材料不随项目分发。


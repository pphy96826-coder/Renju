from publish27 import PUB,HERE,sheet
from pathlib import Path
from zipfile import ZipFile,ZIP_STORED,ZIP_DEFLATED
import hashlib,csv,collections,json
def pack():
    txt="""# H8 · 远距规约与复验

[11 棵树的落点热图](Heat-v79.html)　·　[逐白四查证](All-v78.html)　·　[27 个代表的选择](Choices-v79.csv)　·　[剩余缺口](Remaining-v78.csv)

## 结论

原八个白二开局的 1,776 条白四全部通过。另 27 个代表的 5,994 条白四已通过 5,770 条，A15、B15、B14 达到 222 / 222。两组合计 7,546 / 7,770。未解的 224 条白四位于其余 24 个代表，当前策略下有 234 个按盘面去重的末端缺口。这个结果还不能证明黑一 H8 对全盘白二必胜。

15 路，黑一 H8，黑有禁手，遵守项目规定的黑着生成区和 18 个锁定局面。白可下任何空点，无实战停着，双方合计最多 35 手。每条已证白四均须覆盖以下全部实战白应。虚拟白停着只在战术核验中使用。

按每个实际白二预先选定的旋转或镜像，另行核对生成区、成五与禁手窗口和固定黑着。对有潜在锁定局面冲突的三个方向检查了 239 个决策。由此推得 224 种实际白二中的 56 种完全闭合，49,728 条实际白四覆盖 48,160 条。映射见 [实际白二表](Physical-v78.csv)。

## 怎样选规约

先从八个源开局得到 1,728 个候选。新闭合三支后排除来源与目标相同的情形，总计 2,352 个候选，逐个测试 222 种白四。黑三须在白四前选定。每个代表的现有证书保持一个黑三，另外 27 个代表都使用 I7。不同黑三下的子树仅用于排序或在实际局面重算。

- **距离最远**。从黑五起按出现次数展开实际走法，同一盘面经不同顺序到达分别计权。默认分支遍历每个真实白应，冲四不挡计入黑方成五。可同时取多个胜点时按原坐标顺序取第一个可用点。将所有黑着旋转或镜像后，求到目标白二的加权平均欧氏距离。两格内占比按横纵距离都不超过两格计算。热图另列去掉终局的黑着、成五点以及强制封堵和单独列出的白应。
- **兼顾直移**。为每个代表找出单个模板通过的最多白四数，保留至少达到该值 95% 的方案，再选平均距离最远者。95% 是可调整的搜索偏好。全选距离最远时原样通过 27 条，兼顾直移后达到 4,125 条，各自选最大通过数为 4,226 条。这些是预检结果，不能与已证路线相加。
- **保留 I7**。只比较可保留当前黑三的候选，再应用同一比例。相同白四的证明已有合并或补算时，优先保留通过复验的结果。

含成五的分布中，终着约占 99.5%。选择距离最远的 H9 旋转 180° 或上下镜像，原白二都变成 H7。只有白四 H7 能直接恢复两边的完整同色棋子集合。其余 221 个白四在原战术表复验中都至少有一处失败。距离衡量目标白子离原黑着有多远，无法反映移走原白子后腾出的空点、白方新反击或黑方禁手变化。

实际补树时选用与黑三相容且通过预检的远距方案。[16 条换序路线](Grafted-v79.csv)来自 H9、H10、G9 各 5 条及 G11 的 1 条。加上新三支后，未找到能在保持 I7 和原战术表的条件下直接覆盖当前缺口的完整白四。局部策略仍可用作替代黑着和子树补算的线索。

[全部候选与通过白四](All-plans-v79.csv)　·　[原方向逐点次数](Density-v79.csv)　·　[各代表已证范围](Orbits-v78.csv)

## 如何复验

解压完整包，在根目录运行 `sh verify.sh`，需要 Python 3.10 以上版本、C11 和 C++17 编译器。三步依次复验原八支、27 支已证路线以及实际白二的对称映射。可用 `JOBS=8 sh verify.sh` 调整并发。附带的距离比较和直移预检数据用于候选排序，复验程序只从已提交的具体决策与战术证书判定覆盖范围。
"""
    (PUB/'Summary-v79.md').write_text(txt)
    with ZipFile(PUB/'Renju-v79.zip','w',ZIP_DEFLATED,compresslevel=2)as out:
        done={}
        def put(s,b):
            if s in done:
                assert done[s]==hashlib.sha256(b).hexdigest(),s
                return
            done[s]=hashlib.sha256(b).hexdigest()
            out.writestr(s,b,compress_type=ZIP_STORED if s.endswith('.gz') else ZIP_DEFLATED)
        for name,target in [('Renju-v78.zip','sources.sh'),('Reduction-v78.zip','targets.sh')]:
            with ZipFile(PUB/name)as f:
                for s in f.namelist():
                    if s=='README.txt':continue
                    put(target if s=='verify.sh'else s,f.read(s))
        for s in ['Summary-v79.md','Heat-v79.html','All-v78.html','All-v78.csv','Choices-v79.csv','Physical-v78.csv','Grafted-v79.csv','Density-v79.csv','All-plans-v79.csv']:
            put(s,(PUB/s).read_bytes())
        for s in ['validate_orbits78.py','sym/symmetry.py','snapshot78.py','results/status78.json']:
            put('work/v77/'+s,(HERE/s).read_bytes())
        put('verify.sh',b'''#!/bin/sh
set -eu
cd "$(dirname "$0")"
sh sources.sh
sh targets.sh
python3 -B work/v77/validate_orbits78.py -d results --csv repeat.csv
cmp Physical-v78.csv repeat.csv
''')
        put('README.txt','先打开 Summary-v79.md。可直接打开 Heat-v79.html 和 All-v78.html。完整重放请运行 sh verify.sh。\n'.encode())
        out.writestr('SHA256SUMS',''.join(v+'  '+p+'\n'for p,v in sorted(done.items())))
    with ZipFile(PUB/'Renju-v79.zip')as z:
        assert z.testzip()is None
        print(len(z.namelist()),'entries',len(done),'checksums')
if __name__=='__main__':pack()

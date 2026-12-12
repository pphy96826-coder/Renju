"""Create a self-contained, disjoint certificate release; never edit the v77 outputs."""
from snapshot78 import snapshot as coverage
import distribute as old
from distribute import PUB,HERE,OUT,read,need,dependencies,group,cell,seq,ROOTS,TAG,report
import json,hashlib,tempfile,zipfile,shutil
from collections import Counter
from pathlib import Path
def publish():
    tag,pairs,missing=coverage()
    old.PAIRS=pairs
    doc=report(tag)
    old.snapshot=lambda:doc
    dep=dependencies(doc)
    need(missing=={q.hex()for q in dep},'coverage')
    with tempfile.TemporaryDirectory(dir=PUB)as d:
        old.PUB=Path(d)
        old.export()
        for f in Path(d).glob('*'):
            target=PUB/f.name.replace('v77','v78')
            if f.suffix=='.html':
                f.write_text(f.read_text().replace('v77','v78'))
            f.replace(target)
    verified,decisions=old.gather();n=len(verified)
    by=Counter(group(p)for p in dep)
    rows=[]
    for g in TAG:
        vals=[d for k,d in verified.items()if group(bytes.fromhex(k))==g]
        w=seq(q[-1]for q in sorted(dep)if group(q)==g)
        rows.append(f'| {g} | {cell(ROOTS[g][-1])} | {len(vals)} / 222 | {max(vals)} | {w or "已全部复验"} |')
    rows.append('| E11 | I7 | 222 / 222 | 31 | 已全部复验 |')
    lines=chr(10).join(rows)
    cnt=8-len(by)
    heading=f'已复验 {n+222:,} / 1,776 条白四路线，八个白二代表中 {cnt} 个完整闭合。'
    msg='还需补齐表中列出的白四，才会开始向剩余 27 个代表迁移。' if dep else '八个代表均已完整复验，其他白二代表的迁移结果需单独核对。'
    note=f"""# H8 先手证明进度 · {tag}

**{heading}** {msg}

[七个开局的交互棋盘](Map-v78.html)　·　[逐条核验清单](Lines-v78.csv)　·　[待补局面](Queue-v78.csv)

| 白二 | 黑三 | 已复验的白四 | 已证路线最晚黑胜手数 | 待补白四 |
|---|---|---:|---:|---|
{lines}

## 如何理解这份结果

15 路棋盘，黑一 H8，黑有禁手并遵守既定生成区和固定着。白方可下全盘任一空点。35 手为黑白合计，包含开局。每一条已复验的白四都包含其后全部实战白应。表中手数是给定策略的上界，未解路线没有胜负结论。整盘结论还取决于余下白二与对称映射的核对。

交互棋盘与 CSV 列七个开局的 {n:,} / 1,554 条，较 v77 新增 {n-1459} 条。E11 使用独立的 v76 证书，单独计入上表。七支共 {len(pairs)} 份互不重复的白四声明分卷，包含 {decisions:,} 条决策记录。不同分卷的后续局面可能相同。待补数量按白四统计，队列中的末端局面会随候选黑着和搜索深度变化。

## 搜索与验收

先试之前通过验证的黑着。高成本路线往前比较替代着，保留已覆盖的兄弟节点。相同黑白子集合、换序和镜像可提供已知策略。遇到白子位置改变，重新检查目标局面的占点、白方反击、黑方禁手和后续覆盖。

引擎评分和报杀用于排列候选。长策略先拆成上层实际黑着和至多 19 手的战术证书，再由独立程序核对。上层不允许停手，战术中的虚拟停着单独检验。若黑方已产生唯一成五点，核验器同时检查白方能否立即获胜以及不挡时黑方能否合法成五。

## 从源码重放

解压后在包根目录运行 `sh verify.sh`。需要 Python 3.10 或以上、C11 和 C++17 编译器。默认并发 4，可用 `JOBS=16 sh verify.sh` 调整。核验会编译独立裁判、重放各卷、比对原始证书摘要和逐条上界、核对 CSV，最后验证 E11。原逐着复验器也在包内，可设 `REPLAY=classic` 使用。无须联网、模型权重或 A800。
"""
    (PUB/'Renju-v78.md').write_text(note)
    files=['v73/'+x for x in ('rules.c','rules.h','forbidden.c','mate10.cpp')]+['v75/kill/'+x for x in ('search.cpp','replay.cpp','api.py','__init__.py','build.sh')]+['v75/pins.json','math_proof/reference.py','v77/checklocks/__init__.py','v77/verify77.py','v76/verify76.py','v76/results/scope.json','v76/results/proof76.json.gz','v76/results/verified.json']
    files+=['v77/fastverify78/'+x for x in ('run.py','build.sh','replay.cpp','index.py')]
    for a,b in pairs:files+=['v77/results/'+a+'.json.gz','v77/results/'+b+'.json']
    with zipfile.ZipFile(PUB/'Renju-v78.zip','w',zipfile.ZIP_DEFLATED,compresslevel=4)as z:
        for f in files:z.write(HERE.parent/f,'work/'+f)
        for f in ('Map-v78.html','Lines-v78.csv','Groups-v78.csv','Queue-v78.csv','Renju-v78.md'):z.write(PUB/f,f)
        z.writestr('work/v77/verify_index.py',(HERE/'verify_index.py').read_text().replace('Lines-v77','Lines-v78'))
        runner=(HERE/'replay78.sh').read_text().replace('@@RUN@@','\n'.join(f'replay {a} {b}'for a,b in pairs))
        z.writestr('verify.sh',runner)
        z.writestr('README.txt','请先阅读 Renju-v78.md，打开 Map-v78.html 浏览七支，用 sh verify.sh 复验全部八个开局中的已证路线。\n')
if __name__=='__main__':publish()

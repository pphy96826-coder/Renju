from pathlib import Path
import csv,hashlib,zipfile,json
from collections import Counter
basedir=Path(__file__).resolve().parent
p=basedir/'results/release80'
out=basedir.parents[1]/'outputs'
def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()
zipfile_path=out/'Renju-v80.zip'
with zipfile.ZipFile(zipfile_path)as z:
    manifest=z.read('SHA256SUMS').decode().splitlines()
    ok=(p/'hashes.log').read_text().splitlines()
    assert len(manifest)==len(ok)==198 and len(z.namelist())==len(manifest)+1
    for item,s in zip(manifest,ok):
        h,f=item.split('  ',1)
        assert h==hashlib.sha256(z.read(f)).hexdigest() and s==f+': OK'
log=(p/'replay80.log').read_text()
assert 'PASS 35 / 35 representatives' in log and 'Ran 5 tests' in log and 'Verified 5994 of 5994' in log
assert 'PASS 15540' in (basedir/'core80.log').read_text()
assert 'PASS' in (basedir/'brow80.log').read_text()
assert '8 viewport widths passed' in (p/'overview.log').read_text()
assert 'initiative example H8 G15 I7 I15 G9 H15 F10 E11 J6' in (basedir/'brow80.log').read_text()
with (out/'Initiative-v80.csv').open(encoding='utf-8-sig')as f:
    rows=list(csv.reader(f))[1:]
assert len(rows)==len(set(tuple(r[:6]) for r in rows))==49280
assert set(Counter(tuple(r[:5])for r in rows).values())=={220}
assert any(r[10]=='G15 I15 H15' and r[6]=='F10' and r[7]=='活三' and r[8]=='2' for r in rows)
short=json.loads((p/'tactics80.json').read_text())
def idx(a):return ord(a[0])-65+15*(15-int(a[1:]))
def result(r):return short.get(bytes(map(idx,r[:6])).hex(),(-1,0))
assert sum(bool(result(r)[1])for r in rows)==len(short)==47245
assert max(v[1]for v in short.values())==17
table=[]
for label in ['活三','其他三子同处无黑子的五格线','未形成无阻三子线','全部']:
    c=Counter(int(r[8])for r in rows if r[7]==label or label=='全部')
    assert set(c)<={0,1,2}
    hit=sum(bool(result(r)[1])for r in rows if r[7]==label or label=='全部')
    table.append(f'| {label} | {sum(c.values()):,} | {hit:,}（{hit/sum(c.values()):.1%}） | {c[2]:,} | {c[1]:,} | {c[0]:,} |')
text=f"""# H8 抢攻策略 v80 复验记录

在 A800 主机将 [证书包](Renju-v80.zip) 解压到独立目录，核对 198 个文件后重编译并重放。所有分卷通过。回传的清单结果和本地压缩包逐项一致。

- 包的 SHA-256 为 `{sha(zipfile_path)}`
- 在解压后的根目录先运行 `sha256sum -c SHA256SUMS`，再运行 `JOBS=42 sh verify.sh`。并发数可调低。
- 7 支共 1,554 条，E11 共 222 条，另 27 支共 5,994 条，合计 7,770 条代表白四。每条都复验到黑方能够合法成五。对称映射覆盖 224 个实际白二和 49,728 个实际白二、白四组合。固定黑着另行核对。
- 全部 5 项回归测试通过。另一套裁判对 27 份样本共 216 个方向交叉抽检，检查 336,336 个战术节点、71,313,768 个白应或虚拟停着。虚拟停着只在战术表检查时使用。
- 证明范围和规则见[证明说明](Summary-v80.md)。该计算机辅助证明依赖复验器和规则实现的正确性。

## 最后修复的 224 条路线

逐条取最终黑五，在[实战页](Play-v80.html)的策略中枚举所有 220 种白六，读取实际黑七。下表按落子顺序计数，换序得到的相同盘面也分别计入。[全部 49,280 行](Initiative-v80.csv)的最后一列可直接复制到实战页。

| 白六棋形 | 局面数 | 搜到短杀 | 黑七有两个成五点 | 黑七有一个成五点 | 黑七暂时无成五点 |
| --- | ---: | ---: | ---: | ---: | ---: |
{chr(10).join(table)}

白六活三指白方下一手可将这三子扩成两端为空的连续四子，包含跳三。白方到白八最多有四子。若黑七已有两个成五点，白八封任一端，另一端都必能取胜。对每个这样的局面，实战程序额外逐端试挡，并确认黑九成五。只有一个成五点时仍要验证被封后的变化。后三列描述所选策略，没有穷举其他黑七。

“搜到短杀”单独统计短杀程序在相同前六手下找到的候选，从黑七算起，双方合计不超过 17 手。该数字包含原策略已有的短杀，最终策略也可以保留其他已证黑着。搜索限额内没找到短杀的局面，仍有通过整树复验的获胜路线。

## 离线界面

[总览](All-v80.html)逐一测试全部 7,770 个选点和 8 种窗口宽度。[实战页](Play-v80.html)的走棋程序按每条代表白四走两局，共 15,540 局。完整版与轻量版均通过浏览器测试。示例输入 `G15 I15 H15 E11`，得到 `H8 G15 I7 I15 G9 H15 F10 E11 J6`。

## 复验末行

```text
{log.strip().splitlines()[-1]}
```
"""
print(*table,sep='\n')
(out/'Verification-v80.md').write_text(text)

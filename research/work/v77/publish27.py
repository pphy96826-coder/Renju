"""Check target-specific receipts. Keep orbit size separate from proof coverage."""
from snapshot78 import *
from sym.symmetry import REPS,images,name,pt,representative
from transfer78.transfer import opening
import csv,zipfile
PUB=HERE.parents[1]/'outputs'
D=DATA/'checked79'
KNOWN={'H9','G9','H10','G10','E11','F10','G11','H11'}
def sheet(path,header,rows):
    with (PUB/path).open('w',encoding='utf-8-sig',newline='')as f:
        w=csv.writer(f);w.writerow(header);w.writerows(rows)
def publish():
    tag,pairs,missing=snapshot()
    require(not missing,'first eight incomplete')
    data=readfile(D/'summary.json')
    require(data['source']==tag and data['reviewed']==27,'wrong source or incomplete run')
    lines=[];gaps=[];table=[];files=['summary.json'];area=set();proofs=[];keys=set()
    for w in REPS:
        if name(w) in KNOWN:continue
        p=opening(w);stem='-'.join(map(name,p))
        group=set(images(w))
        require(not area&group and all(representative(x)==w for x in group),'symmetry')
        area.update(group)
        route=stem+'.routes.json'
        files.append(route);info=readfile(D/route)
        require(info['scope']==222 and info['untested']==0 and set(info['routes'])=={name(x)for x in range(225)if x not in p},'all White 4')
        good={};failure=[];unique=set()
        if info['verified']:
            proof=stem+'.proof.json.gz';receipt=stem+'.verified.json'
            files.extend([proof,receipt]);proofs.append(proof)
            status=readfile(D/receipt)
            require(not status['unused'] and hashlib.sha256((D/proof).read_bytes()).hexdigest()==status['sha256']==info['proof_sha256'],'digest')
            good=status['depths']
        for x,r in info['routes'].items():
            q=p+bytes([pt(x)]);h=q.hex()
            require(h==r['q'] and good.get(h)==r['absolute_bound'] and (h in good)==(not r['gaps']),'route receipt')
            lines.append([name(w),name(p[2]),x,r['black5'],'已复验'if h in good else '待补',good.get(h,''),len(r['gaps'])])
            if h in good:continue
            failure.append(x)
            for g in r['gaps']:
                path=bytes.fromhex(g['q'])
                require(path.startswith(q) and len(path)%2==0,'invalid gap path')
                k=bytes(sorted(path[::2])+sorted(path[1::2]));unique.add(k);keys.add(k)
                gaps.append([name(w),x,g['moves'],'、'.join({'tactic_rejected':'原战术复验未通过','no_donor':'缺少可用模板','occupied':'候选点被占','locked_move':'与固定黑着冲突','white_immediate':'白方有直接胜点'}.get(z,z) for z in g['why']),k.hex()])
        require(len(good)==info['verified']==data['roots'][name(w)]['verified'] and len(good)+len(failure)==222,'missing evidence')
        table.append([name(w),len(group),name(p[2]),len(good),len(failure),len(unique),' '.join(sorted(map(name,group)))])
    require(len(area)==184 and len(lines)==5994 and len(table)==27,'total')
    verified=sum(r[3]for r in table);closed=sum(not r[4]for r in table)
    require(verified==data['verified'] and closed==data['closed_roots'],'summary')
    sheet('Orbits-v78.csv',['白二代表','轨道大小','试用黑三','通过白四','待补白四','不同缺口','轨道内白二'],table)
    sheet('Targets-v78.csv',['白二','黑三','白四','黑五','状态','最晚获胜手数','当前缺口数'],lines)
    sheet('Remaining-v78.csv',['白二','白四','实际棋序','模板未通过原因','同色换序键'],gaps)
    report=f"""# 剩余 27 个白二的规约结果

八个原开局已独立复验。其余 27 个代表共检查 5,994 条白四，已有 {verified:,} 条通过，{5994-verified:,} 条需补。逐代表达到 222 / 222 的有 {closed} 个。当前所选方案保留 {len(keys):,} 个按完整同色棋子集合去重的待补局面。

黑一 H8 固定后，15 路棋盘的 224 种白二按相对中心的横纵距离绝对值排序，得到 35 个旋转与镜像轨道。剩余 27 个代表对应 184 个实际位置。轨道大小仅用于几何计数，实际对称覆盖需另验固定黑着。不同代表之间，不能只按对称合并。实际移用策略时还须核对锁定黑着和禁手。

保留每个代表的黑三 I7。首轮以 E11 为模板，4,294 条通过。补算后达到 5,463 条，再用八个开局的黑着与战术搜索扩展至 5,714 条。最后一轮加入远距排序、同色换序和独立补算。在同色换序、旋转、镜像与替换白子后，对目标实际盘面重算全部应手。已复验只统计完整白四。待补表中的原因只说明本轮模板未通过，仍可换黑着或继续搜索。最晚获胜手数为黑白双方合计，上限 35 手。

[按代表查看](Orbits-v78.csv)　·　[逐白四查看](Targets-v78.csv)　·　[待补棋序](Remaining-v78.csv)

解压后执行 `sh verify.sh` 可在不读取原模板的情况下重放已证路线。需要 Python 3.10 以上版本与 C++17 编译器。
"""
    (PUB/'Reduction-v78.md').write_text(report)
    with zipfile.ZipFile(PUB/'Reduction-v78.zip','w',zipfile.ZIP_DEFLATED,compresslevel=4)as z:
        for path in ['Reduction-v78.md','Orbits-v78.csv','Targets-v78.csv','Remaining-v78.csv']:z.write(PUB/path,path)
        for f in files:z.write(D/f,'results/'+f)
        for f in ['v75/kill/api.py','v75/kill/__init__.py','v75/pins.json','math_proof/reference.py','v77/checklocks/__init__.py','v77/verify77.py','v77/transfer78/verify.py']+['v77/fastverify78/'+x for x in ('run.py','index.py','build.sh','replay.cpp')]:
            z.write(HERE.parent/f,'work/'+f)
        z.write(HERE/'audit_release79.py','audit_release79.py')
        z.writestr('verify.sh','#!/bin/sh\nset -eu\ncd "$(dirname "$0")"\nsh work/v77/fastverify78/build.sh\npython3 -B audit_release79.py\n')
    print('total',verified,'closed',closed,'remaining',len(keys))
if __name__=='__main__':publish()

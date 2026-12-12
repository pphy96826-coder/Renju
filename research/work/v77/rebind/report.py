import json,csv
from collections import Counter
from pathlib import Path
D=Path(__file__).resolve().parent
result=json.loads((D/'result.json').read_bytes())
patches=json.loads((D/'patch.json').read_bytes())
def coord(x):return chr(65+x%15)+str(15-x//15)
fixed=Counter(coord(v[0])for v in patches if v[3])
with (D/'summary.csv').open('w',encoding='utf-8-sig',newline='')as f:
    wr=csv.writer(f)
    wr.writerow(['代表白二','身份','抽样','占点冲突','实测','原模板复验通过','双端修复增量','复验合计','余缺','独立新搜成功','原模板复验CPU秒','先复验再搜余缺CPU秒估算（未计修复）','全搜CPU秒'])
    for k in result['skipped']:wr.writerow([k,'锁定黑三，跳过'])
    for k,r in result['openings'].items():
        n=r['tested'];m=r['matched'];z=fixed[k]
        wr.writerow([k,'源盘对照' if k=='E11'else '迁移测试',r['n'],r['n']-n,n,m,z,m+z,n-m-z,r['fresh_hits']if k!='E11'else '',r['replay_us']/1e6,*([r['replay_then_fresh_us']/1e6,r['fresh_us']/1e6]if k!='E11'else ['',''])])

"""Produce an auditable backlog of exact White replies needing further proofs."""
from pathlib import Path
from collections import defaultdict
import csv,json,hashlib
d=Path(__file__).resolve().parent
base=(d.parent/'math_proof/coverage.json').read_bytes()
cov=json.loads(base)
extra=json.loads((d/'outside.json').read_bytes())
check=json.loads((d/'rechecked.json').read_bytes())
if not (extra['source']==hashlib.sha256(base).hexdigest() and cov['source']==extra['root']==check['graph']):
    raise ValueError('coverage mismatch')
def cell(n):return chr(65+n%15)+str(15-n//15)
left=defaultdict(list)
for i,w,t,*_ in extra['rows']:
    if t is None:left[i].append(w)
if {str(i):len(set(v)) for i,v in left.items()}!=check['missing_by_node']:raise ValueError('unresolved count')
with (d/'remaining.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.writer(f)
    writer.writerow(['原图节点','白方手数','白落子后剩余总手数','未证区外点数','实际前缀','未证白应','前缀十六进制'])
    for i in sorted(left,key=lambda k:(-len(left[k]),k)):
        a=bytes.fromhex(cov['rows'][str(i)]['p'])
        writer.writerow([i,len(a)+1,34-len(a),len(left[i]),' '.join(map(cell,a)),' '.join(map(cell,sorted(left[i]))),a.hex()])
print(len(left),sum(map(len,left.values())))

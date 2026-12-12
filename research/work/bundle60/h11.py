"""Inspect the complete Black H6 response to White H11 and walk every path length."""
from cases54 import *
from collections import Counter
from functools import lru_cache
def main():
    root = current54()
    idx = json.loads((root/'index.json').read_bytes())
    proofs = []
    for part in idx['parts']:
        f = root/part['file']
        demand(digest(f)+'.json.gz' == f.name, 'graph block digest')
        for x in json.loads(gzip.decompress(f.read_bytes())):
            if group(x['graph']['path']) == 'H8 H11':
                proofs.append(x)
    demand(len(proofs)==1, 'expected a single H11 root')
    x = proofs[0]
    g = x['graph']
    demand(validate8(g, ranks(g), bytes.fromhex(idx['profile']),35).hex()==x['digest'], 'proof digest')
    nodes = g['nodes']
    @lru_cache(None)
    def length(j):
        z = nodes[j]
        if 'vcf' in z:
            return 2*len(z['vcf'])-1
        if 'white' not in z:
            return 1
        demand(len(z['white'])==8,'wrong branching')
        return 2+max(length(i) for i in z['white'].values())
    root = nodes[0]
    demand(group([root['black']])=='H6' and 2+length(0)<=35 and length.cache_info().currsize==len(nodes), 'horizon or reachability')
    print('H8 H11 H6',len(nodes),'nodes',length(0)+2,'max total plies',x['digest'])
    print('Types',Counter('vcf' if 'vcf' in n else 'branch' if 'white' in n else 'terminal' for n in nodes))
    for w in root['order']:
        j = root['white'][str(w)]
        print(group([w,nodes[j]['black']]),length(j)+4)
if __name__=='__main__':main()

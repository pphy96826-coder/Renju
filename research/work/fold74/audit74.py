"""Standalone copy of the v74 audit counter checks."""
from fold74 import require
def stats(rows):
    common=('original','retained','removed','branches_before','branches','leaves','short','old_branches_cut',
            'long_vcf_shortened','vcf','vcf_suffix','terminal','proof_nodes','proof_white','vcf_white',
            'bytes','d1','d3','d5','d7','d9')
    a={name:sum(r.get(name,0) for r in rows)for name in common}
    a.update(receipts=len(rows),max_ply=max(r['max_ply'] for r in rows),
             original_max=max(r['original_max'] for r in rows))
    require(a['retained']+a['removed']==a['original'] and a['retained']==a['branches']+a['leaves'] and
            a['leaves']==a['short']+a['vcf']+a['vcf_suffix']+a['terminal'] and
            a['short']==a['old_branches_cut']+a['long_vcf_shortened'] and
            a['leaves']==sum(a['d'+str(i)] for i in (1,3,5,7,9)) and a['max_ply']<=35,'count mismatch')
    return a

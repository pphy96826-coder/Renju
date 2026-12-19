"""A replayed positive Black witness can exclude a specific White decision.
No evaluation score, failure, timeout, local similarity or smaller, unrelated
position can create a block. Scope is fixed H8 H9 with a Black 33 deadline.
SPDX-License-Identifier: GPL-3.0-only
"""
import gzip,json,hashlib,sys
from pathlib import Path
from functools import lru_cache
from attack_proof import replay
from defense import parsed,encode,need
from bank import canonical

@lru_cache(8192)
def checked(engine,proof,mtime,size,seq):
    h=parsed(seq)
    need(h[:2]==(112,97)and 6<=len(h)<33 and len(h)%2==0,'unexpected counter prefix')
    data=proof.read_bytes()
    result=replay(json.loads(gzip.decompress(data)),33,engine,[h])
    bound=result['bounds'][encode(h)]
    need(len(h)<bound<=33 and bound%2==1,'late attack')
    return canonical(h,0),bound

def install(g):
    need(g.t==33,'wrong deadline')
    engine=Path(__file__).resolve().parent/'build/upper/v75'
    for marker in sorted(Path('build/h9-refuted').glob('*/target.txt')):
        proof=marker.parent/'proof.json.gz'
        st=proof.stat()
        k,end=checked(engine,proof,st.st_mtime_ns,st.st_size,marker.read_text().strip())
        g.dead[k]=min(end,g.dead.get(k,99))
    g.counts['positive_counters']=len(g.dead)

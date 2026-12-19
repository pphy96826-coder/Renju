"""Build an optional White move proposer. Leave standalone replay untouched."""
# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path

def inject(s,before,after):
    if s.count(before)!=1:
        raise ValueError('missing or ambiguous injection '+before[:50])
    return s.replace(before,after)

def exporter(s):
    s=inject(s,'struct Validator{','''#define H35_MIRROR_EXPORT
#include "offset_policy.hpp"
struct Validator{
    offset_policy::Writer mirror;''')
    s=inject(s,'        Conditions c;\n        if(extract&&','''        mirror.offer(child.b,a.w,k,rank,w);
        Conditions c;
        if(extract&&''')
    s=inject(s,'read(reorient(a,t),k,0);extract=saved;', '''auto keep=mirror.map;mirror.orient(t);
            read(reorient(a,t),k,0);mirror.map=keep;extract=saved;''')
    s=inject(s,'        if(tag!="H35w")read(a,(end-n+1)/2,0);','''        mirror.open();
        mirror.offer(a.b,a.w-bit[path.back()],(end-n+1)/2+1,0,path.back());
        if(tag!="H35w")read(a,(end-n+1)/2,0);
        mirror.close();''')
    return s

def engine(s):
    s=inject(s,'#include "order_attack.hpp"','#include "order_attack.hpp"\n#include "offset_policy.hpp"')
    s=inject(s,'        auto attempt=[&](int w){','''        int skipped=-1;
        auto attempt=[&](int w){
            if(w==skipped)return false;''')
    s=inject(s,'        int score[N]={},fork[N]={};int sel[N],cnt=0;', '''        // Only a legal, non-forced White choice. Never bypass a mask
        // or an outer split budget. A miss falls back to the full policy.
        int mirrored=offset_policy::pick(a,k,rank);
        if(mirrored>=0&&offset_policy::fast&&
            (rank||b<0||(!survivors::level[k-1]&&(k-1<sliceK||!quantum)))){
            if(attempt(mirrored))return true;
            skipped=mirrored;mirrored=-1;
        }
        int score[N]={},fork[N]={};int sel[N],cnt=0;''')
    s=inject(s,'        if(valid&&survivors::level[k-1]){','''        if(int w=mirrored;w>=0){
            h.recommended=w;h.avoid=-1;local=false;
            if(!cnt)add(w,1);
        }
        if(valid&&survivors::level[k-1]){''')
    s=inject(s,'        incremental::initJob(cacheStem,x.rootK);','''        offset_policy::start();
        incremental::initJob(cacheStem,x.rootK);''')
    s=inject(s,'        auto&s=x.stat;\n        cout<<serial','''        auto&s=x.stat;
        offset_policy::report();
        cout<<serial''')
    return s

if __name__=='__main__':
    Path('build/export_offset.cpp').write_text(exporter(Path('src/replay.cpp').read_text()))
    Path('build/mirror.cpp').write_text(engine(Path('build/advance.cpp').read_text()))

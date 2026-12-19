"""Generate a move indexer from the standalone checker. Never used for admission.
SPDX-License-Identifier: GPL-3.0-only
"""
from pathlib import Path
source=Path('src/replay.cpp').read_text()
def insert(prev,new):
    global source
    if source.count(prev)!=1:raise RuntimeError(('checker changed',prev))
    source=source.replace(prev,new)
insert('int extract=0,capacity=0;U seen=0;', '''int extract=0,capacity=0;U seen=0;
    int high=0;
    array<priority_queue<Row>,17> lists;
    array<U,17> totals{};
    void level(int remaining,U cost,size_t begin){
        if(remaining>high)return;
        ++totals[remaining];
        auto& q=lists[remaining];
        size_t cap=remaining==high?225:size_t(capacity);
        if(q.size()<cap||cost>q.top().cost){
            q.push({cost,begin,at,path});
            if(q.size()>cap)q.pop();
        }
    }''')
insert('if(k==extract+1)collect(nodes-v,start);','if(high)level(k-1,nodes-v,start);else if(k==extract+1)collect(nodes-v,start);')
insert('for(const auto&row:sample)emit(row,"SAMPLE");','''for(int z=high;z>=extract&&z>0;--z){
            seen=totals[z];auto& q=lists[z];
            while(!q.empty()){emit(q.top(),"HEAVY");q.pop();}
        }
        for(const auto&row:sample)emit(row,"SAMPLE");''')
insert('if(argc==4&&string(argv[1])=="--export"){','''if(argc==5&&string(argv[1])=="--levels"){
            v.extract=stoi(argv[2]);v.high=stoi(argv[3]);v.capacity=stoi(argv[4]);
            require(v.extract>=1&&v.high<=16&&v.high>=v.extract&&v.capacity>0&&v.capacity<=100000,"invalid levels");
        }else if(argc==4&&string(argv[1])=="--export"){''')
out=Path('build/move_index.cpp')
out.parent.mkdir(exist_ok=True)
out.write_text(source)

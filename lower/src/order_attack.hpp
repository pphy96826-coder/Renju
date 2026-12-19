// SPDX-License-Identifier: GPL-3.0-only
// Try an attack suggested by a historical search before its siblings.
// No pruning or proof bytes depend on a recommendation.
namespace initiative {
struct Hint{Points b,e;int move,weight;};
unordered_multimap<u64,Hint> moves;
bool enabled[18]{};
u64 hits=0;
void load(const char*file){
    ifstream src(file);
    if(!src)throw runtime_error("missing attack suggestions");
    string line;
    while(getline(src,line)){
        istringstream row(line);
        int weight,m,x;
        if(!(row>>weight>>m)||weight<1||weight>100000000||m<0||m>=N)
            throw runtime_error("bad attack suggestion");
        vector<int> q;
        while(row>>x)q.push_back(x);
        if(!row.eof()||q.size()<2||q.size()>34||q.size()%2||q[0]!=112)
            throw runtime_error("bad attack prefix");
        enabled[q.size()/2]=true;
        for(int t=0;t<8;t++){
            Points b,e=reuse::all;
            for(size_t j=0;j<q.size();j++){
                if(unsigned(q[j])>=N)throw runtime_error("invalid attack point");
                int p=reuse::view[t][q[j]];
                if(!e.get(p))throw runtime_error("invalid prefix");
                e.flip(p);if(j%2==0)b.add(p);
            }
            int attack=reuse::view[t][m];
            if(!e.get(attack))throw runtime_error("occupied attack");
            moves.emplace(Pos::raw(b,e),Hint{b,e,attack,weight});
        }
    }
}
int best(const Pos&a){
    if(moves.empty())return -1;
    int n=a.black.count();if(n>17||!enabled[n])return -1;
    auto range=moves.equal_range(a.hash());
    int pick=-1,rank=0;
    for(auto i=range.first;i!=range.second;++i){
        const auto&e=i->second;
        if((e.weight>rank||(e.weight==rank&&e.move<pick))&&
           reuse::equal(e.b,a.black)&&reuse::equal(e.e,a.free)){
            pick=e.move;rank=e.weight;
        }
    }
    return pick;
}
}

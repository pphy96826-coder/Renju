// SPDX-License-Identifier: GPL-3.0-only
// A rejection can only decline to search an actual White choice.
// Rejections never produce a winning or survival proof and never replace
// a Black obligation. The independent verifier does not load this code.
namespace refute {
struct Loss {Points black,empty;int need,b,stones;};
unordered_multimap<u64,Loss> index;
u64 hits=0;
bool levels[19]{};
// Each bit denotes one exact D4 orientation. A query asks whether every
// occupied point of the job is present with the correct colour. False
// positives would only enable extra lookups. The full match still happens
// in find() before a White response can be rejected.
struct Chunk{
    u64 incidence[2*N]{},can[19]{};
    int count=0;
};
array<vector<Chunk>,18> layers;
void addLayer(const vector<int>&q,int t,int need){
    auto&v=layers[q.size()/2];
    if(v.empty()||v.back().count==64)v.emplace_back();
    auto&c=v.back();
    const u64 bit=1ULL<<c.count++;
    for(int k=need;k<=17;++k)c.can[k]|=bit;
    for(size_t i=0;i<q.size();++i)
        c.incidence[reuse::view[t][q[i]]+(i%2)*N]|=bit;
}
#include "refute_map.hpp"
void load(const char*file){
    ifstream f(file);
    if(!f)throw runtime_error("cannot open attack table");
    char tag[8];
    if(f.read(tag,8)&&!memcmp(tag,packed::magic,8)){packed::openFile(file);return;}
    f.clear();f.seekg(0);
    string line;
    while(getline(f,line)){
        istringstream src(line);
        int k,b,x;vector<int> q;
        if(!(src>>k>>b)||k<1||k>17||b<0||b>=N)throw runtime_error("bad counter");
        while(src>>x)q.push_back(x);
        if(!src.eof()||q.size()<2||q.size()%2||q.size()+2*k-1>35||q.front()!=112)
            throw runtime_error("bad counter length");
        for(int t=0;t<8;t++){
            Points black,emp=reuse::all;
            for(size_t i=0;i<q.size();i++){
                if(unsigned(q[i])>=N)throw runtime_error("bad square");
                int s=reuse::view[t][q[i]];
                if(!emp.get(s))throw runtime_error("occupied");
                emp.flip(s);if(i%2==0)black.add(s);
            }
            int move=reuse::view[t][b];
            if(!emp.get(move))throw runtime_error("occupied attack");
            addLayer(q,t,k);
            index.emplace(Pos::raw(black,emp),Loss{black,emp,k,move,int(q.size())});
        }
    }
}
void beginJob(const Pos&a,int horizon){
    hits=0;
    if(index.empty()&&!packed::base)return;
    fill_n(levels,19,false);
    int required[N],length=0;
    Points W=reuse::all;
    for(int j=0;j<4;j++)W.u[j]^=a.free.u[j]|a.black.u[j];
    a.black.each([&](int b){if(b!=112)required[length++]=b;});
    W.each([&](int w){required[length++]=w+N;});
    for(int n=(length+2)/2;n<=17;n++){
        int k=(horizon+1)/2-n;
        if(k<1||k>17)continue;
        if(packed::base){levels[k]=packed::possible(n,k,required,length);continue;}
        for(const auto&row:layers[n]){
            u64 m=row.can[k];
            for(int j=0;m&&j<length;++j)m&=row.incidence[required[j]];
            if(m){levels[k]=true;break;}
        }
    }
}
int find(const Pos&a,int k){
    if(packed::base)return packed::find(a,k);
    auto r=index.equal_range(a.hash());
    for(auto i=r.first;i!=r.second;++i){
        const auto&e=i->second;
        if(k>=e.need&&reuse::equal(a.black,e.black)&&reuse::equal(a.free,e.empty)){
            ++hits;return e.b;
        }
    }
    return -1;
}
}

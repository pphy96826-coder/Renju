// SPDX-License-Identifier: GPL-3.0-only
// Hints for real White decisions. A negative mask never closes a Black branch.
// Each mask lists the squares not yet refuted at its particular turn budget.
namespace survivors {
struct Row{Points black,empty,allowed;int k,ply;};
unordered_multimap<u64,Row> rows;
bool level[19]{};
u64 hits=0;
// A layer has 2*i+1 stones. Each bit denotes a complete mask row,
// including its orientation. Columns are contiguous for the common
// negative test. The per-job filter can only avoid hash table lookups.
struct Planes {
    array<vector<u64>,2*N+18> cols;
    size_t count=0;
    void add(const vector<int>&z,int n,int t,int need){
        const unsigned offset=count++%64;
        if(!offset)for(auto&c:cols)c.push_back(0);
        const u64 bit=1ULL<<offset;
        for(int k=need;k<=17;++k)cols[2*N+k].back()|=bit;
        for(int j=0;j<n;++j)cols[reuse::view[t][z[j]]+(j%2)*N].back()|=bit;
    }
    bool fits(const int*required,int len,int k)const{
        if(!count||k<1||k>17)return false;
        const auto &can=cols[2*N+k];
        const u64* ptr[N];
        for(int j=0;j<len;j++)ptr[j]=cols[required[j]].data();
        for(size_t i=0;i<can.size();++i){
            u64 m=can[i];
            for(int j=0;m&&j<len;++j)m&=ptr[j][i];
            if(m)return true;
        }
        return false;
    }
};
array<Planes,18> layers;
void load(const char*file){
    ifstream f(file);
    if(!f)throw runtime_error("cannot read response masks");
    string line;
    while(getline(f,line)){
        istringstream src(line);
        int n,k,p;vector<int> z;
        if(!(src>>k>>n)||n<3||n%2==0||k<1||k>16||n+2*k>35)
            throw runtime_error("bad mask horizon");
        while(src>>p){
            if(p<0||p>=N)throw runtime_error("bad mask point");
            z.push_back(p);
        }
        if(!src.eof()||int(z.size())<n||int(z.size())>N||z.front()!=112)
            throw runtime_error("bad mask");
        for(int t=0;t<8;++t){
            Points b,e=reuse::all,m;
            for(int j=0;j<(int)z.size();++j){
                int w=reuse::view[t][z[j]];
                if(!e.get(w)||m.get(w))throw runtime_error("mask point not empty");
                if(j<n){e.flip(w);if(!(j%2))b.add(w);}
                else m.add(w);
            }
#ifndef H35_SCAN_MASK
            layers[n/2].add(z,n,t,k);
#endif
            rows.emplace(Pos::raw(b,e),Row{b,e,m,k,n});
        }
    }
}
void begin(const Pos&a,int horizon){
    hits=0;
    if(rows.empty())return;
    fill_n(level,19,false);
#ifndef H35_SCAN_MASK
    int required[N],length=0;
    Points white=reuse::all;
    for(int i=0;i<4;++i)white.u[i]^=a.free.u[i]|a.black.u[i];
    // Rare off-centre stones usually empty the intersection first.
    white.each([&](int p){required[length++]=p+N;});
    a.black.each([&](int p){if(p!=112)required[length++]=p;});
    for(int i=0;i<17;++i){
        const int k=(horizon-1)/2-i;
        if(k<1)break;
        level[k]=layers[i].fits(required,length,k);
    }
#endif
#if defined(H35_VALIDATE_MASK) || defined(H35_SCAN_MASK)
    bool reference[19]{};
    for(const auto&r:rows){
        const auto&x=r.second;int k=(horizon-x.ply)/2;
        if(k<x.k||reference[k])continue;
        bool fits=true;
        for(int j=0;j<4;++j){
            if((a.black.u[j]&~x.black.u[j])||
               (~a.free.u[j]&~a.black.u[j]&(x.empty.u[j]|x.black.u[j]))){fits=false;break;}
        }
        if(fits)reference[k]=true;
    }
#ifdef H35_SCAN_MASK
    copy(reference,reference+19,level);
#else
    if(!equal(reference,reference+19,level))abort();
#endif
#endif
}
bool query(const Pos&a,int k,Points&m){
    if(!level[k])return false;
    auto it=rows.equal_range(a.hash());
    bool found=false;
    for(auto p=it.first;p!=it.second;++p){
        const auto&r=p->second;
        if(k<r.k||!reuse::equal(a.black,r.black)||!reuse::equal(a.free,r.empty))continue;
        if(!found)m=r.allowed;
        else m&=r.allowed;
        found=true;
    }
    if(found)++hits;
    return found;
}
}

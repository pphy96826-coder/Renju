// SPDX-License-Identifier: GPL-3.0-only
// Store only completed real White responses. Hidden Black sets, incomplete
// Black cut sets and negative heuristics have no entry in this table.
// The final checker recomputes ALL moves. Hashes are indexing aids only.
namespace incremental {
int levels=0,tail=0,stages=0,extra=0;
int mainK=0,liveFactor=1,keepFactor=1;bool trim=false;
bool reset=false,splitResume=false,spill=false;
u64 pauses=0;
struct Edges{
    struct Edge{ Points b,e;int k,stage;u64 work;vector<uint8_t> payload;bool used=false; };
    unordered_multimap<u64,Edge> table;
    u64 discard=0;
    u64 bytes=0,hits=0,staged=0,priorWork=0,copy=0,recovered=0;
    static constexpr u64 capacity=48*1024*1024;
    void clear(){table.clear();discard=0;bytes=hits=staged=priorWork=copy=recovered=0;}
    Edge*get(const Pos&a,int k){
        auto r=table.equal_range(a.hash()^u64(k));
        for(auto i=r.first;i!=r.second;++i){
            auto&e=i->second;
            if(e.k==k&&reuse::equal(e.b,a.black)&&reuse::equal(e.e,a.free))return &e;
        }
        return nullptr;
    }
    bool apply(const Pos&a,int k,vector<uint8_t>&dst){
        auto*e=get(a,k);
        if(!e)return false;
        dst.insert(dst.end(),e->payload.begin(),e->payload.end());
        e->used=true;
        ++hits;copy+=e->payload.size();
        if(e->stage<stages){++staged;priorWork+=e->work;}
        return true;
    }
    // Only complete real White replies can enter this cache. Discarding one
    // simply sends the position back through choose(). Keep the WEDGE1 bounds
    // by default. Larger journals are explicitly marked with a different version.
    void prune(u64 maxBytes,size_t maxCount){
        if(bytes<=maxBytes && table.size()<=maxCount)return;
        using It=decltype(table.begin());
        struct Pick{ double value; u64 key; It it; };
        vector<Pick> candidates;
        candidates.reserve(table.size());
        for(auto it=table.begin();it!=table.end();++it){
            const auto&e=it->second;
            // Raise shallow, repeatedly accessed and expensive replies.
            // Use both work and bytes. A very cheap leaf is readily recomputed.
            double value=(e.work+8.)/(128.+e.payload.size());
            value*=double(u64(1)<<min(18,2*max(0,e.k-(mainK-6))));
            if(e.used)value*=6.;
            if(e.stage<stages&&!e.used)value*=.32;
            candidates.push_back({value,it->first,it});
        }
        sort(candidates.begin(),candidates.end(),[](const Pick&a,const Pick&b){
            return a.value==b.value ? a.key<b.key : a.value<b.value;});
        for(auto&v:candidates){
            if(bytes<=maxBytes && table.size()<=maxCount)break;
            bytes-=v.it->second.payload.size();
            table.erase(v.it);++discard;
        }
    }
    void add(const Pos&a,int k,const vector<uint8_t>&src,size_t start,u64 work){
        size_t n=src.size()-start;
        if(!n||src[start]>=N||!a.free.get(src[start]))abort();
        if(work<8||n>capacity)return;
        if(trim){
            if(bytes+n>capacity*2*liveFactor||table.size()>=81920u*liveFactor)
                prune(capacity*liveFactor,40960u*liveFactor);
        }else if(bytes+n>capacity||table.size()>=49152)return;
        table.emplace(a.hash()^u64(k),Edge{a.black,a.free,k,stages,work,
            vector<uint8_t>(src.begin()+start,src.end())});
        bytes+=n;
    }
    // The journal is a local restart cache. Only positive proof fragments
    // survive a process change, and each inclusion is checked by replay.
    void write(const string&path){
        if(trim)prune(capacity*keepFactor,49152u*keepFactor);
        ofstream f(path,ios::binary);
        if(!f)throw runtime_error("cannot write restart data");
        f<<((bytes>capacity||table.size()>49152)?"WEDGE2 ":"WEDGE1 ")<<table.size()<<"\n";
        for(const auto&kv:table){
            const auto&e=kv.second;
            f<<e.k<<" "<<e.work<<" "<<e.payload.size();
            for(auto m:e.b.u)f<<" "<<m;
            for(auto m:e.e.u)f<<" "<<m;
            f<<"\n";f.write((const char*)e.payload.data(),e.payload.size());
        }
        f.close();if(!f)throw runtime_error("short restart file");
    }
    void read(const string&path){
        ifstream f(path,ios::binary);
        if(!f)return;
        string label;size_t n=0;
        f>>label>>n;
        const u64 multiplier=label=="WEDGE2"?8:1;
        if(!f||(label!="WEDGE1"&&label!="WEDGE2")||n>49152*multiplier||f.get()!='\n')throw runtime_error("bad restart header");
        for(size_t j=0;j<n;++j){
            Edge e{};size_t len=0;
            f>>e.k>>e.work>>len;
            for(auto&m:e.b.u)f>>m;
            for(auto&m:e.e.u)f>>m;
            if(!f||f.get()!='\n'||e.k<2||e.k>17||len==0||len>capacity||len>capacity*multiplier-bytes)
                throw runtime_error("bad restart entry");
            e.stage=-1;e.payload.resize(len);
            f.read((char*)e.payload.data(),len);
            if(!f||e.payload[0]>=N||!e.e.get(e.payload[0]))throw runtime_error("truncated restart entry");
            bytes+=len;++recovered;
            u64 key=Pos::raw(e.b,e.e)^u64(e.k);
            table.emplace(key,std::move(e));
        }
        if(f.peek()!=char_traits<char>::eof())throw runtime_error("trailing restart data");
        if(multiplier>1)prune(capacity*liveFactor,49152u*liveFactor);
    }
};
Edges edges;
void initJob(const string&base,int k){
    mainK=k;
    trim=getenv("TRIM_EDGES")&&atoi(getenv("TRIM_EDGES"));
    liveFactor=getenv("EDGE_FACTOR")?atoi(getenv("EDGE_FACTOR")):1;
    if(liveFactor<1||liveFactor>8)abort();
    keepFactor=getenv("EDGE_KEEP")?atoi(getenv("EDGE_KEEP")):1;
    if(keepFactor<1||keepFactor>8)abort();
    liveFactor=max(liveFactor,keepFactor);
    trim=trim||liveFactor>1;
    levels=getenv("B_LAYERS")?atoi(getenv("B_LAYERS")):0;
    tail=getenv("EDGE_DEPTH")?atoi(getenv("EDGE_DEPTH")):0;
    extra=getenv("B_ORDER")?atoi(getenv("B_ORDER")):0;
    reset=getenv("RESET_STAGE")!=nullptr;
    splitResume=getenv("LIVE_CEILING")!=nullptr;
    spill=getenv("SPILL_EDGES")!=nullptr;
    if(levels<0||levels>16||tail<0||tail>16||(spill&&!tail))abort();
    stages=0;pauses=0;edges.clear();
    if(spill)edges.read(base+".seed");
}
bool resume(u64&limit,int k,u64 actual){
    if(!splitResume)return false;
    cout<<"YIELD "<<limit<<" "<<k<<" "<<actual<<" "<<edges.bytes<<endl;
    string answer,cmd,rest;
    if(!getline(cin,answer))return false;
    istringstream in(answer);u64 next=0;
    if(!(in>>cmd>>next)||cmd!="EXTEND"||next<=limit||next>1000000000000ULL||(in>>rest))
        return false;
    ++pauses;limit=next;return true;
}
}

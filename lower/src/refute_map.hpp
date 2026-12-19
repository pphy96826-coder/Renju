// SPDX-License-Identifier: GPL-3.0-only
// A native, machine-local cache of refutations. It has no role in replay.
// Freeze once, then map read-only. All loss decisions still match BOTH boards
// and the remaining turn budget. Hash collisions only add comparisons.
namespace packed {
constexpr u64 HEADER=24*8, ROW=80, BITS=2*N+19;
constexpr char magic[]="H35NEG01";
const unsigned char*base=nullptr;
size_t extent=0;
u64 count=0,buckets=0;
array<const unsigned char*,18> incidence{};
array<size_t,18> strides{};
const unsigned char*heads=nullptr,*table=nullptr;
template<class T>T read(const unsigned char*p){T x;memcpy(&x,p,sizeof(x));return x;}
void openFile(const char*path){
    int fd=open(path,O_RDONLY);struct stat st{};
    if(fd<0)throw runtime_error("missing mapped attack table");
    if(fstat(fd,&st)!=0||st.st_size<int64_t(HEADER)){close(fd);throw runtime_error("short attack table");}
    extent=size_t(st.st_size);
    auto p=mmap(nullptr,extent,PROT_READ,MAP_PRIVATE,fd,0);close(fd);
    if(p==MAP_FAILED)throw runtime_error("mmap attack table failed");
    base=static_cast<const unsigned char*>(p);
    if(memcmp(base,magic,8)||read<u64>(base+8)!=extent||read<u64>(base+32)!=ROW||read<u64>(base+40)!=BITS)
        throw runtime_error("invalid attack table header");
    count=read<u64>(base+16);buckets=read<u64>(base+24);
    if(count>UINT32_MAX||buckets<2||buckets>(1ULL<<32)||(buckets&(buckets-1)))
        throw runtime_error("illegal attack table size");
    u64 cursor=HEADER+(buckets+2)*4+count*ROW;
    if(cursor>extent)throw runtime_error("incomplete attack table");
    heads=base+HEADER;table=heads+(buckets+2)*4;
    if(read<uint32_t>(heads)||read<uint32_t>(heads+4*buckets)!=count)
        throw runtime_error("invalid attack directory");
    for(int n=0;n<18;n++){
        size_t s=read<u64>(base+48+8*n);
        if(s>(count+63)/64||cursor+8*s*BITS>extent)throw runtime_error("bad incidence directory");
        strides[n]=s;incidence[n]=base+cursor;cursor+=8*s*BITS;
    }
    if(cursor!=extent)throw runtime_error("trailing mapped attack data");
}
int find(const Pos&a,int k){
    const u64 hash=a.hash(),b=hash&(buckets-1);
    const uint32_t i=read<uint32_t>(heads+4*b),j=read<uint32_t>(heads+4*(b+1));
    if(i>j||j>count)throw runtime_error("invalid attack bucket");
    for(u64 r=i;r<j;r++){
        const auto*e=table+ROW*r;
        if(read<u64>(e)!=hash||e[72]>k)continue;
        if(memcmp(e+8,a.black.u,32)||memcmp(e+40,a.free.u,32))continue;
        if(!e[72]||e[73]>=N||!a.free.get(e[73]))throw runtime_error("invalid mapped attack");
        ++hits;return int(e[73]);
    }
    return -1;
}
bool possible(int n,int k,const int*required,int len){
    const size_t s=strides[n];
    if(!s)return false;
    // One bit per row. Consecutive words for the same square touch adjacent
    // cache lines. An empty intersection may only skip the expensive lookup.
    const auto*f=incidence[n];const unsigned char*cols[N];
    for(int j=0;j<len;j++)cols[j]=f+8*s*required[j];
    const auto*can=f+8*s*(2*N+k);
    for(size_t w=0;w<s;w++){
        u64 x=read<u64>(can+8*w);
        for(int j=0;x&&j<len;++j)x&=read<u64>(cols[j]+8*w);
        if(x)return true;
    }
    return false;
}
void freeze(const char*path){
    static_assert(sizeof(u64)==8&&sizeof(Points)==32,"unexpected bitboard layout");
    if(base||index.size()>UINT32_MAX)throw runtime_error("expected text loss table");
    u64 n=index.size(),s=2;
    while(s<n)s*=2;
    array<u64,24> h{};
    memcpy(h.data(),magic,8);h[2]=n;h[3]=s;h[4]=ROW;h[5]=BITS;
    h[1]=HEADER+4*(s+2)+ROW*n;
    for(int l=0;l<18;l++){h[6+l]=layers[l].size();h[1]+=8*h[6+l]*BITS;}
    vector<uint32_t> dir(s+2,0);
    for(const auto&kv:index)++dir[1+(kv.first&(s-1))];
    for(size_t i=1;i<=s;i++)dir[i]+=dir[i-1];
    // Exclusive creation protects any table still mapped by a live worker.
    auto closeFile=[](FILE*p){fclose(p);};
    unique_ptr<FILE,decltype(closeFile)> f(fopen(path,"wbx"),closeFile);
    if(!f)throw runtime_error("cannot open attack cache for writing");
    auto put=[&](const char*data,size_t z){
        if(z&&fwrite(data,1,z,f.get())!=z)throw runtime_error("short mapped attack write");
    };
    put((const char*)h.data(),HEADER);
    put((const char*)dir.data(),4*dir.size());
    {
        vector<unsigned char> rows(ROW*n,0);
        for(const auto&kv:index){
            const Loss&e=kv.second;
            auto*p=rows.data()+ROW*dir[kv.first&(s-1)]++;
            memcpy(p,&kv.first,8);memcpy(p+8,e.black.u,32);memcpy(p+40,e.empty.u,32);
            p[72]=e.need;p[73]=e.b;p[74]=e.stones;
        }
        if(n)put((const char*)rows.data(),rows.size());
    }
    for(const auto&v:layers){
        if(v.empty())continue;
        vector<u64> tmp(v.size());
        for(size_t j=0;j<BITS;j++){
            for(size_t i=0;i<v.size();i++)
                tmp[i]=j<2*N?v[i].incidence[j]:v[i].can[j-2*N];
            put((const char*)tmp.data(),tmp.size()*sizeof(u64));
        }
    }
    if(fclose(f.release())!=0)throw runtime_error("incomplete mapped attack write");
    openFile(path);
    for(size_t b=0;b<s;b++)dir[b]=read<uint32_t>(heads+4*b);
    for(const auto&kv:index){
        const auto&e=kv.second;
        const auto*p=table+ROW*dir[kv.first&(s-1)]++;
        if(read<u64>(p)!=kv.first||memcmp(e.black.u,p+8,32)||memcmp(e.empty.u,p+40,32)
           ||p[72]!=e.need||p[73]!=e.b||p[74]!=e.stones)
            throw runtime_error("inconsistent mapped attack");
    }
    for(int l=0;l<18;l++){
        const auto&v=layers[l];
        if(v.size()!=strides[l])throw runtime_error("inconsistent attack layer");
        for(size_t j=0;j<BITS;j++)
            for(size_t i=0;i<v.size();i++){
                u64 w=j<2*N?v[i].incidence[j]:v[i].can[j-2*N];
                if(read<u64>(incidence[l]+8*(v.size()*j+i))!=w)throw runtime_error("inconsistent attack filter");
            }
    }
    cout<<"PASS "<<n<<" "<<h[1]<<endl;
}
} // namespace packed

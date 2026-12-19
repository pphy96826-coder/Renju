// SPDX-License-Identifier: GPL-3.0-only
// Negative-only query of the pinned Black policy. No translation, no fuzzy
// match. Every prescribed stone must be consumed, each colour separately.
// A hit never supplies any bytes to the survival proof.
namespace upper {
using byte8=uint8_t;
struct Opening {int w,ref,t,inv;};
struct Routes {
    const byte8 *base=nullptr,*first=nullptr,*offset=nullptr,*table=nullptr,*raw=nullptr;
    size_t bytes_n=0;uint32_t count=0,bytes=0;
    vector<Opening> starts[N];
    int last=0,horizon=0;u64 queries=0,hits=0,steps=0;
    static uint32_t get(const byte8*p){
        return uint32_t(p[0])|(uint32_t(p[1])<<8)|(uint32_t(p[2])<<16)|(uint32_t(p[3])<<24);
    }
    ~Routes(){if(base)munmap((void*)base,bytes_n);}
    void load(const char*name){
        int fd=open(name,O_RDONLY);struct stat st{};
        if(fd<0)throw runtime_error("missing upper route index");
        if(fstat(fd,&st)||st.st_size!=30875648){close(fd);throw runtime_error("bad upper index length");}
        bytes_n=st.st_size;
        void*map=mmap(nullptr,bytes_n,PROT_READ,MAP_PRIVATE,fd,0);close(fd);
        if(map==MAP_FAILED)throw runtime_error("cannot map upper index");
        base=(const byte8*)map;
        if(memcmp(base,"H8MATCH1",8))throw runtime_error("invalid upper index version");
        count=get(base+8);bytes=get(base+12);
        if(count!=1148137||bytes!=26080359)throw runtime_error("unsupported policy");
        first=base+16;table=first+N;offset=table+N*N*4;raw=offset+4*count;
        if(raw+bytes!=base+bytes_n)throw runtime_error("upper route boundaries");
        for(int u=0;u<N;u++)if(first[u]<N){
            for(int t=0;t<8;t++){
                int b=reuse::view[t][first[u]];
                starts[b].push_back({reuse::view[t][u],u,t,reuse::inverse[t]});
            }
        }
        last=getenv("UPPER_AT")?atoi(getenv("UPPER_AT")):14;
        if(last<4||last>30||last%2)throw runtime_error("invalid last route ply");
    }
    void begin(int h){horizon=h;queries=hits=steps=0;}
    int walk(const Pos&a,uint32_t i,Points B,const int*w,int n,int t,int depth,int&budget){
        if(!i||budget<=0)return -1;
        --budget;
        if(i>=count)throw runtime_error("bad policy target");
        uint32_t pos=get(offset+4*i);
        if(pos>bytes-7)throw runtime_error("policy offset out of range");
        auto row=raw+pos;
        if(row[0]>=N||pos+7+5*row[2]>bytes||row[1]<1||row[1]>35||!(row[1]&1))throw runtime_error("bad policy record");
        int b=reuse::view[t][row[0]];
        if(!n)return row[1]<=depth&&a.free.get(b)?b:-1;
        if(!B.get(b)||row[1]==1)return -1;
        B.flip(b);
        for(int j=0;j<n&&budget>0;j++){
            uint32_t child=get(row+3);
            for(int z=0;z<row[2];z++)if(row[7+z*5]==w[j]){child=get(row+8+z*5);break;}
            int next[17];
            for(int l=0;l<n;l++)if(l!=j)next[l-(l>j)]=w[l];
            int hit=walk(a,child,B,next,n-1,t,depth,budget);
            if(hit>=0)return hit;
        }
        return -1;
    }
    int find(const Pos&a,int k){
        if(!last||horizon+1-2*k>last)return -1;
        int n=a.black.count();
        if(n<2||2*n>last||!a.black.get(112)||a.free.count()!=225-2*n)return -1;
        ++queries;
        Points blacks=a.black;blacks.flip(112);
        Points whites=reuse::all;
        for(int j=0;j<4;j++)whites.u[j]^=a.free.u[j]|a.black.u[j];
        int moves[17],m=0;
        whites.each([&](int w){moves[m++]=w;});
        if(m!=n)throw runtime_error("inconsistent board");
        int hit=-1,budget=512;
        blacks.each([&](int x){
            if(hit>=0||budget<=0)return;
            Points B=blacks;B.flip(x);
            for(const auto&o:starts[x]){
                if(!whites.get(o.w))continue;
                int avail[17],countw=0;
                for(int j=0;j<n;j++)if(moves[j]!=o.w)avail[countw++]=reuse::view[o.inv][moves[j]];
                for(int j=0;j<countw;j++){
                    uint32_t i=get(table+4*(o.ref*N+avail[j]));
                    int rest[17];
                    for(int l=0;l<countw;l++)if(j!=l)rest[l-(l>j)]=avail[l];
                    hit=walk(a,i,B,rest,countw-1,o.t,2*k-1,budget);
                    if(hit>=0||budget<=0)return;
                }
            }
        });
        steps+=512-budget;
        if(hit>=0)++hits;
        return hit;
    }
};
Routes book;
}

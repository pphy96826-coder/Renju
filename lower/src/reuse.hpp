// SPDX-License-Identifier: GPL-3.0-only
// Reuse in three distinct modes: exact boards, board isometries, and
// advisory-only local response patterns. The independent replay never
// opens this cache. Each exported proof embeds the complete witness.
#include <unordered_map>
#include <stdexcept>
#include <limits>
#include <sys/types.h>
#include <sys/stat.h>
#include <sys/mman.h>
#include <fcntl.h>
#include <unistd.h>
namespace reuse {
int foldK=0,learnK=0;
bool persist=false;
int view[8][N],inverse[8],to[8][8];
Points all;
int map_point(int p,int t){
    int x=p%15,y=p/15;
    if(t&4)swap(x,y);
    if(t&1)x=14-x;
    if(t&2)y=14-y;
    return x+15*y;
}
void init(){
    for(int p=0;p<N;p++){
        all.add(p);
        for(int t=0;t<8;t++)view[t][p]=map_point(p,t);
    }
    for(int i=0;i<8;i++)for(int j=0;j<8;j++)
        if(view[j][view[i][1]]==1)inverse[i]=j;
    for(int i=0;i<8;i++)for(int j=0;j<8;j++)for(int t=0;t<8;t++)
        if(view[t][1]==view[inverse[j]][view[i][1]])to[i][j]=t;
}
struct Key{
    Points b,e;
    u64 h;
    int t;
    explicit Key(const Pos&a,bool fold):b(a.black),e(a.free),h(a.hash()),t(0){
        if(!fold)return;
        Points occ=all;
        for(int i=0;i<4;++i)occ.u[i]^=e.u[i];
        for(int j=1;j<8;j++){
            Points bb,ee=all;
            occ.each([&](int p){
                int q=view[j][p];ee.flip(q);
                if(a.black.get(p))bb.add(q);
            });
            u64 n=Pos::raw(bb,ee);
            if(n<h){h=n;b=bb;e=ee;t=j;}
        }
    }
};
bool equal(const Points&a,const Points&b){return memcmp(a.u,b.u,sizeof(a.u))==0;}
struct Record {const uint8_t*source;uint32_t len;uint8_t t;};
struct Bank{
    vector<pair<void*,size_t>> mappings;
    int minK=19,maxK=0;
    unordered_multimap<u64,Record> index;
    ~Bank(){for(auto &m:mappings)munmap(m.first,m.second);}
    void load(const char*name){
        // Each data segment uses the original format. A list is flat,
        // ordered, and relative to the directory containing the list.
        ifstream in(name,ios::binary);
        char type[8];in.read(type,8);
        if(!in)throw runtime_error("missing proof bank");
        if(memcmp(type,"H35LIST1",8)){segment(name);return;}
        if(in.get()!='\n')throw runtime_error("bad bank list");
        string dir(name),line;
        auto slash=dir.find_last_of('/');
        dir=slash==string::npos?string():dir.substr(0,slash+1);
        size_t count=0;
        while(getline(in,line)){
            if(line.empty()||line.find('\0')!=string::npos)
                throw runtime_error("invalid bank segment name");
            string path=line[0]=='/'?line:dir+line;
            segment(path.c_str());++count;
        }
        if(!count||!in.eof())throw runtime_error("empty or incomplete bank list");
    }
    void segment(const char*name){
        int fd=open(name,O_RDONLY);
        struct stat st{};
        if(fd<0)throw runtime_error("missing proof bank");
        if(fstat(fd,&st)||st.st_size<8){close(fd);throw runtime_error("short proof bank");}
        const size_t bytes_n=size_t(st.st_size);
        void*p=mmap(nullptr,bytes_n,PROT_READ,MAP_PRIVATE,fd,0);close(fd);
        if(p==MAP_FAILED)throw runtime_error("cannot map proof bank");
        mappings.emplace_back(p,bytes_n);
        auto bytes=static_cast<const uint8_t*>(p);
        if(memcmp(bytes,"H35LIB01",8))throw runtime_error("wrong proof bank");
        size_t i=8;
        while(i<bytes_n){
            if(bytes_n-i<6)throw runtime_error("short proof index");
            auto a=bytes+i;
            int k=a[0],n=a[1];
            uint32_t len=uint32_t(a[2])|(uint32_t(a[3])<<8)|(uint32_t(a[4])<<16)|(uint32_t(a[5])<<24);
            if(n<2||n%2||k<4||n+2*k-1>35||!len||bytes_n-i<6+size_t(n)+len)
                throw runtime_error("invalid proof index");
            if(a[6]!=112||a[n+6]==250)throw runtime_error("invalid proof image");
            minK=min(minK,k);maxK=max(maxK,k);
            for(int t=0;t<8;t++){
                Points b,e=all;
                for(int j=0;j<n;j++){
                    if(a[j+6]>=N)throw runtime_error("invalid bank point");
                    int q=view[t][a[j+6]];
                    if(!e.get(q))throw runtime_error("repeated bank point");
                    if(j%2==0)b.add(q);
                    e.flip(q);
                }
                index.emplace(Pos::raw(b,e),Record{a,len,uint8_t(inverse[t])});
            }
            i+=6+n+len;
        }
    }
    const Record*find(const Pos&a,int k)const{
        auto range=index.equal_range(a.hash());
        for(auto it=range.first;it!=range.second;it++){
            auto&r=it->second;auto d=r.source;
            if(d[0]!=k||d[1]+a.free.count()!=N)continue;
            bool same=true;
            for(int j=0;j<d[1]&&same;j++)
                same=a.z[view[inverse[r.t]][d[6+j]]]==(j%2?WHITE:BLACK);
            if(same)return &r;
        }
        return nullptr;
    }
};
Bank bank;
// A local best move may be relevant after a translation, a D4 image or
// changes away from the action. The candidate is only an ordering hint.
struct Shape{
    u64 pattern=~u64(0);int t=0,b=0;
    explicit Shape(const Pos&a,int p):b(p){
        // Encode a neighbourhood and the edge of the board in two bits
        // per point. Both the shape and the answer transform together.
        for(int r=0;r<8;r++){
            u64 pat=0;
            int origin=view[r][p];
            for(int dy=-2;dy<=2;dy++)for(int dx=-2;dx<=2;dx++){
                int x=origin%15+dx,y=origin/15+dy;
                int v=unsigned(x)<15&&unsigned(y)<15?a.z[view[inverse[r]][x+15*y]]:3;
                pat=(pat<<2)|v;
            }
            if(pat<pattern){pattern=pat;t=r;}
        }
    }
    int offset(int w)const{
        int s=view[t][b],u=view[t][w];
        int dx=u%15-s%15,dy=u/15-s/15;
        return abs(dx)<=4&&abs(dy)<=4?(dy+4)*9+dx+4:-1;
    }
    int move(int delta)const{
        if(delta<0)return -1;
        int origin=view[t][b];
        int x=origin%15+delta%9-4,y=origin/15+delta/9-4;
        return unsigned(x)<15&&unsigned(y)<15?view[inverse[t]][x+15*y]:-1;
    }
};
struct Hint {int recommended=-1,avoid=-1;};
struct Advice{
    unordered_map<u64,int> previous;
    unordered_map<u64,Hint> exact;
    bool available[18]{};
    unordered_map<u64,int> played;
    void remember(const Pos&a,int k,int w){
        // Repeated incoming White-turn requests can use the move in
        // its own orientation before consulting local shape history.
        // A hash match is advice. The child must still pass save().
        if(played.size()>=32768)return;
        Key z(a,true);
        played[z.h^u64(k)]=view[z.t][w];
    }
    void learn(const Pos&a,int p,int w){
        Shape s(a,p);int d=s.offset(w);
        if(d>=0&&previous.size()<131072)previous[s.pattern]=d;
    }
    void load(const char*file){
        // Each row specifies the remaining Black turns, vote (+/-),
        // proposed White point, then a legal odd-length prefix. Untrusted.
        ifstream input(file);string line;
        if(!input)throw runtime_error("missing advice");
        while(getline(input,line)){
            istringstream in(line);
            int k,vote,w,x;vector<int> q;
            if(!(in>>k>>vote>>w)||w<0||w>=N||k<1||k>17)throw runtime_error("bad advice");
            while(in>>x)q.push_back(x);
            if(!in.eof()||q.empty()||q[0]!=112||q.size()%2==0||q.size()+2*k>35)
                throw runtime_error("bad advice position");
            available[k]=true;
            for(int t=0;t<8;t++){
                Points b,e=all;
                for(size_t j=0;j<q.size();j++){
                    if(unsigned(q[j])>=N||!e.get(view[t][q[j]]))throw runtime_error("bad advice point");
                    e.flip(view[t][q[j]]);
                    if(j%2==0)b.add(view[t][q[j]]);
                }
                int m=view[t][w];
                if(!e.get(m))continue;
                auto&h=exact[Pos::raw(b,e)^u64(k)];
                if(vote>0)h.recommended=m;
                else h.avoid=m;
            }
            if(vote>0&&learnK){
                // Patterns only look at z. Do not change line counters
                // for user-supplied training data.
                Pos a;
                for(size_t i=0;i<q.size();i++)a.z[q[i]]=i%2?WHITE:BLACK;
                learn(a,q.back(),w);
            }
        }
    }
    Hint pick(const Pos&a,int p,int k,bool&local)const{
        Hint h;
        if(available[k]){
            auto it=exact.find(a.hash()^u64(k));
            if(it!=exact.end())h=it->second;
        }
        if(h.recommended<0&&learnK&&k>=learnK&&!played.empty()){
            Key z(a,true);auto it=played.find(z.h^u64(k));
            if(it!=played.end())h.recommended=view[inverse[z.t]][it->second];
        }
        if(h.recommended<0&&learnK&&k>=learnK&&!previous.empty()){
            Shape s(a,p);auto it=previous.find(s.pattern);
            if(it!=previous.end()){h.recommended=s.move(it->second);local=true;}
        }
        if(h.recommended>=0&&!a.free.get(h.recommended))h.recommended=-1;
        return h;
    }
};
Advice advice;
}

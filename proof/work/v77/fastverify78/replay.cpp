// Strict v75 compact-strategy replay. Independent implementation of the
// set referee in math_proof/reference.py. No evaluation or search interfaces.
#include <array>
#include <algorithm>
#include <cstdint>
#include <vector>
#include <cstdlib>

namespace {
constexpr int N=225;
struct M {
    uint64_t v[4]{};
    explicit operator bool() const { return v[0]|v[1]|v[2]|v[3]; }
    int count() const {
        int n=0; for(auto a:v)n+=__builtin_popcountll(a); return n;
    }
    bool operator==(M a) const {
        return v[0]==a.v[0] && v[1]==a.v[1] && v[2]==a.v[2] && v[3]==a.v[3];
    }
    M operator&(M a) const { M r; for(int i=0;i<4;i++)r.v[i]=v[i]&a.v[i];return r; }
    M operator|(M a) const { M r; for(int i=0;i<4;i++)r.v[i]=v[i]|a.v[i];return r; }
    M operator~() const { M r; for(int i=0;i<4;i++)r.v[i]=~v[i];return r; }
    M& operator|=(M a) {return *this=*this|a;}
    int first() const {
        for(int i=0;i<4;i++)if(v[i]){
            int k=64*i+__builtin_ctzll(v[i]);
            return k/16*15+k%16;
        }
        return N;
    }
    template<int d> M right() const {
        M r;
        for(int i=0;i<4-d/64;i++){
            r.v[i]=v[i+d/64]>>(d%64);
            if constexpr(d%64)if(i+d/64+1<4)r.v[i]|=v[i+d/64+1]<<(64-d%64);
        }
        return r;
    }
    template<int d> M left() const {
        M r;
        for(int i=d/64;i<4;i++){
            r.v[i]=v[i-d/64]<<(d%64);
            if constexpr(d%64)if(i>d/64)r.v[i]|=v[i-d/64-1]>>(64-d%64);
        }
        return r;
    }
};
struct Window {M span,ends;};
struct Three {M span,ends,beyond;};
struct At {std::vector<Window> five; std::vector<M> six; std::vector<Three> open;};
struct Geometry {
    M cell[N],area[N],start[4],all;
    At at[N];
    Geometry(){
        for(int i=0;i<N;i++){
            int k=(i/15)*16+i%15;
            cell[i].v[k/64]=uint64_t(1)<<(k%64);
            all|=cell[i];
        }
        for(int i=0;i<N;i++){
            for(int j=0;j<N;j++){
                int x=std::abs(i%15-j%15),y=std::abs(i/15-j/15);
                if(std::max(x,y)<=3 || (std::max(x,y)==4 && (x==y || !x || !y)))area[i]|=cell[j];
            }
            const int dx[4]={1,-1,0,1},dy[4]={0,1,1,1};
            for(int j=0;j<4;j++){
                auto pos=[&](int h){
                    int x=i%15+h*dx[j],y=i/15+h*dy[j];
                    return (unsigned)x<15 && (unsigned)y<15 ? 15*y+x : -1;
                };
                auto point=[&](int h){int k=pos(h);return k<0? M{}:cell[k];};
                if(pos(4)<0)continue;
                start[j]|=cell[i];
                M five;for(int k=0;k<5;k++)five|=point(k);
                for(int k=0;k<5;k++)at[pos(k)].five.push_back({five,point(-1)|point(5)});
                if(pos(5)<0)continue;
                M six=five|point(5);
                for(int k=0;k<6;k++)at[pos(k)].six.push_back(six);
                for(int k=1;k<5;k++)at[pos(k)].open.push_back(
                    {five&~point(0),point(0)|point(5),point(-1)|point(6)});
            }
        }
    }
};
const Geometry g;

// Only windows with valid starts can contribute. A one-cell border prevents
// adjacent rows from forming a line and supplies zero at board boundaries.
template<int d> M ends_axis(M T,M start){
    M a=T,b=T.right<d>(),c=T.right<2*d>(),e=T.right<3*d>(),f=T.right<4*d>();
    M m=start&~T.left<d>()&~T.right<5*d>();
    return (m&b&c&e&f) | (m&a&c&e&f).template left<d>()
        | (m&a&b&e&f).template left<2*d>() | (m&a&b&c&f).template left<3*d>()
        | (m&a&b&c&e).template left<4*d>();
}
M wins(M T,M W){
    return ~(T|W)&(ends_axis<1>(T,g.start[0]) | ends_axis<15>(T,g.start[1])
                   | ends_axis<16>(T,g.start[2]) | ends_axis<17>(T,g.start[3]));
}
template<int d> bool threat_axis(M T,M W,M extra,M start){
    M a=W,b=W.right<d>(),c=W.right<2*d>(),e=W.right<3*d>(),f=W.right<4*d>();
    M m=start&~(T|T.right<d>()|T.right<2*d>()|T.right<3*d>()|T.right<4*d>());
    M four=(a&b&c&(e|f))|(((a&b)|(a&c)|(b&c))&e&f);
    if(m&four)return true;
    if(!extra)return false;
    M three=(a&b&(c|e|f))|((a|b)&((c&e)|(c&f)|(e&f)))|(c&e&f);
    m=m&three;
    return bool(m&(extra|extra.right<d>()|extra.right<2*d>()|extra.right<3*d>()|extra.right<4*d>()));
}
bool threatened(M T,M W,M X){
    if(W.count()+(X?1:0)<4)return false;
    return threat_axis<1>(T,W,X,g.start[0]) || threat_axis<15>(T,W,X,g.start[1])
        || threat_axis<16>(T,W,X,g.start[2]) || threat_axis<17>(T,W,X,g.start[3]);
}
enum {OK,FIVE,LONG,FOURS,THREES};
// The dependency mask contains every witness whose emptiness was needed.
// Extra White stones outside it preserve the trial result by induction.
int judge(M B,M W,int b,M& dep){
    const At& at=g.at[b];M spot=g.cell[b],T=B|spot;
    dep|=spot;
    for(auto& l:at.five)if(!(T&l.ends) && !(l.span&~T))return FIVE;
    for(M six:at.six)if(!(six&~T))return LONG;
    M first,guards;
    for(auto& l:at.five){
        if((T&l.ends)|(W&l.span))continue;
        M gap=l.span&~T;
        if(gap.count()!=1)continue;
        M stones=T&l.span;
        if(first && !(stones==first)){dep|=guards|gap;return FOURS;}
        first=stones;guards=gap;
    }
    struct Trial{M stones,ends; int b;};
    Trial options[16];int n=0;bool different=false;
    for(auto& l:at.open){
        if((T&(l.ends|l.beyond))|(W&(l.span|l.ends)))continue;
        M gap=l.span&~T;
        if(gap.count()!=1)continue;
        M stones=T&l.span;
        if(n && !(stones==options[0].stones))different=true;
        options[n++]={stones,l.ends,gap.first()};
    }
    if(!different)return OK;
    M found;
    for(int i=0;i<n;i++){
        auto& o=options[i];
        if(o.stones==found)continue;
        dep|=o.ends;
        if(judge(T,W,o.b,dep)==OK){
            if(found)return THREES;
            found=o.stones;
        }
    }
    return OK;
}
bool prefix(const uint8_t* q,int n,M& B,M& W){
    if(n<2 || n>34 || n%2 || q[0]!=112)return false;
    for(int i=0;i<n;i++){
        int x=q[i];if(x>=N || ((B|W)&g.cell[x]))return false;
        if(i%2){
            W|=g.cell[x];
            for(auto& l:g.at[x].five)if(!(l.span&~W))return false;
        }else{
            if(i && !(g.area[x]&(B|W)))return false;
            M dep;if(judge(B,W,x,dep)!=OK)return false;
            B|=g.cell[x];
        }
    }
    return true;
}
struct Row{const int* p;int len;};
struct Replay{
    std::vector<Row> rows;
    std::vector<uint8_t> seen;
    uint64_t stats[10]={};
    bool load(const int* a,int n){
        for(int i=0;i<n;){
            int m=a[i++];
            if(m<3 || m>454 || m>n-i)return false;
            auto p=a+i;i+=m;
            int b=p[0],d=p[1],f=p[2];
            if((unsigned)b>=N || d<1 || d>19 || !(d&1) || f< -3 || f>=N)return false;
            if(f==-2 || f==-1){
                if(m!=3 || d!=(f==-2?1:3))return false;
            }else{
                if(m<4 || m%2 || (f>=0 && m!=4))return false;
                int worst=0;
                for(int j=3;j<m;j+=2){
                    int k=p[j];if(k<0 || size_t(k)>=rows.size())return false;
                    if(j>3 && ((unsigned)p[j-1]>=N || (j>5 && p[j-1]<=p[j-3]) || k==p[3]))return false;
                    worst=std::max(worst,rows[k].p[1]);
                }
                if(d!=worst+2)return false;
            }
            rows.push_back({p,m});
        }
        seen.resize(rows.size());
        return !rows.empty();
    }
    // W is the pass board, X indexes one additional movable White stone.
    // Each call represents W and all W+e for e in X, at identical ply depth.
    bool check(M B,M W,M X,int id){
        auto [p,m]=rows[id];int b=p[0],f=p[2];
        if(f==-3 && X){
            // Split before a second independent default, then group anew.
            while(X){
                int x=X.first();X=X&~g.cell[x];
                if(!check(B,W|g.cell[x],{},id))return false;
            }
        }
        seen[id]=1;
        int n=X.count()+1;
        stats[0]+=n;stats[6]++;stats[7]+=n-1;
        if(((B|W|X)&g.cell[b]) || !(g.area[b]&(B|W)))return false;
        M dep;
        int result=judge(B,W,b,dep);
        if(result==FIVE)return f==-2;
        if(result!=OK || f==-2)return false;
        for(M e=X&dep;e;){
            int x=e.first();e=e&~g.cell[x];M unused;
            stats[8]++;
            if(judge(B,W|g.cell[x],b,unused)!=OK)return false;
        }
        M T=B|g.cell[b];
        if(threatened(T,W,X))return false;
        M ends=wins(T,W);
        int choices=(N-(T|W).count()+1)*n-(n-1);
        stats[1]+=choices;stats[2]+=n;
        if(ends.count()>=2){
            stats[3]+=choices;
            return f==-1 && (ends.count()>2 || !(ends&X));
        }
        if(ends){
            if(f!=ends.first() || (ends&X))return false;
            stats[3]+=choices-n;stats[4]+=n;
            return check(T,W|ends,X,p[3]);
        }
        if(f!=-3)return false;
        stats[5]++;
        M rest=g.all&~(T|W);
        for(int j=4;j<m;j+=2){
            M w=g.cell[p[j]];
            if(!(rest&w) || !check(T,W|w,{},p[j+1]))return false;
            rest=rest&~w;
        }
        return check(T,W,rest,p[3]);
    }
};
} // namespace

extern "C" int replay78(const uint8_t* q,int n,const int* data,int len,uint64_t* out){
    try{
        M B,W;if(!prefix(q,n,B,W))return 0;
        Replay r;
        if(!r.load(data,len) || r.rows.back().p[1]>35-n)return 0;
        if(!r.check(B,W,{},int(r.rows.size()-1)))return 0;
        for(auto s:r.seen)if(!s)return 0;
        std::copy_n(r.stats,10,out);
        return 1;
    }catch(...){return 0;}
}
// Differential-test entry points. They do not participate in proof acceptance.
extern "C" int trial78(const uint8_t* s,int b,uint8_t* out){
    M B,W;
    for(int i=0;i<N;i++){
        if(s[i]==1)B|=g.cell[i];else if(s[i]==2)W|=g.cell[i];
    }
    if((unsigned)b>=N || s[b])return -1;
    M dep;int r=judge(B,W,b,dep);M ends=wins(B,W);
    for(int i=0;i<N;i++){
        out[i]=bool(g.cell[i]&dep);out[i+N]=bool(g.cell[i]&ends);
    }
    out[2*N]=threatened(B,W,{});
    for(int i=0;i<N;i++)out[i+2*N+1]=(!s[i] && threatened(B,W,g.cell[i]));
    return r;
}

#include <unordered_map>
namespace {
struct Key {
    M B,W;
    bool operator==(const Key& s)const{return B==s.B && W==s.W;}
};
struct Hash {
    size_t operator()(const Key& s)const{
        uint64_t h=0x7645f0ea80a987d1ULL;
        for(int i=0;i<4;i++){
            h=(h^s.B.v[i])*0x9e3779b185ebca87ULL;
            h=(h^s.W.v[i])*0xc2b2ae3d27d4eb4fULL;
        }
        h^=h>>33;h*=0xff51afd7ed558ccdULL;
        h^=h>>33;h*=0xc4ceb9fe1a85ec53ULL;
        return h^(h>>33);
    }
};
struct Choice {uint8_t value,depth=0;};
struct Strategy {
    // Hash only selects the bucket. All eight words are compared on lookup.
    std::unordered_map<Key,Choice,Hash> index;
    std::unordered_map<Key,int,Hash> pins;
    uint64_t counters[6]={}; Key missing{};
    int add(const uint8_t* buf,int n,bool lock){
        for(int j=0;j<n;){
            if(n-j<2)return 0;
            int len=buf[j++];uint8_t v=buf[j++];
            if(len<2 || len>34 || len%2 || len>n-j || buf[j]!=112)return 0;
            Key k;
            for(int i=0;i<len;i++){
                int m=buf[j++];
                if(m>=N || ((k.B|k.W)&g.cell[m]))return 0;
                (i%2?k.W:k.B)|=g.cell[m];
            }
            if(lock){
                if(v>=N || !pins.emplace(k,v).second)return 0;
            }else{
                if((v<24 && (v>19 || !(v&1))) || v>=N+24)return 0;
                if(!index.emplace(k,Choice{v}).second)return -1;
            }
        }
        return 1;
    }
    int pin(const Key& k)const{
        auto it=pins.find(k);
        return it==pins.end()?-1:it->second;
    }
    int solve(Key k,int ply){
        auto it=index.find(k);
        if(it==index.end()){missing=k;return -1;}
        Choice& c=it->second;
        if(c.depth){counters[2]++;return c.depth;}
        int depth=c.value;
        if(depth<24){
            // This row was independently replayed, including all downstream locks.
            counters[1]++;
        }else{
            counters[0]++;
            int b=depth-24;
            M dep;int lock=pin(k);
            if((lock>=0 && lock!=b) || ((k.B|k.W)&g.cell[b]) || !(g.area[b]&(k.B|k.W)))return -2;
            int result=judge(k.B,k.W,b,dep);
            if(result==FIVE)depth=1;
            else{
                if(result!=OK || ply+3>35)return -3;
                M T=k.B|g.cell[b];
                if(threatened(T,k.W,{}))return -4;
                M ends=wins(T,k.W);
                int worst=0;
                for(M free=g.all&~(T|k.W);free;){
                    int w=free.first();M t=g.cell[w];
                    free=free&~t;counters[3]++;
                    Key next{T,k.W|t};M available=ends&~t;
                    if(available){
                        int required=pin(next);
                        if(required>=0)available=available&g.cell[required];
                    }
                    int d;
                    if(available){
                        M test;
                        if(judge(T,next.W,available.first(),test)!=FIVE)return -5;
                        counters[4]++;d=1;
                    }else{
                        d=solve(next,ply+2);
                        if(d<=0)return d;
                    }
                    worst=std::max(worst,d);
                }
                depth=worst+2;
            }
        }
        if(depth<1 || !(depth&1) || ply+depth>35)return -6;
        c.depth=uint8_t(depth);return depth;
    }
};
}
extern "C" void* new_index78(){
    try{return new Strategy();}catch(...){return nullptr;}
}
extern "C" void drop_index78(Strategy* s){delete s;}
extern "C" int add_index78(Strategy* s,const uint8_t* rows,int n,int pins){
    try{return s->add(rows,n,pins!=0);}catch(...){return 0;}
}
extern "C" int solve_index78(Strategy* s,const uint8_t* q,int count,uint8_t* depths,
                             uint64_t* out,uint8_t* failure){
    if(s->pins.size()!=18 || count<1 || count>1554)return 0;
    for(int i=0;i<count;i++,q+=4){
        M B,W;if(!prefix(q,4,B,W))return -7;
        if(s->pin({g.cell[112],g.cell[q[1]]})>=0 && s->pin({g.cell[112],g.cell[q[1]]})!=q[2])return -8;
        int d=s->solve({B,W},4);
        if(d<=0){
            if(d==-1)for(int x=0;x<N;x++)
                failure[x]=(s->missing.B&g.cell[x])?1:(s->missing.W&g.cell[x])?2:0;
            return d;
        }
        depths[i]=uint8_t(d);
    }
    s->counters[5]=s->index.size();
    std::copy_n(s->counters,6,out);
    return 1;
}

// Move ordering only. The caller must check the target position and prove every reply.
#include <algorithm>
#include <array>
#include <cstdint>
#include <vector>
#include <cmath>
#include <cstring>
#include <memory>
#include <limits>
namespace {
using u8=uint8_t;using u32=uint32_t;using U=uint64_t;
constexpr int N=225, DEPTH=34;
constexpr U INNER=(1ULL<<25)-1;
inline U mix(U z){z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;z=(z^(z>>27))*0x94d049bb133111ebULL;return z^(z>>31);}
inline int bits(U m){return __builtin_popcountll(m);}
struct Shape { U b=0,w=0;U inner()const{return (b&INNER)|((w&INNER)<<25);} };
struct Offset {U mask[8]{};};
void turn(int g,int&x,int&y){
    if(g&4)x=-x;
    for(int r=0;r<(g&3);++r){int a=x;x=-y;y=a;}
}
struct Tables{
    U z[N],edge[N][8]{};
    u8 d4[8][N],inv[8]{};
    Offset rel[29*29]{};
    int dx[N][N];
    Tables(){
        int ids[9][9],n=0;
        for(auto&r:ids)for(int&i:r)i=-1;
        for(int size=2;size<=4;++size)
            for(int y=-size;y<=size;++y)for(int x=-size;x<=size;++x){
                if(ids[y+4][x+4]>=0)continue;
                if(size==4&&x&&y&&abs(x)!=abs(y))continue;
                ids[y+4][x+4]=n++;
            }
        for(int y=-4;y<=4;++y)for(int x=-4;x<=4;++x){
            if(ids[y+4][x+4]<0)continue;
            auto&r=rel[(14+y)*29+14+x];
            for(int g=0;g<8;g++){
                int a=x,b=y;turn(g,a,b);r.mask[g]=1ULL<<ids[b+4][a+4];
            }
        }
        for(int i=0;i<N;i++){
            z[i]=mix(i+100);
            for(int g=0;g<8;g++){
                int x=i%15-7,y=i/15-7;turn(g,x,y);d4[g][i]=(y+7)*15+x+7;
                inv[g]=g>=4?g:((4-g)&3);
            }
            for(int j=0;j<N;j++)dx[i][j]=(14+j/15-i/15)*29+14+j%15-i%15;
            for(int y=-4;y<=4;y++)for(int x=-4;x<=4;x++){
                if(0<=i%15+x&&i%15+x<15&&0<=i/15+y&&i/15+y<15)continue;
                for(int g=0;g<8;g++)edge[i][g]|=rel[(14+y)*29+14+x].mask[g];
            }
        }
    }
} const T;
struct Local{
    Shape s[8];U key=0;
    bool init(int m,const u8*p,int n){
        // First 25 cells form a 5 x 5 exact colored signature, including edge walls.
        // The extra 32 cells cover the surrounding ring and the ends of five-in-a-row lines.
        int close=0;
        for(int i=0;i<n;i++){
            const auto&v=T.rel[T.dx[m][p[i]]];
            if(!v.mask[0])continue;
            if(i<n/2){
                close+=!!(v.mask[0]&INNER);
                for(int g=0;g<8;g++)s[g].b|=v.mask[g];
            }else for(int g=0;g<8;g++)s[g].w|=v.mask[g];
        }
        if(close<2||bits(s[0].b|s[0].w)<4)return false;
        key=~0ULL;
        for(int g=0;g<8;++g){
            s[g].b|=T.edge[m][g];s[g].w|=T.edge[m][g];
            key=std::min(key,s[g].inner());
        }
        return true;
    }
};
struct Row{
    U black,white;
    Shape local;
    u32 next[3];
    u8 stones[DEPTH];
    u8 n,h,b,kind;
};
struct Hit{
    int32_t b,score,type,sym,idx,source,donor_rank,target_rank,delta,support;
};
// type 0 same board, 1 cross-opening, 2 D4, 3 top-four sibling, 4 one other
// White stone, 5 two or three different White stones, 6 local, 7 local near-match.
struct Best{
    Hit hits[N];
    int n=0;int index[N]{};
    void put(int b,int score,int type,int g,int idx,int donor,int dr=0,int tr=0,int delta=0){
        if(index[b]){
            Hit&old=hits[index[b]-1];old.support++;
            if(old.score>=score)return;
            old={b,score,type,g,idx,donor,dr,tr,delta,old.support};
        }else{
            index[b]=++n;hits[n-1]={b,score,type,g,idx,donor,dr,tr,delta,1};
        }
    }
    void finish(Hit*out,int limit){
        int count=std::min(n,limit);
        std::partial_sort(hits,hits+count,hits+n,[](const Hit&a,const Hit&b){
            int av=a.score+std::min(a.support-1,6)*2,bv=b.score+std::min(b.support-1,6)*2;
            if(av!=bv)return av>bv;
            return a.b<b.b;
        });
        std::copy(hits,hits+count,out);
        if(count<limit)out[count].b=-1;
    }
};
inline U combined(U b,U w){return b^(w<<19|w>>45);}
struct Index{
    std::vector<Row> rows;
    std::vector<u32> head[3];
    u32 mask;
    explicit Index(size_t count){
        u32 k=4096;
        while(k<count&&k<(1u<<25))k<<=1;
        mask=k-1;
        for(auto &v:head)v.resize(k);
        rows.reserve(count+1);rows.emplace_back();
    }
    void link(Row&r,int t,U key,u32 id){
        auto&slot=head[t][key&mask];r.next[t]=slot;slot=id;
    }
    bool append(const u8*p,int n,int h,int b,int kind){
        if(n<2||n>DEPTH||n%2||h>=N||b>=N||p[n/2]!=255||kind<1||kind>3)return false;
        bool occ[N]{};U hb=0,hw=0;
        Row r{};r.h=h;r.b=b;r.kind=kind;r.n=n;
        for(int i=0;i<n;i++){
            int x=p[i+(i>=n/2)];
            if(x>=N||occ[x]||b==x||(i&&i!=n/2&&r.stones[i-1]>=x))return false;
            occ[x]=true;r.stones[i]=x;
            (i<n/2?hb:hw)^=T.z[x];
        }
        r.black=hb;r.white=hw;
        Local local;bool use=local.init(b,r.stones,n);
        if(use)r.local=local.s[0];
        if(rows.size()>=std::numeric_limits<int32_t>::max())return false;
        u32 id=(u32)rows.size();
        rows.push_back(r);
        auto&d=rows.back();
        link(d,0,combined(hb,hw),id);link(d,1,hb,id);
        if(use)link(d,2,mix(local.key),id);
        return true;
    }
    void query(const u8*p,const u8*rank,int n,int limit,int budget,int mode,Hit*out)const{
        // Query buffer uses chronological order. Donor rows use color-sorted stones.
        u8 stones[DEPTH],at[N]{},which[N]{};
        for(int i=0;i<n;i++){
            if(p[i]>=N||at[p[i]]){out[0].b=-1;return;}
            at[p[i]]=1+(i&1);which[p[i]]=i;
            stones[(i%2)*(n/2)+i/2]=p[i];
        }
        Best best;
        for(int g=0;g<8;g++){
            // g maps the target to the stored donor, inv maps suggestions back.
            const auto&tr=T.d4[g];int sym=T.inv[g];const auto&back=T.d4[sym];
            U hb=0,hw=0;
            for(int i=0;i<n;i+=2){hb^=T.z[tr[p[i]]];hw^=T.z[tr[p[i+1]]];}
            auto match=[&](u32 id,bool same){
                const Row&r=rows[id];
                if(r.n!=n||r.black!=hb||same!=(r.white==hw))return;
                int b=back[r.b];if(at[b])return;
                for(int j=0;j<n/2;j++)if(at[back[r.stones[j]]]!=1)return;
                int diff=0,old=0;U xorw=0;
                for(int j=n/2;j<n;j++){
                    int m=back[r.stones[j]];
                    if(at[m]!=2){old=m;if(++diff>3)return;}
                    else xorw^=T.z[r.stones[j]];
                }
                if((diff==0)!=same)return;
                int feat=(r.kind==3?12:r.kind==2?7:0)+(r.h==tr[p[1]]?3:0);
                if(!diff){
                    int type=g?2:(r.h==p[1]?0:1);
                    best.put(b,1200-25*type+feat,type,sym,id,r.b);return;
                }
                int from=0,to=0,bonus=0;
                if(diff==1){
                    U miss=hw^xorw;
                    for(int j=1;j<n;j+=2)if(T.z[tr[p[j]]]==miss){
                        const u8*o=rank+(j/2)*8;
                        for(int i=0;i<8;++i){if(o[i]==old)from=i+1;if(o[i]==p[j])to=i+1;}
                        if(!g&&j==n-1)bonus=9;
                        break;
                    }
                }
                int type=diff==1?(from&&from<=4&&to>=5?3:4):5;
                int score=(type==3?1060:type==4?930:825-35*(diff-2))+feat+bonus;
                if(from)score+=3*(8-from);
                if(from&&to&&from>to)score-=28;
                if(g)score-=4;
                best.put(b,score,type,sym,id,r.b,from,to,diff);
            };
            auto exact=[&](U hw2,bool same){
                for(u32 id=head[0][combined(hb,hw2)&mask];id;id=rows[id].next[0])
                    if(rows[id].white==hw2)match(id,same);
            };
            exact(hw,true);
            if(!(mode&1))continue;
            // Probe ranked stronger siblings directly even when the Black posting is huge.
            for(int i=1;i<n;i+=2){
                const u8*o=rank+(i/2)*8;
                if(o[4]!=p[i]&&o[5]!=p[i]&&o[6]!=p[i]&&o[7]!=p[i])continue;
                for(int j=0;j<4;j++)if(o[j]<N&&!at[o[j]]){
                    exact(hw^T.z[tr[p[i]]]^T.z[tr[o[j]]],false);
                }
            }
            int left=budget;
            for(u32 id=head[1][hb&mask];id&&left-->0;id=rows[id].next[1])match(id,false);
        }
        if((mode&2)&&n>=4){
            for(int m=0;m<N;m++){
                if(at[m])continue;
                Local target;
                if(!target.init(m,stones,n))continue;
                int left=std::min(12,budget);
                for(u32 id=head[2][mix(target.key)&mask];id&&left-->0;id=rows[id].next[2]){
                    const auto&r=rows[id];auto s=r.local;U key=s.inner();
                    int opt=-1,err=100,common=0;
                    for(int g=0;g<8;g++){
                        auto a=target.s[g];if(a.inner()!=key)continue;
                        if(T.edge[m][g]!=T.edge[r.b][0])continue;
                        int change=bits(a.b^s.b)+bits(a.w^s.w);
                        if(change>2||change>=err)continue;
                        int overlap=bits(((a.b&s.b)|(a.w&s.w))&~T.edge[r.b][0]);
                        if(overlap<4||overlap<3*change)continue;
                        err=change;opt=T.inv[g];common=overlap;
                    }
                    if(opt<0)continue;
                    int score=525+std::min(common,14)*11-err*60-std::min(35,abs(n-int(r.n))*3);
                    score+=r.kind==3?9:r.kind==2?5:0;
                    best.put(m,score,err?7:6,opt,id,r.b,0,0,err);
                }
            }
        }
        best.finish(out,limit);
    }
};
}
extern "C" {
void* donor_new(size_t count){try{return new Index(count);}catch(...){return nullptr;}}
void donor_free(Index*idx){delete idx;}
int donor_add(Index*idx,const u8*data,size_t len){
    int n=0;
    try{
        while(len){
            if(len<5||size_t(data[0])+5>len)return -1;
            int sz=data[0];
            if(idx->append(data+4,sz,data[1],data[2],data[3]))n++;
            data+=sz+5;len-=sz+5;
        }
        return n;
    }catch(...){return -2;}
}
size_t donor_count(Index*idx){return idx->rows.size()-1;}
size_t donor_memory(Index*idx){return idx->rows.capacity()*sizeof(Row)+3*idx->head[0].capacity()*sizeof(u32);}
int donor_batch(Index*idx,const u8*data,int cnt,int limit,int budget,int mode,Hit*out){
    for(int j=0;j<cnt;j++,data+=171,out+=limit){
        if(data[0]>DEPTH||data[0]%2||data[0]<2)return -1;
        idx->query(data+1,data+35,data[0],limit,budget,mode,out);
    }
    return 0;
}
int donor_source(Index*idx,int id,u8*out){
    if(id<=0||size_t(id)>=idx->rows.size())return -1;
    const Row&r=idx->rows[id];out[0]=r.h;out[1]=r.kind;
    std::memcpy(out+2,r.stones,r.n);
    return r.n;
}
}

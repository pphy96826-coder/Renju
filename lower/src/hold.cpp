// SPDX-License-Identifier: GPL-3.0-only
// Constructive White survival search. All 225 intersections, no forced
// Black book moves, no locality restriction. Failure is inconclusive.
#include <algorithm>
#include <array>
#include <cassert>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cstring>
#include <ctime>
#include <fstream>
#include <iostream>
#include <string>
#include <sstream>
#include <vector>
extern "C" {
#include "rules.h"
}
using namespace std;
using u64=uint64_t;
constexpr int N=225,L=572;
template<int M> struct Mask {
    u64 u[(M+63)/64]{};
    void add(int p){u[p/64]|=1ULL<<(p%64);}
    void flip(int p){u[p/64]^=1ULL<<(p%64);}
    bool get(int p)const{return u[p/64]>>(p%64)&1;}
    Mask&operator|=(const Mask& m){
        for(int i=0;i<(M+63)/64;i++)u[i]|=m.u[i];
        return *this;
    }
    Mask&operator&=(const Mask& m){
        for(int i=0;i<(M+63)/64;i++)u[i]&=m.u[i];
        return *this;
    }
    int count()const{int n=0;for(u64 w:u)n+=__builtin_popcountll(w);return n;}
    int first()const{for(int i=0;i<(M+63)/64;i++)if(u[i])return i*64+__builtin_ctzll(u[i]);return -1;}
    template<class F> inline void each(F f)const {
        for(int i=0;i<(M+63)/64;i++)
            for(u64 w=u[i];w;w&=w-1)f(i*64+__builtin_ctzll(w));
    }
};
using Points=Mask<N>;using Lines=Mask<L>;
struct Seg {int p[5],a,b,c;Points full;};
Seg seg[L];int touch[N][21],nt[N];
void init(){
    int n=0;
    for(int i=0;i<N;i++)for(int d:{1,15,16,14}){
        int dx=d==15?0:d==14?-1:1,dy=d==1?0:1;
        auto cell=[&](int j){return unsigned(i%15+dx*j)<15&&unsigned(i/15+dy*j)<15?i+j*d:-1;};
        if(cell(4)<0)continue;
        auto&s=seg[n];
        s.a=cell(-1);s.b=cell(5);s.c=cell(6);
        for(int j=0;j<5;j++){
            int x=cell(j);s.p[j]=x;s.full.add(x);touch[x][nt[x]++]=n;
        }
        n++;
    }
    if(n!=L)abort();
}
struct Pos{
    // Indexed by BLACK = 1, WHITE = -8, so counts of unblocked
    // five-windows are updated in O(number touching a changed cell).
    int8_t num[L]{};uint8_t gap[L]{},z[N]{};
    Lines f[38];Points free,black;
    // Hashes address the cache only. The equality check compares the exact
    // Black and empty bitmaps (and hence the entire White bitmap).
    u64 hash()const{return raw(black,free);}
    static u64 raw(const Points&black,const Points&free){
        u64 x=black.u[0]*0x9e3779b97f4a7c15ULL+free.u[0];
        x^=black.u[1]*0x2545f4914f6cdd1dULL+free.u[1]*0xe7037ed1a0b428dbULL;
        x+=black.u[2]*0x85ebca77c2b2ae63ULL+free.u[2]*0x1d8e4e27c47d124fULL;
        x^=black.u[3]*0xd6e8feb86659fd93ULL+free.u[3]*0xc2b2ae3d27d4eb4fULL;
        x=(x^(x>>30))*0xbf58476d1ce4e5b9ULL;
        x=(x^(x>>27))*0x94d049bb133111ebULL;
        return x^(x>>31);
    }
    Pos(){
        for(int i=0;i<N;i++)free.add(i);
        for(int i=0;i<L;i++){
            f[32].add(i);for(int p:seg[i].p)gap[i]^=p;
        }
    }
    void set(int x,int who){
        const int change=who==BLACK?1:-8;
        const int a=z[x]?-change:change;
        z[x]^=who;free.flip(x);if(who==BLACK)black.flip(x);
        for(int j=0;j<nt[x];j++){
            int i=touch[x][j];int n=num[i];gap[i]^=x;
            f[32+n].flip(i);f[32+n+a].flip(i);num[i]=n+a;
        }
    }
    bool at(int p,int who)const{return p>=0&&z[p]==who;}
    bool ends(int i)const{return at(seg[i].a,BLACK)||at(seg[i].b,BLACK);}
    Points finish(int who)const{
        Points p;
        f[who==BLACK?36:0].each([&](int i){if(who==WHITE||!ends(i))p.add(gap[i]);});
        return p;
    }
    // For an open four the two different completion points must belong
    // to the same set of four stones. Otherwise the move is a double four.
    // The new stone supplies the last missing interior point of a 6-run.
    bool room(int i)const{
        const auto &s=seg[i];
        return s.b>=0&&!z[s.p[0]]&&!z[s.b]&&!ends(i)&&!at(s.c,BLACK);
    }
    bool open(int i,int&x)const{
        if(!room(i))return false;
        x=gap[i]^seg[i].p[0];return true;
    }
    // From an actual (not virtual) board before Black, bound the last
    // three Black plays. For every first move intersect all sets of
    // blocking points for new wins and potential straight fours.
    bool quiet3(Points*base=nullptr,Points*used=nullptr)const{
        Points active;
        static thread_local Points meet[N];
        bool ok=true;
        auto add=[&](int b,Points block){
            if(active.get(b)){
                meet[b]&=block;
                if(meet[b].first()<0)ok=false;
            }else {active.add(b);meet[b]=block;}
        };
        f[35].each([&](int i){
            if(!ok||ends(i))return;
            if(room(i)){ok=false;return;}
            for(int p:seg[i].p)if(!z[p]){
                Points hole;hole.add(gap[i]^p);add(p,hole);
            }
        });
        if(!ok)return false;
        f[34].each([&](int i){
            if(!ok||!room(i))return;
            auto&s=seg[i];
            for(int j=1;j<5;j++){
                int p=s.p[j];if(z[p])continue;
                Points block;block.add(s.p[0]);block.add(s.b);
                block.add(gap[i]^p^s.p[0]);add(p,block);
            }
        });
        if(ok&&base){*used=active;active.each([&](int b){base[b]=meet[b];});}
        return ok;
    }
    int win3(int must)const{
        int found=-1;
        f[35].each([&](int i){
            int p;
            if(found<0&&open(i,p)&&(must<0||must==p)&&!point_foul(z,p))found=p;
        });
        return found;
    }
};
// Safety for a family of hidden Black sets X. No X can touch 'reserved'.
// At most j additional stones may lie in a window marked quota[j-1].
// For an explicit child take conjunction. To absorb another Black stone
// in the generic case decrease every quota and move zeroes to reserved.
struct Guard{
    Points reserved;
    Lines quota[3];
    void init(const Pos&a,int rank){
        if(rank==0)return;
        a.f[35].each([&](int i){if(!a.ends(i))reserved|=seg[i].full;});
        for(int j=1;j<=3&&j<rank;j++)quota[j-1]=a.f[35-j];
    }
    void merge(const Guard&o,int rank){
        if(!rank)return;
        reserved|=o.reserved;
        for(int j=1;j<=3&&j<rank;j++)quota[j-1]|=o.quota[j-1];
    }
    void lift(const Guard&o,int rank){
        if(!rank)return;
        reserved|=o.reserved;
        o.quota[0].each([&](int i){reserved|=seg[i].full;});
        for(int j=1;j<=2&&j<rank;j++)quota[j-1]|=o.quota[j];
    }
};
#include "tail10.hpp"
#include "reuse.hpp"
struct Count{
    u64 visits=0,black=0,actual=0,absorbed=0,cut=0,immediate=0,foul=0,white=0,attempts=0;
    u64 symHits=0,bankHits=0,hints=0,adopted=0,rollbacks=0,alternates=0,locals=0,demoted=0;
    u64 one=0,fastFork=0,forcedPair=0,forkCut=0,cheapBlock=0;
    u64 per[19]{},covered[19]{};
};
struct Budget{};struct Slice{};
u64 quantum=0;int sliceK=7;bool delayLog=false,planRoot=false;
string label(int p){
    if(p<0)return "-";
    return string(1,char('A'+p%15))+to_string(15-p/15);
}
int policy=0,traceDepth=0,orderK=0,cacheK=0,cacheBits=15,dropEmpty=0;
struct Entry{
    Points B,empty;
    Guard guard;
    vector<uint8_t> proof;
    int k=0,rank=0,orientation=0;bool value=false;
    u64 epoch=0;
};
vector<Entry> sharedCache;
u64 jobId=0;
struct Engine{
    vector<Entry> localCache;
    vector<Entry>&cache=reuse::persist?sharedCache:localCache;
    u64 sliceEnd=0,epoch=++jobId;
    vector<int> stem;
    vector<uint8_t> todoRoot;
    u64 hits=0,reused=0,failHits=0;
    Pos a;Count stat;u64 limit;int width;bool compress;
    vector<uint8_t> proof;
    int rootK,rootB=-1;
    int hint[19];int pathB[19]{},pathW[19]{};u64 spent[19]{};
    void progress(int depth,const char*state)const{
        cerr<<state<<" "<<stat.visits;
        for(int i=rootK;i>=depth;i--)cerr<<" "<<label(pathB[i])<<"-"<<label(pathW[i])<<"/"<<stat.visits-spent[i];
        cerr<<endl;
    }
    int style=0;
    Engine(u64 l,int w,bool comp):limit(l),width(w),compress(comp){fill_n(hint,19,-1);if(cacheK)cache.resize(1<<cacheBits);}
    bool solve(int k,int rank,Guard&result);
    bool save(int k,int rank,Guard&result){
        if(!rank&&k>=reuse::bank.minK&&k<=reuse::bank.maxK){
            if(auto r=reuse::bank.find(a,k)){
                if(r->t){proof.push_back(250);proof.push_back(r->t);++stat.symHits;}
                auto bytes=r->source+6+r->source[1];
                proof.insert(proof.end(),bytes,bytes+r->len);
                ++stat.bankHits;reused+=r->len;
                result=Guard{};return true;
            }
        }
        if(!cacheK||k<cacheK||(k==rootK&&!reuse::persist))return solve(k,rank,result);
        bool fold=!rank&&reuse::foldK&&k>=max(4,reuse::foldK);
        reuse::Key z(a,fold);
        Entry&e=cache[z.h&(cache.size()-1)];
        if(e.k==k&&e.rank==rank&&reuse::equal(e.B,z.b)&&reuse::equal(e.empty,z.e)&&
           (e.value||(e.epoch==epoch&&z.t==e.orientation))){
            hits++;
            if(!e.value){failHits++;return false;}
            if(z.t!=e.orientation&&!e.proof.empty()){
                proof.push_back(250);proof.push_back(reuse::to[z.t][e.orientation]);++stat.symHits;
            }
            proof.insert(proof.end(),e.proof.begin(),e.proof.end());
            reused+=e.proof.size();
            result=e.guard;return true;
        }
        size_t start=proof.size();
        bool ok=solve(k,rank,result);
        if(ok&&proof.size()-start>24000)return true;
        if(k<e.k&&e.value&&e.proof.size()>192)return ok;
        e.k=k;e.rank=rank;e.B=z.b;e.empty=z.e;e.value=ok;
        e.orientation=z.t;e.epoch=epoch;
        if(ok){e.guard=result;e.proof.assign(proof.begin()+start,proof.end());}
        return ok;
    }
    bool response(int k,int rank,int b,Guard&result){
        // In save(), White's existing winning cells were already dealt with.
        // Black has just played b or the proof attempts a generic response.
        pathB[k]=b;pathW[k]=-1;spent[k]=stat.visits;
        ++stat.white;
        Points threat;
        if(b>=0)for(int j=0;j<nt[b];j++){
            int i=touch[b][j];
            if(a.num[i]==4&&!a.ends(i))threat.add(a.gap[i]);
        }
        int force=threat.first();
        if(force>=0&&threat.count()>1)return false;
        auto attempt=[&](int w){
            ++stat.attempts;pathW[k]=w;
            size_t length=proof.size();
            proof.push_back(w);a.set(w,WHITE);
            Guard child{};
            bool success=save(k-1,rank,child);
            a.set(w,WHITE);
            if(!success){proof.resize(length);return false;}
            child.reserved.add(w);result=child;
            return true;
        };
        if(force>=0)return attempt(force);
        if(k<=6&&k>=3&&(tail::features&tail::FastWhite)&&a.f[8].first()>=0){
            tail::Forks f;f.find(a,false);
            if(f.best>=0){++stat.fastFork;return attempt(f.best);}
        }
        if(k==3&&!rank&&(tail::features&tail::QuickBlock)){
            int w=tail::cheap_block(a);
            if(w>=0){++stat.cheapBlock;return attempt(w);}
        }
        // Only the White player is heuristically narrowed. Every success
        // returns one actual White move. Failed probes never prove a loss.
        int score[N]={},fork[N]={};int sel[N],cnt=0;
        auto add=[&](int p,int value){
            if(score[p]==0)sel[cnt++]=p;
            score[p]+=value;
        };
        if(hint[k]>=0&&a.free.get(hint[k]))add(hint[k],style==2?1800000:470);
        a.f[8].each([&](int i){
            for(int p:seg[i].p)if(!a.z[p]){
                int other=a.gap[i]^p;
                if(fork[p]&&fork[p]!=other+1)add(p,900000);
                fork[p]=other+1;
                add(p,(policy&2)?1250:3200);
            }
        });
        a.f[35].each([&](int i){
            if(a.ends(i))return;
            int x=-1;const bool possible=a.open(i,x);
            for(int p:seg[i].p)if(!a.z[p])add(p,possible?(p==x?5900:2100):65);
            if(possible)add(seg[i].b,2000);
        });
        a.f[16].each([&](int i){
            auto&s=seg[i];
            bool live=(policy&1)&&s.b>=0&&!a.z[s.p[0]]&&!a.z[s.b];
            for(int p:s.p)if(!a.z[p]){
                add(p,155);
                if(live&&p!=s.p[0])add(p,(policy&2)?2900:1250);
            }
        });
        a.f[34].each([&](int i){for(int p:seg[i].p)if(!a.z[p])add(p,62);});
        if(policy&4){
            a.f[34].each([&](int i){
                auto&s=seg[i];
                if(s.b<0||a.z[s.p[0]]||a.z[s.b]||a.ends(i)||a.at(s.c,BLACK))return;
                for(int j=1;j<5;j++)if(!a.z[s.p[j]])add(s.p[j],150);
            });
        }
        if(k>=4||!cnt){
            a.f[24].each([&](int i){
                auto&s=seg[i];
                bool live=(policy&8)&&s.b>=0&&!a.z[s.p[0]]&&!a.z[s.b];
                for(int p:s.p)if(!a.z[p])add(p,live&&p!=s.p[0]?30:9);
            });
            a.f[33].each([&](int i){for(int p:seg[i].p)if(!a.z[p])add(p,4);});
        }
        reuse::Hint h;bool local=false;
        bool valid=!rank&&b>=0;
        if(valid&&((reuse::learnK&&k-1>=reuse::learnK)||!reuse::advice.exact.empty())){
            h=reuse::advice.pick(a,b,k-1,local);
            if(h.recommended>=0&&h.recommended!=h.avoid){
                ++stat.hints;if(local)++stat.locals;
            }else h.recommended=-1;
        }
        if(!cnt)return attempt(a.free.first());
        int count=min(width,cnt);
        auto select=[&](int m){
            int best=m;
            for(int j=m+1;j<cnt;j++)if(score[sel[j]]>score[sel[best]])best=j;
            swap(sel[m],sel[best]);
        };
        const bool adjusted=h.recommended>=0||h.avoid>=0;
        if(adjusted){
            // Freeze the ordinary shortlist first. A learned move may
            // add one legal candidate, but must not evict the last one.
            for(int j=0;j<count;++j)select(j);
            if(h.avoid>=0){
                int*pos=find(sel,sel+count,h.avoid);
                if(pos!=sel+count){rotate(pos,pos+1,sel+count);++stat.demoted;}
            }
            if(h.recommended>=0){
                int i=int(find(sel,sel+count,h.recommended)-sel);
                if(i==count&&count<N)sel[count++]=h.recommended;
                int target=local?1:0;
                if(i<count&&i>target)rotate(sel+target,sel+i,sel+i+1);
            }
        }
        auto found=[&](int w){
            if(w==h.recommended)++stat.adopted;
            if(valid&&reuse::learnK&&k-1>=reuse::learnK){
                reuse::advice.learn(a,b,w);
                if(k>rootK)reuse::advice.remember(a,k-1,w);
            }
            return true;
        };
        bool slicing=valid&&quantum&&!sliceEnd&&k-1>=sliceK&&count>1;
        int retry[3],pending=0;
        for(int m=0;m<count;m++){
            if(!adjusted)select(m);
            if(slicing&&m<3){
                // Expensive unforced choices get a small first tranche.
                // If all alternatives miss, resume normal unbounded order.
                Pos snapshot=a;
                size_t bytes=proof.size();
                sliceEnd=stat.visits+quantum;
                try{
                    bool ok=attempt(sel[m]);sliceEnd=0;
                    if(ok){if(pending)++stat.alternates;return found(sel[m]);}
                }catch(Slice&){
                    a=snapshot;proof.resize(bytes);sliceEnd=0;
                    retry[pending++]=sel[m];++stat.rollbacks;
                    if(delayLog||traceDepth>rootK-k){
                        cerr<<"DEFER "<<k-1<<" "<<sel[m];
                        for(int p:stem)cerr<<" "<<p;
                        for(int i=rootK;i>k;i--)cerr<<" "<<pathB[i]<<" "<<pathW[i];
                        if(k<=rootK)cerr<<" "<<b;
                        cerr<<endl;
                    }
                }
            }else if(m<3||!pending){
                if(attempt(sel[m]))return found(sel[m]);
            }else break;
        }
        for(int j=0;j<pending;j++)if(attempt(retry[j]))return found(retry[j]);
        if(pending)for(int j=3;j<count;j++){
            if(!adjusted)select(j);
            if(attempt(sel[j]))return found(sel[j]);
        }
        return false;
    }
};
bool Engine::solve(int k,int rank,Guard& result){
    if(sliceEnd&&stat.visits>=sliceEnd)throw Slice{};
    ++stat.visits;
    if(limit&&stat.visits>limit){if(traceDepth)progress(k+1,"LIMIT");throw Budget{};}
    stat.per[k]++;
    // Caller excluded a Black five, and any White reply covered Black's
    // last hole. Adding White stones cannot make a new black completion.
    Guard g{};
    g.init(a,rank);
    auto done=[&](){
        g.reserved&=a.free;result=g;return true;
    };
    if(k==1){stat.cut++;return done();}
    auto counters=a.finish(WHITE);
    int must=counters.first();
    if(must>=0){
        g.reserved|=counters;
        if(counters.count()>=2){stat.immediate++;return done();}
    }
    if(k==2&&must>=0&&(tail::features&tail::LastPair)&&tail::last_pair(a,must,rank,g)){
        proof.push_back(251);++stat.forcedPair;return done();
    }
    const int loss=a.win3(must);
    if(loss>=0){if(k==rootK)rootB=loss;return false;}
    if(k==2&&must<0){
        bool danger=false;
        a.f[35].each([&](int i){int x;if(a.open(i,x))danger=true;});
        if(!danger){
            if(rank&&(tail::features&tail::Tight)){
                tail::tight_pair(a,rank,g);proof.push_back(249);
            }else if(rank){
                a.f[34].each([&](int i){if(a.room(i))g.reserved|=seg[i].full;});
                if(rank>=2)g.quota[0]|=a.f[33];
                if(rank>=3)g.quota[1]|=a.f[32];
            }
            stat.cut++;return done();
        }
    }
    if(k==3&&!rank&&must<0&&a.quiet3()){
        proof.push_back(253);stat.cut++;return done();
    }
    ++stat.black;
    Points todo;
    if(must>=0){
        todo.add(must);
        stat.immediate+=a.free.count()-1;
    }else if(k<=5&&k>=3&&(tail::features&tail::ForkCuts)&&
             (!rank||(tail::features&tail::VirtualForks))&&tail::fork_cut(a,rank,g,todo)){
        proof.push_back(252);++stat.forkCut;
        stat.absorbed+=a.free.count()-todo.count();
    }else if(k==3&&rank==1&&(tail::features&tail::OneExtra)&&tail::one_extra(a,g)){
        proof.push_back(248);++stat.one;return done();
    }else{
        Guard guide{};
        const size_t before=proof.size();
        bool ok=compress&&response(k,rank+1,-1,guide);
        if(ok&&dropEmpty&&guide.reserved.count()==a.free.count()){
            proof.resize(before);ok=false;
        }
        if(ok){
            todo=guide.reserved;todo&=a.free;
            g.lift(guide,rank);
            stat.absorbed+=a.free.count()-todo.count();
            stat.covered[k]+=a.free.count()-todo.count();
        }else{
            proof.push_back(255);todo=a.free;
        }
    }
    // Emit an INCOMPLETE root plan. Its generic part covers only Black
    // moves outside todo. The two checkers deliberately reject H35p.
    // No root plan may enter a persistent proof cache.
    if(planRoot&&k==rootK&&!rank){
        todo.each([&](int x){todoRoot.push_back(uint8_t(x));});
        return done();
    }
    int cand[N],n=0;
    todo.each([&](int x){cand[n++]=x;});
    // Stable order for independent replay. Occupancy of the actual
    // point makes branches impossible and is handled by overcoverage.
    const bool ordered=orderK&&k>=orderK&&n>=2;
    size_t start=proof.size();
    int idx[N];size_t begin[N],end[N];
    if(ordered){
        int score[N]{};
        for(int i=0;i<n;i++){
            int b=cand[i];idx[i]=i;
            score[i]=-abs(7-b%15)-abs(7-b/15);
            for(int j=0;j<nt[b];j++){
                int t=touch[b][j];
                switch(a.num[t]){
                    case 3: if(!a.ends(t))score[i]+=1200;break;
                    case 2: score[i]+=a.room(t)?240:45;break;
                    case 1: score[i]+=6;break;
                    case -24: score[i]+=120;break;
                    case -16: score[i]+=22;break;
                }
            }
        }
        sort(idx,idx+n,[&](int i,int j){
            return score[i]==score[j]?i<j:score[i]>score[j];});
    }
    for(int j=0;j<n;j++){
        int ix=ordered?idx[j]:j;
        if(ordered)begin[ix]=proof.size();
        int b=cand[ix];
        ++stat.actual;
        a.set(b,BLACK);Guard child{};
        bool ok=response(k,rank,b,child);
        a.set(b,BLACK);
        if(!ok){
            if(point_foul(a.z,b)){
                ++stat.foul;proof.push_back(254);if(ordered)end[ix]=proof.size();
                if(rank)g.reserved=a.free;
                continue;
            }
            if(traceDepth>rootK-k)progress(k,"UNKNOWN");
            if(k==rootK)rootB=b;
            return false;
        }
        if(traceDepth>rootK-k)progress(k,"OK");
        if(ordered)end[ix]=proof.size();
        g.merge(child,rank);
    }
    if(ordered){
        vector<uint8_t> linear(proof.size()-start);
        size_t dst=0;
        for(int j=0;j<n;j++){
            auto bytes=end[j]-begin[j];
            memcpy(linear.data()+dst,proof.data()+begin[j],bytes);
            dst+=bytes;
        }
        if(dst!=linear.size())abort();
        memcpy(proof.data()+start,linear.data(),dst);
    }
    return done();
}
int main(int argc,char**argv){
    init();
    reuse::init();
    if(const char*p=getenv("PLAN_ROOT"))planRoot=atoi(p);
    if(const char*p=getenv("FOLD"))reuse::foldK=atoi(p);
    if(const char*p=getenv("PERSIST"))reuse::persist=atoi(p);
    if(const char*p=getenv("NEAR"))reuse::learnK=atoi(p);
    if(const char*p=getenv("SLICE"))quantum=strtoull(p,nullptr,10);
    if(const char*p=getenv("DEFER_LOG"))delayLog=atoi(p);
    if(const char*p=getenv("SLICE_K"))sliceK=atoi(p);
    try{
        if(const char*p=getenv("BANK"))reuse::bank.load(p);
        if(const char*p=getenv("ADVICE"))reuse::advice.load(p);
    }catch(const exception&e){cerr<<e.what()<<endl;return 2;}
    if(const char* p=getenv("TAIL"))tail::features=atoi(p);
    if(const char* p=getenv("POLICY"))policy=atoi(p);
    if(const char* p=getenv("TRACE"))traceDepth=atoi(p);
    if(const char* p=getenv("ORDER"))orderK=atoi(p);
    if(const char* p=getenv("CACHE"))cacheK=atoi(p);
    if(const char* p=getenv("CBITS"))cacheBits=atoi(p);
    if(const char* p=getenv("DROP"))dropEmpty=atoi(p);
    if(cacheBits<3||cacheBits>19)return 2;
    if(planRoot)reuse::persist=false;
    if(argc<6){
        cerr<<"usage: hold total_odd_ply_limit node_limit width compress name [use_hint] < prefixes.txt"<<endl;
        return 2;
    }
    const int horizon=atoi(argv[1]);u64 effort=strtoull(argv[2],nullptr,10);
    int wid=atoi(argv[3]),comp=atoi(argv[4]);string target=argv[5];
    const int hint=argc>=7?atoi(argv[6]):0;
    const bool autoWhite=getenv("WHITE_FIRST")&&atoi(getenv("WHITE_FIRST"))!=0;
    if(wid<=0||wid>N||horizon<=1||horizon>35||!(horizon%2))return 2;
    string line;int serial=0;
    while(getline(cin,line)){
        if(line.empty())continue;
        istringstream in(line);vector<int> q;string word;
        while(in>>word){
            int p=coordinate(word.c_str(),0);if(p<0)return 2;
            q.push_back(p);
        }
        if(q.empty()||q.size()>35)return 2;
        int n=int(q.size());const bool pending=autoWhite&&(n%2);
        if(planRoot&&(n%2||horizon-n<11))return 2;
        if(!pending&&n%2)n=horizon-int(2*(argc>7?atoi(argv[7]):2))+1;
        if(n<=0||n>int(q.size())||n>=horizon||(!pending&&n%2)||!(horizon%2)||horizon>35)return 2;
        Board board;board_init(&board);
        Engine x(effort,wid,comp);x.style=hint;x.stem.assign(q.begin(),q.begin()+n);
        for(int i=0;i<n;i++) {
            if(!board_play(&board,q[i])||board.reason)return 3;
            x.a.set(q[i],1+(i%2));
        }
        int k=(horizon-n+1)/2;
        x.rootK=k;
        if(!pending&&hint)for(int j=n+1;j<min(horizon,int(q.size()));j+=2)
            x.hint[(horizon-j+2)/2]=q[j];
        bool ok=false,cap=false,whiteWin=false;
        int reply=-1;
        auto start=clock();double wall=wall_seconds();
        try{
            auto quick=x.a.finish(BLACK);
            if(pending){
                reply=x.a.finish(WHITE).first();
                Guard r;
                if(reply>=0){ok=whiteWin=true;}
                else if(quick.count()>=2){x.rootB=quick.first();}
                else if(quick.count()==1){
                    reply=quick.first();x.a.set(reply,WHITE);
                    ok=x.save(k,0,r);
                }else{
                    // White can exhibit any one legal move. Never apply the
                    // two-turn shortcut to an unblocked earlier Black win.
                    ok=x.response(k+1,0,q.back(),r);
                    if(ok){reply=x.proof.front();x.proof.erase(x.proof.begin());}
                }
                if(ok){q.push_back(reply);++n;}
            }else if(quick.count())x.rootB=quick.first();
            else{Guard r;ok=x.save(k,0,r);}
        }catch(Budget&){cap=true;}
        double secs=wall_seconds()-wall,cpu=double(clock()-start)/CLOCKS_PER_SEC;
        if(ok)x.rootB=-1;
        ++serial;
        if(ok&&target!="-"){
            ofstream fo(target+"-"+to_string(serial)+".bin",ios::binary);
            if(!fo)return 4;
            fo<<(planRoot?"H35p ":whiteWin?"H35w ":"H35c ")<<horizon<<' '<<n;
            for(int i=0;i<n;i++)fo<<' '<<q[i];
            fo<<'\n';
            if(planRoot){
                fo.put(char(x.todoRoot.size()));
                fo.write(reinterpret_cast<const char*>(x.todoRoot.data()),x.todoRoot.size());
            }
            fo.write(reinterpret_cast<const char*>(x.proof.data()),x.proof.size());
            if(!fo)return 4;
        }
        auto&s=x.stat;
        cout<<serial<<","<<horizon<<","<<n<<","<<k<<","<<label(q.size()>1?q[1]:-1)<<","<<(ok?(planRoot?"SPLIT":"SAFE"):cap?"LIMIT":"UNKNOWN")<<","<<label(x.rootB)
        <<","<<s.visits<<","<<s.black<<","<<s.actual<<","<<s.absorbed<<","<<s.immediate<<","<<s.foul<<","<<s.attempts<<","<<(ok?x.proof.size():0)<<","<<cpu<<","<<secs<<","<<x.hits<<","<<x.failHits<<","<<x.reused<<","<<s.fastFork<<","<<s.forcedPair<<","<<s.forkCut<<","<<s.cheapBlock<<","<<label(ok?reply:-1)
        <<","<<s.symHits<<","<<s.bankHits<<","<<s.hints<<","<<s.adopted<<","<<s.rollbacks<<","<<s.alternates<<","<<s.locals<<","<<s.demoted<<","<<s.one<<endl;
    }
}

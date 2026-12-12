// Renju tactical leaf. Candidate selection is selective unless the exact pass is requested.
// All accepted non-forcing moves cover the entire board and a White pass.
#include <algorithm>
#include <array>
#include <chrono>
#include <cstring>
#include <memory>
#include <sstream>
#include <string>
#include <unordered_map>
#include <vector>
extern "C" {
#include "rules.h"
}
namespace {
using namespace std;
constexpr int N=225, PASS=225;
using List=vector<int>;
struct Window {int t[5];};
struct OpenLine {int first,step;};
struct Tables {
    vector<Window> lines;
    vector<OpenLine> spans[N];
    int sixth[572];
    vector<int> near[N],touch[N];
    Tables(){
        for(int p=0;p<N;++p){
            for(int q=0;q<N;++q){
                int x=abs(p%15-q%15),y=abs(p/15-q/15);
                if(max(x,y)<=3 || (max(x,y)==4 && (!x||!y||x==y))) near[p].push_back(q);
            }
            for(auto [dx,dy]:{pair<int,int>{1,0},{0,1},{1,1},{-1,1}}){
                int x=p%15+dx*4,y=p/15+dy*4;
                if(x<0||x>=15||y>=15)continue;
                Window v;for(int i=0;i<5;++i)v.t[i]=p+(dx+15*dy)*i;
                for(int q:v.t)touch[q].push_back(int(lines.size()));
                int id=lines.size();
                lines.push_back(v);
                sixth[id]=x+dx>=0 && x+dx<15 && y+dy<15?p+5*(dx+15*dy):-1;
                if(sixth[id]>=0)
                    for(int i=1;i<=4;++i)spans[v.t[i]].push_back({p,dx+15*dy});
            }
        }
    }
};
const Tables T;
// One byte per five-window. Negative means blocked by at least one White,
// otherwise the value is the Black stone count. A move touches <=20 windows.
struct Windows {
    int8_t count[2*15*11+2*11*11]={};
    uint64_t triples[9]={},pairs[9]={},white3[9]={};
    void move(int p,int who){
        for(int id:T.touch[p]){
            int old=count[id];
            count[id]+=(who==BLACK?1:-8);
            if(old==3 || count[id]==3)triples[id/64]^=uint64_t(1)<<(id%64);
            if(old==-24 || count[id]==-24)white3[id/64]^=uint64_t(1)<<(id%64);
            if(old==2 || count[id]==2)pairs[id/64]^=uint64_t(1)<<(id%64);
        }
    }
    // A non-forcing move with five plies left must leave at least two
    // different possible follow-ups to a double-ended four. Otherwise White
    // can occupy the only candidate. Count geometry only, never assume
    // legality from it. A White stone cannot add any unblocked Black line.
    bool potential5(const Board& a,int b) const{
        uint8_t countByPoint[N]={};int attacks=0;
        auto add=[&](int id){
            for(int p:T.lines[id].t)if(p!=b && !a.stones[p])
                if(++countByPoint[p]==2 && ++attacks>=2)return true;
            return false;
        };
        for(int id:T.touch[b]){
            if(count[id]==3)return true; // b may force a unique reply.
            if(count[id]==2 && add(id))return true;
        }
        for(int i=0;i<9;++i)for(auto mask=triples[i];mask;mask&=mask-1)
            if(add(64*i+__builtin_ctzll(mask)))return true;
        return false;
    }
    // A White fork at u creates two distinct wins x and y. A quiet
    // Black move outside {u,x,y} cannot stop either threat in time.
    // Intersect these necessary defence sets. Fours bypass this filter
    // because they may force White to block instead of playing u.
    struct Defence {
        int choice[3]={-1,-1,-1};bool danger=false;
        bool allows(int p)const{return !danger||p==choice[0]||p==choice[1]||p==choice[2];}
        void add(int u,int x,int y){
            if(!danger){choice[0]=u;choice[1]=x;choice[2]=y;danger=true;return;}
            for(int& p:choice)if(p!=u&&p!=x&&p!=y)p=-1;
        }
    };
    Defence defend(const Board& a)const{
        Defence d;
        uint8_t found[N]={};
        auto mark=[&](int u,int x){
            if(found[u] && found[u]!=x+1)d.add(u,found[u]-1,x);
            else found[u]=uint8_t(x+1);
        };
        for(int i=0;i<9;++i)for(auto mask=white3[i];mask;mask&=mask-1){
            int x=-1;
            for(int p:T.lines[64*i+__builtin_ctzll(mask)].t)if(!a.stones[p]){
                if(x==-1)x=p;
                else {mark(x,p);mark(p,x);break;}
            }
        }
        return d;
    }
    explicit Windows(const Board& a){
        for(int p=0;p<N;++p)if(a.stones[p])move(p,a.stones[p]);
    }
};
bool allowed(const Board& b,int p){
    if(b.stones[p])return false;
    for(int q:T.near[p])if(b.stones[q])return true;
    return !b.count && p==112;
}
List wins(const Board& b,int who){
    uint8_t mask[N];winning_points(b.stones,who,mask);
    List r;for(int i=0;i<N;++i)if(mask[i])r.push_back(i);
    return r;
}
// Called only when this side had no immediate win before its last move.
// A new winning line must contain the last stone. In each direction only
// the first empty past its run, on either side, can complete that line.
List newEnds(const Board& a,int who){
    List out;
    int m=a.last;
    if(m<0 || a.stones[m]!=who)return out; // White pass
    for(auto [dx,dy]:{pair<int,int>{1,0},{0,1},{1,1},{-1,1}}){
        int n=1,x[2],y[2];
        for(int i=0;i<2;++i){
            int sx=i?dx:-dx,sy=i?dy:-dy;
            x[i]=m%15+sx;y[i]=m/15+sy;
            while(unsigned(x[i])<15 && unsigned(y[i])<15 && a.stones[15*y[i]+x[i]]==who){
                ++n;x[i]+=sx;y[i]+=sy;
            }
        }
        for(int i=0;i<2;++i){
            if(unsigned(x[i])>=15 || unsigned(y[i])>=15)continue;
            int p=15*y[i]+x[i];
            if(a.stones[p])continue;
            int sx=i?dx:-dx,sy=i?dy:-dy;
            int u=x[i]+sx,v=y[i]+sy,len=n+1;
            while(unsigned(u)<15 && unsigned(v)<15 && a.stones[15*v+u]==who){
                ++len;u+=sx;v+=sy;
            }
            if(len==5 || (who==WHITE && len>5))out.push_back(p);
        }
    }
    sort(out.begin(),out.end());
    return out;
}
bool playW(Board& b,int w){
    if(w==PASS){b.next=BLACK;return true;}
    return board_play(&b,w) && !b.reason;
}
struct Node;
using Tree=shared_ptr<Node>;
struct Node {
    int b,d,f;
    List ends;
    vector<pair<int,Tree>> ch;
    Node(int b,int d,int f,List ends={}):b(b),d(d),f(f),ends(std::move(ends)){}
};
// On an already legal Black move an extra White stone cannot create a
// Black overline or a new four. It can change recursive three legality:
// an extension that was forbidden might now be legal. Two geometric
// threes in different directions are necessary. Each fits a six-cell
// line with both ends empty and three Black stones inside, including b.
// Keep both false threes and true threes in this conservative test.
bool mayChangeFoul(const Board& a,int b){
    int dir=0;
    for(auto [p,s]:T.spans[b]){
        if(a.stones[p] || a.stones[p+5*s])continue;
        int sum=0;
        for(int j=1;j<=4;++j){
            int c=a.stones[p+j*s];
            sum+=c==WHITE?8:c;
        }
        if(sum!=3)continue;
        if(dir && dir!=s)return true;
        dir=s;
    }
    return false;
}
// Safe sharing of a pass continuation across many real White placements.
// An extra White stone can occupy a prescribed point or help form a White
// counterwin. Recheck all prescribed moves if three legality can change.
struct Replay {
    uint8_t bad[N]={};
    bool ok=false,stable=true;
    void test(Board a, const Tree& guide,Windows lines){
        for(const Node* t=guide.get(); ; t=t->ch.front().second.get()){
            if(t->f==-3)return;
            bad[t->b]=1;
            if(t->f==-2)break;
            for(int p:t->ends)bad[p]=1;
            a.stones[t->b]=BLACK;
            if(mayChangeFoul(a,t->b))stable=false;
            // For an added White stone at w to create a new immediate win,
            // a 5-window now containing three Whites must have w among its
            // two empties. Existing threats were checked by the pass line.
            lines.move(t->b,BLACK);
            for(size_t id=0;id<T.lines.size();++id)if(lines.count[id]==-24)
                for(int p:T.lines[id].t)if(!a.stones[p])bad[p]=1;
            if(t->f==-1)break;
            a.stones[t->f]=WHITE;
            lines.move(t->f,WHITE);
        }
        ok=true;
    }
    bool accepts(Board a,int w,const Tree& guide) const{
        if(!ok||bad[w])return false;
        if(stable)return true;
        for(const Node* t=guide.get(); ; t=t->ch.front().second.get()){
            if(!board_play(&a,t->b))return false;
            if(t->f==-2)return a.reason==FIVE;
            if(a.reason)return false;
            if(t->f==-1)return true;
            if(!playW(a,t->f))return false;
        }
    }
};
struct OutOfWork{};
struct Context {
    uint64_t ticks=0,calls=0,hits=0,forced=0,full=0,reused=0,replayed=0,cap;
    bool complete=false;
    int locked=-1;
    List rootCounter,rootImmediate;
    uint64_t forkSkips=0;
    unordered_map<string,Tree> tt;
    explicit Context(uint64_t limit):cap(limit){}
    void tick(){if(++ticks>cap && cap)throw OutOfWork{};}
    static string key(const Board& b,int d,int q,bool all){
        string s((const char*)b.stones,N);s.push_back(char(d));s.push_back(char(q));s.push_back(char(all));return s;
    }
    // Generate all immediate attacks first, then threes, then optional quiet preparations.
    List options(const Board& a,const Windows& windows,int h,int quiet,bool all,int must,int prefer,bool root){
        if(must>=0){
            if(h==3 || !quiet){
                int count=0;
                for(int id:T.touch[must])count+=windows.count[id]==3;
                if(count<(h==3?2:1))return {};
            }
            return allowed(a,must)?List{must}:List{};
        }
        int sc[N]={};uint8_t four[N]={};bool possible=false;
        if(h==3 || !quiet){
            List out;
            for(int i=0;i<9;++i)for(auto mask=windows.triples[i];mask;mask&=mask-1){
                int id=64*i+__builtin_ctzll(mask);
                for(int p:T.lines[id].t)if(!a.stones[p]){
                    sc[p]+=1000;
                    if(sc[p]==(h==3?2000:1000))out.push_back(p);
                }
            }
            if(out.size()>1){
                for(int p:out){
                    if(h>3)for(int id:T.touch[p])sc[p]+=20*(windows.count[id]==2);
                    if(p==prefer)sc[p]+=100000;
                }
                sort(out.begin(),out.end(),[&](int x,int y){return sc[x]!=sc[y]?sc[x]>sc[y]:x<y;});
            }
            return out;
        }
        if(!all){
            List out;
            for(int i=0;i<9;++i)for(auto mask=windows.triples[i];mask;mask&=mask-1){
                int id=64*i+__builtin_ctzll(mask);
                for(int p:T.lines[id].t)if(!a.stones[p]){
                    if(!sc[p])out.push_back(p);
                    sc[p]+=1000;
                }
            }
            int nf=out.size();
            for(int i=0;i<9;++i)for(auto mask=windows.pairs[i];mask;mask&=mask-1){
                int id=64*i+__builtin_ctzll(mask);
                for(int p:T.lines[id].t)if(!a.stones[p]){
                    if(!sc[p])out.push_back(p);
                    sc[p]+=20;
                }
            }
            if((quiet==1 || (root && h==9)) && h>=7 && nf){
                uint8_t seen[572]={};
                for(int j=0;j<nf;++j)for(int id:T.touch[out[j]]){
                    if(windows.count[id]!=1 || seen[id])continue;
                    seen[id]=1;
                    for(int p:T.lines[id].t)if(!a.stones[p] && sc[p]<10)
                        if(sc[p]++==0)out.push_back(p);
                }
            }
            if(prefer>=0){
                if(!sc[prefer] && allowed(a,prefer))out.push_back(prefer);
                sc[prefer]+=100000;
            }
            sort(out.begin(),out.end(),[&](int x,int y){return sc[x]!=sc[y]?sc[x]>sc[y]:x<y;});
            return out;
        }
        for(size_t id=0;id<T.lines.size();++id){
            int black=windows.count[id];
            if(black+(h+1)/2<5)continue;
            const auto& l=T.lines[id];
            possible=true;
            if(black<2)continue;
            for(int p:l.t)if(!a.stones[p]){
                if(black==3){sc[p]+=1000;four[p]=1;}
                if(black==2)sc[p]+=20;
            }
        }
        if(!possible)return {};
        List out;
        for(int i=0;i<N;++i){
            if(a.stones[i])continue;
            if(!four[i] && (!quiet || h<5 || (!all && !sc[i] && i!=prefer)))continue;
            if(!allowed(a,i))continue;
            if(i==prefer)sc[i]+=100000;
            out.push_back(i);
        }
        sort(out.begin(),out.end(),[&](int x,int y){return sc[x]!=sc[y]?sc[x]>sc[y]:x<y;});
        return out;
    }
    // An open four is a three-ply win only after checking the defender,
    // the Black move's legality and both actual exact-five completions.
    // Candidate detection alone cannot settle a Renju node.
    Tree quickOpen(const Board& a,const Windows& windows,int must,int pin){
        int best=-1;
        for(int i=0;i<9;++i)for(auto m=windows.triples[i];m;m&=m-1){
            int id=64*i+__builtin_ctzll(m),e=T.sixth[id];
            if(e<0 || a.stones[e])continue;
            const auto& l=T.lines[id];
            if(a.stones[l.t[0]])continue;
            int b=l.t[1];
            for(int j=2;j<=4;++j)if(!a.stones[l.t[j]])b=l.t[j];
            if((must>=0 && b!=must) || (pin>=0 && b!=pin))continue;
            if(best!=-1 && best!=b)return {}; // Keep the ordinary tie order.
            best=b;
        }
        if(best<0)return {};
        Board v=a;
        if(!board_play(&v,best) || v.reason)return {};
        List ends=newEnds(v,BLACK);
        if(ends.size()<2)return {};
        tick();
        return make_shared<Node>(best,3,-1,ends);
    }
    // The reply to a four is forced only after ruling out every White win.
    Tree solve(const Board& a,const Windows& windows,int h,int quiet,bool all,int prefer=-1,bool root=false){
        tick();++calls;
        if(h<1 || a.reason || (h<3 && !root))return {};
        auto k=key(a,h,h==3?0:quiet,h!=3 && all);
        if(quiet && !all && h>=5)k.push_back(char(prefer+1));
        auto i=tt.find(k);if(i!=tt.end()){++hits;return i->second;}
        auto store=[&](Tree z){if(tt.size()<50000)tt.emplace(std::move(k),z);return z;};
        // In every recursive call White blocked the only winning point
        // or Black had none. White cannot create a new Black completion.
        if(root && h==1){
            const auto& immediate=rootImmediate;
            if(!immediate.empty()){
                if(locked>=0 && find(immediate.begin(),immediate.end(),locked)==immediate.end()){
                    return store(nullptr); // Inconclusive for a different prescribed move.
                }
                return store(make_shared<Node>(locked>=0 ? locked : immediate[0],1,-2));
            }
        }
        if(h<3)return store(nullptr);
        auto counter=root?rootCounter:newEnds(a,WHITE);
        if(counter.size()>=2)return store(nullptr);
        int must=counter.empty()?-1:counter.front();
        if(h==3){
            if(auto fast=quickOpen(a,windows,must,root?locked:-1))return store(fast);
        }
        auto defence=(h>=5 && quiet)?windows.defend(a):Windows::Defence{};
        auto opts=options(a,windows,h,quiet,all,must,prefer,root);
        for(int b:opts){
            if(root && locked>=0 && b!=locked)continue;
            if(!defence.allows(b)){
                bool forcing=false;
                for(int id:T.touch[b])if(windows.count[id]==3){forcing=true;break;}
                if(!forcing){++forkSkips;continue;}
            }
            if(h==5 && quiet && !windows.potential5(a,b))continue;
            tick();Board v=a;
            if(!board_play(&v,b) || v.reason)continue;
            auto ends=newEnds(v,BLACK);
            if(h==3 && ends.size()<2)continue;
            // A new Black stone can remove a White winning point but cannot create one.
            if(v.count>=224)continue;
            if(ends.size()>1)return store(make_shared<Node>(b,3,-1,ends));
            if(!ends.empty()){
                int m=ends[0];Board child=v;
                if(!playW(child,m))continue;
                ++forced;
                Windows next=windows;next.move(b,BLACK);next.move(m,WHITE);
                auto sub=solve(child,next,h-2,quiet,all);
                if(!sub)continue;
                Tree z=make_shared<Node>(b,sub->d+2,m,ends);z->ch.emplace_back(m,sub);return store(z);
            }
            if(!quiet || h<5 || !defence.allows(b))continue;
            ++full;
            // The pass line supplies move-ordering information only. No reply is discarded.
            Board after=v;playW(after,PASS);
            Windows post=windows;post.move(b,BLACK);
            Tree guide=solve(after,post,h-2,quiet-1,all);
            if(!guide)continue;
            // A legal open four after the pass narrows the explicit
            // defense tests to its occupied points and possible counterwins
            // whenever recursive three legality is stable. Always try the
            // pre-emption first. It refutes many candidate attacks.
            if(h==5 && guide->f==-1){
                auto check=[&](int w)->Tree{
                    Board child=v;
                    if(!playW(child,w))return {};
                    Windows next=post;next.move(w,WHITE);
                    return solve(child,next,3,quiet-1,all,guide->b);
                };
                Tree first=check(guide->b);
                if(!first)continue;
                Replay quick;
                quick.test(after,guide,post);
                if(quick.ok && quick.stable){
                    Tree z=make_shared<Node>(b,5,-3);
                    z->ch.reserve(N+1-v.count);
                    z->ch.emplace_back(PASS,guide);
                    z->ch.emplace_back(guide->b,first);
                    bool good=true;
                    for(int w=0;w<N;++w)if(!v.stones[w] && quick.bad[w] && w!=guide->b){
                        auto sub=check(w);
                        if(!sub){good=false;break;}
                        if(sub->b==guide->b)++reused;
                        z->ch.emplace_back(w,sub);
                    }
                    if(!good)continue;
                    for(int w=0;w<N;++w)if(!v.stones[w] && !quick.bad[w]){
                        tick();++replayed;++reused;
                        z->ch.emplace_back(w,guide);
                    }
                    return store(z);
                }
            }
            int score[N]={};
            for(size_t id=0;id<T.lines.size();++id){
                const auto& l=T.lines[id];
                int code=post.count[id];
                if(code<=1 && code!=-16 && code!=-24 && code!=-32)continue;
                int w=code<0?-code/8:0,kb=code>0?code:0;
                for(int p:l.t)if(!v.stones[p]){
                    if(w>=3)score[p]+=1000;
                    if(kb>=3)score[p]+=300;
                    if(w==2 || kb==2)score[p]+=3;
                }
            }
            score[guide->b]+=10000;
            List replies;
            for(int w=0;w<N;++w)if(!v.stones[w])replies.push_back(w);
            sort(replies.begin(),replies.end(),[&](int x,int y){return score[x]!=score[y]?score[x]>score[y]:x<y;});
            Tree z=make_shared<Node>(b,2+guide->d,-3);
            z->ch.reserve(replies.size()+1);z->ch.emplace_back(PASS,guide);
            Replay replay;
            bool good=true;
            for(int w:replies){
                if(z->ch.size()==4)replay.test(after,guide,post);
                if(replay.ok && replay.stable && !replay.bad[w]){
                    tick();++replayed;++reused;
                    z->ch.emplace_back(w,guide);
                    continue;
                }
                Board child=v;if(!playW(child,w)){good=false;break;}
                Tree sub;
                if(replay.accepts(child,w,guide)){tick();++replayed;sub=guide;}
                else {
                    Windows next=post;next.move(w,WHITE);
                    sub=solve(child,next,h-2,quiet-1,all,guide->b);
                }
                if(!sub){good=false;break;}
                if(sub->b==guide->b)++reused;
                z->ch.emplace_back(w,sub);z->d=max(z->d,2+sub->d);
            }
            if(good)return store(z);
        }
        return store(nullptr);
    }
    Tree query(const Board& b,int h,int mode,int hint){
        if(h%2==0)--h;
        Windows windows(b);
        rootCounter=wins(b,WHITE);
        rootImmediate=wins(b,BLACK);
        if(h<1)return {};
        // Search short lines first. Optional exact pass includes all quiet Black moves.
        for(int d=1;d<=h;d+=2){
            Tree t=solve(b,windows,d,0,false,hint,true);
            if(t)return t;
            if(d==1 && !rootImmediate.empty())return {}; // a different move was prescribed
            if(d>=5 && mode!=0){
                t=solve(b,windows,d,1,false,hint,true);
                if(t)return t;
            }
        }
        if(mode>=2){
            for(int d=7;d<=h;d+=2){Tree z=solve(b,windows,d,(d-1)/2,false,hint,true);if(z)return z;}
        }
        if(mode>=3){
            auto z=solve(b,windows,h,(h-1)/2,true,hint,true);complete=true;return z;
        }
        return {};
    }
};
// Emit canonical JSON directly so a compact leaf can hash it without
// constructing or sorting several hundred Python dictionaries.
struct Canonical {
    string numbers[PASS+4];
    int order[PASS+1];
    Canonical(){
        for(int n=-3;n<=PASS;++n)numbers[3+n]=to_string(n);
        for(int n=0;n<=PASS;++n)order[n]=n;
        sort(order,order+PASS+1,[this](int a,int b){return numbers[3+a]<numbers[3+b];});
    }
    void emit(string& s,const Node* z)const{
        s+="{\"b\":";s+=numbers[3+z->b];s+=",\"d\":";s+=numbers[3+z->d];
        s+=",\"f\":";s+=numbers[3+z->f];s+=",\"w\":{";
        bool first=true;
        auto append=[&](int w,const Node* v){
            if(!first)s+=',';
            first=false;s+='"';s+=numbers[3+w];s+="\":";emit(s,v);
        };
        if(z->ch.size()==1)append(z->ch[0].first,z->ch[0].second.get());
        else if(!z->ch.empty()){
            const Node* links[PASS+1]={};
            for(const auto& e:z->ch)links[e.first]=e.second.get();
            string common;
            if(links[PASS])emit(common,links[PASS]);
            for(int w:order)if(links[w]){
                if(links[w]!=links[PASS]){append(w,links[w]);continue;}
                if(!first)s+=',';
                first=false;s+='"';s+=numbers[3+w];s+="\":";s+=common;
            }
        }
        s+="},\"wins\":[";first=true;
        for(int w:z->ends){if(!first)s+=',';first=false;s+=numbers[3+w];}
        s+="]}";
    }
};
const Canonical canonical;
thread_local string output;
}
extern "C" const char* probe10(const uint8_t* moves,int size,int bound,uint64_t budget,int mode,int hint,int detail,int locked){
    if(size<2 || size>34 || (size&1) || bound<1 || bound>10 || mode<0 || mode>3 || hint< -1 || hint>=225 || locked< -1 || locked>=225)return nullptr;
    Board b;board_init(&b);
    for(int i=0;i<size;i++){
        if(moves[i]>=N || !board_play(&b,moves[i]) || b.reason)return nullptr;
    }
    auto start=chrono::steady_clock::now();Context s(budget);s.locked=locked;Tree z;bool cutoff=false;
    try{z=s.query(b,min(bound,35-size),mode,locked>=0?locked:hint);}catch(const OutOfWork&){cutoff=true;}
    auto usec=chrono::duration_cast<chrono::microseconds>(chrono::steady_clock::now()-start).count();
    ostringstream out;
    out<<"{\"status\":\""<<(z?"WIN":(s.complete && locked<0)?"NO_WIN":"UNKNOWN")<<"\",\"stats\":{\"ticks\":"<<s.ticks
       <<",\"calls\":"<<s.calls<<",\"cache\":"<<s.hits<<",\"forced\":"<<s.forced<<",\"pass\":"<<s.full
       <<",\"hints\":"<<s.reused<<",\"replay\":"<<s.replayed<<",\"fork_skips\":"<<s.forkSkips<<",\"cutoff\":"<<int(cutoff)<<",\"us\":"<<usec<<"}";
    if(z)out<<",\"b\":"<<z->b<<",\"d\":"<<z->d;
    output=out.str();
    if(z && detail){output+=",\"proof\":";canonical.emit(output,z.get());}
    output+='}';return output.c_str();
}
extern "C" const char* mate10(const uint8_t* moves,int size,int bound,uint64_t budget,int mode,int hint,int detail){
    return probe10(moves,size,bound,budget,mode,hint,detail,-1);
}

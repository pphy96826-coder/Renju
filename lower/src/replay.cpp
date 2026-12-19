// SPDX-License-Identifier: GPL-3.0-only
// Standalone replay for H35a, H35b and H35c. No generator, evaluation, move
// ordering, transposition table, generation zone or preassigned Black moves.
// Read one raw certificate on stdin, reject on any failed obligation.
// Rows start at A15. Pattern and interval identifiers never enter a proof.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>
#include <queue>
#include <tuple>
using namespace std;
using U=uint64_t;
inline void require(bool b,const char *why){if(!b)throw runtime_error(why);}

template<int Len> struct Set {
    static constexpr int N=(Len+63)/64;
    U v[N]{};
    void insert(int x){v[x>>6]|=U(1)<<(x&63);}
    bool has(int x)const{return (v[x>>6]>>(x&63))&1;}
    bool empty()const{U s=0;for(U n:v)s|=n;return !s;}
    int size()const{int n=0;for(U a:v)n+=__builtin_popcountll(a);return n;}
    bool intersects(const Set&r)const{U s=0;for(int i=0;i<N;i++)s|=v[i]&r.v[i];return s!=0;}
    bool operator==(const Set&r)const{for(int i=0;i<N;i++)if(v[i]!=r.v[i])return false;return true;}
    Set operator|(const Set&r)const{Set o;for(int i=0;i<N;i++)o.v[i]=v[i]|r.v[i];return o;}
    Set operator&(const Set&r)const{Set o;for(int i=0;i<N;i++)o.v[i]=v[i]&r.v[i];return o;}
    Set operator-(const Set&r)const{Set o;for(int i=0;i<N;i++)o.v[i]=v[i]&~r.v[i];return o;}
    template<class F> void visit(F fn)const{
        for(int i=0;i<N;i++){
            U w=v[i];while(w){int x=__builtin_ctzll(w);fn(i*64+x);w&=w-1;}
        }
    }
    int one()const{
        for(int i=0;i<N;i++)if(v[i])return i*64+__builtin_ctzll(v[i]);
        throw runtime_error("empty set");
    }
};
using Board=Set<225>;using Lines=Set<572>;
struct Span{Board cells,edges,interior,tips,beyond;};
static array<Span,572> spans;
static Lines contains[225];
static vector<int> axis[225],inner[225];
static vector<Board> six[225];
static Board all,bit[225];
void geometry(){
    for(int i=0;i<225;i++){all.insert(i);bit[i].insert(i);}
    int n=0;
    for(int step:{15,16,1,-14})for(int p=0;p<225;p++){
        auto cell=[&](int j)->Board{
            int x=p%15+(step==15?0:j),y=p/15+(step==1?0:step<0?-j:j);
            if(x<0||x>=15||y<0||y>=15)return Board{};
            require(p+j*step==y*15+x,"geometry step");return bit[y*15+x];
        };
        if(cell(4).empty())continue;
        require(n<572,"too many 5 windows");
        Span&s=spans[n];
        for(int j=0;j<5;j++)s.cells=s.cells|cell(j);
        s.edges=cell(-1)|cell(5);
        s.cells.visit([&](int q){contains[q].insert(n);axis[q].push_back(n);});
        if(!cell(5).empty()){
            s.interior=s.cells-cell(0);s.tips=cell(0)|cell(5);
            s.beyond=cell(-1)|cell(6);
            Board m=s.interior|s.tips;
            m.visit([&](int q){six[q].push_back(m);});
            s.interior.visit([&](int q){inner[q].push_back(n);});
        }
        ++n;
    }
    require(n==572,"window count");
}
// The orientation of a length-six line matters for the H35b extra-stone
// guard: the reserved five cells start at the left, top, or top-right end.
// Match this *set* convention even on the anti-diagonal.
inline Board guarded_span(const Span&s){
    // For descending numerical step -14 the generator starts at the other
    // end. The two endpoint cells are recovered from their numerical order.
    if(!s.tips.empty() && s.cells.has(s.tips.one())==false)
        return s.interior|bit[s.tips.one()];
    return s.cells;
}
// A win is checked first. Count distinct stone sets, not lines or ends.
// A geometric three qualifies only if at least one extension is a legal
// nonwinning Black move. Recursion adds a stone at every level.
enum Result{LEGAL,WIN,FOUL};
Result verdict(Board b,Board w,int p){
    require(!b.has(p)&&!w.has(p),"occupied Black trial");
    b.insert(p);
    for(int i:axis[p]){
        auto&s=spans[i];
        if((s.cells-b).empty()&&!b.intersects(s.edges))return WIN;
    }
    for(const Board&block:six[p])if((block-b).empty())return FOUL;
    Board first;bool have=false;
    for(int i:axis[p]){
        auto&s=spans[i];if(b.intersects(s.edges)||w.intersects(s.cells))continue;
        Board inside=s.cells&b;if(inside.size()!=4)continue;
        if(have&&!(first==inside))return FOUL;
        have=true;first=inside;
    }
    vector<pair<Board,int>> candidates;
    for(int i:inner[p]){
        auto&s=spans[i];
        if(w.intersects(s.interior|s.tips)||b.intersects(s.tips|s.beyond))continue;
        Board gap=s.interior-b;
        if(gap.size()==1)candidates.emplace_back(s.interior&b,gap.one());
    }
    if(candidates.size()<2)return LEGAL;
    have=false;
    for(const auto&e:candidates){
        if(have&&e.first==first)continue;
        if(verdict(b,w,e.second)==LEGAL){
            if(have)return FOUL;
            have=true;first=e.first;
        }
    }
    return LEGAL;
}
// Immutable bit-sliced histograms: masks of unblocked intervals with
// 0..4 stones of one colour. They are updated by whole-word operations.
struct Stats {
    Lines n[5];
    Stats next(const Lines&set,const Lines&block)const{
        Stats out;
        for(int i=0;i<5;i++){
            Lines old=n[i]-set;
            if(i)old=old|(n[i-1]&set);
            out.n[i]=old-block;
        }
        return out;
    }
};
struct State{Board b,w;Stats p,q;};
struct Conditions{Board avoid;Lines maxHits[3];};
Board project(Lines m){
    Board r;
    for(int i=0;i<Lines::N;i++){
        for(U w=m.v[i];w;w&=w-1)r=r|spans[i*64+__builtin_ctzll(w)].cells;
        if(r==all)break;
    }
    return r;
}
inline bool open(const Span&s,Board b,Board w){
    return !s.tips.empty()&&!s.tips.intersects(b|w)&&!s.beyond.intersects(b);
}
bool quiet3(const State&a,Board*out=nullptr){
    // Intersect the sets of defenses. They suffice whether or not an
    // individual Black move is forbidden. This macro uses no virtual stones.
    Board active;
    static thread_local Board common[225];
    auto record=[&](int move,Board stops){
        if(active.has(move))common[move]=common[move]&stops;
        else{active.insert(move);common[move]=stops;}
        require(!common[move].empty(),"no common last-three defense");
    };
    a.p.n[3].visit([&](int i){
        const auto&s=spans[i];if(a.b.intersects(s.edges))return;
        require(!open(s,a.b,a.w),"pre-existing straight-four threat");
        Board gaps=s.cells-a.b;gaps.visit([&](int p){record(p,gaps-bit[p]);});
    });
    a.p.n[2].visit([&](int i){
        const auto&s=spans[i];if(!open(s,a.b,a.w))return;
        Board gaps=s.interior-a.b;gaps.visit([&](int p){record(p,(gaps-bit[p])|s.tips);});
    });
    if(out)active.visit([&](int b){out[b]=common[b];});
    return true;
}
// Rebuild, for each candidate extra Black stone u, the new constraints
// involving u. Only intersections of actual sets are used, no XOR gaps.
Board quietExtra(const State&a){
    Board common[225]{},result;
    quiet3(a,common);
    Board relevant=(project(a.p.n[2])|project(a.p.n[1]))-(a.b|a.w);
    relevant.visit([&](int u){
        Board known;
        static thread_local Board blocks[225];
        for(int i:axis[u]){
            const auto&s=spans[i];
            Board gaps,ends;
            if(a.p.n[2].has(i)&&!s.edges.intersects(a.b)){
                if(open(s,a.b,a.w)&&s.interior.has(u)){result.insert(u);return;}
                gaps=s.cells-a.b;
            }else if(a.p.n[1].has(i)&&s.interior.has(u)&&open(s,a.b,a.w)){
                gaps=s.interior-a.b;ends=s.tips;
            }else continue;
            gaps=gaps-bit[u];
            gaps.visit([&](int b){
                Board required=(gaps-bit[b])|ends;
                if(known.has(b))required=required&blocks[b];
                else if(!common[b].empty())required=required&common[b];
                blocks[b]=required;known.insert(b);
                if(required.empty())result.insert(u);
            });
            if(result.has(u))break;
        }
    });
    return result;
}
// Independently recompute every legal obstruction to a White double.
// "critical" has the Black moves that disrupt all such White forks.
Board spoilers(const State&a,int r,Conditions&c){
    Board have;
    static thread_local Board dest[225];
    a.q.n[3].visit([&](int i){
        Board e=spans[i].cells-a.w;
        e.visit([&](int w){
            if(!have.has(w)){have.insert(w);dest[w]=Board{};}
            dest[w]=dest[w]|(e-bit[w]);
        });
    });
    Board critical=all;
    have.visit([&](int w){
        int n=dest[w].size();
        if(n<2)return;
        critical=critical&(n==2?(bit[w]|dest[w]):bit[w]);
        if(r)c.avoid=c.avoid|dest[w]|bit[w];
    });
    require(!(critical==all),"missing White double threat");
    a.p.n[3].visit([&](int i){
        if(!a.b.intersects(spans[i].edges))critical=critical|spans[i].cells;
    });
    if(r){
        a.p.n[2].visit([&](int i){
            if(!a.b.intersects(spans[i].edges))c.avoid=c.avoid|spans[i].cells;
        });
        if(r>1)c.maxHits[0]=c.maxHits[0]|a.p.n[1];
        if(r>2)c.maxHits[1]=c.maxHits[1]|a.p.n[0];
    }
    return critical-(a.b|a.w);
}
void lastPair(const State&a,int r,Conditions&c,int p){
    for(int i:inner[p]){
        const auto&s=spans[i];
        if(a.w.intersects(s.interior)||!open(s,a.b,a.w))continue;
        int n=(s.interior&a.b).size();
        require(n<3,"forced move creates straight four");
        if(2-n>=r)continue;
        Board window=guarded_span(s);
        if(n==2)c.avoid=c.avoid|window;
        else{
            bool found=false;
            for(int j:axis[p])if(spans[j].cells==window){
                c.maxHits[1-n].insert(j);found=true;break;
            }
            require(found,"axis mismatch");
        }
    }
}
State reorient(const State&a,int t){
    require(t>=0&&t<8,"invalid symmetry");
    State v;
    for(int i=0;i<572;i++){v.p.n[0].insert(i);v.q.n[0].insert(i);}
    auto point=[t](int p){
        int x=p%15,y=p/15;
        if(t&4)swap(x,y);
        if(t&1)x=14-x;
        if(t&2)y=14-y;
        return 15*y+x;
    };
    Lines none;
    a.b.visit([&](int x){
        int p=point(x);v.b.insert(p);v.p=v.p.next(contains[p],none);v.q=v.q.next(none,contains[p]);
    });
    a.w.visit([&](int x){
        int p=point(x);v.w.insert(p);v.q=v.q.next(contains[p],none);v.p=v.p.next(none,contains[p]);
    });
    return v;
}
struct Validator{
    // Optional post-check index of actual (rank-zero) continuations.
    // One fixed reservoir by visit order and a separate heavy-tail list.
    struct Row {
        U cost;size_t begin,end;vector<int> path;
        bool operator<(const Row&b)const{return tie(cost,begin)>tie(b.cost,b.begin);}
    };
    int extract=0,capacity=0;U seen=0;
    vector<int> path;vector<Row> sample;priority_queue<Row> heavy;
    void collect(U cost,size_t begin){
        U v=++seen;
        v=(v^(v>>30))*0xbf58476d1ce4e5b9ULL;
        v=(v^(v>>27))*0x94d049bb133111ebULL;
        size_t j=(v^(v>>31))%seen;
        if(sample.size()<size_t(capacity))sample.push_back({cost,begin,at,path});
        else if(j<sample.size())sample[j]={cost,begin,at,path};
        if(heavy.size()<size_t(capacity)||cost>heavy.top().cost){
            heavy.push({cost,begin,at,path});
            if(heavy.size()>size_t(capacity))heavy.pop();
        }
    }
    void emit(const Row&v,const char*group)const{
        cout<<group<<" "<<seen<<" "<<v.cost<<" "<<v.begin<<" "<<v.end;
        for(int p:v.path)cout<<" "<<p;
        cout<<"\n";
    }
    // The replay cursor uses a bounded window, including in framed mode.
    // Never seek back and never read bytes belonging to the following job.
    array<unsigned char,65536> data;
    size_t at=0,base=0,buffered=0,extent=SIZE_MAX;
    bool second=false,modern=false;
    bool more(){
        if(at<base+buffered)return true;
        if(at==extent)return false;
        require(at==base+buffered&&at<extent,"invalid input cursor");
        base=at;
        auto request=min(data.size(),extent-at);
        cin.read(reinterpret_cast<char*>(data.data()),request);buffered=size_t(cin.gcount());
        if(buffered!=request){
            require(extent==SIZE_MAX&&cin.eof(),"truncated input");
            extent=base+buffered;
        }
        return buffered>0;
    }
    U nodes=0,singles=0,grouped=0,white=0,fouls=0;
    int peek(){require(more(),"truncated stream");return data[at-base];}
    Conditions reply(const State&a,int b,int k,int rank){
        int w=peek();++at;
        require(w<225&&b!=w&&!(a.b|a.w).has(w),"invalid White reply");
        const Lines&bw=contains[w];
        static const Lines nothing;
        const Lines&bb=b<0?nothing:contains[b];
        require(!(a.q.n[4]-bb).intersects(bw),"unexpected immediate White win");
        State child{b<0?a.b:(a.b|bit[b]),a.w|bit[w],a.p.next(bb,bw),a.q.next(bw,bb)};
        Conditions c;
        if(extract&&rank==0&&k>extract){
            size_t start=at;U v=nodes;
            path.push_back(b);path.push_back(w);
            c=read(child,k-1,rank);
            if(k==extract+1)collect(nodes-v,start);
            path.pop_back();path.pop_back();
        }else c=read(child,k-1,rank);
        c.avoid.insert(w);return c;
    }
    Conditions read(const State&a,int k,int r){
        ++nodes;
        Board free=all-(a.b|a.w);
        a.p.n[4].visit([&](int i){
            require(a.b.intersects(spans[i].edges),"unopposed Black win");
        });
        Conditions c;
        if(r){
            a.p.n[3].visit([&](int i){
                if(!a.b.intersects(spans[i].edges))c.avoid=c.avoid|spans[i].cells;
            });
            for(int i=1;i<min(r,4);i++)c.maxHits[i-1]=a.p.n[3-i];
        }
        auto finish=[&](){c.avoid=c.avoid&free;return c;};
        if(k==1)return finish();
        Board count=project(a.q.n[4])&free;
        Board explicitMoves;
        if(modern&&k>=4&&r==0&&count.size()<=1&&peek()==250){
            ++at;int t=peek();++at;
            require(peek()!=250,"recursive orientation without descending");
            --nodes;int saved=extract;extract=0;
            read(reorient(a,t),k,0);extract=saved;return Conditions{};
        }
        if(!count.empty()){
            c.avoid=c.avoid|count;
            if(count.size()>1){white+=free.size();return finish();}
            white+=free.size()-1;explicitMoves=count;
            if(modern&&k==2&&peek()==251){
                ++at;lastPair(a,r,c,count.one());return finish();
            }
        }else{
            bool shortCut=k==2;
            if(shortCut)a.p.n[3].visit([&](int i){if(open(spans[i],a.b,a.w))shortCut=false;});
            if(shortCut){
                if(r){
                    bool tight=modern&&more()&&peek()==249;
                    if(tight)++at;
                    if(!second)c.avoid=c.avoid|project(a.p.n[2]);
                    else a.p.n[2].visit([&](int i){
                        const auto&s=spans[i];
                        if(open(s,a.b,a.w))c.avoid=c.avoid|(tight?s.interior:guarded_span(s));
                    });
                    if(r>1&&!tight)c.maxHits[0]=c.maxHits[0]|a.p.n[1];
                    if(r>1&&tight)a.p.n[1].visit([&](int i){
                        auto&s=spans[i];
                        if(!open(s,a.b,a.w))return;
                        Board m=guarded_span(s);
                        for(int j:axis[m.one()])if(spans[j].cells==m){
                            c.maxHits[0].insert(j);return;
                        }
                        require(false,"missing guard");
                    });
                    if(r>2)c.maxHits[1]=c.maxHits[1]|a.p.n[0];
                }
                return finish();
            }
            if(second&&k==3&&r==0&&peek()==253){
                ++at;require(quiet3(a),"invalid last-three proof");return finish();
            }
            if(modern&&k==3&&r==1&&peek()==248){
                ++at;c.avoid=c.avoid|quietExtra(a);return finish();
            }
            if(modern&&k>=3&&k<=5&&peek()==252){
                ++at;explicitMoves=spoilers(a,r,c);
                grouped+=free.size()-explicitMoves.size();
            }else if(peek()==255){++at;explicitMoves=free;}
            else{
                Conditions d=reply(a,-1,k,r+1);
                explicitMoves=d.avoid&free;
                grouped+=free.size()-explicitMoves.size();
                if(r){
                    c.avoid=c.avoid|d.avoid|project(d.maxHits[0]);
                    if(r>1)c.maxHits[0]=c.maxHits[0]|d.maxHits[1];
                    if(r>2)c.maxHits[1]=c.maxHits[1]|d.maxHits[2];
                }
            }
        }
        explicitMoves.visit([&](int b){
            ++singles;
            if(peek()==254){
                require(verdict(a.b,a.w,b)==FOUL,"legal Black move marked foul");
                ++at;++fouls;if(r)c.avoid=free;
            }else{
                Conditions d=reply(a,b,k,r);
                if(r){
                    c.avoid=c.avoid|d.avoid;
                    for(int j=0;j<min(3,r-1);j++)c.maxHits[j]=c.maxHits[j]|d.maxHits[j];
                }
            }
        });
        return finish();
    }
    void run(size_t frame=0){
        string header;require(bool(getline(cin,header))&&header.size()<512,"missing header");
        istringstream s(header);string tag;int end,n;
        require(bool(s>>tag>>end>>n)&&(tag=="H35a"||tag=="H35b"||tag=="H35c"||tag=="H35w"),"unknown format");
        second=tag!="H35a";modern=tag=="H35c";
        require(end%2&&end<=35&&n>=2&&n%2==0&&n<end,"bad horizon");
        State a;
        for(int i=0;i<572;i++){a.p.n[0].insert(i);a.q.n[0].insert(i);}
        Lines empty;
        for(int i=0;i<n;i++){
            int p;require(bool(s>>p)&&p>=0&&p<225&&(i||p==112)&&!(a.b|a.w).has(p),"invalid prefix");
            path.push_back(p);
            if(i%2){
                a.w.insert(p);
                bool win=false;
                for(int j:axis[p])if((spans[j].cells-a.w).empty())win=true;
                require(win==(tag=="H35w"&&i==n-1),"unexpected White terminal state");
                a.q=a.q.next(contains[p],empty);a.p=a.p.next(empty,contains[p]);
            }else{
                require(verdict(a.b,a.w,p)==LEGAL,"foul or win in prefix");a.b.insert(p);
                a.p=a.p.next(contains[p],empty);a.q=a.q.next(empty,contains[p]);
            }
        }
        s>>ws;require(s.eof(),"extra header field");
        if(frame){
            require(frame>=header.size()+1,"bad frame");
            extent=frame-header.size()-1;
        }
        if(tag!="H35w")read(a,(end-n+1)/2,0);
        require(!more()&&at==extent,"unused moves");
        cout<<"PASS "<<nodes<<" "<<singles<<" "<<grouped<<" "<<white<<" "<<fouls<<" "<<header<<"\n";
        for(const auto&row:sample)emit(row,"SAMPLE");
        while(!heavy.empty()){emit(heavy.top(),"HEAVY");heavy.pop();}
    }
};
int main(int argc,char**argv){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    try{
        geometry();Validator v;
        if(argc==2&&string(argv[1])=="--stream"){
            string frame;
            while(getline(cin,frame)){
                require(!frame.empty()&&frame.size()<=19&&frame.find_first_not_of("0123456789")==string::npos,"bad frame length");
                size_t n=stoull(frame);require(n>=8&&n<SIZE_MAX,"frame outside bounds");
                Validator item;item.run(n);
                cout<<flush;
            }
            require(cin.eof(),"framing error");
            return 0;
        }
        if(argc==4&&string(argv[1])=="--export"){
            v.extract=stoi(argv[2]);v.capacity=stoi(argv[3]);
            require(1<=v.extract&&v.extract<=16&&v.capacity>0&&v.capacity<=100000,"invalid sample size");
        }else require(argc==1,"usage: replay [--export remaining_black count]");
        v.run();
    }
    catch(const exception&e){cerr<<"REJECT "<<e.what()<<"\n";return 2;}
}

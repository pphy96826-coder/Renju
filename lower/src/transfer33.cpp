// SPDX-License-Identifier: GPL-3.0-only
// Apply a fixed strategy to many positions differing in one White stone.
// This is a search aid. The released book is checked independently.
#include <algorithm>
#include <array>
#include <bitset>
#include <cstdint>
#include <utility>
#include <vector>
extern "C" {
#include "rules.h"
}
namespace {
constexpr int N=225;
using Set=std::bitset<N+1>; // N denotes no extra stone
struct Line {Set cells;int before,after;};
struct Geometry {
    std::vector<Line> line;
    std::array<std::vector<unsigned>,N> touch;
    Geometry(){
        for(int p=0;p<N;p++){
            for(auto delta:{std::pair<int,int>{1,0},{0,1},{1,1},{-1,1}}){
                const int dx=delta.first,dy=delta.second;
                auto cell=[&](int k){
                    int x=p%15+k*dx,y=p/15+k*dy;
                    return x>=0&&x<15&&y>=0&&y<15?15*y+x:N;
                };
                if(cell(4)==N)continue;
                Set pts;
                for(int k=0;k<5;k++){
                    int j=cell(k);pts.set(j);touch[j].push_back(line.size());
                }
                line.push_back({pts,cell(-1),cell(5)});
            }
        }
    }
};
const Geometry g;
struct Rule {
    int black,fallback;
    std::vector<std::pair<int,int>> edges;
};
struct Data {
    std::vector<Rule> r{{-1,0,{}}};
};
struct Work {
    const Data& data;
    uint8_t stones[N+1]{};
    Set free;
    int count[3][572]{},active[3][572]{},used[3]{};
    uint64_t visits=0,cap=0,checks=0;
    bool exhausted=false,individual=false;
#ifdef COUNT_ENDINGS
    // Each active bit represents one distinct history. Count a terminal
    // history once, even if there are several possible winning Black moves.
    // A failed proof discards its counters along with the failed attempt.
    std::array<uint64_t,36> outcomes{};
    bool overflow=false;
    int end=0;
    void tally(int turns,uint64_t n) {
        int ply=end-turns+1;
        if(ply<1 || ply>end || ply>35 || outcomes[ply]>UINT64_MAX-n){
            overflow=true;return;
        }
        outcomes[ply]+=n;
    }
#endif
    Work(const Data& graph,uint64_t limit):data(graph),cap(limit){free.set();free.reset(N);}
    void add(int p,int side){
        stones[p]=side;free.reset(p);
        for(auto w:g.touch[p])if(++count[side][w]==(side==BLACK?4:3))
            active[side][used[side]++]=int(w);
    }
    void unset(int p,int side){
        stones[p]=EMPTY;free.set(p);
        for(auto w:g.touch[p])if(count[side][w]--==(side==BLACK?4:3))--used[side];
    }
    bool init(const uint8_t* moves,int n){
        Board a;board_init(&a);
        for(int i=0;i<n;i++){
            int turn=a.next;
            if(!board_play(&a,moves[i])||a.reason)return false;
            add(moves[i],turn);
        }
        return true;
    }
    Set finishes()const{
        Set f;
        for(int j=0;j<used[BLACK];j++){
            auto w=active[BLACK][j];const auto& span=g.line[w];
            if(!count[WHITE][w]&&count[BLACK][w]==4&&
               stones[span.before]!=BLACK&&stones[span.after]!=BLACK)
                f|=span.cells&free;
        }
        return f;
    }
    // Remove precisely those extra White placements which create a win on
    // White's next move. The dummy bit represents a single, fixed position.
    Set avoidCounter(Set valid)const{
        for(int j=0;j<used[WHITE];j++){
            auto w=active[WHITE][j];
            if(count[BLACK][w])continue;
            if(count[WHITE][w]>=4)return {};
            valid&=~g.line[w].cells;
        }
        return valid;
    }
    // A White stone cannot create a Black four or lengthen a Black run.
    // A double three needs two distinct sets of three stones. Each such set
    // must extend into an open four, so before b it needs two distinct
    // White-free 5-windows (the two ends), each with the same pair of Black
    // stones. No 5-window can serve two different sets. With fewer than four
    // windows, a legal move stays legal. In all other cases recheck each x
    // independently: a blocked hypothetical move can make a false three real.
    Set legal(int b,Set valid){
        valid.reset(b);
        if(!individual && valid.count()>1){
            ++checks;
            if(!point_foul(stones,b)){
                int n=0;
                for(auto w:g.touch[b])n+=(count[BLACK][w]==2 && !count[WHITE][w]);
                if(n<4)return valid;
            }
        }
        for(int x=0;x<=N;++x)if(valid[x]){
            if(x<N)stones[x]=WHITE;
            ++checks;
            if(point_foul(stones,b))valid.reset(x);
            if(x<N)stones[x]=EMPTY;
        }
        return valid;
    }
    // For each x, all y in responses except y=x must allow an immediate win.
    Set immediate(Set valid,Set responses)const{
        if(responses.none())return valid;
        Set f=finishes();
        if(f.count()>=3)return valid;
        for(int x=0;x<=N;++x)if(valid[x]){
            auto y=responses;y.reset(x);
            if(y.none())continue;
            Set left=f;left.reset(x);
            if(left.none() || (left.count()==1&&(left&y).any()))valid.reset(x);
        }
        return valid;
    }
    Set visit(int i,int turns,Set valid){
        if(valid.none()||turns<1||exhausted)return {};
        if(++visits>cap&&cap){exhausted=true;return {};}
        if(!i){
            auto f=finishes();
            if(f.none())return {};
            if(f.count()==1)valid&=~f;
#ifdef COUNT_ENDINGS
            tally(turns,valid.count());
#endif
            return valid;
        }
        const Rule& rule=data.r[i];int b=rule.black;
        if(!free[b])return {};
        valid.reset(b);
        // With all Black stones fixed, adding White on an empty point cannot
        // change a contiguous run of Black stones through the proposed move.
        if(line_wins(stones,b,BLACK)){
#ifdef COUNT_ENDINGS
            tally(turns,valid.count());
#endif
            return valid;
        }
        if(turns<3)return {};
        valid=legal(b,valid);
        if(valid.none())return {};
        add(b,BLACK);
        valid=avoidCounter(valid);
        Set rest=free;
        auto child=[&](int w,int k){
            // Unless x=w, the branch w is obligatory. x=w is impossible for
            // this edge and must remain eligible for all the other edges.
            bool same=valid[w];Set next=valid;next.reset(w);
            if(next.none())return;
            add(w,WHITE);
            valid=visit(k,turns-2,next);
            unset(w,WHITE);
            if(same)valid.set(w);
        };
        for(auto [w,k]:rule.edges){
            if(valid.none()||exhausted)break;
            if(!free[w])continue;
            rest.reset(w);child(w,k);
        }
        if(valid.any()&&!exhausted){
            if(!rule.fallback){
                valid=immediate(valid,rest);
#ifdef COUNT_ENDINGS
                // All distinct pairs of the previous choice x and the
                // following White reply y. Occupied y=x is never a move.
                tally(turns-2,valid.count()*rest.count()-(valid&rest).count());
#endif
            }
            else if(!individual && valid.count()<rest.count()){
                // Preserve which original stones x work. For each one we can
                // instead vary the next White stone w over the default edge.
                for(int x=0;x<=N&&!exhausted;x++)if(valid[x]){
                    auto choices=rest;choices.reset(x);
                    if(choices.none())continue;
                    if(x<N)add(x,WHITE);
                    Set covered=visit(rule.fallback,turns-2,choices);
                    if(x<N)unset(x,WHITE);
                    if(covered!=choices)valid.reset(x);
                }
            }else for(int w=0;w<N&&valid.any()&&!exhausted;w++)
                if(rest[w])child(w,rule.fallback);
        }
        unset(b,BLACK);
        return exhausted?Set{}:valid;
    }
};
}
extern "C" {
void* reuse_new(){return g.line.size()==572?new Data:nullptr;}
void reuse_del(void* ptr){delete static_cast<Data*>(ptr);}
int reuse_add(void* ptr,int b,int fallback,const int* edges,int pairs){
    auto& d=*static_cast<Data*>(ptr);
    const int n=int(d.r.size());
    if(b<0||b>=N||fallback<0||fallback>=n||pairs<0||pairs>N)return -1;
    Rule r{b,fallback,{}};
    for(int i=0;i<pairs;i++){
        int w=edges[2*i],k=edges[2*i+1];
        if(w<0||w>=N||k<0||k>=n||(i&&w<=edges[2*i-2]))return -1;
        r.edges.emplace_back(w,k);
    }
    d.r.push_back(std::move(r));return n;
}
// An odd prefix varies the next White stone. An even prefix is tested directly.
int reuse_try(void* ptr,const uint8_t* moves,int n,int end,int root,uint64_t limit,
              const uint8_t* candidates,int length,uint8_t* good,uint64_t* costs,int individual){
    const auto& data=*static_cast<Data*>(ptr);
    if(n<1||n>=end||end>35||end%2==0||length<0||length>N||
       root<0||root>=int(data.r.size()))return -1;
    Work u(data,limit);u.individual=individual!=0;
    if(!u.init(moves,n))return -2;
    Set valid;
    if(n%2){
        for(int j=0;j<length;j++)if(candidates[j]<N&&u.free[candidates[j]])valid.set(candidates[j]);
        for(int j=0;j<u.used[WHITE];j++){
            auto w=u.active[WHITE][j];
            if(u.count[WHITE][w]==4&&!u.count[BLACK][w])valid&=~g.line[w].cells;
        }
    }else valid.set(N);
    auto result=u.visit(root,end-n-(n%2),valid);
    costs[0]=u.visits;costs[1]=u.checks;costs[2]=u.exhausted;
    for(int i=0;i<=N;i++)good[i]=uint8_t(result[i]);
    return int(result.count());
}
}

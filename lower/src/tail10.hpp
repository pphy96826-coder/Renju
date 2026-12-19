// SPDX-License-Identifier: GPL-3.0-only
// Included inside namespace of the constructor, after Pos and Guard.
// Fixed width = at most five Black turns. A miss falls back to normal search.
// No evaluation threshold or neighbourhood cut-off implies safety.
namespace tail {
enum Feature { FastWhite=1, LastPair=2, ForkCuts=4, VirtualForks=8, QuickBlock=16, Tight=32, OneExtra=64 };
int features=63;

// Find a move producing at least two distinct White wins. Record the gaps
// of unopposed windows with three White stones. For a candidate White move
// w and two exits u,v the only Black spoilers are w,u,v. With >=3 exits
// only w itself spoils it. Compute the intersection across ALL such moves.
// A Black move threatening an immediate five must be handled separately.
struct Forks {
    uint8_t first[N]{},second[N]{};
    Points necessary,protect;
    int best=-1,degree=0;
    void edge(int w,int hole,bool all){
        int v=hole+1;
        if(!first[w]){first[w]=v;return;}
        if(second[w]==255){if(all)protect.add(hole);return;}
        if(first[w]==v||second[w]==v)return;
        Points branch;
        branch.add(w);
        if(!second[w]){
            second[w]=v;
            branch.add(first[w]-1);branch.add(hole);
            if(best<0)best=w;
        }else{
            second[w]=255;
            if(all)protect.add(hole);
        }
        if(all){
            protect|=branch;
            if(!degree++)necessary=branch;else necessary&=branch;
        }
    }
    void find(const Pos&a,bool all){
        a.f[8].each([&](int i){
            if(best>=0&&!all)return;
            for(int p:seg[i].p)if(!a.z[p])edge(p,a.gap[i]^p,all);
        });
    }
};
// For each possible hidden Black move set, keep all the witnesses of the
// selected forks. Disallow new unopposed three-stone windows. The only
// possible Black threats left after the explicit stone then start at an
// already visible three. Black stones outside a span can only spoil it.
inline bool fork_cut(const Pos&a,int rank,Guard&g,Points&todo){
    if(a.f[8].first()<0)return false;
    Forks f;f.find(a,true);
    if(f.best<0)return false;
    todo=f.necessary;
    a.f[35].each([&](int i){if(!a.ends(i))todo|=seg[i].full;});
    todo&=a.free;
    if(rank){
        g.reserved|=f.protect;
        a.f[34].each([&](int i){if(!a.ends(i))g.reserved|=seg[i].full;});
        if(rank>=2)g.quota[0]|=a.f[33];
        if(rank>=3)g.quota[1]|=a.f[32];
    }
    return true;
}
// Only a single move can prevent White from winning next. With two Black
// turns left that move can create two distinct winning cells legally only
// by creating an open four. Restrict the hidden stones for this one point.
inline bool last_pair(const Pos&a,int must,int rank,Guard&g){
    Guard delta;
    for(int j=0;j<nt[must];j++){
        int i=touch[must][j],n=a.num[i];
        if(n<0||seg[i].p[0]==must||!a.room(i))continue;
        if(n==3)return false;
        if(n==2&&rank)delta.reserved|=seg[i].full;
        if(n==1&&rank>=2)delta.quota[0].add(i);
        if(n==0&&rank>=3)delta.quota[1].add(i);
    }
    g.merge(delta,rank);return true;
}
// A hidden stone on a tip closes that end. It cannot create a new
// straight four. For one remaining pair we can restrict the activated
// windows to the four interior cells and skip already closed six-spans.
inline void tight_pair(const Pos&a,int rank,Guard&g){
    a.f[34].each([&](int i){
        if(a.room(i)){
            Points interior=seg[i].full;
            interior.flip(seg[i].p[0]);
            g.reserved|=interior;
        }
    });
    if(rank>=2)a.f[33].each([&](int i){if(a.room(i))g.quota[0].add(i);});
    if(rank>=3)g.quota[1]|=a.f[32];
}
// Three Black moves, with at most one earlier hidden Black stone u.
// Keep the original requirements for every explicit first move b.
// Extra requirements that can arise from placing u are:
//
//  1. a pre-existing straight-four setup in a six-span with two stones,
//  2. an immediate win after u,b share a five-window with two stones,
//  3. a new open setup after u,b share the interior with one stone.
//
// For (2),(3) intersect the blocking sets separately per ordered pair.
// We may keep a requirement that u would spoil, which is conservative.
// A required point equal to u in the base was either already prohibited
// or a tip now closed by u. Newly created requirements never contain u.
inline bool one_extra(const Pos&a,Guard&g){
    static thread_local Points base[N];Points used;
    if(!a.quiet3(base,&used))return false;
    struct Item{unsigned stamp;Points stop;};
    static thread_local vector<Item> records(N*N);
    static thread_local unsigned generation=0;
    if(!++generation){for(auto&r:records)r.stamp=0;++generation;}
    auto limit=[&](int u,int b,Points mask){
        if(g.reserved.get(u))return;
        Item&r=records[u*N+b];
        if(r.stamp==generation)mask&=r.stop;
        else if(used.get(b))mask&=base[b];
        r.stamp=generation;r.stop=mask;
        if(mask.first()<0)g.reserved.add(u);
    };
    a.f[34].each([&](int i){
        if(a.ends(i))return;
        const auto&s=seg[i];
        if(a.room(i))for(int j=1;j<5;j++)if(!a.z[s.p[j]])g.reserved.add(s.p[j]);
        for(int u:s.p)if(!a.z[u]&&!g.reserved.get(u))
            for(int b:s.p)if(!a.z[b]&&u!=b){
                Points m;m.add(a.gap[i]^u^b);limit(u,b,m);
            }
    });
    a.f[33].each([&](int i){
        if(!a.room(i))return;
        const auto&s=seg[i];
        int empty[3],n=0;
        for(int j=1;j<5;j++)if(!a.z[s.p[j]])empty[n++]=s.p[j];
        for(int j=0;j<3;j++){
            Points m;m.add(s.p[0]);m.add(s.b);m.add(empty[j]);
            int u=empty[(j+1)%3],b=empty[(j+2)%3];
            limit(u,b,m);limit(b,u,m);
        }
    });
    return true;
}
// At an actual White turn, if every open-four setup is stopped by one
// empty point, the two-turn test settles the child without any ranking.
inline int cheap_block(const Pos&a){
    Points keep=a.free;
    a.f[35].each([&](int i){
        int x;
        if(a.open(i,x)){
            Points d;d.add(x);d.add(seg[i].p[0]);d.add(seg[i].b);
            keep&=d;
        }
    });
    return keep.first();
}
}

// Verification of a complete strategy, independent of search and its hints.
// Only board_play() and board_init() are shared with the search engine.
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdlib>
#include <vector>
extern "C" {
#include "../../v73/rules.h"
}
namespace {
constexpr int N=225;
bool area(const Board& s,int p) {
    if(s.count==0) return p==112;
    for(int k=0;k<N;++k) if(s.stones[k]){
        int x=abs(k%15-p%15),y=abs(k/15-p/15);
        if((x<=3&&y<=3)||(std::max(x,y)==4&&(x*y==0||x==y)))return true;
    }
    return false;
}
// Independent geometry. One empty in a five-cell window completes it.
// Exclude longer runs only for Black and deduplicate overlapping windows.
struct Window {int cells[5],before,after;};
std::vector<Window> lines(){
    std::vector<Window> spans;
    for(int m=0;m<N;m++)for(auto direction:{std::pair<int,int>{1,0},{0,1},{1,-1},{1,1}}){
        int dx=direction.first,dy=direction.second;
        auto point=[&](int i){
            int x=m%15+dx*i,y=m/15+dy*i;
            return x<0||y<0||x>=15||y>=15 ? -1:15*y+x;
        };
        if(point(4)<0)continue;
        Window l;
        for(int i=0;i<5;i++)l.cells[i]=point(i);
        l.before=point(-1);l.after=point(5);
        spans.push_back(l);
    }
    return spans;
}
const auto spans=lines();
bool completions(const Board& s,uint8_t* mask) {
    for(const auto& l:spans){
        int m=-1,side=0;
        bool ok=true;
        for(int p:l.cells){
            int who=s.stones[p];
            if(!who){
                if(m!=-1){ok=false;break;}
                m=p;
            } else if(side && who!=side){ok=false;break;}
            else side=who;
        }
        if(!ok||m<0)continue;
        if(side==WHITE)return false;
        if((l.before<0||s.stones[l.before]!=BLACK)&&(l.after<0||s.stones[l.after]!=BLACK))mask[m]=1;
    }
    return true;
}
struct Row { const int* v;int len; };
struct Replay75 {
    std::vector<Row> rows;
    std::vector<bool> seen;
    uint64_t nodes=0,white=0,passes=0,implicit=0,forced=0,full=0;
    bool check(Board a,int index,int limit) {
        if(limit<1||a.next!=BLACK||a.reason)return false;
        seen[index]=true;
        ++nodes;
        auto [v,m]=rows[index];
        int b=v[0],d=v[1],f=v[2];
        if(d>limit || !area(a,b) || !board_play(&a,b))return false;
        if(a.reason) return a.reason==FIVE && a.winner==BLACK && f==-2 && d==1;
        if(f==-2||d<3)return false;
        // Count every immediate win from the actual position. No claims about
        // end points or forced replies supplied by the generator are trusted.
        uint8_t mask[N]={};
        if(!completions(a,mask))return false;
        int wins=0,end=-1;
        for(int p=0;p<N;++p)if(mask[p]){
            Board q=a;q.next=BLACK;
            if(!area(q,p)||!board_play(&q,p)||q.reason!=FIVE||q.winner!=BLACK)return false;
            ++wins;end=p;
        }
        // An extra white stone cannot alter an exact black run except by
        // occupying its completion. All non-blocks therefore lose in one.
        int choices=N-a.count+1;white+=choices;++passes;
        if(wins>=2){
            implicit+=choices;
            return f==-1 && d==3;
        }
        if(wins==1){
            implicit+=choices-1;++forced;
            return f==end && board_play(&a,end) && !a.reason &&
                   d==2+rows[v[3]].v[1] && check(a,v[3],d-2);
        }
        if(f!=-3)return false;
        ++full;
        // Use the default for pass and all unlisted empty cells, rechecking
        // every resulting board even if many use the same strategy row.
        int j=4,worst=0;
        for(int w=0;w<=N;++w){
            if(w<N&&a.stones[w])continue;
            int child=v[3];
            if(j<m && v[j]==w){child=v[j+1];j+=2;}
            Board q=a;
            if(w==N)q.next=BLACK;
            else if(!board_play(&q,w)||q.reason)return false;
            if(!check(q,child,d-2))return false;
            worst=std::max(worst,rows[child].v[1]);
        }
        return j==m && d==worst+2;
    }
    bool load(const int* v,int n) {
        for(int j=0;j<n;){
            int m=v[j++];if(m<3 ||m>4+2*N||m>n-j)return false;
            const int* r=v+j;j+=m;
            if(r[0]<0 || r[0]>=N || r[1]<1 || r[1]>19 || !(r[1]&1) || r[2]< -3 || r[2]>=N)return false;
            const auto valid=[&](int k){return k>=0&&size_t(k)<rows.size();};
            if(r[2]==-2||r[2]==-1){
                if(m!=3)return false;
            } else {
                if(m<4 || m%2 || !valid(r[3]) || (r[2]>=0 && m!=4))return false;
                for(int l=4;l<m;l+=2)if(r[l]<0||r[l]>=N || (l>4&&r[l]<=r[l-2])
                    || !valid(r[l+1])||r[l+1]==r[3])return false;
            }
            rows.push_back({r,m});
        }
        seen.resize(rows.size(),false);
        return !rows.empty();
    }
};
}
extern "C" int replay75(const uint8_t* moves,int n,int bound,int lock,const int* data,int size,uint64_t* counters){
    if(n<2||n>34||n%2||bound<=0||bound>19||lock< -1||lock>=N)return 0;
    Board a;board_init(&a);
    for(int j=0;j<n;j++){
        int p=moves[j];
        if(p>=N || (a.next==BLACK&&!area(a,p)) || !board_play(&a,p) || a.reason)return 0;
    }
    try{
        Replay75 r;
        if(!r.load(data,size) || (lock!=-1&&r.rows.back().v[0]!=lock))return 0;
        if(!r.check(a,int(r.rows.size())-1,std::min(35-n,bound)))return 0;
        for(bool used:r.seen)if(!used)return 0;
        counters[0]=r.nodes;counters[1]=r.white;counters[2]=r.passes;
        counters[3]=r.implicit;counters[4]=r.forced;counters[5]=r.full;
        return 1;
    }catch(...){return 0;}
}

// Separate reader for the canonical strategy bytes. No candidate ordering,
// threat templates, symmetric positions, table hits or heuristic scores.
#include <cstdlib>
#include <algorithm>
#include <cstdint>
#include <string_view>
extern "C" {
#include "rules.h"
}
namespace {
struct Invalid{};
void need(bool b){if(!b)throw Invalid{};}
struct Reader {
    std::string_view input;
    int nodes=0,white=0;
    void take(std::string_view s){
        need(input.substr(0,s.size())==s);
        input.remove_prefix(s.size());
    }
    bool is(char c)const{return !input.empty()&&input.front()==c;}
    int number(){
        bool minus=is('-');if(minus)input.remove_prefix(1);
        int v=0,n=0;
        while(!input.empty() && input[0]>='0' && input[0]<='9'){
            need(++n<=3 && (n==1 || v>0));
            v=v*10+input[0]-'0';input.remove_prefix(1);
        }
        need(n && (!minus || v));return minus?-v:v;
    }
    bool area(const Board& a,int b){
        for(int p=0;p<225;++p)if(a.stones[p]){
            int x=std::abs(b%15-p%15),y=std::abs(b/15-p/15);
            int r=std::max(x,y);
            if(r<=3 || (r==4 && (x==y || !x || !y)))return true;
        }
        return false;
    }
    int walk(Board a,int left,int prescribed=-1){
        need(left>0 && a.next==BLACK && !a.reason);
        take("{\"b\":");int b=number();take(",\"d\":");int d=number();
        take(",\"f\":");int f=number();take(",\"w\":{");
        need(b>=0 && b<225 && (prescribed==-1 || b==prescribed) && area(a,b));
        need(d>=1 && (d&1) && d<=left && f>=-3 && f<225);
        need(board_play(&a,b));++nodes;
        bool finished=a.reason==FIVE && a.winner==BLACK;
        need(finished ? f==-2 && d==1 : !a.reason && f!=-2 && d>=3);
        uint8_t ends[225]={};int nends=0;
        if(!finished){
            winning_points(a.stones,BLACK,ends);
            for(int x=0;x<225;++x)if(ends[x]){
                Board v=a;v.next=BLACK;
                need(area(a,x) && board_play(&v,x) && v.reason==FIVE && v.winner==BLACK);
                ++nends;
            }
            need((f==-3 && !nends) || (f==-1 && nends>=2) || (f>=0 && nends==1 && ends[f]));
            white+=226-a.count;
            // For implicit replies, a White move may occupy only one empty
            // endpoint. It cannot change a Black run already on the board.
            // This implication is valid only if White has no winning move.
            if(f!=-3){
                uint8_t counter[225];winning_points(a.stones,WHITE,counter);
                for(uint8_t x:counter)need(!x);
            }
        }
        bool seen[226]={};int children=0,dist=finished?1:3;
        if(!is('}'))for(;;){
            take("\"");int w=number();take("\":");
            need(!finished && w>=0 && w<=225 && !seen[w] && (f==-3 || f==w));
            seen[w]=true;++children;
            Board q=a;
            if(w==225)q.next=BLACK;
            else need(board_play(&q,w) && !q.reason);
            dist=std::max(dist,2+walk(q,left-2));
            if(!is(','))break;
            take(",");
        }
        need(children==(f==-3 ? 226-a.count : f>=0 ? 1:0) && d==dist);
        take("},\"wins\":[");
        for(int x=0;x<225;++x)if(ends[x]){
            need(number()==x);if(--nends)take(",");
        }
        take("]}");
        return dist;
    }
};
}
extern "C" int check73(const uint8_t* p,int n,int limit,int root,int distance,
                       const char* witness,int length,int* counts){
    try{
        need(p && n>=2 && n<=34 && !(n&1) && limit>=1 && limit<=10);
        need(witness && length>0 && root>=0 && root<225 && counts);
        Board a;board_init(&a);
        for(int i=0;i<n;++i)need(board_play(&a,p[i]) && !a.reason);
        Reader parser{std::string_view(witness,size_t(length))};
        need(parser.walk(a,std::min(35-n,limit),root)==distance && parser.input.empty());
        counts[0]=parser.nodes;counts[1]=parser.white;
        return 1;
    }catch(...){return 0;}
}

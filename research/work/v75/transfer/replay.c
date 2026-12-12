/* Independent replay. Check each claimed replacement from fresh initial stones.
 * A forcing cut is allowed only when no White placement can end the game and
 * the advertised exact-five endpoint(s) are legal on the actual board. */
#include "rules.h"
#include <stdint.h>
#include <stdlib.h>
enum {N = 225, PASS = 225, WIDTH=229};
typedef struct { const int *v; int count; int64_t *stats; } Tree;
static int zone(const Board *a,int b) {
    for(int i=0;i<N;i++) if(a->stones[i]) {
        int x=abs(b%15-i%15),y=abs(b/15-i/15);
        if((x<=3 && y<=3) || (x<=4 && y<=4 && (!x || !y || x==y))) return 1;
    }
    return 0;
}
static int exact(const Board *a,int b) {
    /* An exact five is legal by precedence, and necessarily in area because
     * one neighbour already has a black stone. */
    return b>=0 && b<N && !a->stones[b] && line_wins(a->stones,b,BLACK);
}
static int threatened(const Board *a,int last) {
    if(last<0) {
        uint8_t mask[N];
        winning_points(a->stones,WHITE,mask);
        for(int i=0;i<N;i++) if(mask[i]) return 1;
        return 0;
    }
    if(last==PASS) return 0;
    /* The previous Black step ruled out every immediate White win.
     * A new White threat must contain the last White placement. Count its
     * contiguous run, plus the continuation beyond either free endpoint. */
    const int dx[]={1,0,1,1},dy[]={0,1,1,-1};
    for(int k=0;k<4;k++){
        int run=1,after=-1;
        for(int sign=-1;sign<=1;sign+=2){
            int u=sign*dx[k],v=sign*dy[k],x=last%15+u,y=last/15+v,n=0;
            while((unsigned)x<15 && (unsigned)y<15 && a->stones[x+y*15]==WHITE){
                run++;x+=u;y+=v;
            }
            if((unsigned)x>=15 || (unsigned)y>=15 || a->stones[x+y*15])continue;
            x+=u;y+=v;
            while((unsigned)x<15 && (unsigned)y<15 && a->stones[x+y*15]==WHITE){
                n++;x+=u;y+=v;
            }
            if(n>after)after=n;
        }
        if(after>=0 && run+after>=4)return 1;
    }
    return 0;
}
static int step(Tree t,Board a,int id,int left,int last) {
    if(id<0 || id>=t.count || left<1 || a.reason || a.next!=BLACK) return 0;
    const int *r=t.v+(size_t)id*WIDTH;
    int b=r[0],d=r[1],f=r[2];
    if(d<1 || d>left || b<0 || b>=N || !zone(&a,b) || !board_play(&a,b)) return 0;
    t.stats[0]++;
    if(a.reason) return a.reason==FIVE && a.winner==BLACK && f==-2 && d==1;
    if(d<3 || f==-2) return 0;
    t.stats[1]+=N-a.count+1;
    if(threatened(&a,last))return 0;
    if(f!=-3){
        /* The pass and every non-block still allow an exact-five finish.
         * White cannot increase a black line length or create a black foul
         * on an already winning point because exact five has precedence. */
        if(f==-1){
            int n=0;
            if(r[3]>=2) {
                if(r[3]>=N)return 0;
                for(int i=0;i<r[3];i++)if(exact(&a,r[4+i])) n++;
            } else {
                for(int i=0;i<N;i++)if(r[i+3] && exact(&a,i)) n++;
            }
            return n>=2 && d==3;
        }
        if(f<0 || f>=N || !exact(&a,f) || !board_play(&a,f) || a.reason) return 0;
        return step(t,a,r[f+3],d-2,f);
    }
    t.stats[2]++;
    for(int w=0;w<=N;w++){
        if(w<N && a.stones[w]) continue;
        Board after=a;
        if(w==PASS) after.next=BLACK;
        else if(!board_play(&after,w) || after.reason) return 0;
        if(!step(t,after,r[w+3],d-2,w)) return 0;
    }
    return 1;
}
/* Returns 1 for a completed evaluation, negative for malformed input. */
int replay75(const uint8_t *p,int n,const int *rows,int count,int maxd,
        const uint8_t *candidates,int k,uint8_t *result,int64_t *stats){
    if(n<1 || n>33 || !(n&1) || count<1 || maxd<1 || maxd>19 || k<0 || k>N) return -1;
    Board a;board_init(&a);
    for(int j=0;j<n;j++){
        if(j && !(j&1) && !zone(&a,p[j])) return -2;
        if(!board_play(&a,p[j]) || a.reason) return -3;
    }
    if(a.next!=WHITE) return -4;
    Tree t={rows,count,stats};
    if(maxd>34-n) maxd=34-n;
    for(int i=0;i<k;i++){
        Board q=a;int e=candidates[i];
        if(!board_play(&q,e)) return -5;
        result[i]=!q.reason && step(t,q,count-1,maxd,-1);
    }
    return 1;
}

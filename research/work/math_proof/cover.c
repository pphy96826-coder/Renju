/* Positive certificates only. No width, odds, or source ordering consulted by prove(). */
#include "rules.h"
#include <string.h>
enum { CELLS=225, NONE=255, OVER=254, STRIDE=20 };
static int near(const Board *s,int b) {
    for(int m=0;m<CELLS;m++) if(s->stones[m]){
        int x=b%15-m%15,y=b/15-m/15;
        if(x<0)x=-x;
        if(y<0)y=-y;
        if((x<=3 && y<=3) || (x<=4 && y<=4 && (!x || !y || x==y)))return 1;
    }
    return 0;
}
static int ends(const Board *s,int side,int *last){
    uint8_t mask[CELLS];
    winning_points(s->stones,side,mask);
    int count=0;
    for(int i=0;i<CELLS;i++)if(mask[i]){count++;*last=i;}
    return count;
}
/* Return worst actual distance in plies for a fixed Black attack vector.
   The only White child needing recursion after a four is its sole blocker. */
static int prove(Board s,const uint8_t *attacks,int h){
    for(int i=0;i<STRIDE && 2*i+1<=h;i++){
        int b=attacks[i],block=NONE,t;
        if(b>=CELLS || !near(&s,b) || !board_play(&s,b))return 0;
        if(s.reason)return s.reason==FIVE && s.winner==BLACK?2*i+1:0;
        if(2*i+3>h)return 0;
        int n=ends(&s,BLACK,&block);
        if(n==0 || ends(&s,WHITE,&t))return 0;
        if(n>1)return 2*i+3;
        if(!board_play(&s,block) || s.reason)return 0;
    }
    return 0;
}
int scan(const uint8_t *path,int n,const uint8_t *pool,int lines,uint8_t *witness,uint8_t *depth,uint8_t *area){
    if(n<1 || n%2==0 || n>33 || lines<0 || lines>8)return 0;
    Board s; board_init(&s);
    for(int i=0;i<n;i++)if(!board_play(&s,path[i]) || s.reason)return 0;
    for(int w=0;w<=CELLS;w++){
        witness[w]=NONE;depth[w]=0;area[w]=0;
        Board v=s;
        if(w==CELLS)v.next=BLACK;
        else{
            if(v.stones[w]){witness[w]=OVER;continue;}
            area[w]=near(&s,w);
            if(!board_play(&v,w) || v.reason)continue;
        }
        for(int j=0;j<lines;j++){
            int d=prove(v,pool+j*STRIDE,35-n-1);
            if(d && (!depth[w] || d<depth[w])){
                depth[w]=d;witness[w]=j;
                if(d==1)break;
            }
        }
    }
    return 1;
}

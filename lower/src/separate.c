// SPDX-License-Identifier: GPL-3.0-only
// A second referee for the two explicitly stated interpretations of threes.
// Default: require two extending threes for each individual test in §3.4.
// -DJOINT_TESTS requires witnesses passing both tests simultaneously.
// The distinction is local and is applied recursively, including on extensions
// which already make an overline or two different fours.
#include "rules.h"
#include <string.h>

enum { LINE = 1, FOUR = 2, THREE = 4, EXACT = 8, BORDER = 3 };
static const int dx[]={1,0,1,1}, dy[]={0,1,1,-1};

static int at(int p, int d, int s) {
    int u=p%15+s*dx[d], v=p/15+s*dy[d];
    return (unsigned)u<15 && (unsigned)v<15 ? 15*v+u : -1;
}
static void record(int set[2],int tag) {
    if(set[0]<0)set[0]=tag;
    else if(tag!=set[0])set[1]=tag;
}
static int mark(uint8_t *a, int p) {
    int flags=0, f[2]={-1,-1}, first[2]={-1,-1}, second[2]={-1,-1};
    struct extension {int tag,place;} e[16];
    int count=0;
    for(int d=0;d<4;d++) {
        int s[11];
        for(int j=0;j<11;j++){
            int b=at(p,d,j-5);
            s[j]=b<0?BORDER:a[b];
        }
        int lo=5,hi=5;
        while(lo>0&&s[lo-1]==BLACK)--lo;
        while(hi<10&&s[hi+1]==BLACK)++hi;
        if(hi-lo==4)return EXACT;
        if(hi-lo>4)flags|=LINE;
        for(int n=4;n<=5;n++)for(int start=6-n;start<=5;start++){
            int end=start+n;
            if(n==4){
                if(s[start-1] || s[end] || s[start-2]==BLACK || s[end+1]==BLACK)continue;
            }else if(s[start-1]==BLACK || s[end]==BLACK)continue;
            // A line and its stone mask identify a group even if several
            // extensions or completions of that group are possible.
            int mask=d<<11, free=-1,blacks=0;
            for(int i=start;i<end;i++){
                if(s[i]==BLACK){++blacks;mask|=1<<i;}
                if(!s[i])free=i;
            }
            if(blacks!=n-1 || free==-1)continue;
            if(n==5)record(f,mask);
            else e[count++]=(struct extension){mask,at(p,d,free-5)};
        }
    }
    if(f[1]>=0)flags|=FOUR;
    int different=0;
    for(int j=1;j<count;j++)different|=e[j].tag!=e[0].tag;
    if(!different)return flags;
    for(int j=0;j<count;j++) {
        int q=e[j].place;
        a[q]=BLACK;
        int r=mark(a,q);
        a[q]=EMPTY;
        if(r&EXACT)continue;
#ifdef JOINT_TESTS
        if(!r){record(first,e[j].tag);record(second,e[j].tag);}
#else
        if(!(r&(LINE|FOUR)))record(first,e[j].tag);
        if(!(r&THREE))record(second,e[j].tag);
#endif
        if(first[1]>=0&&second[1]>=0)return flags|THREE;
    }
    return flags;
}
int point_foul(const uint8_t *a,int p) {
    if((unsigned)p>=RENJU_CELLS || a[p])return 0;
    uint8_t copy[RENJU_CELLS];
    memcpy(copy,a,sizeof(copy));copy[p]=BLACK;
    int r=mark(copy,p);
    return (r&(LINE|FOUR|THREE))!=0;
}
void foul_map(const uint8_t *a,uint8_t *mask) {
    for(int p=0;p<RENJU_CELLS;p++)mask[p]=(uint8_t)point_foul(a,p);
}

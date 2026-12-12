#if !defined(_WIN32) && !defined(_POSIX_C_SOURCE)
#define _POSIX_C_SOURCE 200809L
#endif
#include "rules.h"
#include <ctype.h>
#include <stdio.h>
#include <string.h>
#include <time.h>

void board_init(Board *b) {
    memset(b,0,sizeof(*b));
    b->next=BLACK;
    b->last=-1;
}

int line_wins(const uint8_t *stones,int point,int side) {
    static const int dx[4]={1,0,1,1}, dy[4]={0,1,1,-1};
    if(point<0 || point>=RENJU_CELLS) return 0;
    for(int d=0; d<4; ++d) {
        int n=1;
        for(int sign=-1; sign<=1; sign+=2) {
            int x=point%15+sign*dx[d], y=point/15+sign*dy[d];
            while(x>=0 && x<15 && y>=0 && y<15 && stones[y*15+x]==side) {
                ++n;
                x+=sign*dx[d];
                y+=sign*dy[d];
            }
        }
        if(n==5 || (side==WHITE && n>5)) return 1;
    }
    return 0;
}

static void mark_fives(const uint8_t *stones,int side,uint8_t *mask,
                       int start,int step,int length) {
    if(length<5) return;
    uint32_t bits=0;
    for(int i=0,p=start; i<length; ++i,p+=step)
        bits|=(uint32_t)(stones[p]==side)<<i;
    const uint32_t a=bits, b=a>>1, c=a>>2, d=a>>3, e=a>>4;
    const uint32_t starts=(1u<<(length-4))-1;
    uint32_t hits=(((b&c&d&e)&starts) |
        (((a&c&d&e)&starts)<<1) |
        (((a&b&d&e)&starts)<<2) |
        (((a&b&c&e)&starts)<<3) |
        (((a&b&c&d)&starts)<<4)) & ~bits;
    if(!hits) return;
    for(int i=0,p=start; i<length; ++i,p+=step) {
        if((hits&(1u<<i)) && !stones[p] && (side==WHITE || line_wins(stones,p,side)))
            mask[p]=1;
    }
}

void winning_points(const uint8_t *stones,int side,uint8_t *mask) {
    memset(mask,0,RENJU_CELLS);
    for(int i=0; i<RENJU_SIZE; ++i) {
        mark_fives(stones,side,mask,15*i,1,15);
        mark_fives(stones,side,mask,i,15,15);
        mark_fives(stones,side,mask,i,16,15-i);
        mark_fives(stones,side,mask,i,14,i+1);
        if(i) {
            mark_fives(stones,side,mask,15*i,16,15-i);
            mark_fives(stones,side,mask,15*i+14,14,15-i);
        }
    }
}

int board_play(Board *b,int point) {
    if(b->reason || point<0 || point>=RENJU_CELLS || b->stones[point] ||
       (b->count==0 && point!=RENJU_CENTER)) return 0;
    int side=b->next;
    int five=line_wins(b->stones,point,side);
    int foul=side==BLACK && !five && point_foul(b->stones,point);
    b->stones[point]=(uint8_t)side;
    b->last=point;
    b->next=3-side;
    ++b->count;
    if(five) { b->winner=side; b->reason=FIVE; }
    else if(foul) { b->winner=WHITE; b->reason=FOUL; }
    else if(b->count==RENJU_CELLS) { b->winner=DRAW; b->reason=FULL; }
    return 1;
}

int legal_book(int point,int side,const void *context) {
    const uint8_t *stones=context;
    return point>=0 && point<RENJU_CELLS && !stones[point] &&
        (side!=BLACK || !point_foul(stones,point));
}

int coordinate(const char *str,int gtp) {
    static const char cols[]="ABCDEFGHJKLMNOP";
    while(isspace((unsigned char)*str)) ++str;
    int c=toupper((unsigned char)*str++);
    if(c<'A' || c>'P') return -1;
    const char *where=gtp ? strchr(cols,c) : NULL;
    int x=gtp ? (where ? (int)(where-cols) : -1) : c-'A';
    if(x<0 || x>=15 || !isdigit((unsigned char)*str)) return -1;
    int y=*str++-'0';
    if(isdigit((unsigned char)*str)) y=10*y+*str++-'0';
    while(isspace((unsigned char)*str)) ++str;
    if(*str || y<1 || y>15) return -1;
    return (15-y)*15+x;
}

void format_point(int point,int gtp,char out[8]) {
    static const char cols[]="ABCDEFGHJKLMNOP";
    if(point<0 || point>=225) {
        memcpy(out,"--",3);
        return;
    }
    snprintf(out,8,"%c%d",gtp ? cols[point%15] : 'A'+point%15,15-point/15);
}

double wall_seconds(void) {
    struct timespec now;
#ifdef CLOCK_MONOTONIC
    if(clock_gettime(CLOCK_MONOTONIC,&now)==0)
        return (double)now.tv_sec+1e-9*(double)now.tv_nsec;
#endif
    if(timespec_get(&now,TIME_UTC)==TIME_UTC)
        return (double)now.tv_sec+1e-9*(double)now.tv_nsec;
    return (double)clock()/CLOCKS_PER_SEC;
}

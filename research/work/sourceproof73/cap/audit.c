// SPDX-License-Identifier: GPL-3.0-only
// Explain the referee's FOUL mark. The result is a mask because a move
// can produce more than one forbidden pattern. A line boundary never counts
// as an empty point. Count distinct sets, not the number of winning ends.
#include "rules.h"
#include "forbidden.c"

int explain(const Board *b, int p) {
    if ((unsigned)p >= RENJU_CELLS || b->next != BLACK || b->stones[p]) return 0;
    uint8_t board[RENJU_CELLS];
    memcpy(board, b->stones, sizeof board);
    board[p] = BLACK;
    if (inspect(board,p) != BANNED) return 0;
    int flags=0, four=-1, three=-1;
    for (int d=0; d<4; ++d) {
        uint8_t s[11];
        for (int i=0; i<11; ++i) {
            int q=offset(p,d,i-MID);
            s[i]=q<0 ? BORDER : board[q];
        }
        int l=MID, h=MID;
        while (l>0 && s[l-1]==BLACK) --l;
        while (h<10 && s[h+1]==BLACK) ++h;
        if (h-l>=5) flags|=1;
        for (int i=1; i<=5; ++i) {
            int key;
            if (s[i-1]==BLACK || s[i+5]==BLACK || one_hole(s,i,5,&key)<0) continue;
            key|=d<<11;
            if (four>=0 && key!=four) flags|=2;
            four=key;
        }
        for (int i=2; i<=5; ++i) {
            int key;
            if (s[i-1]!=EMPTY || s[i+4]!=EMPTY || s[i-2]==BLACK || s[i+5]==BLACK) continue;
            int gap=one_hole(s,i,4,&key);
            if (gap<0) continue;
            int q=offset(p,d,gap-MID);
            board[q]=BLACK;
            enum outcome out=inspect(board,q);
            board[q]=EMPTY;
            if (out!=SAFE) continue;
            key|=d<<11;
            if (three>=0 && key!=three) flags|=4;
            three=key;
        }
    }
    return flags;
}

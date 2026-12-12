// SPDX-License-Identifier: GPL-3.0-only
// Line-window implementation of the project's set referee (math_proof/reference.py).
// The candidate stone belongs to every pattern we count. On one line the
// identifying key of a four or three is the SET of black stones. Alternative
// open ends and different extensions of one set do not create a second threat.
#include "rules.h"
#include <string.h>

enum outcome { SAFE, EXACT_FIVE, BANNED };
enum { BORDER = 3, MID = 5 };
static const int vx[4] = {1,0,1,1}, vy[4] = {0,1,1,-1};
static int offset(int p, int d, int i) {
    int x = p % 15 + vx[d]*i, y = p / 15 + vy[d]*i;
    return (unsigned)x < 15 && (unsigned)y < 15 ? y*15+x : -1;
}

// Return the unique empty cell of the window and encode its black set.
static int one_hole(const uint8_t *line, int from, int size, int *key) {
    int hole = -1, mask = 0;
    for (int i=from; i<from+size; ++i) {
        if (line[i]==BLACK) mask |= 1<<i;
        else if (line[i]!=EMPTY || hole>=0) return -1;
        else hole = i;
    }
    *key = mask;
    return hole;
}

// Each recursive extension places an additional black stone. A recursive
// return of EXACT_FIVE ends the game, so it is never a valid open-four extension.
static enum outcome inspect(uint8_t *board, int p) {
    uint8_t lines[4][11];
    int long_line=0;
    for (int d=0; d<4; ++d) {
        uint8_t *s=lines[d];
        for (int j=0; j<11; ++j) {
            int q=offset(p,d,j-MID);
            s[j]=q<0 ? BORDER : board[q];
        }
        int i=MID, j=MID;
        while (i>0 && s[i-1]==BLACK) --i;
        while (j<10 && s[j+1]==BLACK) ++j;
        if (j-i==4) return EXACT_FIVE;
        long_line |= j-i>4;
    }
    if (long_line) return BANNED;
    int first_four=-1, first_three=-1;
    struct trial { int key, gap; } trials[16];
    int count=0, any_distinct=0;
    for (int d=0; d<4; ++d) {
        const uint8_t *s=lines[d];
        for (int i=1; i<=5; ++i) {
            if (s[i-1]==BLACK || s[i+5]==BLACK) continue;
            int key;
            if (one_hole(s,i,5,&key)<0) continue;
            key |= d<<11;
            if (first_four!=-1 && first_four!=key) return BANNED;
            first_four=key;
        }
        for (int i=2; i<=5; ++i) {
            if (s[i-1]!=EMPTY || s[i+4]!=EMPTY || s[i-2]==BLACK || s[i+5]==BLACK) continue;
            int key;
            int hole=one_hole(s,i,4,&key);
            if (hole<0) continue;
            key |= d<<11;
            any_distinct |= count>0 && trials[0].key!=key;
            trials[count++]=(struct trial){key,offset(p,d,hole-MID)};
        }
    }
    if (!any_distinct) return SAFE;
    for (int i=0; i<count; ++i) {
        const int key=trials[i].key, q=trials[i].gap;
        if (key==first_three) continue;
        board[q]=BLACK;
        enum outcome child=inspect(board,q);
        board[q]=EMPTY;
        if (child==SAFE) {
            if (first_three!=-1) return BANNED;
            first_three=key;
        }
    }
    return SAFE;
}

int point_foul(const uint8_t *stones, int point) {
    if ((unsigned)point>=RENJU_CELLS || stones[point]!=EMPTY) return 0;
    uint8_t copy[RENJU_CELLS];
    memcpy(copy,stones,sizeof copy);
    copy[point]=BLACK;
    return inspect(copy,point)==BANNED;
}
void foul_map(const uint8_t *stones, uint8_t *mask) {
    for (int p=0; p<RENJU_CELLS; ++p) mask[p]=(uint8_t)point_foul(stones,p);
}

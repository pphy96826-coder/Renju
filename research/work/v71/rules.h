#ifndef RENJU_RULES_H
#define RENJU_RULES_H
#include <stdint.h>

enum { RENJU_SIZE=15, RENJU_CELLS=225, RENJU_CENTER=112 };
enum { EMPTY=0, BLACK=1, WHITE=2, DRAW=3 };
enum { ACTIVE=0, FIVE, FOUL, FULL, TIMEOUT };
typedef struct {
    uint8_t stones[RENJU_CELLS];
    int count, next, last, winner, reason;
} Board;

void board_init(Board *b);
int board_play(Board *b, int point);
int line_wins(const uint8_t *stones, int point, int side);
void winning_points(const uint8_t *stones, int side, uint8_t *mask);
int point_foul(const uint8_t *stones, int point);
void foul_map(const uint8_t *stones, uint8_t *mask);
int legal_book(int point, int side, const void *context);
int coordinate(const char *str, int gtp);
void format_point(int point, int gtp, char out[8]);
double wall_seconds(void);
#endif

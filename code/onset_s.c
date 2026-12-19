/*
 * onset_s.c -- sampler for the board-size sweep.
 *
 * Draws a random colouring of a W x H board at density p (each cell black with
 * probability p, independently), runs the ant until the highway certificate of
 * CONVENTIONS.md holds or the step budget runs out, and prints the onset.
 *
 * Two ways of deciding a cell's colour, and the difference is stated in every
 * table that uses this program:
 *   finite  the board is drawn explicitly, cell by cell, and stored sparsely
 *           (only black cells are inserted). Used while W*H <= --explicit-max.
 *   hash    no board is stored at all: an untouched cell's colour is decided by
 *           hashing (sample salt, x, y), so the board is a finite board in
 *           distribution but its edge is never reached and never materialised.
 *           Used for the large boards, where a board of 10^10 cells cannot be
 *           drawn. This is the method the paper's own infinite-cloud runs used.
 *
 * Usage:
 *   onset_s <W> <H> <density_pct> <nsample> <seed> <cap> <period> <mode>
 *           [explicit-max] [rule]
 *   mode: finite | hash
 * Output, one line per sample:
 *   sample <i> onset <s> status <st> steps <n> extent <e>
 * and a final summary line with the count settled, capped, non-travelling.
 */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>

#define HSIZE (1u << 22)
#define HMASK (HSIZE - 1)
#define EMPTY 0x7FFFFFFFFFFFFFFFLL
#define NPERIODS 20
#define MARGIN 20

static const int DX[4] = {0, 1, 0, -1};
static const int DY[4] = {1, 0, -1, 0};

static int64_t *hkey;
static uint8_t *hcol;
static int32_t *hused;
static long nhused;
static uint8_t *tbits;
static int32_t *px, *py;
static int NCOL = 2, TURNT[8] = {1, 3};
static int64_t CAP;
static int PERIOD;
static uint64_t SALT;

static inline long hslot(int32_t x, int32_t y)
{
    uint64_t k = ((uint64_t)(uint32_t)x << 32) | (uint32_t)y;
    uint64_t h = k * 0x9E3779B97F4A7C15ULL;
    long i = (long)(h >> 40) & (long)HMASK;
    while (hkey[i] != EMPTY && hkey[i] != (int64_t)k) i = (i + 1) & (long)HMASK;
    return i;
}

static inline uint64_t mix64(uint64_t z)
{
    z += 0x9E3779B97F4A7C15ULL;
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL;
    return z ^ (z >> 31);
}

/* black with probability pct/100, decided by hashing the coordinates */
static inline int hash_black(int32_t x, int32_t y, int pct)
{
    uint64_t k = ((uint64_t)(uint32_t)x << 32) | (uint32_t)y;
    uint64_t h = mix64(k ^ SALT);
    return (int)((h >> 11) % 100) < pct;
}

static inline int bitat(int64_t n) { return (tbits[n >> 3] >> (n & 7)) & 1; }
static inline void bitset(int64_t n, int v)
{
    if (v) tbits[n >> 3] |= (uint8_t)(1u << (n & 7));
    else tbits[n >> 3] &= (uint8_t)~(1u << (n & 7));
}

typedef struct { int status; int64_t s, steps; int dispx, dispy; } res_t;

static res_t run_board(int W, int H, int pct, int mode, int64_t explicit_max, uint64_t sample_seed)
{
    SALT = sample_seed;
    for (long i = 0; i < nhused; i++) hkey[hused[i]] = EMPTY;
    nhused = 0;
    memset(tbits, 0, (size_t)((CAP >> 3) + 2));
    int xmin = -(W / 2), ymin = -(H / 2);
    if (mode == 0) {                      /* finite: draw the board */
        for (int j = 0; j < H; j++) {
            for (int i = 0; i < W; i++) {
                uint64_t k = ((uint64_t)(uint32_t)(xmin + i) << 32) | (uint32_t)(ymin + j);
                if (mix64(k ^ sample_seed) % 100 < (uint64_t)pct) {
                    long s = hslot(xmin + i, ymin + j);
                    hkey[s] = (int64_t)k;
                    hcol[s] = 1;
                    hused[nhused++] = (int32_t)s;
                }
            }
        }
    }
    int x = 0, y = 0, dir = 0;
    int64_t n = 0, L = 0, ext = 0;
    int status = 1, dispx = 0, dispy = 0;
    int64_t certlen = (NPERIODS + 1) * PERIOD;
    /* running box of modified cells, and a ring of boxes/positions PERIOD back */
    int bx0 = 0, bx1 = 0, by0 = 0, by1 = 0;
    static int32_t *rb0, *rb1, *rc0, *rc1;
    static int rb_alloc = 0;
    int RS = 1; while (RS < PERIOD + 2) RS <<= 1;
    if (!rb_alloc) {
        rb0 = malloc(sizeof(int32_t) * 8192); rb1 = malloc(sizeof(int32_t) * 8192);
        rc0 = malloc(sizeof(int32_t) * 8192); rc1 = malloc(sizeof(int32_t) * 8192);
        rb_alloc = 8192;
    }
    if (RS > rb_alloc) { fprintf(stderr, "period too large\n"); exit(2); }
    int mask = RS - 1;
    int sb0 = 0, sb1 = 0, sc0 = 0, sc1 = 0;
    px[0] = 0; py[0] = 0;
    rb0[0] = rb1[0] = rc0[0] = rc1[0] = 0;
    while (n < CAP) {
        n++;
        long s = hslot(x, y);
        int col;
        if (hkey[s] == EMPTY) col = (mode == 1) ? hash_black(x, y, pct) : 0;
        else col = hcol[s];
        int t = (TURNT[col] == 1);
        dir = (dir + TURNT[col]) & 3;
        int nc = (col + 1) % NCOL;
        if (hkey[s] == EMPTY) {
            hkey[s] = ((int64_t)x << 32) | (uint32_t)y;
            hcol[s] = (uint8_t)nc;
            hused[nhused++] = (int32_t)s;
        } else hcol[s] = (uint8_t)nc;
        if (x < bx0) bx0 = x; else if (x > bx1) bx1 = x;
        if (y < by0) by0 = y; else if (y > by1) by1 = y;
        x += DX[dir]; y += DY[dir];
        px[n] = x; py[n] = y;
        int ax = x < 0 ? -x : x, ay = y < 0 ? -y : y;
        if (ax > ext) ext = ax;
        if (ay > ext) ext = ay;
        bitset(n, t);
        int ri = (int)(n & mask);
        if (n > PERIOD && bitat(n - PERIOD) != t) {
            L = n - PERIOD;
            int pi = (int)((n - PERIOD) & mask);
            sb0 = rb0[pi]; sb1 = rb1[pi]; sc0 = rc0[pi]; sc1 = rc1[pi];
        }
        rb0[ri] = bx0; rb1[ri] = bx1; rc0[ri] = by0; rc1[ri] = by1;
        if (n >= L + certlen) {
            dispx = x - px[n - PERIOD];
            dispy = y - py[n - PERIOD];
            if (dispx != 0 && dispy != 0) {
                int okx = dispx > 0 ? (x >= sb1 + MARGIN) : (x <= sb0 - MARGIN);
                int oky = dispy > 0 ? (y >= sc1 + MARGIN) : (y <= sc0 - MARGIN);
                if (okx && oky) { status = 0; break; }
            }
        }
    }
    if (status == 1 && n >= L + certlen && (dispx == 0 || dispy == 0)) status = 3;
    res_t r;
    r.status = status; r.s = L; r.steps = n; r.dispx = dispx; r.dispy = dispy;
    return r;
}

int main(int argc, char **argv)
{
    if (argc < 9) {
        fprintf(stderr, "usage: %s <W> <H> <density_pct> <nsample> <seed> <cap> <period> <finite|hash> [explicit-max] [rule]\n", argv[0]);
        return 2;
    }
    int W = atoi(argv[1]), H = atoi(argv[2]), pct = atoi(argv[3]), ns = atoi(argv[4]);
    uint64_t seed = strtoull(argv[5], 0, 10);
    CAP = atoll(argv[6]);
    PERIOD = atoi(argv[7]);
    int mode = strcmp(argv[8], "hash") == 0 ? 1 : 0;
    int64_t explicit_max = argc > 9 ? atoll(argv[9]) : 4000000;
    if (argc > 10) {
        const char *r = argv[10];
        NCOL = (int)strlen(r);
        for (int i = 0; i < NCOL && i < 8; i++) TURNT[i] = (r[i] == 'R' || r[i] == 'r') ? 1 : 3;
    }
    if (mode == 0 && (int64_t)W * H > explicit_max) {
        fprintf(stderr, "board %dx%d exceeds the explicit limit %lld; use hash mode\n", W, H, (long long)explicit_max);
        return 2;
    }
    hkey = malloc(sizeof(int64_t) * HSIZE);
    hcol = calloc(HSIZE, 1);
    hused = malloc(sizeof(int32_t) * HSIZE);
    tbits = calloc((size_t)((CAP >> 3) + 2), 1);
    px = malloc(sizeof(int32_t) * (size_t)(CAP + 2));
    py = malloc(sizeof(int32_t) * (size_t)(CAP + 2));
    if (!hkey || !hcol || !hused || !tbits || !px || !py) { fprintf(stderr, "alloc failed\n"); return 1; }
    for (long i = 0; i < (long)HSIZE; i++) hkey[i] = EMPTY;
    int64_t ncert = 0, ncap = 0, nnt = 0;
    for (int i = 0; i < ns; i++) {
        uint64_t sd = mix64(seed + 0x9E3779B97F4A7C15ULL * (uint64_t)(i + 1));
        res_t r = run_board(W, H, pct, mode, explicit_max, sd);
        printf("sample %d onset %lld status %d steps %lld disp %d,%d\n", i, (long long)r.s, r.status,
               (long long)r.steps, r.dispx, r.dispy);
        if (r.status == 0) ncert++; else if (r.status == 1) ncap++; else nnt++;
    }
    fprintf(stderr, "board %dx%d density %d%% samples %d mode %s cap %lld certified %lld cap_hit %lld nontravel %lld\n",
            W, H, pct, ns, mode ? "hash" : "finite", (long long)CAP,
            (long long)ncert, (long long)ncap, (long long)nnt);
    return 0;
}

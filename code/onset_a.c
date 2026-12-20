/*
 * onset_a.c -- reference enumerator for Langton-ant highway onsets over all
 * N-colourings of a k x k box.  Implementation A (dense grid, incremental ring).
 *
 * Conventions are the ones of the external work this dataset is meant to check
 * (evanmack45/langtons-ant-highway, research/CONVENTIONS.md), generalised to N
 * colours:
 *
 *   - Infinite grid Z^2, one of N colours per cell, all cells colour 0 except an
 *     explicitly given finite set.
 *   - Ant starts at (0,0) facing North.  Directions N=(0,1) E=(1,0) S=(0,-1) W=(-1,0).
 *   - One step: read the colour c under the ant, rotate by TURN[c] (+1 = right /
 *     clockwise, +3 = left / counter-clockwise), repaint the cell as (c+1) mod N,
 *     move forward one cell.
 *   - Turn trace t[n] = 1 if step n turned right, else 0.
 *   - Configuration index: digit i (0 <= i < k*k) of the index in base N is the
 *     colour of cell (xmin + i%k, ymin + i/k), xmin = ymin = -(k/2) (integer
 *     division), so the box is -k/2 <= x,y < k/2 for even k and
 *     -floor(k/2) <= x,y <= floor(k/2) for odd k.
 *   - Onset step s = max{ n >= 1 : t[n] != t[n+P] }, or 0 if no mismatch, where P
 *     is the rule's highway period (P = 104 for the classic two-colour rule).
 *   - Certificate (same as the external default pass): stop at the first n with
 *     n >= s + (1+20)*P, both components of the displacement over the last P
 *     steps nonzero, and the ant at least MARGIN=20 cells beyond the bounding box
 *     of every cell modified up to step s (including the initial cells and the
 *     origin) in both coordinates, in its direction of travel.
 *   - STRICT mode additionally requires: heading after n equals heading after
 *     n-P; every one of the last P positions clears the box by MARGIN; the last P
 *     positions' own span is narrower than the drift accumulated over the 20
 *     verified periods.  Strict never certifies earlier, and the onset is
 *     unaffected.
 *
 * Usage:
 *   onset_a enum   <ncol> <k> <lo> <hi> <cap> <period> <grid> <prefix> [strict] [stats] [rule]
 *   onset_a probe  <ncol> <k> <cap> <nsample> <seed> [rule]
 *   onset_a one    <ncol> <k> <cfg> <cap> <period> <grid> [strict] [rule]
 *
 * <rule> is a string of N characters from {R,L}: the turn taken on colour 0, 1,
 * ..., N-1.  Default "RL" for N=2, "RRL" for N=3, "RLLR" for N=4.
 *
 * `enum` writes <prefix>_hist.bin (uint64 counts indexed by onset 0..cap),
 * <prefix>_summary.txt, <prefix>_special.txt (non-certified runs),
 * <prefix>_stats.txt (exact population moment/Sobol/MI accumulators) when the
 * stats flag is given, and <prefix>_records.csv when stats is 2.
 */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <math.h>
#include <time.h>
#include <unistd.h>

#ifndef RSIZE
#define RSIZE 16384
#endif
#define RMASK (RSIZE - 1)
#define NPERIODS 20
#define MARGIN 20

static const int DX[4] = {0, 1, 0, -1};
static const int DY[4] = {1, 0, -1, 0};

static int GRID, ORIGIN;
static uint8_t *cells;          /* low nibble = colour, bit 4 = touched */
static int32_t *touched;        /* cell indices to clear after a run */
static long ntouched;
static int NCOL, TURNT[8], PERIOD, STRICT;
static int64_t CAP;

static uint8_t th[RSIZE];
static int32_t rb0[RSIZE], rb1[RSIZE], rc0[RSIZE], rc1[RSIZE], rpx[RSIZE], rpy[RSIZE];
static uint8_t rdir[RSIZE];
static int32_t *trax, *tray;    /* every position, for the displacement detector */

enum { ST_CERT = 0, ST_CAP = 1, ST_BOUNDARY = 2, ST_NONTRAVEL = 3 };

typedef struct {
    int status;
    int64_t s;          /* onset step (last mismatch index) */
    int64_t steps;      /* steps executed */
    int dispx, dispy;   /* displacement over one period at certification */
    int fx, fy;         /* final position relative to origin */
    int bx0, by0, bx1, by1;  /* bounding box at onset, relative to origin */
    int per;            /* period used */
    int pdisp;          /* period found by the displacement detector, 0 if none */
    int64_t sdisp;      /* displacement-convention onset, -1 if not computed */
} res_t;

static int parse_rule(const char *r)
{
    if (!r || !*r) {
        if (NCOL == 2) r = "RL";
        else if (NCOL == 3) r = "RRL";
        else if (NCOL == 4) r = "RLLR";
        else { fprintf(stderr, "need a rule string\n"); exit(2); }
    }
    if ((int)strlen(r) != NCOL) { fprintf(stderr, "rule must have %d chars\n", NCOL); exit(2); }
    for (int i = 0; i < NCOL; i++) {
        if (r[i] == 'R' || r[i] == 'r') TURNT[i] = 1;
        else if (r[i] == 'L' || r[i] == 'l') TURNT[i] = 3;
        else { fprintf(stderr, "rule chars must be R or L\n"); exit(2); }
    }
    return 0;
}

static void decode(uint64_t cfg, int k, int *dig)
{
    uint64_t v = cfg;
    for (int i = 0; i < k * k; i++) { dig[i] = (int)(v % (uint64_t)NCOL); v /= (uint64_t)NCOL; }
}

static void run(uint64_t cfg, int k, res_t *r)
{
    int dig[64];
    decode(cfg, k, dig);
    int xmin = -(k / 2), ymin = -(k / 2);
    int bx0 = ORIGIN, by0 = ORIGIN, bx1 = ORIGIN, by1 = ORIGIN;   /* includes origin */
    ntouched = 0;
    for (int i = 0; i < k * k; i++) {
        int c = dig[i];
        if (c) {
            int cx = ORIGIN + xmin + i % k, cy = ORIGIN + ymin + i / k;
            int32_t idx = cy * GRID + cx;
            cells[idx] = (uint8_t)(0x10 | c);
            touched[ntouched++] = idx;
            if (cx < bx0) bx0 = cx;
            if (cx > bx1) bx1 = cx;
            if (cy < by0) by0 = cy;
            if (cy > by1) by1 = cy;
        }
    }
    int x = ORIGIN, y = ORIGIN, dir = 0;
    int sb0 = bx0, sb1 = bx1, sc0 = by0, sc1 = by1;  /* snapshot at step L */
    int64_t L = 0, n = 0;
    int status = ST_CAP, dispx = 0, dispy = 0;
    int certlen = (NPERIODS + 1) * PERIOD;

    th[0] = 0; rb0[0] = bx0; rb1[0] = bx1; rc0[0] = by0; rc1[0] = by1;
    rpx[0] = x; rpy[0] = y; rdir[0] = 0;

    while (n < CAP) {
        n++;
        int32_t idx = y * GRID + x;
        uint8_t c = cells[idx];
        int col = c & 15;
        int t = (TURNT[col] == 1);
        dir = (dir + TURNT[col]) & 3;
        if (!(c & 0x10)) { touched[ntouched++] = idx; cells[idx] = (uint8_t)(0x10 | ((col + 1) % NCOL)); }
        else cells[idx] = (uint8_t)(0x10 | ((col + 1) % NCOL));
        if (x < bx0) bx0 = x; else if (x > bx1) bx1 = x;
        if (y < by0) by0 = y; else if (y > by1) by1 = y;
        x += DX[dir]; y += DY[dir];
        if (trax && n <= CAP) { trax[n] = x; tray[n] = y; }
        if (x <= 0 || x >= GRID - 1 || y <= 0 || y >= GRID - 1) { status = ST_BOUNDARY; break; }
        int ri = (int)(n & RMASK);
        if (n > PERIOD) {
            int pi = (int)((n - PERIOD) & RMASK);
            if (th[pi] != (uint8_t)t) {
                L = n - PERIOD;
                sb0 = rb0[pi]; sb1 = rb1[pi]; sc0 = rc0[pi]; sc1 = rc1[pi];
            }
        }
        th[ri] = (uint8_t)t;
        rb0[ri] = bx0; rb1[ri] = bx1; rc0[ri] = by0; rc1[ri] = by1;
        rpx[ri] = x; rpy[ri] = y; rdir[ri] = (uint8_t)dir;
        if (n >= L + certlen) {
            int pi = (int)((n - PERIOD) & RMASK);
            dispx = x - rpx[pi]; dispy = y - rpy[pi];
            if (dispx != 0 && dispy != 0) {
                int okx = dispx > 0 ? (x >= sb1 + MARGIN) : (x <= sb0 - MARGIN);
                int oky = dispy > 0 ? (y >= sc1 + MARGIN) : (y <= sc0 - MARGIN);
                if (okx && oky && STRICT) {
                    if (rdir[pi] != (uint8_t)dir) okx = 0;
                    int px0 = x, px1 = x, py0 = y, py1 = y;
                    for (int i = 0; i < PERIOD && okx; i++) {
                        int qi = (int)((n - i) & RMASK);
                        int qx = rpx[qi], qy = rpy[qi];
                        int mx = dispx > 0 ? (qx >= sb1 + MARGIN) : (qx <= sb0 - MARGIN);
                        int my = dispy > 0 ? (qy >= sc1 + MARGIN) : (qy <= sc0 - MARGIN);
                        if (!(mx && my)) okx = 0;
                        if (qx < px0) px0 = qx;
                        if (qx > px1) px1 = qx;
                        if (qy < py0) py0 = qy;
                        if (qy > py1) py1 = qy;
                    }
                    if (px1 - px0 >= NPERIODS * abs(dispx) || py1 - py0 >= NPERIODS * abs(dispy)) okx = 0;
                }
                if (okx && oky) { status = ST_CERT; break; }
            }
        }
    }
    if (status == ST_CAP && n >= L + certlen && (dispx == 0 || dispy == 0)) status = ST_NONTRAVEL;
    for (long i = 0; i < ntouched; i++) cells[touched[i]] = 0;

    r->status = status;
    r->s = L;
    r->steps = n;
    r->dispx = dispx; r->dispy = dispy;
    r->fx = x - ORIGIN; r->fy = y - ORIGIN;
    r->bx0 = sb0 - ORIGIN; r->by0 = sc0 - ORIGIN;
    r->bx1 = sb1 - ORIGIN; r->by1 = sc1 - ORIGIN;
    r->per = PERIOD;
    r->pdisp = 0;
    r->sdisp = -1;
    if (status == ST_CERT && trax) {
        /* displacement-convention onset: search p in 1..200 over the last 1,200
         * steps of the trajectory that was actually walked, then walk back to the
         * last index at which the displacement relation fails */
        int64_t T = n, win = 1200, base = T - win;
        if (base < 0) base = 0;
        if (base < r->s) base = r->s;   /* the relation can only hold from the onset on */
        for (int p = 1; p <= 200 && p < win / 3; p++) {
            int64_t dx = trax[T] - trax[T - p], dy = tray[T] - tray[T - p];
            int64_t i = T - p;
            int ok = 1;
            /* the relation can only be tested where BOTH ends lie inside the
             * periodic part, so the window floor moves up by one period */
            int64_t lo = r->s + p;
            if (lo < base) lo = base;
            if (i <= lo) continue;
            while (i > lo) {
                if (trax[i] - trax[i - p] != dx || tray[i] - tray[i - p] != dy) { ok = 0; break; }
                i--;
            }
            if (ok) { r->pdisp = p; break; }
        }
        if (r->pdisp > 0) {
            int p = r->pdisp;
            int64_t dx = trax[T] - trax[T - p], dy = tray[T] - tray[T - p];
            int64_t fs = T - p;
            while (fs >= p && trax[fs] - trax[fs - p] == dx && tray[fs] - tray[fs - p] == dy) fs--;
            r->sdisp = fs;
        }
    }
}

/* ---------- exact population statistics over the configuration space ---------- */
static int D;                /* number of cells k*k */
static int NB;               /* onset bins */
static double *sum_f;        /* D */
static double *sum_ff;       /* D*D */
static double *sum_sf;       /* D */
static double sum_s, sum_s2, sum_s3;
static int64_t cnt_all;
static double *fo_sum;       /* D*NCOL  sum of s over configs with cell i = v */
static int64_t *fo_cnt;      /* D*NCOL */
static double *po_sum;       /* npairs*NCOL*NCOL */
static int64_t *po_cnt;
static int64_t *mi_cnt;      /* D*NCOL*NB */
static int npairs;

static int onset_bin(int64_t s)
{
    if (s <= 0) return 0;
    int b = 1;
    int64_t v = s;
    while (v > 1 && b < NB - 1) { v >>= 1; b++; }
    return b;
}

static void stats_init(int k)
{
    D = k * k;
    NB = 56;
    npairs = D * (D - 1) / 2;
    sum_f = calloc((size_t)D, sizeof(double));
    sum_ff = calloc((size_t)D * D, sizeof(double));
    sum_sf = calloc((size_t)D, sizeof(double));
    fo_sum = calloc((size_t)D * NCOL, sizeof(double));
    fo_cnt = calloc((size_t)D * NCOL, sizeof(int64_t));
    po_sum = calloc((size_t)npairs * NCOL * NCOL, sizeof(double));
    po_cnt = calloc((size_t)npairs * NCOL * NCOL, sizeof(int64_t));
    mi_cnt = calloc((size_t)D * NCOL * NB, sizeof(int64_t));
}

static void stats_add(uint64_t cfg, int k, int64_t s)
{
    int dig[64];
    decode(cfg, k, dig);
    int b = onset_bin(s);
    sum_s += (double)s;
    sum_s2 += (double)s * (double)s;
    sum_s3 += (double)s * (double)s * (double)s;
    cnt_all++;
    for (int i = 0; i < D; i++) {
        double f = NCOL > 1 ? (double)dig[i] / (double)(NCOL - 1) : 0.0;
        sum_f[i] += f;
        sum_sf[i] += f * (double)s;
        for (int j = 0; j < D; j++) {
            double g = NCOL > 1 ? (double)dig[j] / (double)(NCOL - 1) : 0.0;
            sum_ff[i * D + j] += f * g;
        }
        fo_sum[i * NCOL + dig[i]] += (double)s;
        fo_cnt[i * NCOL + dig[i]]++;
        mi_cnt[(size_t)(i * NCOL + dig[i]) * NB + b]++;
    }
    int p = 0;
    for (int i = 0; i < D; i++)
        for (int j = i + 1; j < D; j++, p++) {
            int idx = (p * NCOL + dig[i]) * NCOL + dig[j];
            po_sum[idx] += (double)s;
            po_cnt[idx]++;
        }
}

static void stats_dump(const char *prefix, int k)
{
    char fn[512];
    snprintf(fn, sizeof fn, "%s_stats.txt", prefix);
    FILE *f = fopen(fn, "w");
    if (!f) { perror("stats"); exit(1); }
    fprintf(f, "ncol %d\nk %d\nD %d\nNB %d\nnpairs %d\ncnt %lld\n", NCOL, k, D, NB, npairs, (long long)cnt_all);
    fprintf(f, "sum_s %.17g\nsum_s2 %.17g\nsum_s3 %.17g\n", sum_s, sum_s2, sum_s3);
    fprintf(f, "sum_f"); for (int i = 0; i < D; i++) fprintf(f, " %.17g", sum_f[i]); fprintf(f, "\n");
    fprintf(f, "sum_sf"); for (int i = 0; i < D; i++) fprintf(f, " %.17g", sum_sf[i]); fprintf(f, "\n");
    fprintf(f, "sum_ff"); for (int i = 0; i < D * D; i++) fprintf(f, " %.17g", sum_ff[i]); fprintf(f, "\n");
    fprintf(f, "fo_sum"); for (int i = 0; i < D * NCOL; i++) fprintf(f, " %.17g", fo_sum[i]); fprintf(f, "\n");
    fprintf(f, "fo_cnt"); for (int i = 0; i < D * NCOL; i++) fprintf(f, " %lld", (long long)fo_cnt[i]); fprintf(f, "\n");
    fprintf(f, "po_sum"); for (size_t i = 0; i < (size_t)npairs * NCOL * NCOL; i++) fprintf(f, " %.17g", po_sum[i]); fprintf(f, "\n");
    fprintf(f, "po_cnt"); for (size_t i = 0; i < (size_t)npairs * NCOL * NCOL; i++) fprintf(f, " %lld", (long long)po_cnt[i]); fprintf(f, "\n");
    fprintf(f, "mi_cnt"); for (size_t i = 0; i < (size_t)D * NCOL * NB; i++) fprintf(f, " %lld", (long long)mi_cnt[i]); fprintf(f, "\n");
    fclose(f);
}

static void print_cells(FILE *f, int k, uint64_t cfg)
{
    int dig[64];
    decode(cfg, k, dig);
    int xmin = -(k / 2), ymin = -(k / 2), first = 1;
    fputc('[', f);
    for (int i = 0; i < k * k; i++) {
        if (dig[i]) {
            fprintf(f, "%s[%d,%d,%d]", first ? "" : ",", xmin + i % k, ymin + i / k, dig[i]);
            first = 0;
        }
    }
    fputc(']', f);
}

/* splitmix64 for the sampler */
static uint64_t sm_state;
static uint64_t sm_next(void)
{
    uint64_t z = (sm_state += 0x9E3779B97F4A7C15ULL);
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL;
    return z ^ (z >> 31);
}

/* ---- resume support -------------------------------------------------------
 * The per-configuration records file is the checkpoint. On start-up, if it
 * exists, every complete line is replayed into the accumulators, a torn final
 * line is truncated away, and *lo is moved to the configuration after the last
 * complete record. Returns the number of records replayed.
 */
static long resume_records(const char *path, uint64_t *lo, uint64_t *hist, int k,
                           int64_t *ncert, int64_t *ncap, int64_t *nbound, int64_t *nnontr,
                           int64_t *smin, int64_t *smax, double *ssum,
                           uint64_t *argmax, uint64_t *argmin, int64_t *dircount,
                           int64_t *total_steps, int64_t *max_steps, int64_t *max_abs,
                           int statsmode)
{
    FILE *f = fopen(path, "r+");
    if (!f) return 0;
    char line[8192];
    long count = 0, good_end = 0;
    uint64_t last_cfg = 0;
    int first = 1;
    while (fgets(line, sizeof line, f)) {
        long here = ftell(f);
        size_t len = strlen(line);
        if (first) {
            first = 0;
            if (!strncmp(line, "cfg,", 4)) { good_end = here; continue; }
        }
        unsigned long long cfg; int st; long long sv, steps;
        int dx, dy, fx, fy, bx0, by0, bx1, by1;
        int n = sscanf(line, "%llu,%d,%lld,%lld,%d,%d,%d,%d,%d,%d,%d,%d",
                       &cfg, &st, &sv, &steps, &dx, &dy, &fx, &fy, &bx0, &by0, &bx1, &by1);
        if (n != 12 || len == 0 || line[len - 1] != '\n') break;   /* torn record: stop */
        if (sv < 0 || sv > CAP) break;                             /* out of range: stop */
        *total_steps += steps;
        int64_t ax = labs(fx), ay = labs(fy);
        if (ax > *max_abs) *max_abs = ax;
        if (ay > *max_abs) *max_abs = ay;
        if (st == ST_CERT) {
            (*ncert)++;
            hist[sv]++;
            *ssum += (double)sv;
            dircount[(dx > 0 ? 0 : 2) + (dy > 0 ? 0 : 1)]++;
            if (steps > *max_steps) *max_steps = steps;
            if (*smax < 0 || sv > *smax) { *smax = sv; *argmax = cfg; }
            if (*smin < 0 || sv < *smin) { *smin = sv; *argmin = cfg; }
            if (statsmode) stats_add(cfg, k, sv);
        } else if (st == ST_CAP) (*ncap)++;
        else if (st == ST_BOUNDARY) (*nbound)++;
        else (*nnontr)++;
        last_cfg = cfg;
        good_end = here;
        count++;
    }
    if (count > 0) {
        fflush(f);
        if (ftruncate(fileno(f), good_end) != 0) { /* best effort */ }
        *lo = last_cfg + 1;
    }
    fclose(f);
    return count;
}

int main(int argc, char **argv)
{
    if (argc < 2) {
        fprintf(stderr, "usage: %s enum|probe|one ...\n", argv[0]);
        return 2;
    }
    const char *mode = argv[1];
    if (!strcmp(mode, "enum")) {
        if (argc < 9) { fprintf(stderr, "enum <ncol> <k> <lo> <hi> <cap> <period> <grid> <prefix> [strict] [stats] [rule]\n"); return 2; }
        NCOL = atoi(argv[2]);
        int k = atoi(argv[3]);
        uint64_t lo = strtoull(argv[4], 0, 10), hi = strtoull(argv[5], 0, 10);
        CAP = atoll(argv[6]);
        PERIOD = atoi(argv[7]);
        GRID = atoi(argv[8]);
        const char *prefix = argv[9];
        STRICT = argc > 10 ? atoi(argv[10]) : 0;
        int statsmode = argc > 11 ? atoi(argv[11]) : 0;
        parse_rule(argc > 12 ? argv[12] : NULL);
        ORIGIN = GRID / 2;
        uint64_t total = 1;
        for (int i = 0; i < k * k; i++) total *= (uint64_t)NCOL;
        if (hi > total) hi = total;
        trax = malloc(sizeof(int32_t) * (size_t)(CAP + 2));
        tray = malloc(sizeof(int32_t) * (size_t)(CAP + 2));
        if (trax) { trax[0] = ORIGIN; tray[0] = ORIGIN; }
        cells = calloc((size_t)GRID * GRID, 1);
        touched = malloc(sizeof(int32_t) * (size_t)(CAP + k * k + 16));
        uint64_t *hist = calloc((size_t)CAP + 1, sizeof(uint64_t));
        if (!cells || !touched || !hist) { fprintf(stderr, "alloc failed\n"); return 1; }
        if (statsmode) stats_init(k);

        int64_t ncert = 0, ncap = 0, nbound = 0, nnontr = 0, smin = -1, smax = -1;
        uint64_t argmax = 0, argmin = 0;
        double ssum = 0;
        int64_t dircount[4] = {0, 0, 0, 0};
        int64_t total_steps = 0, max_steps = 0, max_abs = 0;
        res_t rmax; memset(&rmax, 0, sizeof rmax);
        res_t rmin; memset(&rmin, 0, sizeof rmin);

        char fn[600];
        snprintf(fn, sizeof fn, "%s_special.txt", prefix);
        FILE *fspec = fopen(fn, "a");            /* append: a resumed run keeps what is on disk */
        snprintf(fn, sizeof fn, "%s_records.csv", prefix);
        FILE *frec = NULL;
        long resumed = 0;
        uint64_t lo_orig = lo;
        if (statsmode == 2) {
            resumed = resume_records(fn, &lo, hist, k, &ncert, &ncap, &nbound, &nnontr,
                                     &smin, &smax, &ssum, &argmax, &argmin, dircount,
                                     &total_steps, &max_steps, &max_abs, statsmode);
            frec = fopen(fn, resumed > 0 ? "a" : "w");
            if (frec && resumed == 0)
                fprintf(frec, "cfg,status,s,steps,dispx,dispy,fx,fy,bx0,by0,bx1,by1,pdisp,sdisp,class\n");
            if (frec) setvbuf(frec, NULL, _IOFBF, 1 << 20);
            if (resumed > 0)
                fprintf(stderr, "resumed: %ld records replayed, continuing at cfg %llu\n",
                        resumed, (unsigned long long)lo);
        }

        struct timespec t0, t1;
        clock_gettime(CLOCK_MONOTONIC, &t0);

        for (uint64_t cfg = lo; cfg < hi; cfg++) {
            res_t r;
            run(cfg, k, &r);
            total_steps += r.steps;
            int64_t ax = labs(r.fx), ay = labs(r.fy);
            if (ax > max_abs) max_abs = ax;
            if (ay > max_abs) max_abs = ay;
            if (r.status == ST_CERT) {
                ncert++;
                hist[r.s]++;
                ssum += (double)r.s;
                dircount[(r.dispx > 0 ? 0 : 2) + (r.dispy > 0 ? 0 : 1)]++;
                if (r.steps > max_steps) max_steps = r.steps;
                if (smax < 0 || r.s > smax) { smax = r.s; argmax = cfg; rmax = r; }
                if (smin < 0 || r.s < smin) { smin = r.s; argmin = cfg; rmin = r; }
                if (statsmode) stats_add(cfg, k, r.s);
            } else {
                if (r.status == ST_CAP) ncap++;
                else if (r.status == ST_BOUNDARY) nbound++;
                else nnontr++;
                fprintf(fspec, "cfg=%llu status=%d s=%lld steps=%lld fx=%d fy=%d cells=",
                        (unsigned long long)cfg, r.status, (long long)r.s, (long long)r.steps, r.fx, r.fy);
                print_cells(fspec, k, cfg);
                fputc('\n', fspec);
            }
            if (frec) {
                const char *cls =
                    r.status == ST_CERT     ? ((r.dispx && r.dispy) ? "highway" : "axial")
                  : r.status == ST_NONTRAVEL ? "nontravel"
                  : r.status == ST_BOUNDARY ? "boundary"
                  :                           "cap";
                fprintf(frec, "%llu,%d,%lld,%lld,%d,%d,%d,%d,",
                        (unsigned long long)cfg, r.status, (long long)r.s, (long long)r.steps,
                        r.dispx, r.dispy, r.fx, r.fy);
                /* The box is defined at the onset step. A row with no certificate has
                 * no onset step, so it has no box: the four fields are empty (null),
                 * never 0 and never the extent at the end of the run. */
                if (r.status == ST_CERT)
                    fprintf(frec, "%d,%d,%d,%d,", r.bx0, r.by0, r.bx1, r.by1);
                else
                    fprintf(frec, ",,,,");
                if (r.status == ST_CERT && r.pdisp > 0)
                    fprintf(frec, "%d,%lld,%s\n", r.pdisp, (long long)r.sdisp, cls);
                else
                    fprintf(frec, "na,na,%s\n", cls);   /* not computable: na, never 0 or -1 */
                if ((cfg & 0x3FFF) == 0) fflush(frec);   /* records are the checkpoint */
            }
        }
        clock_gettime(CLOCK_MONOTONIC, &t1);
        double wall = (t1.tv_sec - t0.tv_sec) + 1e-9 * (t1.tv_nsec - t0.tv_nsec);
        fclose(fspec);
        if (frec) fclose(frec);
        snprintf(fn, sizeof fn, "%s_hist.bin", prefix);
        FILE *fh = fopen(fn, "wb");
        fwrite(hist, sizeof(uint64_t), (size_t)CAP + 1, fh);
        fclose(fh);
        snprintf(fn, sizeof fn, "%s_summary.txt", prefix);
        FILE *fs = fopen(fn, "w");
        fprintf(fs, "ncol %d\nk %d\nrule ", NCOL, k);
        for (int i = 0; i < NCOL; i++) fputc(TURNT[i] == 1 ? 'R' : 'L', fs);
        fprintf(fs, "\nperiod %d\ncap %lld\ngrid %d\nstrict %d\nlo %llu\nhi %llu\n",
                PERIOD, (long long)CAP, GRID, STRICT, (unsigned long long)lo_orig, (unsigned long long)hi);
        if (resumed > 0) fprintf(fs, "resumed_from %llu\n", (unsigned long long)lo);
        fprintf(fs, "certified %lld\ncap_hit %lld\nboundary %lld\nnontravel %lld\n",
                (long long)ncert, (long long)ncap, (long long)nbound, (long long)nnontr);
        fprintf(fs, "s_min %lld\ns_max %lld\ns_sum %.17g\n", (long long)smin, (long long)smax, ssum);
        fprintf(fs, "argmax_cfg %llu\nargmin_cfg %llu\n", (unsigned long long)argmax, (unsigned long long)argmin);
        fprintf(fs, "argmax_cells "); if (smax >= 0) print_cells(fs, k, argmax); fprintf(fs, "\n");
        fprintf(fs, "argmin_cells "); if (smin >= 0) print_cells(fs, k, argmin); fprintf(fs, "\n");
        fprintf(fs, "dir_++ %lld\ndir_+- %lld\ndir_-+ %lld\ndir_-- %lld\n",
                (long long)dircount[0], (long long)dircount[1], (long long)dircount[2], (long long)dircount[3]);
        fprintf(fs, "total_steps %lld\nmax_steps %lld\nmax_abs_coord %lld\nwall_s %.3f\n",
                (long long)total_steps, (long long)max_steps, (long long)max_abs, wall);
        fclose(fs);
        if (statsmode) stats_dump(prefix, k);
        printf("certified=%lld cap=%lld boundary=%lld nontravel=%lld smin=%lld smax=%lld wall=%.2f\n",
               (long long)ncert, (long long)ncap, (long long)nbound, (long long)nnontr,
               (long long)smin, (long long)smax, wall);
        return 0;
    }
    if (!strcmp(mode, "one")) {
        if (argc < 8) { fprintf(stderr, "one <ncol> <k> <cfg> <cap> <period> <grid> [strict] [rule]\n"); return 2; }
        NCOL = atoi(argv[2]);
        int k = atoi(argv[3]);
        uint64_t cfg = strtoull(argv[4], 0, 10);
        CAP = atoll(argv[5]);
        PERIOD = atoi(argv[6]);
        GRID = atoi(argv[7]);
        STRICT = argc > 8 ? atoi(argv[8]) : 0;
        parse_rule(argc > 9 ? argv[9] : NULL);
        ORIGIN = GRID / 2;
        cells = calloc((size_t)GRID * GRID, 1);
        touched = malloc(sizeof(int32_t) * (size_t)(CAP + k * k + 16));
        res_t r;
        run(cfg, k, &r);
        printf("cfg=%llu status=%d s=%lld steps=%lld disp=%d,%d fpos=%d,%d bbox=%d,%d,%d,%d period=%d\n",
               (unsigned long long)cfg, r.status, (long long)r.s, (long long)r.steps,
               r.dispx, r.dispy, r.fx, r.fy, r.bx0, r.by0, r.bx1, r.by1, r.per);
        printf("cells "); print_cells(stdout, k, cfg); printf("\n");
        return 0;
    }
    if (!strcmp(mode, "probe")) {
        /* generic period finder: simulate, keep the whole turn trace and the whole
         * position trace, then report the smallest p <= PMAX whose equality holds
         * for the last WINDOW turns, plus the drift over p. */
        if (argc < 7) { fprintf(stderr, "probe <ncol> <k> <cap> <nsample> <seed> [rule]\n"); return 2; }
        NCOL = atoi(argv[2]);
        int k = atoi(argv[3]);
        CAP = atoll(argv[4]);
        int ns = atoi(argv[5]);
        sm_state = strtoull(argv[6], 0, 10);
        parse_rule(argc > 7 ? argv[7] : NULL);
        int PMAX = 4096, WINDOW = 40000;
        if (WINDOW > CAP / 2) WINDOW = (int)(CAP / 2);
        uint8_t *tb = calloc((size_t)CAP + 1, 1);
        int32_t *px = malloc(sizeof(int32_t) * (size_t)(CAP + 1));
        int32_t *py = malloc(sizeof(int32_t) * (size_t)(CAP + 1));
        /* probe uses a big sparse-free dense grid via a hash of coordinates is not
         * needed: probe reuses run() only for the trace, so we need our own grid. */
        GRID = 8192; ORIGIN = GRID / 2;
        cells = calloc((size_t)GRID * GRID, 1);
        touched = malloc(sizeof(int32_t) * (size_t)(CAP + k * k + 16));
        uint64_t total = 1;
        for (int i = 0; i < k * k; i++) total *= (uint64_t)NCOL;
        for (int s = 0; s < ns; s++) {
            uint64_t cfg = sm_next() % total;
            int dig[64];
            decode(cfg, k, dig);
            int xmin = -(k / 2), ymin = -(k / 2);
            ntouched = 0;
            for (int i = 0; i < k * k; i++) {
                int c = dig[i];
                if (c) {
                    int cx = ORIGIN + xmin + i % k, cy = ORIGIN + ymin + i / k;
                    int32_t idx = cy * GRID + cx;
                    cells[idx] = (uint8_t)(0x10 | c);
                    touched[ntouched++] = idx;
                }
            }
            int x = ORIGIN, y = ORIGIN, dir = 0;
            int64_t n = 0;
            int status = 0;
            tb[0] = 0; px[0] = x; py[0] = y;
            while (n < CAP) {
                n++;
                int32_t idx = y * GRID + x;
                uint8_t c = cells[idx];
                int col = c & 15;
                int t = (TURNT[col] == 1);
                dir = (dir + TURNT[col]) & 3;
                if (!(c & 0x10)) { touched[ntouched++] = idx; }
                cells[idx] = (uint8_t)(0x10 | ((col + 1) % NCOL));
                x += DX[dir]; y += DY[dir];
                if (x <= 0 || x >= GRID - 1 || y <= 0 || y >= GRID - 1) { status = 2; break; }
                tb[n] = (uint8_t)t; px[n] = x; py[n] = y;
            }
            for (long i = 0; i < ntouched; i++) cells[touched[i]] = 0;
            int found = 0, bestp = 0;
            int64_t start = n - WINDOW;
            if (start < 1) start = 1;
            for (int p = 1; p <= PMAX && !found; p++) {
                if (start - p < 0) break;
                int ok = 1;
                for (int64_t m = n; m > start && ok; m--) if (tb[m] != tb[m - p]) ok = 0;
                if (ok) { found = 1; bestp = p; }
            }
            if (found) {
                int64_t m = n - bestp;
                printf("sample %d cfg %llu status %d steps %lld period %d disp %d,%d\n",
                       s, (unsigned long long)cfg, status, (long long)n, bestp,
                       px[n] - px[m], py[n] - py[m]);
            } else {
                printf("sample %d cfg %llu status %d steps %lld period none\n",
                       s, (unsigned long long)cfg, status, (long long)n);
            }
        }
        return 0;
    }
    fprintf(stderr, "unknown mode %s\n", mode);
    return 2;
}

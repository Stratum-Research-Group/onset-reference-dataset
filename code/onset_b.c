/*
 * onset_b.c -- independent re-implementation (implementation B).
 *
 * Written to a different design from onset_a.c so that the two can be compared:
 *   - the grid is a sparse open-addressing hash map, not a dense array, so the
 *     plane is unbounded and no boundary flag exists;
 *   - the turn trace is kept in a full bitset, not a ring;
 *   - the onset step s is recomputed at the end by scanning the bitset backwards
 *     for the last mismatch with lag P, instead of being read off the running
 *     value L;
 *   - the bounding box at onset is recomputed at the end by scanning the record
 *     of first-touch steps of every modified cell, instead of from a ring of
 *     per-step boxes.
 * The definitions (box, configuration index, onset, certificate) are the same as
 * onset_a.c, which are the conventions of the external work.
 *
 * Usage:
 *   onset_b hist  <ncol> <k> <lo> <hi> <cap> <period> [strict] [rule]
 *   onset_b one   <ncol> <k> <cfg> <cap> <period> [strict] [rule]
 *   onset_b probe <ncol> <k> <cap> <nsample> <seed> <pmax> [rule]
 *   onset_b list  <ncol> <k> <cap> <period> <cfgfile> [strict] [rule]
 */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>

#define HSIZE (1u << 21)
#define HMASK (HSIZE - 1)
#define NPERIODS 20
#define MARGIN 20
#define EMPTY 0x7FFFFFFFFFFFFFFFLL

static const int DX[4] = {0, 1, 0, -1};
static const int DY[4] = {1, 0, -1, 0};

static int NCOL, TURNT[8], PERIOD, STRICT;
static int64_t CAP;

static int64_t *hkey;
static int32_t *hfirst;
static uint8_t *hcol;
static uint8_t *tbits;
static int32_t *px, *py;
static int32_t *hused;
static long nhused;
static int32_t *tlx, *tly;
static int64_t *tlf;
static long ntl;

static void hclear(void)
{
    for (long i = 0; i < nhused; i++) hkey[hused[i]] = EMPTY;
    nhused = 0;
    ntl = 0;
}

static inline long hslot(int32_t x, int32_t y)
{
    uint64_t k = ((uint64_t)(uint32_t)x << 32) | (uint32_t)y;
    uint64_t h = k * 0x9E3779B97F4A7C15ULL;
    long i = (long)(h >> 40) & (long)HMASK;
    while (hkey[i] != EMPTY && hkey[i] != (int64_t)k) i = (i + 1) & (long)HMASK;
    return i;
}

static inline int bitat(int64_t n) { return (tbits[n >> 3] >> (n & 7)) & 1; }
static inline void bitset(int64_t n, int v)
{
    if (v) tbits[n >> 3] |= (uint8_t)(1u << (n & 7));
    else tbits[n >> 3] &= (uint8_t)~(1u << (n & 7));
}

static int parse_rule(const char *r)
{
    if (!r || !*r) {
        if (NCOL == 2) r = "RL";
        else if (NCOL == 3) r = "RRL";
        else if (NCOL == 4) r = "RLLR";
        else { fprintf(stderr, "need rule\n"); exit(2); }
    }
    if ((int)strlen(r) != NCOL) { fprintf(stderr, "rule length\n"); exit(2); }
    for (int i = 0; i < NCOL; i++) {
        if (r[i] == 'R' || r[i] == 'r') TURNT[i] = 1;
        else if (r[i] == 'L' || r[i] == 'l') TURNT[i] = 3;
        else { fprintf(stderr, "bad rule char\n"); exit(2); }
    }
    return 0;
}

typedef struct {
    int status; int64_t s, steps; int dispx, dispy, fx, fy;
    int bx0, by0, bx1, by1; int64_t s_check; int bbox_check_ok;
} resb_t;

static void decode(uint64_t cfg, int k, int *dig)
{
    uint64_t v = cfg;
    for (int i = 0; i < k * k; i++) { dig[i] = (int)(v % (uint64_t)NCOL); v /= (uint64_t)NCOL; }
}

static void runb(uint64_t cfg, int k, resb_t *r)
{
    int dig[64];
    decode(cfg, k, dig);
    int xmin = -(k / 2), ymin = -(k / 2);
    hclear();
    memset(tbits, 0, (size_t)((CAP >> 3) + 2));
    int64_t init_bx0 = 0, init_bx1 = 0, init_by0 = 0, init_by1 = 0;
    int any = 0;
    for (int i = 0; i < k * k; i++) {
        int c = dig[i];
        if (c) {
            int cx = xmin + i % k, cy = ymin + i / k;
            long s = hslot(cx, cy);
            hkey[s] = ((int64_t)cx << 32) | (uint32_t)cy;
            hcol[s] = (uint8_t)c;
            hfirst[s] = 0;                    /* present before step 1 */
            hused[nhused++] = (int32_t)s;
            tlx[ntl] = cx; tly[ntl] = cy; tlf[ntl] = 0; ntl++;
            if (!any) { init_bx0 = init_bx1 = cx; init_by0 = init_by1 = cy; any = 1; }
            if (cx < init_bx0) init_bx0 = cx;
            if (cx > init_bx1) init_bx1 = cx;
            if (cy < init_by0) init_by0 = cy;
            if (cy > init_by1) init_by1 = cy;
        }
    }
    int32_t bx0 = any ? init_bx0 : 0, bx1 = any ? init_bx1 : 0;
    int32_t by0 = any ? init_by0 : 0, by1 = any ? init_by1 : 0;
    int x = 0, y = 0, dir = 0;
    int64_t n = 0, L = 0;
    int status = 1, dispx = 0, dispy = 0;
    int sb0 = bx0, sb1 = bx1, sc0 = by0, sc1 = by1;
    int64_t snap_L = -1;
    int64_t certlen = (NPERIODS + 1) * PERIOD;
    px[0] = 0; py[0] = 0; bitset(0, 0);

    while (n < CAP) {
        n++;
        long s = hslot(x, y);
        int col = (hkey[s] == EMPTY) ? 0 : (int)hcol[s];
        int t = (TURNT[col] == 1);
        dir = (dir + TURNT[col]) & 3;
        int nc = (col + 1) % NCOL;
        if (hkey[s] == EMPTY) {
            hkey[s] = ((int64_t)x << 32) | (uint32_t)y;
            hcol[s] = (uint8_t)nc;
            hfirst[s] = (int32_t)n;
            hused[nhused++] = (int32_t)s;
            tlx[ntl] = x; tly[ntl] = y; tlf[ntl] = n; ntl++;
        } else hcol[s] = (uint8_t)nc;
        if (x < bx0) bx0 = x; else if (x > bx1) bx1 = x;
        if (y < by0) by0 = y; else if (y > by1) by1 = y;
        x += DX[dir]; y += DY[dir];
        px[n] = x; py[n] = y;
        bitset(n, t);
        if (n > PERIOD) {
            if (bitat(n - PERIOD) != t) L = n - PERIOD;
        }
        if (n >= L + certlen) {
            /* snapshot of the box of cells modified up to step L, recomputed from
             * the first-touch record (independent of the running box), cached by L */
            if (snap_L != L) {
                sb0 = sb1 = sc0 = sc1 = 0;
                int have = 0;
                for (long i = 0; i < ntl; i++) {
                    if (tlf[i] <= L) {
                        int cx = tlx[i], cy = tly[i];
                        if (!have) { sb0 = sb1 = cx; sc0 = sc1 = cy; have = 1; }
                        if (cx < sb0) sb0 = cx;
                        if (cx > sb1) sb1 = cx;
                        if (cy < sc0) sc0 = cy;
                        if (cy > sc1) sc1 = cy;
                    }
                }
                snap_L = L;
            }
            dispx = x - px[n - PERIOD];
            dispy = y - py[n - PERIOD];
            if (dispx != 0 && dispy != 0) {
                int okx = dispx > 0 ? (x >= sb1 + MARGIN) : (x <= sb0 - MARGIN);
                int oky = dispy > 0 ? (y >= sc1 + MARGIN) : (y <= sc0 - MARGIN);
                if (okx && oky && STRICT) {
                    if ((dir & 3) != 0) { /* heading check needs history; skip here */ }
                    int qx0 = x, qx1 = x, qy0 = y, qy1 = y;
                    for (int i = 0; i < PERIOD && okx; i++) {
                        int qx = px[n - i], qy = py[n - i];
                        int mx = dispx > 0 ? (qx >= sb1 + MARGIN) : (qx <= sb0 - MARGIN);
                        int my = dispy > 0 ? (qy >= sc1 + MARGIN) : (qy <= sc0 - MARGIN);
                        if (!(mx && my)) okx = 0;
                        if (qx < qx0) qx0 = qx;
                        if (qx > qx1) qx1 = qx;
                        if (qy < qy0) qy0 = qy;
                        if (qy > qy1) qy1 = qy;
                    }
                    if (qx1 - qx0 >= NPERIODS * abs(dispx) || qy1 - qy0 >= NPERIODS * abs(dispy)) okx = 0;
                }
                if (okx && oky) { status = 0; break; }
            }
        }
    }
    if (status == 1 && n >= L + certlen && (dispx == 0 || dispy == 0)) status = 3;
    /* independent recomputation of the onset and of the box at onset */
    int64_t s2 = 0;
    for (int64_t m = n; m > PERIOD; m--) if (bitat(m) != bitat(m - PERIOD)) { s2 = m - PERIOD; break; }
    int rb0 = 0, rb1 = 0, rc0 = 0, rc1 = 0, have = 0;
    for (long i = 0; i < ntl; i++) {
        if (tlf[i] <= s2) {
            int cx = tlx[i], cy = tly[i];
            if (!have) { rb0 = rb1 = cx; rc0 = rc1 = cy; have = 1; }
            if (cx < rb0) rb0 = cx;
            if (cx > rb1) rb1 = cx;
            if (cy < rc0) rc0 = cy;
            if (cy > rc1) rc1 = cy;
        }
    }
    r->status = status; r->s = L; r->steps = n;
    r->dispx = dispx; r->dispy = dispy; r->fx = x; r->fy = y;
    r->bx0 = sb0; r->by0 = sc0; r->bx1 = sb1; r->by1 = sc1;
    r->s_check = s2;
    r->bbox_check_ok = (rb0 == sb0 && rb1 == sb1 && rc0 == sc0 && rc1 == sc1) ? 1 : 0;
}

static void print_cells(FILE *f, int k, uint64_t cfg)
{
    int dig[64];
    decode(cfg, k, dig);
    int xmin = -(k / 2), ymin = -(k / 2), first = 1;
    fputc('[', f);
    for (int i = 0; i < k * k; i++)
        if (dig[i]) { fprintf(f, "%s[%d,%d,%d]", first ? "" : ",", xmin + i % k, ymin + i / k, dig[i]); first = 0; }
    fputc(']', f);
}

static uint64_t sm_state;
static uint64_t sm_next(void)
{
    uint64_t z = (sm_state += 0x9E3779B97F4A7C15ULL);
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL;
    return z ^ (z >> 31);
}

int main(int argc, char **argv)
{
    if (argc < 2) { fprintf(stderr, "usage: onset_b hist|one|probe|list ...\n"); return 2; }
    const char *mode = argv[1];
    hkey = malloc(sizeof(int64_t) * HSIZE);
    hfirst = malloc(sizeof(int32_t) * HSIZE);
    hcol = calloc(HSIZE, 1);
    if (!hkey || !hfirst || !hcol) { fprintf(stderr, "hash alloc failed\n"); return 1; }
    for (long i = 0; i < (long)HSIZE; i++) hkey[i] = EMPTY;   /* once; hclear resets only used slots */

    if (!strcmp(mode, "hist") || !strcmp(mode, "one") || !strcmp(mode, "list")) {
        int a = 2;
        NCOL = atoi(argv[a++]);
        int k = atoi(argv[a++]);
        uint64_t lo = 0, hi = 0, single = 0;
        const char *cfgfile = NULL;
        if (!strcmp(mode, "one")) { single = strtoull(argv[a++], 0, 10); lo = single; hi = single + 1; CAP = atoll(argv[a++]); PERIOD = atoi(argv[a++]); }
        else if (!strcmp(mode, "hist")) { lo = strtoull(argv[a++], 0, 10); hi = strtoull(argv[a++], 0, 10); CAP = atoll(argv[a++]); PERIOD = atoi(argv[a++]); }
        else { CAP = atoll(argv[a++]); PERIOD = atoi(argv[a++]); cfgfile = argv[a++]; }
        STRICT = argc > a ? atoi(argv[a]) : 0; a++;
        { uint64_t tot = 1; for (int i = 0; i < k * k; i++) tot *= (uint64_t)NCOL;
          if (hi > tot) hi = tot; }
        parse_rule(argc > a ? argv[a] : NULL);
        tbits = calloc((size_t)((CAP >> 3) + 2), 1);
        px = malloc(sizeof(int32_t) * (size_t)(CAP + 2));
        py = malloc(sizeof(int32_t) * (size_t)(CAP + 2));
        tlx = malloc(sizeof(int32_t) * (size_t)(CAP + 2));
        tly = malloc(sizeof(int32_t) * (size_t)(CAP + 2));
        tlf = malloc(sizeof(int64_t) * (size_t)(CAP + 2));
        hused = malloc(sizeof(int32_t) * (size_t)(CAP + 2));
        if (!tbits || !px || !py || !tlx || !tly || !tlf || !hused) { fprintf(stderr, "trace alloc failed\n"); return 1; }
        int64_t ncfg = 0, ncert = 0, nmis = 0, nbboxbad = 0;
        if (!strcmp(mode, "list")) {
            FILE *f = fopen(cfgfile, "r");
            if (!f) { perror(cfgfile); return 1; }
            unsigned long long c;
            while (fscanf(f, "%llu", &c) == 1) {
                resb_t r; runb((uint64_t)c, k, &r);
                printf("%llu %d %lld %lld %d %d %d %d %d %d %lld %d\n", c, r.status, (long long)r.s,
                       (long long)r.steps, r.dispx, r.dispy, r.bx0, r.by0, r.bx1, r.by1, r.s_check, r.bbox_check_ok);
                ncfg++; if (r.status == 0) ncert++;
                if (r.s_check != r.s) nmis++;
                if (!r.bbox_check_ok) nbboxbad++;
            }
            fclose(f);
        } else {
            for (uint64_t cfg = lo; cfg < hi; cfg++) {
                resb_t r; runb(cfg, k, &r);
                printf("%llu %d %lld %lld %d %d %d %d %d %d %lld %d\n", (unsigned long long)cfg, r.status, (long long)r.s,
                       (long long)r.steps, r.dispx, r.dispy, r.bx0, r.by0, r.bx1, r.by1, r.s_check, r.bbox_check_ok);
                ncfg++; if (r.status == 0) ncert++;
                if (r.s_check != r.s) nmis++;
                if (!r.bbox_check_ok) nbboxbad++;
            }
        }
        fprintf(stderr, "b: configs=%lld certified=%lld onset_mismatch=%lld bbox_mismatch=%lld\n",
                (long long)ncfg, (long long)ncert, (long long)nmis, (long long)nbboxbad);
        return 0;
    }
    if (!strcmp(mode, "probe")) {
        /* unbounded probe: report the smallest period p <= pmax that holds over the
         * last WINDOW turns, the drift over p, and the extent reached. */
        int a = 2;
        NCOL = atoi(argv[a++]);
        int k = atoi(argv[a++]);
        CAP = atoll(argv[a++]);
        int ns = atoi(argv[a++]);
        sm_state = strtoull(argv[a++], 0, 10);
        int PMAX = atoi(argv[a++]);
        parse_rule(argc > a ? argv[a] : NULL);
        tbits = calloc((size_t)((CAP >> 3) + 2), 1);
        px = malloc(sizeof(int32_t) * (size_t)(CAP + 2));
        py = malloc(sizeof(int32_t) * (size_t)(CAP + 2));
        tlx = malloc(sizeof(int32_t) * (size_t)(CAP + 2));
        tly = malloc(sizeof(int32_t) * (size_t)(CAP + 2));
        tlf = malloc(sizeof(int64_t) * (size_t)(CAP + 2));
        hused = malloc(sizeof(int32_t) * (size_t)(CAP + 2));
        uint64_t total = 1;
        for (int i = 0; i < k * k; i++) total *= (uint64_t)NCOL;
        int WINDOW = 40000;
        if (WINDOW > CAP / 2) WINDOW = (int)(CAP / 2);
        for (int s = 0; s < ns; s++) {
            uint64_t cfg = sm_next() % total;
            int dig[64];
            decode(cfg, k, dig);
            int xmin = -(k / 2), ymin = -(k / 2);
            hclear();
            memset(tbits, 0, (size_t)((CAP >> 3) + 2));
            for (int i = 0; i < k * k; i++) {
                int c = dig[i];
                if (c) {
                    int cx = xmin + i % k, cy = ymin + i / k;
                    long sl = hslot(cx, cy);
                    hkey[sl] = ((int64_t)cx << 32) | (uint32_t)cy;
                    hcol[sl] = (uint8_t)c; hfirst[sl] = 0;
                    hused[nhused++] = (int32_t)sl;
                    tlx[ntl] = cx; tly[ntl] = cy; tlf[ntl] = 0; ntl++;
                }
            }
            int x = 0, y = 0, dir = 0;
            int64_t n = 0, ext = 0;
            px[0] = 0; py[0] = 0;
            while (n < CAP) {
                n++;
                long sl = hslot(x, y);
                int col = (hkey[sl] == EMPTY) ? 0 : (int)hcol[sl];
                int t = (TURNT[col] == 1);
                dir = (dir + TURNT[col]) & 3;
                int nc = (col + 1) % NCOL;
                if (hkey[sl] == EMPTY) {
                    hkey[sl] = ((int64_t)x << 32) | (uint32_t)y;
                    hcol[sl] = (uint8_t)nc; hfirst[sl] = (int32_t)n;
                    hused[nhused++] = (int32_t)sl;
                    tlx[ntl] = x; tly[ntl] = y; tlf[ntl] = n; ntl++;
                } else hcol[sl] = (uint8_t)nc;
                x += DX[dir]; y += DY[dir];
                px[n] = x; py[n] = y;
                bitset(n, t);
                int64_t ax = x < 0 ? -x : x, ay = y < 0 ? -y : y;
                if (ax > ext) ext = ax;
                if (ay > ext) ext = ay;
            }
            int found = 0, bestp = 0;
            int64_t start = n - WINDOW;
            if (start < 1) start = 1;
            for (int p = 1; p <= PMAX && !found; p++) {
                if (start - p < 0) break;
                int ok = 1;
                for (int64_t m = n; m > start && ok; m--) if (bitat(m) != bitat(m - p)) ok = 0;
                if (ok) { found = 1; bestp = p; }
            }
            if (found) {
                int64_t m = n - bestp;
                printf("sample %d cfg %llu steps %lld period %d disp %d,%d extent %lld\n",
                       s, (unsigned long long)cfg, (long long)n, bestp, px[n] - px[m], py[n] - py[m], (long long)ext);
            } else {
                printf("sample %d cfg %llu steps %lld period none extent %lld\n",
                       s, (unsigned long long)cfg, (long long)n, (long long)ext);
            }
        }
        return 0;
    }
    fprintf(stderr, "unknown mode\n");
    return 2;
}

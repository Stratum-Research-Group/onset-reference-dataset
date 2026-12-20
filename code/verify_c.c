/* verify_c.c -- independent C verifier for one certificate, and a sweep driver.
 *
 * Written from the definition, not derived from onset_a.c or onset_b.c: the grid
 * is cleared with a generation stamp instead of a touched list, the trace ring is
 * indexed differently, and the comparison is field by field against the record.
 * It exists so that every certificate in the dataset can be checked at
 * enumeration speed rather than at Python speed.
 *
 * Conventions (CONVENTIONS.md): the k by k box is centred on the ant, digit i of
 * the configuration in base ncol is the colour of (xmin + i%k, ymin + i/k) with
 * xmin = ymin = -(k/2); the ant starts at (0,0) facing north; a step reads the
 * colour under the ant, turns by the rule letter for that colour (R = +1, L = +3),
 * repaints the cell (c+1) mod ncol and moves one cell; onset s is the last step at
 * which the turn differs from the turn P steps earlier; the certificate completes
 * at the first n >= s + 21*P with both displacement components nonzero and the ant
 * MARGIN = 20 cells beyond the box recorded at step s in both axes.
 *
 * Build: gcc -O2 -o verify_c verify_c.c
 * Sweep: ./verify_c <ncol> <k> <rule> <period> <cap> <grid> <records.csv> ...
 * One:   ./verify_c <ncol> <k> <rule> <period> <cap> <grid> --one <cfg>
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

#define NPERIODS 20
#define MARGIN   20

static const int SX[4] = {0, 1, 0, -1};
static const int SY[4] = {1, 0, -1, 0};

static int GRID, ORIGIN, NCOL, PERIOD, TURN[8];
static long long CAP;
static int32_t *gen;          /* generation stamp per cell */
static uint8_t *col;          /* colour per cell */
static int32_t cur_gen;

static int32_t *tx, *ty;      /* positions, for the displacement onset */
static uint8_t *tturn;        /* turn per step */
static int32_t *tbx0, *tbx1, *tby0, *tby1;

typedef struct {
    int status; long long s, steps; int dx, dy, fx, fy, bx0, by0, bx1, by1;
    int pdisp; long long sdisp;
} res_t;

static int parse_rule(const char *r)
{
    if ((int)strlen(r) != NCOL) return 0;
    for (int i = 0; i < NCOL; i++) {
        if (r[i] == 'R' || r[i] == 'r') TURN[i] = 1;
        else if (r[i] == 'L' || r[i] == 'l') TURN[i] = 3;
        else return 0;
    }
    return 1;
}

static int colour_of(uint64_t cfg, int idx)
{
    uint64_t v = cfg;
    for (int i = 0; i < idx; i++) v /= (uint64_t)NCOL;
    return (int)(v % (uint64_t)NCOL);
}

static void recompute(uint64_t cfg, int k, res_t *r)
{
    cur_gen++;
    int xmin = -(k / 2), ymin = -(k / 2);
    int bx0 = ORIGIN, by0 = ORIGIN, bx1 = ORIGIN, by1 = ORIGIN;
    for (int i = 0; i < k * k; i++) {
        int c = colour_of(cfg, i);
        if (!c) continue;
        int cx = ORIGIN + xmin + i % k, cy = ORIGIN + ymin + i / k;
        col[cy * GRID + cx] = (uint8_t)c;
        gen[cy * GRID + cx] = cur_gen;
        if (cx < bx0) bx0 = cx;
        if (cx > bx1) bx1 = cx;
        if (cy < by0) by0 = cy;
        if (cy > by1) by1 = cy;
    }
    int x = ORIGIN, y = ORIGIN, d = 0;
    long long L = 0, n = 0;
    int status = 1, dx = 0, dy = 0;
    long long certlen = (long long)(NPERIODS + 1) * PERIOD;
    int sb0 = bx0, sb1 = bx1, sc0 = by0, sc1 = by1;

    tx[0] = x; ty[0] = y; tturn[0] = 0;
    tbx0[0] = bx0; tbx1[0] = bx1; tby0[0] = by0; tby1[0] = by1;

    while (n < CAP) {
        n++;
        int idx = y * GRID + x;
        int c = (gen[idx] == cur_gen) ? col[idx] : 0;
        int t = (TURN[c] == 1);
        d = (d + TURN[c]) & 3;
        col[idx] = (uint8_t)((c + 1) % NCOL);
        gen[idx] = cur_gen;
        if (x < bx0) bx0 = x; else if (x > bx1) bx1 = x;
        if (y < by0) by0 = y; else if (y > by1) by1 = y;
        x += SX[d]; y += SY[d];
        if (x <= 0 || x >= GRID - 1 || y <= 0 || y >= GRID - 1) { status = 2; break; }
        if (n > PERIOD) {
            long long pn = n - PERIOD;
            if (tturn[pn] != (uint8_t)t) {
                L = pn;
                sb0 = tbx0[pn]; sb1 = tbx1[pn]; sc0 = tby0[pn]; sc1 = tby1[pn];
            }
        }
        tx[n] = x; ty[n] = y; tturn[n] = (uint8_t)t;
        tbx0[n] = bx0; tbx1[n] = bx1; tby0[n] = by0; tby1[n] = by1;
        if (n >= L + certlen) {
            long long pn = n - PERIOD;
            dx = x - tx[pn]; dy = y - ty[pn];
            if (dx && dy) {
                int okx = dx > 0 ? (x >= sb1 + MARGIN) : (x <= sb0 - MARGIN);
                int oky = dy > 0 ? (y >= sc1 + MARGIN) : (y <= sc0 - MARGIN);
                if (okx && oky) { status = 0; break; }
            }
        }
    }
    if (status == 1 && n >= L + certlen && (dx == 0 || dy == 0)) status = 3;

    r->status = status; r->s = L; r->steps = n;
    r->dx = dx; r->dy = dy;
    r->fx = x - ORIGIN; r->fy = y - ORIGIN;
    r->bx0 = sb0 - ORIGIN; r->by0 = sc0 - ORIGIN;
    r->bx1 = sb1 - ORIGIN; r->by1 = sc1 - ORIGIN;
    r->pdisp = 0; r->sdisp = -1;

    if (status == 0) {
        long long T = n, win = 1200, base = T - win;
        if (base < 0) base = 0;
        if (base < L) base = L;
        for (int p = 1; p <= 200 && p < win / 3; p++) {
            long long ddx = tx[T] - tx[T - p], ddy = ty[T] - ty[T - p];
            long long i = T - p;
            int ok = 1;
            long long lo = L + p;
            if (lo < base) lo = base;
            if (i <= lo) continue;
            while (i > lo) {
                if (tx[i] - tx[i - p] != ddx || ty[i] - ty[i - p] != ddy) { ok = 0; break; }
                i--;
            }
            if (ok) { r->pdisp = p; break; }
        }
        if (r->pdisp > 0) {
            int p = r->pdisp;
            long long ddx = tx[T] - tx[T - p], ddy = ty[T] - ty[T - p];
            long long fs = T - p;
            while (fs >= p && tx[fs] - tx[fs - p] == ddx && ty[fs] - ty[fs - p] == ddy) fs--;
            r->sdisp = fs;
        }
    }
}

/* split a CSV line into fields in place; returns the number of fields found */
static int split_fields(char *line, char **f, int max)
{
    int n = 0;
    char *p = line;
    while (n < max) {
        f[n++] = p;
        char *c = strchr(p, ',');
        if (!c) break;
        *c = 0;
        p = c + 1;
    }
    if (n > 0) {
        size_t L = strlen(f[n - 1]);
        while (L && (f[n - 1][L - 1] == '\n' || f[n - 1][L - 1] == '\r')) f[n - 1][--L] = 0;
    }
    return n;
}

/* returns 1 when the record verifies */
static int check_line(char *line, int k, int *nbad, char *why, size_t whylen)
{
    unsigned long long cfg;
    int st, dx, dy, fx, fy, bx0 = 0, by0 = 0, bx1 = 0, by1 = 0;
    long long s, steps;
    char pdisp[16], sdisp[16];
    char *f[16];
    int n = split_fields(line, f, 16);
    if (n < 15) return 0;
    cfg = strtoull(f[0], 0, 10);
    st = atoi(f[1]);
    s = atoll(f[2]);
    steps = atoll(f[3]);
    dx = atoi(f[4]);
    dy = atoi(f[5]);
    fx = atoi(f[6]);
    fy = atoi(f[7]);
    /* f[8..11] is the box: empty (null) when there is no certificate, numeric when
     * there is. pdisp and sdisp keep their own na convention, which is separate. */
    int box_null = (f[8][0] == 0);
    if (!box_null) { bx0 = atoi(f[8]); by0 = atoi(f[9]); bx1 = atoi(f[10]); by1 = atoi(f[11]); }
    snprintf(pdisp, sizeof pdisp, "%s", f[12]);
    snprintf(sdisp, sizeof sdisp, "%s", f[13]);
    res_t r;
    recompute(cfg, k, &r);
    *nbad = 0;
    if (st != r.status) { (*nbad)++; snprintf(why, whylen, "status %d vs %d", st, r.status); return 0; }
    if (s != r.s) { (*nbad)++; snprintf(why, whylen, "s %lld vs %lld", s, r.s); return 0; }
    if (steps != r.steps) { (*nbad)++; snprintf(why, whylen, "steps %lld vs %lld", steps, r.steps); return 0; }
    if (dx != r.dx || dy != r.dy) { (*nbad)++; snprintf(why, whylen, "drift (%d,%d) vs (%d,%d)", dx, dy, r.dx, r.dy); return 0; }
    if (fx != r.fx || fy != r.fy) { (*nbad)++; snprintf(why, whylen, "pos (%d,%d) vs (%d,%d)", fx, fy, r.fx, r.fy); return 0; }
    /* a null box is correct exactly when there is no certificate, and a numeric
     * box is correct exactly when there is one */
    if (r.status != 0) {
        if (!box_null) { (*nbad)++; snprintf(why, whylen, "bbox present but no onset step"); return 0; }
    } else if (box_null) {
        (*nbad)++; snprintf(why, whylen, "bbox null but certificate present"); return 0;
    } else if (bx0 != r.bx0 || by0 != r.by0 || bx1 != r.bx1 || by1 != r.by1) {
        (*nbad)++; snprintf(why, whylen, "bbox vs (%d,%d,%d,%d)", r.bx0, r.by0, r.bx1, r.by1); return 0;
    }
    /* na is the only correct value when the detector found no period, and a
     * numeric value is the only correct value when it did */
    if (!strcmp(pdisp, "na")) {
        if (r.pdisp != 0) { (*nbad)++; snprintf(why, whylen, "pdisp na but recomputed %d", r.pdisp); return 0; }
    } else if (r.pdisp == 0) {
        (*nbad)++; snprintf(why, whylen, "pdisp %s but not computable", pdisp); return 0;
    } else if (atoi(pdisp) != r.pdisp) {
        (*nbad)++; snprintf(why, whylen, "pdisp %s vs %d", pdisp, r.pdisp); return 0;
    }
    if (!strcmp(sdisp, "na")) {
        if (r.sdisp != -1) { (*nbad)++; snprintf(why, whylen, "sdisp na but recomputed %lld", r.sdisp); return 0; }
    } else if (r.sdisp == -1) {
        (*nbad)++; snprintf(why, whylen, "sdisp %s but not computable", sdisp); return 0;
    } else if (atoll(sdisp) != r.sdisp) {
        (*nbad)++; snprintf(why, whylen, "sdisp %s vs %lld", sdisp, r.sdisp); return 0;
    }
    return 1;
}

int main(int argc, char **argv)
{
    if (argc < 8) {
        fprintf(stderr, "usage: %s <ncol> <k> <rule> <period> <cap> <grid> <records.csv ... | --one cfg>\n", argv[0]);
        return 2;
    }
    NCOL = atoi(argv[1]); int k = atoi(argv[2]);
    const char *rule = argv[3]; PERIOD = atoi(argv[4]);
    CAP = atoll(argv[5]); GRID = atoi(argv[6]); ORIGIN = GRID / 2;
    if (!parse_rule(rule)) { fprintf(stderr, "bad rule\n"); return 2; }

    gen = calloc((size_t)GRID * GRID, sizeof(int32_t));
    col = calloc((size_t)GRID * GRID, 1);
    tx = malloc(sizeof(int32_t) * (size_t)(CAP + 2));
    ty = malloc(sizeof(int32_t) * (size_t)(CAP + 2));
    tturn = malloc((size_t)(CAP + 2));
    tbx0 = malloc(sizeof(int32_t) * (size_t)(CAP + 2));
    tbx1 = malloc(sizeof(int32_t) * (size_t)(CAP + 2));
    tby0 = malloc(sizeof(int32_t) * (size_t)(CAP + 2));
    tby1 = malloc(sizeof(int32_t) * (size_t)(CAP + 2));
    if (!gen || !col || !tx || !ty || !tturn || !tbx0 || !tbx1 || !tby0 || !tby1) {
        fprintf(stderr, "alloc failed\n"); return 1;
    }

    if (!strcmp(argv[7], "--one")) {
        res_t r;
        recompute(strtoull(argv[8], NULL, 10), k, &r);
        printf("cfg=%s status=%d s=%lld steps=%lld drift=(%d,%d) pos=(%d,%d) bbox=(%d,%d,%d,%d) pdisp=%d sdisp=%lld\n",
               argv[8], r.status, r.s, r.steps, r.dx, r.dy, r.fx, r.fy,
               r.bx0, r.by0, r.bx1, r.by1, r.pdisp, r.sdisp);
        return 0;
    }

    long long ok = 0, bad = 0, skipped = 0;
    for (int a = 7; a < argc; a++) {
        FILE *f = fopen(argv[a], "r");
        if (!f) { perror(argv[a]); return 1; }
        char line[4096];
        if (!fgets(line, sizeof line, f)) { fclose(f); continue; }   /* header */
        while (fgets(line, sizeof line, f)) {
            if (line[0] == '#' || line[0] == '\n') { skipped++; continue; }
            int nbad = 0; char why[128] = "";
            if (check_line(line, k, &nbad, why, sizeof why)) ok++;
            else {
                bad++;
                if (bad <= 10) {
                    char cfg[32] = "";
                    sscanf(line, "%31[^,]", cfg);
                    printf("FAIL %s: %s\n", cfg, why);
                }
            }
        }
        fclose(f);
    }
    printf("verified %lld  failed %lld  skipped %lld\n", ok, bad, skipped);
    return bad ? 1 : 0;
}

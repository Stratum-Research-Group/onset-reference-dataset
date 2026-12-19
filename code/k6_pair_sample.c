/* k6_pair_sample.c -- per-rule outcomes for a systematic sample of the k = 6
 * general turmite rule space on the open plane, at a chosen step window.
 *
 * Same protocol as k6census_openplane.c, unchanged:
 *   - rule decoding: index in base 24, colour c digit = turn[c]*6 + nxt[c],
 *     turn in {0=N,1=L,2=U,3=R}, nxt in 0..5
 *   - unbounded lattice, all colour 0, ant at (0,0) facing East
 *   - period search p = 1..200 over the last win = 1,200 steps
 *   - onset = the census's backward scan from T - p, reported one below the last
 *     index at which the period relation holds (same off-by-one as the census)
 *   - non-interacting = distinct cells visited >= T
 *   - highway = settled && (dx,dy not both 0) && not non-interacting
 *
 * Differences from the census binary, all deliberate:
 *   - no turn[0] == 0 shortcut: every rule is stepped honestly, so the shortcut
 *     in the census is cross-checked by this program rather than copied
 *   - the step window is a parameter, and cells/radius are int32 so they cannot
 *     overflow at large windows
 *   - one CSV row per rule, so two runs at different windows can be paired rule
 *     by rule
 *
 * Build: gcc -O3 -o k6_pair_sample k6_pair_sample.c
 * Run:   ./k6_pair_sample --start 12345 --stride 38221 --count 5000 --steps 12000
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

static const int DX[4] = {1, 0, -1, 0};
static const int DY[4] = {0, 1, 0, -1};

static inline uint32_t hashxy(int32_t x, int32_t y) {
    uint32_t h = ((uint32_t)x * 73856093u) ^ ((uint32_t)y * 19349663u);
    h ^= h >> 13;
    return h;
}

int main(int argc, char **argv) {
    long start = 0, stride = 1, count = 1000, T = 12000;
    int win = 1200, PMAX = 200;

    for (int i = 1; i < argc; i++) {
        if (!strcmp(argv[i], "--start")) start = atoll(argv[++i]);
        else if (!strcmp(argv[i], "--stride")) stride = atoll(argv[++i]);
        else if (!strcmp(argv[i], "--count")) count = atoll(argv[++i]);
        else if (!strcmp(argv[i], "--steps")) T = atoll(argv[++i]);
        else if (!strcmp(argv[i], "--win")) win = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--pmax")) PMAX = atoi(argv[++i]);
        else { fprintf(stderr, "unknown arg %s\n", argv[i]); return 2; }
    }
    if (T <= win) { fprintf(stderr, "steps must exceed win\n"); return 2; }

    unsigned hbits = 12;
    while (hbits < 27 && (1L << hbits) < 4 * T) hbits++;
    uint32_t HSIZE = 1u << hbits, HMASK = HSIZE - 1;

    int32_t *hx = (int32_t *)malloc(sizeof(int32_t) * (size_t)HSIZE);
    int32_t *hy = (int32_t *)malloc(sizeof(int32_t) * (size_t)HSIZE);
    uint8_t *hv = (uint8_t *)malloc((size_t)HSIZE);
    uint8_t *hused = (uint8_t *)calloc((size_t)HSIZE, 1);
    int32_t *touched = (int32_t *)malloc(sizeof(int32_t) * (size_t)HSIZE);
    int32_t *touched_prev = (int32_t *)malloc(sizeof(int32_t) * (size_t)HSIZE);
    int32_t *px = (int32_t *)malloc(sizeof(int32_t) * (size_t)(T + 2));
    int32_t *py = (int32_t *)malloc(sizeof(int32_t) * (size_t)(T + 2));
    if (!hx || !hy || !hv || !hused || !touched || !touched_prev || !px || !py) { fprintf(stderr, "alloc fail\n"); return 1; }

    int ntouched_prev = 0;
    printf("rule,steps,cells,radius,period,onset,dx,dy,settled,nonint,highway\n");

    for (long i = 0; i < count; i++) {
        long r = (start + stride * i) % 191102976L;

        int turn[6], nxt[6];
        long rem = r;
        for (int c = 0; c < 6; c++) {
            int dig = (int)(rem % 24L);
            rem /= 24L;
            turn[c] = dig / 6;
            nxt[c] = dig % 6;
        }

        /* clear only the slots the previous rule touched, as the census does */
        for (int j = 0; j < ntouched_prev; j++) hused[touched_prev[j]] = 0;
        ntouched_prev = 0;

        int x = 0, y = 0, d = 0, maxr = 0, ntouched = 0;
        px[0] = 0; py[0] = 0;

        for (long step = 1; step <= T; step++) {
            uint32_t idx = hashxy(x, y) & HMASK;
            int c = 0, found = 0;
            while (hused[idx]) {
                if (hx[idx] == x && hy[idx] == y) {
                    c = hv[idx];
                    hv[idx] = (uint8_t)nxt[c];
                    found = 1;
                    break;
                }
                idx = (idx + 1u) & HMASK;
            }
            if (!found) {
                c = 0;
                hused[idx] = 1;
                if (ntouched < (int)HSIZE) touched[ntouched++] = (int32_t)idx;
                hx[idx] = x; hy[idx] = y;
                hv[idx] = (uint8_t)nxt[0];
            }
            d = (d + turn[c]) & 3;
            x += DX[d];
            y += DY[d];
            px[step] = x;
            py[step] = y;
            int ax = x < 0 ? -x : x;
            int ay = y < 0 ? -y : y;
            int rad = ax > ay ? ax : ay;
            if (rad > maxr) maxr = rad;
        }

        int is_nonint = (ntouched >= T);

        int per = 0, odx = 0, ody = 0;
        int base = (int)(T - win);
        for (int p = 1; p <= PMAX && p < win / 3; p++) {
            int ddx = px[T] - px[T - p];
            int ddy = py[T] - py[T - p];
            int k = (int)(T - p);
            int ok = 1;
            while (k > base) {
                if (px[k] - px[k - p] != ddx || py[k] - py[k - p] != ddy) { ok = 0; break; }
                k--;
            }
            if (ok) { per = p; odx = ddx; ody = ddy; break; }
        }

        int onset = -1;
        if (per > 0) {
            int fs = (int)(T - per);
            while (fs >= per && px[fs] - px[fs - per] == odx && py[fs] - py[fs - per] == ody) fs--;
            onset = fs;
        }
        int highway = (per > 0 && (odx != 0 || ody != 0) && !is_nonint);

        printf("%ld,%ld,%d,%d,%d,%d,%d,%d,%d,%d,%d\n",
               r, T, ntouched, maxr, per, onset, odx, ody,
               per > 0 ? 1 : 0, is_nonint ? 1 : 0, highway ? 1 : 0);

        /* keep this rule's touched slots for the next rule's reset */
        for (int j = 0; j < ntouched; j++) touched_prev[j] = touched[j];
        ntouched_prev = ntouched;
    }
    return 0;
}

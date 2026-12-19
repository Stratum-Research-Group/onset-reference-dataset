/* k6capraise.c -- single-rule cap raise for the k=6 open-plane census.
 *
 * Purpose: take ONE rule index and replay it under exactly the census protocol
 * (k6census_openplane.c) with the step window raised, to find out whether the
 * 12,000-step window was censoring that rule's onset.
 *
 * Everything that defines the protocol is copied unchanged from
 * k6census_openplane.c:
 *   - rule decoding: r in base 24, colour c digit = turn[c]*6 + nxt[c],
 *     turn in {0=N,1=L,2=U,3=R}, nxt in 0..5
 *   - unbounded lattice, all colour 0, ant at (0,0) facing East
 *   - period search p = 1..200 over the last win = 1,200 steps
 *   - onset = the census's backward scan from T - p, reported one below the
 *     last index at which the period relation still holds (same off-by-one as
 *     the census, so the 12,000-step run reproduces the census value exactly)
 *   - highway = settled && (dx,dy not both 0) && not non-interacting
 *   - non-interacting = distinct cells visited >= T
 * The only things that change: the step window T is a parameter, the hash table
 * and the trajectory arrays are sized from T, and nvis/maxr are int32 instead
 * of uint16 so they cannot overflow at large T.
 *
 * Build: gcc -O3 -o k6capraise k6capraise.c
 * Run:   ./k6capraise --rule 534735 --steps 12000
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
    long rule = 534735;
    long T = 12000;
    int win = 1200, PMAX = 200;

    for (int i = 1; i < argc; i++) {
        if (!strcmp(argv[i], "--rule")) rule = atoll(argv[++i]);
        else if (!strcmp(argv[i], "--steps")) T = atoll(argv[++i]);
        else if (!strcmp(argv[i], "--win")) win = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--pmax")) PMAX = atoi(argv[++i]);
        else { fprintf(stderr, "unknown arg %s\n", argv[i]); return 2; }
    }
    if (T <= win) { fprintf(stderr, "steps must exceed win\n"); return 2; }

    int turn[6], nxt[6];
    long rem = rule;
    for (int c = 0; c < 6; c++) {
        int dig = (int)(rem % 24L);
        rem /= 24L;
        turn[c] = dig / 6;
        nxt[c] = dig % 6;
    }

    unsigned hbits = 12;
    while (hbits < 27 && (1L << hbits) < 4 * T) hbits++;
    uint32_t HSIZE = 1u << hbits, HMASK = HSIZE - 1;

    int32_t *hx = (int32_t *)malloc(sizeof(int32_t) * (size_t)HSIZE);
    int32_t *hy = (int32_t *)malloc(sizeof(int32_t) * (size_t)HSIZE);
    uint8_t *hv = (uint8_t *)malloc((size_t)HSIZE);
    uint8_t *hused = (uint8_t *)calloc((size_t)HSIZE, 1);
    int32_t *touched = (int32_t *)malloc(sizeof(int32_t) * (size_t)HSIZE);
    int32_t *px = (int32_t *)malloc(sizeof(int32_t) * (size_t)(T + 2));
    int32_t *py = (int32_t *)malloc(sizeof(int32_t) * (size_t)(T + 2));
    if (!hx || !hy || !hv || !hused || !touched || !px || !py) { fprintf(stderr, "alloc fail\n"); return 1; }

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
            touched[ntouched++] = (int32_t)idx;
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

    /* period detection, identical to the census */
    int per = 0, onset = -1, odx = 0, ody = 0;
    int base = (int)(T - win);
    for (int p = 1; p <= PMAX && p < win / 3; p++) {
        int dx = px[T] - px[T - p];
        int dy = py[T] - py[T - p];
        int i = (int)(T - p);
        int ok = 1, start = i;
        while (i > base) {
            if (px[i] - px[i - p] != dx || py[i] - py[i - p] != dy) { ok = 0; break; }
            i--;
            start = i;
        }
        if (ok) { per = p; onset = start; odx = dx; ody = dy; break; }
    }

    /* backward onset scan across the whole trajectory, identical to the census */
    int full_onset = -1;
    if (per > 0) {
        int fs = (int)(T - per);
        while (fs >= per && px[fs] - px[fs - per] == odx && py[fs] - py[fs - per] == ody) fs--;
        full_onset = fs;
    }

    printf("{\n");
    printf("  \"rule\": %ld,\n", rule);
    printf("  \"turn\": [%d,%d,%d,%d,%d,%d],\n", turn[0], turn[1], turn[2], turn[3], turn[4], turn[5]);
    printf("  \"nxt\": [%d,%d,%d,%d,%d,%d],\n", nxt[0], nxt[1], nxt[2], nxt[3], nxt[4], nxt[5]);
    printf("  \"steps\": %ld,\n", T);
    printf("  \"win\": %d,\n", win);
    printf("  \"pmax\": %d,\n", PMAX);
    printf("  \"cells\": %d,\n", ntouched);
    printf("  \"radius\": %d,\n", maxr);
    printf("  \"non_interacting\": %s,\n", is_nonint ? "true" : "false");
    printf("  \"settled\": %s,\n", per > 0 ? "true" : "false");
    printf("  \"period\": %d,\n", per);
    printf("  \"period_at_cap\": %s,\n", (per == PMAX) ? "true" : "false");
    printf("  \"onset\": %d,\n", full_onset);
    printf("  \"onset_lower_bound_only\": true,\n");
    printf("  \"dx\": %d,\n", odx);
    printf("  \"dy\": %d,\n", ody);
    printf("  \"highway\": %s,\n", (per > 0 && (odx != 0 || ody != 0) && !is_nonint) ? "true" : "false");
    printf("  \"end_x\": %d,\n", x);
    printf("  \"end_y\": %d\n", y);
    printf("}\n");
    return 0;
}

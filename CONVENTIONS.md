# Conventions

Every number in this repository uses the definitions below. They are the conventions of
`evanmack45/langtons-ant-highway` (`research/CONVENTIONS.md`), generalised from two colours to N,
so that the two-colour histograms here can be compared line for line with that repository's. The
files themselves are not byte-identical: the histograms here carry a six-line provenance header and
name the first column `onset` where the external files have no header and name it `s`. See
results/external_two_colour_check.txt.

## The system

- Infinite grid Z^2. Each cell holds one of N colours, 0 to N-1. All cells are colour 0 except an
  explicitly given finite set.
- The ant starts at (0,0) facing North. Directions N=(0,+1), E=(+1,0), S=(0,-1), W=(-1,0). A right
  turn is clockwise (N->E), a left turn is counter-clockwise (N->W).
- A **rule** is one turn per colour: a string over {R,L} of length N, read as the turn taken on
  colour 0, 1, ..., N-1. The classic rule is `RL`: right on white, left on black.
- One step: read the colour c under the ant; rotate by the rule's turn for c; repaint the cell as
  (c+1) mod N; move forward one cell in the new heading. The ant does not read the colour it
  repaints to, only the one it landed on.
- Turn trace t[n] = 1 if step n turned right, else 0.

## Configuration index

For a k x k box, the index is the base-N number whose digit i (0 <= i < k*k) is the colour of cell
(xmin + i mod k, ymin + i div k) with xmin = ymin = -(k div 2). So the box is
-k/2 <= x,y < k/2 for even k and -floor(k/2) <= x,y <= floor(k/2) for odd k, and the origin cell is
always in the box. Index 0 is the all-zero colouring.

## Onset step

s = max { n >= 1 : t[n] != t[n+P] }, or 0 if there is no mismatch, where P is the rule's highway
period. P = 104 for the classic two-colour rule. For the multi-colour rules P is the period the
rule's own highway has, measured by `onset_b probe` and stated with every result; where a rule has
no highway, no run can certify and P is irrelevant.

## Certificate

A run stops at the first step n with

1. n >= s + (1 + 20) P, so that t[k] == t[k+P] has been verified for at least 20 x P consecutive
   indices k;
2. both components of the displacement pos(n) - pos(n-P) nonzero;
3. the ant at least 20 cells beyond the bounding box of every cell modified up to step s (including
   the initial cells and the origin) in both coordinates, in its direction of travel.

The onset s is unaffected by the certificate; the certificate only decides when the run may stop and
is reported separately. Status values: 0 certified, 1 step cap reached, 2 grid boundary reached,
3 periodic but not travelling (a zero displacement component, e.g. the all-right rule, which spins
in a four-cell loop for ever).

STRICT mode adds, and must not certify earlier than the default rule: the heading after n equals the
heading after n-P; every one of the last P positions clears the box by 20; and the span of the last P
positions is narrower than the drift accumulated over the 20 verified periods.

## The bounding box column

The records carry four box columns, `bx0,by0,bx1,by1`, in cells, relative to the origin. They are the
smallest axis-aligned rectangle containing every cell modified up to and including the onset step s,
the initial rule cells and the origin cell included. This is the same rectangle that certificate
condition 3 uses, so a reader can check a certificate against the box in the same row.

The box is defined only where s exists. A run with no certificate has no onset step, so it has no
box: the four fields are empty, which is a null, and never 0 and never the extent at the end of the
run. In a CSV that is an empty field, `cfg,status,s,steps,dispx,dispy,fx,fy,,,,,pdisp,sdisp,class`; in
a table it is NULL. Both implementations follow this, and `verify_c` enforces it in both directions:
a numeric box on a row with no certificate fails, and a null box on a certified row fails. `pdisp` and
`sdisp` keep their own separate `na` convention because they are text columns by construction.

## Where these differ from the external work

- The external repository is two colours only. The N-colour generalisation above is this
  repository's, and the choice of rule is a free parameter; every rule is enumerated where it is
  affordable and the rule is printed with every result.
- The external default pass uses a 4096 x 4096 dense grid. Runs here use the same dense grid for two
  colours and a sparse hash grid (unbounded plane, implementation B) or a 16384 x 16384 dense grid
  for the multi-colour passes, whose ants travel much further; boundary hits are reported as status 2
  and none occurred.
- The step cap is 5,000,000 for the two-colour passes, the same as the external work, and is stated
  per multi-colour pass (20,000 for three colours at k <= 3, 200,000 for four colours at k = 3, and
  20,000 for five colours at k = 3).
- The paper's own detector (position-based, six consistent period pairs, 200 further periods) is a
  different and later-declaring convention. Numbers here are on the turn-trace convention above and
  are therefore directly comparable with the external repository, not with the paper's distances.

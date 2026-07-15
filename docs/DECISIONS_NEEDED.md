# Decisions needed

No human decision is required for the completed Stage 1/2/2.5 milestone. The
source-profile signs, normalization, PF-current direction, single-`2*pi`
convention, explicit pressure/F references, and signed Q definition have been
resolved and independently tested.

A real device scale or limiter would be new external input, not a silent choice
to make here. The follow-up external review supplied maintained readers and a
provenanced fixture; COCOS 3 is now uniquely established and requires no human
decision.

Do not add implementation preferences or minor repository choices here.

The M2 independent qualification found no new sign, normalization, `2*pi`,
COCOS, or multiple-physical-solution decision. The extra same-level roots in the
triangularity case are resolved by the explicit `R_inner/R_outer` constraints
and axis-containing topology. M3 must nevertheless specify its changed-current
physical model before implementation; that future model choice is not inferred
from the frozen forward solver.

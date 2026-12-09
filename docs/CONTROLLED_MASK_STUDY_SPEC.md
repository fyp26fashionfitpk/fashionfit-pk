# Controlled mask study - implementation contract

Preserve the two user-supplied website PNGs unchanged. Their exact request images,
mask and settings were not exported by that website build; mark them illustrative
and provenance-incomplete rather than claiming they are paired benchmark evidence.

Use the existing twenty frozen test cases without changing any split or pairing.
Validate all source/recipient images and reviewed semantic masks against the saved
protocol. For CatVTON, hold donor visible-fabric reference, target, seed (42), steps
(30), guidance (2.5), weights and preprocessing fixed. Run baseline, adapted and
reviewed-mask conditions in the same GPU process and record runtime identity.
Manual means an oracle derived from existing human-reviewed visible-fabric labels,
using the same replacement-mask policy; it is not a complete hidden-garment mask.
FASHN uses original donor photograph, pretrained weights and internal processing.
Reuse only hash/protocol-verified existing FASHN outputs and disclose that execution
occurred in a previous session. This is a system comparison, not a mask ablation.

Create inputs, references, semantic labels, edit masks, overlays, per-case galleries,
raw outputs, sidecars, protocol, progress, mask metrics, two independent review
packets and a private blind key. Record failures and filtered results. Preserve
ratings on resume. No local neural inference. No invented human scores, fit metrics,
FID on tiny unpaired data or automatic claims of cultural accuracy. Existing cases
have been inspected: all conclusions are exploratory. Bridal upper-body cannot
establish full lehenga/choli or donor dupatta transfer.

Acceptance: test tampered input/output refusal, deterministic mask comparison,
fixed reference across all CatVTON conditions, resume identity, reviewed-mask
requirement, coverage and honest incomplete-review reporting. Notebook Run All
prepares data then runs only missing GPU jobs and exports human-review packets.
Final product decision remains provisional until two complete human reviews exist.

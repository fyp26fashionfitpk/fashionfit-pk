# Product operation and release status

## Product decision

Default: official pretrained FASHN VTON 1.5, original model-photo or genuine flat-lay reference, front view. It does not use the externally adapted parser. Secondary: CatVTON with adapted four-class SegFormer masks. Segmentation is a measured research contribution, not a mandatory quality bottleneck for the product.

No validated CatVTON LoRA is deployed. No physical sizing, exact embroidery, whole-domain success or unseen-back accuracy claim is authorized by current evidence. Full bridal uses generic one-pieces conditioning and needs inspected results. Optional views remain disabled without their optional provider.

## Current Colab execution

Use the already mounted notebook:
https://colab.research.google.com/drive/12WXK3ii3Vz2PWmU2rODLoXuMpAKnAVWU

The running comparison preserves twenty frozen cases, hashes and generation settings. Its sixty CatVTON outputs use baseline, adapted and reviewed manual target masks. Twenty verified historical FASHN model-photo outputs supply a separate system comparison. Do not edit/reload the running generator or rerun setup mid-execution.

The final continuation cell verifies and extracts:
`Completion_2026-12-01/FashionFit_Completion_Additions_v2_2026-12-01.zip`

SHA-256: `63edd36df6052dbab5dcb844484fef8184ede39b70555e74464e22e73187a1dd`.

It reuses the mounted Drive, installs the official FASHN runtime, stops a prior live worker before loading a diagnostic model, executes eight domain diagnostics, prepares solo review postprocessing, then starts the updated authenticated live worker. Old package v1 stays immutable. Do not run the old and new continuation concurrently.

Drive root: `MyDrive/FashionFit_PK_Advisor_V4_2026-11-26`.

Evidence locations:

- `10_RUNS/04E_controlled_mask_comparison_v2_2026_12_01/`: protocol, mask metrics, sixty CatVTON outputs, verified FASHN copies, galleries and review packet.
- `10_RUNS/domain_acceptance_2026_12_01_v1/`: eight-case manifest, output CSV, runtime, images, sidecars and comparison panels.
- `10_RUNS/live_evidence_v4_5/<run_id>/`: exact decoded request pixels, result, applicable masks and manifest/ZIP for a live request.

The generation runner SHA remains frozen. Solo postprocessing must not masquerade as an original dual-review protocol or rerun generation under a changed identity. AI visual inspection is explicitly separate from human ratings.

## Website connection and test

1. Wait for the notebook to print local health success and its temporary tunnel URL.
2. Open the deployed studio. Paste that URL and the session token into Connect V4 GPU. Tokens stay private.
3. Select FASHN VTON 1.5. For a catalog donor choose Model-Worn; for a real isolated product choose Flat-Lay. Preset garments are demo assets, not newly collected ground truth.
4. Use the correct target age group. Adult/child outfit and recipient combinations route cross-age automatically. Adult bridal requires full-body coverage and full-outfit mode.
5. Click Generate once. The browser polls a job receipt. A cold T4 model can take several minutes; use the visible job state rather than submitting duplicates.
6. Inspect target identity, donor design, sleeve/hem shape, artifacts and unintended clothing changes. A completed request is not automatically visually accepted.
7. Download PNG and Run Evidence ZIP. Open the PNG and verify the archive contains the corresponding inputs/settings/output. CatVTON includes its edit mask; FASHN must not invent one.

## API contracts

- `GET /health`: nonsecret process/GPU/model/queue readiness.
- `GET /auth/verify`: verifies bearer credentials.
- `POST /jobs/vton`: multipart inputs and declared settings, returns HTTP 202 job receipt.
- `POST /jobs/segment`: authenticated segmentation receipt.
- `GET /jobs/{job_id}`: authenticated queued/running/completed/failed status and result.
- `GET /evidence/{32-hex-run-id}`: authenticated immutable ZIP for a generated run.
- Legacy synchronous `/vton` and `/segment` remain for explicit diagnostics.

The server validates categories, age/scope combinations and upload limits. GPU work is serialized. A timeout does not release a still-running slot. Request deduplication prevents repeated identical generation. Input changes invalidate stale UI results. A queue-full response means capacity is occupied, not that the model needs reinstallation.

## Recovery

Never reset Colab while files are writing. First inspect progress/logs. Frozen hashes or provenance errors require investigating the actual mismatch; do not disable verification. Re-run only a resumable execution cell after resolving the cause. A stale study writer lock requires checking that no process still owns it before manual recovery. Never auto-delete locks while GPU work may run.

If Colab disconnects, reconnect runtime/Drive and start the connector again. The tunnel URL changes. Show saved results only under the Static showcase label until live inference is available. The hosted UI is permanent enough for a demo; temporary Colab is not a 24/7 GPU service. For a commercial rollout, separately validate managed GPU hosting, model/data licenses, tenant isolation and retention policy.

## Recorded verification

The current code passed 36 Python tests before the final resume-regression addition, eight Node controller tests, three React component tests and the production build. Ten focused worker/domain tests passed after effective-setting fixes, and the new CPU regression verifies a failed gallery export resumes without rerunning inference. Updated full-suite results and actual live GPU/website evidence must be appended after execution; none may be inferred from test fixtures.

## Administrative checks

Official repository: https://github.com/fyp26fashionfitpk/fashionfit-pk . Keep global Git identity unchanged. Ambient CLI push access was unavailable; local commits are not claimed as remote publication. Institutional collaborator invitations, project email compliance, actual Missing Semester study and student manual test approval remain separately verifiable. This technical runbook cannot attest them on a student's behalf.

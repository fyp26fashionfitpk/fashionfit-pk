# Live connector correction

The website submits short authenticated requests to POST /jobs/vton or /jobs/segment, receives HTTP 202 with job_id, and polls authenticated GET /jobs/{job_id}. Queued/running/completed/failed are explicit states. Completion returns the existing result schema. Exact decoded inputs and settings deduplicate repeated submissions within a bounded, expiring in-memory registry. The old synchronous endpoints remain for local research smoke tests.

Both endpoint families share the same bounded executor admission. Browser disconnection stops polling, not GPU execution. HTTP 429 means no job was accepted; the client waits and retries without increasing admission. Completed results expire; a worker restart invalidates old jobs. No tokens or images are written to a public store.

Run All in the connector notebook starts the worker/tunnel and shows current queue status, without automatically scheduling GPU smoke generations. Optional smoke tests are explicitly enabled. Website UI reports waiting/loading/generating and automatically polls health. Existing experimental outputs and 03D are unchanged.

Verification: deterministic worker dedup/admission/failure tests, client polling/retry/cancellation tests, rendered component tests, frontend build and browser inspection. Real tunnel/GPU execution remains a separate check.

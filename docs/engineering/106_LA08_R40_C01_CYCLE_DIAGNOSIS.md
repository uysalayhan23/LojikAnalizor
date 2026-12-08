# R40-C01 — observed anchor-entry machine cycles (PARTIAL)
Base a3515f988796a6adc484bc00be29a6e2b0af62c1, tree 737a91ec68d707b084265701f368a210329cae35, parent f7bcb5575202e426e2364c11b8d970765a3b110f,379 sources. R39-R1 modal adapter 2/2 actual Tk interface-fixture tests and 5/5 remote blob check; LA05 native launcher NOT_RUN and unchanged. Exact prior nine sources in /tmp/la40, reused unchanged dwell_reference.runs and record reader. No new Actions or Library writes.
New cycle engine: explicit selected channel mask and 2..64 projected-state sequence (first anchor appears only first, adjacent states differ), nominal duration bounds. Observed entry to anchor through next observed entry, exclusive closing sample; initial anchor baseline does not prove entry. Complete cycle order and timing independent; prefix/unfinished counts separate, lower-bound open_above never complete long cycle. First observed mismatch including missing step at actual closing anchor; first/last/closing/mismatch navigation returns real page samples and verifies SHA256 twice. All exact counts, complete min/max/sum/n (mean derivable), first1000 per group, first64 state-duration steps per retained row, explicit truncation. LA02 blocks independent, LOST unobserved suffix excluded. User-configured bounds, no physical timing or causal/safety guarantee.
Actual Python3.13.5 python -m unittest -v test_cycle_diagnosis:8/8 PASS first run,0 FAIL/ERROR/SKIP,0.040s,100 random sample-level entry/order comparisons, complete matching2/different1 with independent short1/within1/long1, missing/extra step, initial anchor censor/open above, 1200 matching cycles and bounded preview,10M tick interval, invalid config/gap/cancel, actual LA04 page0 tick128 to page1 closing131, mutation reject, actual LOST/LA02. Log996 bytes SHA256 004d1cb0cbef25b24db87f5b1c430b2522ab8ff78f06ba8cb740f12d4bf8099d.
- host/cycle_diagnosis.py 5123 bytes blob 3150896252a10a91db744df9f00daa9c2fdddf20 SHA256 22636398cda77d5dbce9c2cd218d430fc1f86fa71bf785f7ed31c2e59cbb33a9
- host/test_cycle_diagnosis.py 5052 bytes blob 8b8fd1c8f1cd4281dca41ad8a3e9db7ffc128e08 SHA256 123d357a33b3a37cd7160b2e5c12f86387246b592af0fb8021386c2c8be8c48f
Raw log:
```
test_actual_cross_page_and_mutation (test_cycle_diagnosis.CycleRecordTests.test_actual_cross_page_and_mutation) ... ok
test_lost_and_independent_blocks (test_cycle_diagnosis.CycleRecordTests.test_lost_and_independent_blocks) ... ok
test_bounded_preview_and_counts (test_cycle_diagnosis.CycleTests.test_bounded_preview_and_counts) ... ok
test_complete_order_and_duration_independent (test_cycle_diagnosis.CycleTests.test_complete_order_and_duration_independent) ... ok
test_initial_anchor_is_not_start_and_open_above (test_cycle_diagnosis.CycleTests.test_initial_anchor_is_not_start_and_open_above) ... ok
test_invalid_and_cancel (test_cycle_diagnosis.CycleTests.test_invalid_and_cancel) ... ok
test_missing_step_and_extra_step (test_cycle_diagnosis.CycleTests.test_missing_step_and_extra_step) ... ok
test_random_entry_reference (test_cycle_diagnosis.CycleTests.test_random_entry_reference) ... ok

----------------------------------------------------------------------
Ran 8 tests in 0.040s

OK
```
Next actual TR/EN cycle product screen with user-configured sequence/bounds, all category counts and verified waveform. LA05 integration still open; preserve active launcher. R39 10/10, R38 31/31 historical unchanged. G0 PARTIAL G1 BLOCKED G2 OPEN. Full regression/Windows/COM/physical NOT_RUN. P03 historical 50/50,24 ZIP/22 unique,1019 CRC/997 manifest,45957 R16–R21 and47628 Run10 selected bytes; R10–R14 and full Run10 PERSISTENCE_OPEN expiry2026-12-21. No Actions, Library write/delete, PCB/production, other projects/automation. Expected-HEAD force:false [skip ci].

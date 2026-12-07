# R37-C01 — observed state occupancy and directed transition matrix (PARTIAL)
Base 71627f2091d35e26dface38a47d3ae32a27f022c, tree 8c66853fbf3438951e5b6881378f92c5f1707652,358 sources, R36-R1 18/18 unique targeted PASS and 7/7 remote match. Existing product sources untouched. New core projects selected CH1..8 mask (1..255); interval-weighted occupancy, fractions, run count, longest observed dwell, boundary-censored run count, first/last observed samples; directed transition counts and first/last pair of adjacent actual samples. 256 states, at most65280 directed non-self pairs, no per-occurrence unbounded retention. Ignored channel changes do not split runs. LA02 independent pages, LOST/unobserved suffix never extended; no physical simultaneity/causality inference. Hash before/after scan and before/after location revalidation. Nominal ticks, no safety certification.
Actual Python3.13.5 python -m unittest -v test_state_matrix: 8/8 PASS,0 FAIL/ERROR/SKIP,0.035s. 100 randomized traces vs sample-count and transition-pair reference, all 256 states, 10M tick interval without expansion, mask projection, boundary runs, invalid mask/gap/cancel, actual LA04 page crossing ((0,128),(1,129)), actual mutation rejected, LOST and malformed prefix, actual independent LA02 blocks 2048 ticks no cross-block transition. Log890 bytes SHA256 b2e2da850e51097435ee1057f708b7238b94583859739714216b28b85961387d.
- host/state_matrix.py 4444 bytes blob 4fcf9c84adcd297a4a3af1265a8d05b67f552b40 SHA256 f7cfd26473e198133d41ea3857fcfb47f91aaf5a9797f5748e636547328b6aba
- host/test_state_matrix.py 4057 bytes blob 2cfdd8fa313121675283378eaea3ace058a18353 SHA256 2ac971e49c3e0e4ba00c678800f864b895496a5f503f6274e22f60d3b64c7ef5
Raw log:
```
test_actual_la02_no_cross_block (test_state_matrix.StateRecordTests.test_actual_la02_no_cross_block) ... ok
test_cross_page_evidence_and_mutation (test_state_matrix.StateRecordTests.test_cross_page_evidence_and_mutation) ... ok
test_lost_and_prefix (test_state_matrix.StateRecordTests.test_lost_and_prefix) ... ok
test_all_states_and_long_interval (test_state_matrix.StateTests.test_all_states_and_long_interval) ... ok
test_bad_input_and_cancel (test_state_matrix.StateTests.test_bad_input_and_cancel) ... ok
test_independent_boundaries (test_state_matrix.StateTests.test_independent_boundaries) ... ok
test_projected_occupancy_and_runs (test_state_matrix.StateTests.test_projected_occupancy_and_runs) ... ok
test_random_reference (test_state_matrix.StateTests.test_random_reference) ... ok

----------------------------------------------------------------------
Ran 8 tests in 0.035s

OK
```
GUI integration pending. G0 PARTIAL G1 BLOCKED G2 OPEN. Full regression/Windows/COM/physical NOT_RUN. P03 unchanged; R10–R14 and full Run10 PERSISTENCE_OPEN expiry2026-12-21. No Actions, Library writes/deletes, PCB/production, other projects/automation. Expected-HEAD force:false [skip ci].

# R43-R2-C01 — observed delay onset and comparative CSV candidate (PARTIAL)
Base 2132a9d01c3861e47b512967d1a72618b2895da2,tree fe0e1c3a223f973fbda972231d8657347209a74d,parent 2bb1ac8986fe957c6aae7d15fcdf0cd5ffe73468,439 blobs. AGENTS, M1.60, product standard and 123/124 read. Actions 10 runs/10 attempts. R43-R1 source directory unavailable; no broad recovery loop. New independent module cycle_step_report.py, original R43/R43-R1 sources and GUI unchanged. Candidate observes first sequence of 2–100 adjacent confirmed-long selected steps, stores previous adjacent observation, start and confirmation; different variants/LA02 blocks/discontinuities break runs. All complete matching cycles streamed, including the middle not retained in plot. Retained point identity uses record and occurrence, not interpolation. Adapter reuses R43/R43-R1 scan/classification/locate and comparison, complete target SHA rechecks. Full selected-step observation CSV plus summaries and observed deviation/onset markers, selected versus observed ordinal distinguished; same directory temporary, fsync, os.link exclusive publication; unsupported hard-link filesystem fails closed. Nominal 100us, no physical tolerance or causal guarantee. 
Actual local independent unit acceptance: 6/6 PASS,0.009s, /tmp/la43r2/test.log SHA256 5b17431bdbcc89c7fef9ce39a6277b004b35f671fb4bc4136feaabb9bea9563a. First run 5 PASS/1 ERROR on synthetic independent-block fixture lacking three adjacent long cycles; fixture corrected; initial.log SHA256 1ac9b0f0fafdab5136d51b6d69b842da2149b94536d8762e037b42a9495881ac. No previous tests rerun. 
- cycle_step_report.py 9014 bytes blob 9790157f5ee1015e4969ed12a1410aaf44e317b5 SHA256 ce6b1bdc18bab05105e23cc8c9777672b5b63319fd6c979b5da85a2f2fee1eb4
- test_cycle_step_report.py 3999 bytes blob f09dbb9dde82d515f213d8159e5031dae5f27c00 SHA256 1d7d235ed5ae584af2519cf2b53a15e564d07174b7dcad2f0c881b5a196f688f
```
test_breaks_variant_and_independent_page (test_cycle_step_report.ReportTests.test_breaks_variant_and_independent_page) ... ok
test_exclusive_publish_and_race (test_cycle_step_report.ReportTests.test_exclusive_publish_and_race) ... ok
test_failed_verification_and_cancel_cleanup (test_cycle_step_report.ReportTests.test_failed_verification_and_cancel_cleanup) ... ok
test_nonlong_and_discontinuity (test_cycle_step_report.ReportTests.test_nonlong_and_discontinuity) ... ok
test_onset_middle_not_retained (test_cycle_step_report.ReportTests.test_onset_middle_not_retained) ... ok
test_point_identity_and_csv_coordinates (test_cycle_step_report.ReportTests.test_point_identity_and_csv_coordinates) ... ok

----------------------------------------------------------------------
Ran 6 tests in 0.009s

OK
```
Actual R42/LA04 adapter, full CSV rescan, real navigation and Tk integration NOT_RUN. Existing production window not connected to candidate; no complete product acceptance claim. Next priority user-facing trend report panel, graph point selection and actual onset/CSV navigation; targeted integration only, not repeated tests. User explicitly rejects continuous test cycles. Preserve 6 R43-R1/12 R43/15 R42/6 R42-R1/5 R42-R2/13 R41-R1 historical PASS. G0 PARTIAL G1 BLOCKED G2 OPEN; URUN01–05, P03 50/50,24 ZIP/22 unique,1019 CRC/997 manifest,45957 and47628 bytes; R10–R14/full Run10 PERSISTENCE_OPEN expiry 2026-12-21. No Actions/Library/PCB/production/other projects/automation. Expected-HEAD force:false [skip ci].

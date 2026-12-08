# R43-C02 — actual R42 model and LA04 step adapter acceptance (PARTIAL)
Base a6e67a7382229c847f36568d601a305a59895223, tree 0ed9265fa2382ea8a08b489eff308d9b220d873a, parent e1e45ab02d2bbd06da5290f4b68b4099617321c8,428 blobs. C01 remote 423 unchanged/3 new/2 docs updated/0 deleted/15636 net bytes,5/5 readback; M1.56. Existing accepted product sources untouched.
Minimal nine exact original dependencies transferred from current GitHub via connector, no full source recovery or stubs:
capture 1cd113cf717384655ea3ad4c44e0e39dbf21eb30; event_core 243b07bca5471eaec9e6bf8f4b92f68760f2e2d2; sequence_core bf9e31f1f504bd374b68af9575eaeb1c5543decf; session_index c59ce077382bf5b09fdf7d76c35d640d1d0095ee; pulse_search 6f58590236e2aae8494e9ffedeee61415916b518; dwell_reference 2272191efd8e1b8162538cf2e05ef4734ebb7de0; cycle_reference 7d7ef291314d504ef2986d86e0d8dd9b40d5875c; multi_cycle_reference c15af04f0e177034f1f6dcdbb8d3bb50915fcafe; cycle_source_support d669a34cb6b7bff3b040ab575217322ac5c9a469. All local Git blob hashes match, transfer typo corrections before execution. No original files changed in repository.
Actual Python3.13.5 cd /tmp/la43 && python -m unittest -v test_cycle_step_recordings,3/3 PASS,0.023s. Actual R42 learns two valid synthetic LA04 files, saves canonical JSON, R42-R2 inspector loads it read-only and matches hash and total envelope 10 ticks/3 cycles/2 sources, R43 recomputes per-step distributions. R42 whole-cycle within vs R43 short+long; real target index cross-page first/last coordinates P1 tick127/128, P2 tick136, mutation rejected. LOST complete count, duplicate, source-as-target, cancel and changed reference tested. Added internally valid forged R42 stats negative control after first run; reran only affected method PASS 0.008s. 3 distinct new tests +7 C01 =10 targeted historical R43 PASS. Native R42/LA05 UI and full regression/Windows/COM/physical NOT_RUN. Core unchanged.
- host/test_cycle_step_recordings.py 3868 bytes blob 8ac8bee788913806a18be8ef6e5be10b92383a66 SHA256 09283f85ddd58d17bcc584eafa2898a0dd872b0b715f649731af0c613dc15c75
Log 581 bytes SHA256 bbbae8c0e47935a1c373a0473e46344f7f2a89bfb47436d4b0a8024be95a6e78:
```
test_actual_equal_total_deviation_and_cross_page_navigation (test_cycle_step_recordings.RecordingTests.test_actual_equal_total_deviation_and_cross_page_navigation) ... ok
test_actual_r42_file_readonly_inspector_and_step_recompute (test_cycle_step_recordings.RecordingTests.test_actual_r42_file_readonly_inspector_and_step_recompute) ... ok
test_changed_duplicate_forged_cancel_and_lost (test_cycle_step_recordings.RecordingTests.test_changed_duplicate_forged_cancel_and_lost) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.023s

OK
```
Retry 240 bytes SHA256 5e895a0e3edaa8e7bd4e65fb0d6f31726d1b6017e5ce79ad35ff982b856c1903:
```
test_changed_duplicate_forged_cancel_and_lost (test_cycle_step_recordings.RecordingTests.test_changed_duplicate_forged_cancel_and_lost) ... ok

----------------------------------------------------------------------
Ran 1 test in 0.008s

OK
```
Next real native TR/EN step UI, source-support inspector connection through existing multi-record tool, targeted genuine native acceptance. No repeated core/adapter tests unless affected. R42 15/R42-R1 6/R42-R2 5/R41-R1 13 historic PASS, URUN01–04 and URUN05 independent preserved. P03 and gates unchanged, R10–R14/full Run10 PERSISTENCE_OPEN expiry2026-12-21. No Actions,Library,PCB/production,other projects/automation. Expected-HEAD force:false [skip ci].

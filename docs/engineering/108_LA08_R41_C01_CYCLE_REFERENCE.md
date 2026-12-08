# R41-C01 — observed cycle reference learning (PARTIAL)
Base 8ff374e5ba1539c2733fb4123b760bae6a6009b0, tree d08fc5963b7969a1b8b90b991a510166739d6236, parent 1a35f8cf89f1b779ce28dd0d2948a203dff38906,385 blobs. AGENTS and 105/106/107 fully read, M1.43 opening/current entries read, historic manifesto not fully reread. Prior local directories unavailable. Different read-only recovery: Run10 artifact16050300943 retrieved via connector (no Actions run), actual 5200250 bytes SHA256 b1d74eff2a343d400b1f42ac32e8b3c5e7fe346c570d10a48d4b3c8824441d0e,339 CRC PASS, no Python or ZIP entries. Full archive still PERSISTENCE_OPEN (temporary only), expiry2026-12-21. Two existing Library archives LA08-Kanit-ve-Prototip-Paketi.zip and LA08R3-Kanit.zip materialized read-only, recovered exact live gui.py,gui_la04.py,analysis_core.py,timing_core.py,capture.py,event_core.py,sequence_core.py,session_index.py and historical tests; old protocol_core/decoder_gui/gui_la05 not current. Public codeload and raw download failed. Full LA05 closure not recovered; existing launcher unchanged. Exact six runtime source dependencies in /tmp/la41 (capture,event_core,sequence_core,session_index,pulse_search,dwell_reference) verified live blob, all644; no shim.
New bounded streaming cycle reference based on unchanged R39 runs, learned per complete anchor-entry variant count/min/max/sum, minimum sample threshold, exclusion counts/ticks for prefix/open/oversize, maximum64 steps and256 variants, fail closed on variant overflow. Eight categories within/short/long/insufficient/novel/oversize/prefix/open; reference-only variants separate, not fault or location. Real first/last/closing sample navigation with source hash and state checks, LA02 independent, LOST suffix excluded, distinct target hash. Strict model schema, canonical 256KiB JSON, exclusive fsync/hardlink save, original reference source not authenticated by load alone.
Python3.13.5: python -m unittest -v test_cycle_reference (initial seven tests) 7/7 PASS0.103s log851 bytes SHA256 056295efad9b487745c618e2b8d6cd4370fb78ae129493c0af7e672aff6c65c8; added only two tests, python -m unittest -v test_cycle_reference.ReferenceTests.test_short_and_reference_only test_cycle_reference.ReferenceTests.test_variant_limit_fails_closed 2/2 PASS0.018s log312 bytes SHA256 4419b018cb6134ae67517c22503b2933cdfb71d7df9f47847929107934871bf1. Total9 unique PASS, unchanged engine, 100 random sample references, 1200 cycles bounded rows, variant-specific distribution, all8 categories, reference-only variant, 257 variant fail closed, actual LA04 cross-page tick128 to132, mutation, LOST/LA02, model I/O validation, cancel. 
host/cycle_reference.py 8823 bytes blob 7d7ef291314d504ef2986d86e0d8dd9b40d5875c SHA256 8c214fe035ecdec666be7549057f64f147cdb58a7a8b384001ee9e502835811f
host/test_cycle_reference.py 5803 bytes blob 82c244f2afd31259c96daa6883cef637dde6c1d4 SHA256 4c10d584e557bf5322afb025c33aa4ce5988e29fef225e0597054bc37d8ba3b0
Raw logs:
```
test_boundaries_lost_and_la02 (test_cycle_reference.ReferenceTests.test_boundaries_lost_and_la02) ... ok
test_cancel_and_no_reference (test_cycle_reference.ReferenceTests.test_cancel_and_no_reference) ... ok
test_cross_page_navigation_mutation (test_cycle_reference.ReferenceTests.test_cross_page_navigation_mutation) ... ok
test_learn_and_distinct_classes (test_cycle_reference.ReferenceTests.test_learn_and_distinct_classes) ... ok
test_model_roundtrip_and_validation (test_cycle_reference.ReferenceTests.test_model_roundtrip_and_validation) ... ok
test_oversize_and_bounded_details (test_cycle_reference.ReferenceTests.test_oversize_and_bounded_details) ... ok
test_random_reference (test_cycle_reference.ReferenceTests.test_random_reference) ... ok

----------------------------------------------------------------------
Ran 7 tests in 0.103s

OK
```
```
test_short_and_reference_only (test_cycle_reference.ReferenceTests.test_short_and_reference_only) ... ok
test_variant_limit_fails_closed (test_cycle_reference.ReferenceTests.test_variant_limit_fails_closed) ... ok

----------------------------------------------------------------------
Ran 2 tests in 0.018s

OK
```
R39/R40 LA05 integration still NOT_RUN. R40 13/13, R39 10/10, R38 31/31 historical preserved, not rerun. R41 GUI pending. G0 PARTIAL G1 BLOCKED G2 OPEN. Full regression/Windows/COM/physical NOT_RUN. P03 earlier counts preserved, R10–R14 and full Run10 PERSISTENCE_OPEN. Actions10/20 used, no new Actions, Library writes/deletes, other projects/automation, PCB/production. Expected-HEAD force:false [skip ci].

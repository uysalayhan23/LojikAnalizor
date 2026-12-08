# R42 — actual LA05 multi-record reference-cycle product
C01 base 2ff544e06fb215967e8b035af7ff6a0ad5d1e7af,tree cb5d258ac81cd59e89ccb2b9b6c52112c353b703,398 blobs; original R41-R1 64f88ab93d582cc9a725ef85529b65726057a3fb,395 blobs. C01 seven core tests accepted (6+1), five remote files verified. No core changes after C01. Existing 56 exact Python files reused, no repeated recovery. New MultiReferenceApp subclasses unchanged R41 ReferenceApp, separate model schema and UI; native LA05 fourth cycle button in TR/EN, active target prefill, modal restoration and capture control, standalone entry preserved. Multi-file selector 2..16, threshold for distinct source count and complete cycle sample count; each source needs complete bounded variant. Source evidence tab full SHA256, coverage, observed ticks, count and excluded fragment count; selected variant per-source n/min/max/mean; total variant count and support/quality in main table, target rows n/support. Stored per-record stats, derived aggregates, strict load/save, duplicate content/target reject, snapshot waveform navigation and prior-wave clear. Loaded models explicitly not authenticated; distinct content hashes do not establish independence or physical reliability. Reference path selector shows basenames; model stores hashes not paths. Pooled min/max is an observed envelope, not physical tolerance. Index creation for selected files not interruptible until built, R42-specific active close NOT_RUN (inherits R41 worker lifecycle). 16-source/256-variant max-size GUI stress NOT_RUN.
Python3.13.5/Tk/Xvfb Linux actual xvfb-run -a python -m unittest -v test_multi_cycle_reference_gui test_la08_r41_integration: 8/8 PASS first run,6.586s (2 new+6 affected); additional mapped/width/capture-control assertions added to first new test, only that test rerun PASS0.833s. No product change after first run. Actual native Workbench button in TR/EN, two real LA04 reference files and separate target, file dialogs provided deterministic paths, 3 samples/2 sources and 2 samples/1 source, full SHA and contributions, target long closure P2 tick133 real 8-channel waveform; model I/O, duplicate rejection retains model, mutated target clears plot, absent selection nav disabled. Existing R41-R1 six affected tests pass on changed launcher; other seven historical tests not rerun. 7 new core+2 new GUI+6 affected=15 distinct targeted PASS,9 new methods. First GUI log1160 bytes SHA256 5273de9a212cc24d4d692e5b20f0997565f8abdf3340618c19e3c7c67c739798; layout retry251 bytes SHA256 df8c0a65c6531963aa47ff695c9c0cda3e13578be8d6c15357fbbeac241f0058.
- host/multi_cycle_reference_gui.py 7544 bytes blob6479133a4e00e78a7c140f68b609f2ba364103f2 SHA256 33f203c82194c3f92a8ef17247c2b2be5acd81d6268f6659068abb853e461eb3
- host/test_multi_cycle_reference_gui.py 4516 bytes blob03e81b870c56fedd18b410da87ee84ceee5fcc9d SHA256 56a4b801872b6b5ea64bb0148f826dbd2573f51efc96386f39850c1bd0bdbd35
- host/gui_la05.py 6971 bytes blob4ca732023069062b588cadeffaa0639d174aa0fa SHA256 6d5fbc02c1a9040b53892f47775441b04cbe2ac6d4b22350b39b46cd4aa63a87
Raw log:
```
test_bilingual_real_menu_and_source_contributions (test_multi_cycle_reference_gui.MultiGuiTests.test_bilingual_real_menu_and_source_contributions) ... ok
test_model_io_duplicate_rejection_and_target_mutation (test_multi_cycle_reference_gui.MultiGuiTests.test_model_io_duplicate_rejection_and_target_mutation) ... ok
test_actual_app_menu_and_guard (test_la08_r41_integration.IntegrationTests.test_actual_app_menu_and_guard) ... ok
test_cycle_bilingual_menu_and_deviation (test_la08_r41_integration.IntegrationTests.test_cycle_bilingual_menu_and_deviation) ... ok
test_dwell_bilingual_menu_and_wave (test_la08_r41_integration.IntegrationTests.test_dwell_bilingual_menu_and_wave) ... ok
test_learn_bilingual_menu_and_closing (test_la08_r41_integration.IntegrationTests.test_learn_bilingual_menu_and_closing) ... ok
test_neighbor_profile_matrix_reference (test_la08_r41_integration.IntegrationTests.test_neighbor_profile_matrix_reference) ... ok
test_reference_active_close_joins (test_la08_r41_integration.IntegrationTests.test_reference_active_close_joins) ... ok

----------------------------------------------------------------------
Ran 8 tests in 6.586s

OK
```
```
test_bilingual_real_menu_and_source_contributions (test_multi_cycle_reference_gui.MultiGuiTests.test_bilingual_real_menu_and_source_contributions) ... ok

----------------------------------------------------------------------
Ran 1 test in 0.833s

OK
```
Full regression,Windows/COM/native DPI/physical NOT_RUN. R41-R1 13/13 historical,R41 12/12,R40 13/13,R39 10/10,R38 31/31 preserved. G0 PARTIAL G1 BLOCKED G2 OPEN. P03 historical50/50,24 ZIP/22 unique,1019 CRC/997 manifest,45957 R16–R21 and47628 Run10 selected bytes; R10–R14 and full Run10 PERSISTENCE_OPEN expiry2026-12-21. No Actions,Library writes/deletes,other projects/automation,PCB/production. Expected-HEAD force:false [skip ci]. Next R43 actual per-variant step timing diagnosis: learned complete-cycle per-step duration evidence and actual deviating step navigation; preserve R42 model/GUI and distinguish source support from physical confidence.

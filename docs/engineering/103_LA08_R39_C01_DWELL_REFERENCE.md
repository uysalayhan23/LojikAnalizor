# R39-C01 — observed dwell reference envelope (PARTIAL)
Base ef1f719ffca67878263326d10a3bf78764681640, tree 9206ac3b9da16a295e724271e029ee08bdb7e824, parent 80cfd2c75f452982c933ed5ea38cecba94365b98,370 blobs. AGENTS,101/102 full devir, M1.38 opening/current entries/4A/4B read; historical manifesto not fully reread. Previous local directories unavailable; direct GitHub DNS failed. Reconstructed 5 exact existing Python modules in /tmp/la39 from pinned connector: capture.py 1cd113cf717384655ea3ad4c44e0e39dbf21eb30; event_core.py 243b07bca5471eaec9e6bf8f4b92f68760f2e2d2; sequence_core.py bf9e31f1f504bd374b68af9575eaeb1c5543decf; session_index.py c59ce077382bf5b09fdf7d76c35d640d1d0095ee; pulse_search.py 6f58590236e2aae8494e9ffedeee61415916b518. All 644 and byte lengths match. No shim. No full checkout. Actions 10 runs/10 attempts, workflow unchanged.
New streamed state run engine; selected mask, projected runs across LA03/04 pages, LA02 independent, first and last runs censored. Reference model uses complete runs only for min/max/count/sum (mean derivable), separate boundary counts and ticks, configurable minimum complete samples default2. Target seven disjoint categories short/within/long/new_state/insufficient/censored/censored_above; censored_above only observed lower bound already beyond max, not complete duration. Unknown or insufficient reference evidence also retained per censored row. All counts, first1000 per category, source/model SHA and actual first/last sample navigation. Strict 256KiB model, exact keys/types and count constraints; exclusive temp/fsync/hardlink save, fails closed on unsupported FS. Loaded models schema-checked, original source not authenticated. No causal/safety claim.
Actual Python3.13.5 python -m unittest -v test_dwell_reference: 7/7 PASS,0 FAIL/ERROR/SKIP,0.083s. 100 random projected traces vs sample reference, 10M tick interval, actual LA04 2..4 reference ticks and seven statuses, page0 tick128 to page1 tick132, mutation, same source rejection, actual LA03 malformed prefix, LOST and independent LA02, UTF8 strict schema, atomic publication failure/race, bounded details and cancel. Raw log929 bytes SHA256 7c57e57573393357d8a985b5bd5289f67be565258934a0c2e2b7a06d56b4d80f:
```
test_bounded_anomaly_rows_and_cancel (test_dwell_reference.DwellTests.test_bounded_anomaly_rows_and_cancel) ... ok
test_complete_distribution_and_all_statuses (test_dwell_reference.DwellTests.test_complete_distribution_and_all_statuses) ... ok
test_cross_page_and_source_mutation (test_dwell_reference.DwellTests.test_cross_page_and_source_mutation) ... ok
test_lost_prefix_and_la02_boundaries (test_dwell_reference.DwellTests.test_lost_prefix_and_la02_boundaries) ... ok
test_projection_random_and_large_interval (test_dwell_reference.DwellTests.test_projection_random_and_large_interval) ... ok
test_publication_failure_and_race (test_dwell_reference.DwellTests.test_publication_failure_and_race) ... ok
test_reference_roundtrip_exclusive_schema (test_dwell_reference.DwellTests.test_reference_roundtrip_exclusive_schema) ... ok

----------------------------------------------------------------------
Ran 7 tests in 0.083s

OK
```
host/dwell_reference.py 8310 bytes blob 2272191efd8e1b8162538cf2e05ef4734ebb7de0 SHA256 502f1d5a4ed80c87415085ca9d6264f4d9e360ad409f2981ded05c228a4a0a6f
host/test_dwell_reference.py 6290 bytes blob bf29bba6f0fc4366baf09bef921438241abec0c9 SHA256 b23877c6f0cb039a1d71972d31c96d720d5679ab20d1a5c0848ab4e47f199804
Next actual Tk TR/EN GUI, model and candidate I/O, reference statistics and observed waveform. Full LA05 dependencies unavailable; no untested launcher change. R38 31/31 historical retained. Full regression/Windows/COM/physical NOT_RUN. G0 PARTIAL G1 BLOCKED G2 OPEN. P03 unchanged; R10–R14/full Run10 PERSISTENCE_OPEN expiry2026-12-21. No Actions/Library write/delete/PCB/production/other projects/automation. Expected-HEAD force:false [skip ci].

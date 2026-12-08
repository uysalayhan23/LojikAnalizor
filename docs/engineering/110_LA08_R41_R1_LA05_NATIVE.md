# LA08 R41-R1 — Native LA05 integration and source recovery

Date 2026-12-08. Base HEAD 84ecb57578953c2732652aa8f96ec0fd8433b00d, tree 64768b33b7d08e6eafc3db18f38191356f162d01, parent aa1df6ada3fdda1366375c5d549be72ff4cf6588, 391 blobs, M1.45. AGENTS.md, 108/109 and relevant current manifesto rules read; historical manifesto not completely reread. Existing historical results preserved: R38 31/31, R39 10/10, R40 13/13, R41 12/12. Do not rerun unchanged historic tests solely to inflate counts.

Recovery: reused accessible /tmp/la41, including original LA04 archive recoveries. Outdated LA05, protocol_core and decoder_gui replaced by current exact source or exact line delta. Remaining dependency sources retrieved from pinned GitHub connector, raw DEFLATE (fixed Huffman, LZ77 with verified local source dictionary), decoded locally and rejected unless original Git blob SHA1 matches. No replacement modules or stubs. Recovered 54/54 Python files matched current blob/length/mode; 44/44 local modules in real LA05 and three new panel import closure. Entire 391-source repository not copied locally; Git tree preserved. No duplicate source transfer archives committed.

Integration: add one row with TR/EN R39 dwell reference, R40 machine cycle diagnosis and R41 reference cycle learning in actual ProtocolWorkbench. Existing R39 and R41 adapters reused unchanged; R40 modal added with current target recording path, recording/no-index guards and previous modal grab restored. All three controls included in existing capture disable controls. No analysis core edits. Existing menus retained.

Acceptance: Python 3.13.5 / Tk 8.6.16 / Xvfb Linux. Actual command from host directory:
```
xvfb-run -a python -m unittest -v test_la08_r41_launcher
```
First run 7/7 PASS, 4.837s, zero callback exceptions. The tests call the actual LA05App menu and real constructors (factory spy captures real instances, no substituted application logic; file-dialog selection only is provided deterministic local paths). Actual synthetic LA04 recordings used for dwell long result and waveform, cycle order mismatch and waveform, learned reference with three variants and long target plus closing tick 132 on page 2. Both languages for all three entries. All eleven existing English neighbor panels opened and closed; no full neighbor algorithms rerun. Busy/no-record guards, actual R41 running job joined on close, local modal grab restored. No physical hardware acceptance, Windows/COM/native DPI or full regression; NOT_RUN. No Actions execution.

Test log raw output:
```
test_all_existing_neighbor_menus (test_la08_r41_launcher.LauncherTests.test_all_existing_neighbor_menus) ... ok
test_no_record_and_busy_guards (test_la08_r41_launcher.LauncherTests.test_no_record_and_busy_guards) ... ok
test_other_language_new_entries (test_la08_r41_launcher.LauncherTests.test_other_language_new_entries) ... ok
test_r39_tr_menu_and_dwell_result (test_la08_r41_launcher.LauncherTests.test_r39_tr_menu_and_dwell_result) ... ok
test_r40_en_menu_and_cycle_result (test_la08_r41_launcher.LauncherTests.test_r40_en_menu_and_cycle_result) ... ok
test_r41_close_active_job_and_restore_grab (test_la08_r41_launcher.LauncherTests.test_r41_close_active_job_and_restore_grab) ... ok
test_r41_en_menu_and_learned_result (test_la08_r41_launcher.LauncherTests.test_r41_en_menu_and_learned_result) ... ok

----------------------------------------------------------------------
Ran 7 tests in 4.837s

OK
```
Raw log 906 bytes SHA256 e0fb69bf082c9aaf78e594410618b810cb7c45c824d1232d2c104521e36b166b.
- gui_la05.py 6805 bytes, Git blob 16ee024f0edb726675cb67774a6e2ae76088322f, SHA256 550feaf06daf187a4bb30c7cf85cd7e213e659528afa964b21a8d045a928b6ca
- test_la08_r41_launcher.py 9054 bytes, Git blob 39bf6e7ad2d6c57dd3432175818ff87d757f7162, SHA256 5237640d69285b29b3578ec242b6fc3eb711a39a24fce49c551cfa4f99bf17d3

## Verified pre-change recovery inventory (path Git blob bytes mode)
```
host/analysis_core.py a0506da101d73e0d91c7f46d2d80dc3a7c3da350 2183 100644
host/capture.py 1cd113cf717384655ea3ad4c44e0e39dbf21eb30 1522 100644
host/cycle_diagnosis.py 3150896252a10a91db744df9f00daa9c2fdddf20 5123 100644
host/cycle_diagnosis_gui.py f79ee67816aa809782da1cd1e7e33709275659f1 12188 100644
host/cycle_reference.py 7d7ef291314d504ef2986d86e0d8dd9b40d5875c 8823 100644
host/cycle_reference_gui.py 9c2057e436db860e2ce20b1d1e7934855dd43bb6 13872 100644
host/decoder_export.py 1e980ea56e88155ba98007945765447485600e79 2256 100644
host/decoder_gui.py 1dc92099f06174b7cff387b77f7fa8dee753ae4e 3323 100644
host/decoder_pages.py 3bf228f754bc4a152de9a48b8a51e6f19efdcddc 2220 100644
host/decoder_scan.py 7c3bcd6c96b56c965dfdfd9dfcf8037a9a83e59f 8978 100644
host/decoder_scan_gui.py 51576a2bff798ec62826d5e78dcf8dd52a541e62 20719 100644
host/diagnostic_context.py f02dbfb60b39af4e3b0e825136b52e21e2ceab46 2722 100644
host/dwell_reference.py 2272191efd8e1b8162538cf2e05ef4734ebb7de0 8310 100644
host/dwell_reference_gui.py 07e93531804a083f4819268bf2b04d86351db2ab 13698 100644
host/dwell_workbench.py f9ef51c05a1b3560063e0259d78916ec14f07b85 735 100644
host/event_core.py 243b07bca5471eaec9e6bf8f4b92f68760f2e2d2 4041 100644
host/gui.py 96b91f38415f28f8412980e3fdbed0e8665cf2df 13237 100644
host/gui_la04.py abd7a8e2635945188aa19eaba0245c5c853dd7fe 8535 100644
host/gui_la05.py 987aa2d5c6cb8063427ec7e137b93de3d77e94a2 5647 100644
host/level_rule.py fe139a73800692c45481466b1ee31c5ea3e4f6d5 4778 100644
host/level_rule_gui.py f638f6be97562f50ba07a3ba227ccf29a511ce37 8324 100644
host/multi_rule.py 34f60df991af0c60803bb48586f931e7508d4507 6590 100644
host/multi_rule_gui.py 5bc79fd3a262ca85ce72bcc98ec3c0182393e013 11480 100644
host/protocol_core.py d6aa39fc44d6cb1b38a01cad67178d4927c8e4ab 5455 100644
host/pulse_export.py 74119d15368f0f283627e1ca698bf9bb490d81e4 2922 100644
host/pulse_pages.py b4c2505f8eec6c365fcba21ff65fc5e9d96c987b 1837 100644
host/pulse_panel.py fcca8b738d7b5f0f4cefcc743342741cc298a504 18411 100644
host/pulse_search.py 6f58590236e2aae8494e9ffedeee61415916b518 7310 100644
host/response_core.py 8acffc892b6ac58b308fcfde6d14cadcbec7ddb7 4372 100644
host/response_gui.py 1ed608575583b56393b443e132de91493e02880f 9541 100644
host/rule_profile.py 57df65c019b94e6931b9d44a77e3a8fdf87dc33a 4142 100644
host/rule_profile_gui.py 6f6e89061347df8f99903e4723729d30b6da289b 15588 100644
host/sequence_core.py bf9e31f1f504bd374b68af9575eaeb1c5543decf 2122 100644
host/session_index.py c59ce077382bf5b09fdf7d76c35d640d1d0095ee 6171 100644
host/signal_order.py 40b3ce308284dde04259c08543260cf9a45a5230 5436 100644
host/signal_order_gui.py 0361929daf7634fa67da729d35f7da3bceeb5612 9980 100644
host/state_matrix.py 4fcf9c84adcd297a4a3af1265a8d05b67f552b40 4444 100644
host/state_matrix_gui.py bfa009c724f4f4bc03ae036d535d38ba7bf39161 9861 100644
host/test_analysis_core.py ac440427c25010cd3422e9a23cb3d8501fed7cb7 2560 100644
host/test_capture.py 0b1f61b147b2ecef1317b4e81402956a2bc567a0 1482 100644
host/test_cycle_reference.py 82c244f2afd31259c96daa6883cef637dde6c1d4 5803 100644
host/test_cycle_reference_gui.py 17799cd9039f6aafd5a2ac3a43721d7c26993759 4358 100644
host/test_decoder_gui.py 4812cbe99f8dd13d0c33c0895ec09a8181b281a1 1199 100644
host/test_event_core.py f0cdf93aef8fa74b860b50e17d26f36a058a1435 2870 100644
host/test_la04.py a61f4905580ad0d2a050a13e37e517757849b9bc 4561 100644
host/test_la08_integration.py 945db67d9f514967503932f9f81ebfcf26f9ddbf 5225 100644
host/test_la08r3.py 483da6b4679dc6523c23dd96756c0119f08cc3d7 4255 100644
host/test_protocol_core.py 4f77f5b74c12128f9e0b15facf2e1197d578a037 4110 100644
host/timing_core.py 3a1995b28f02c37e60f01066e471751f0ab6e10d 2017 100644
host/transition_reference.py 3f9c8b2cdb23712124ac904732271a2f58487fd0 6121 100644
host/transition_reference_gui.py cb13138cb31267bb1a7def1481f56c245ec484e0 11506 100644
host/uart_report.py 41dc72a072003635b628dddc6251bb5a20983e26 3738 100644
host/uart_scan.py 8d40f365dc7b4389e763516b0f04f48a2fa1bcf7 5016 100644
host/uart_scan_gui.py 7f6ce14945e0cf917d4396affa094ec189601086 13107 100644
```
R42 next: multi-record cycle reference with distinct source fingerprints, per-record contribution and evidence thresholds, preserve existing single-record schema and navigation. Use recovered /tmp/la41r1 if available, verify against new live HEAD before reuse. P03 50/50 historical commits,24 ZIP/22 unique,1019 CRC/997 manifest,45957 R16–R21 and47628 Run10 original report bytes preserved. R10–R14 and full Run10 PERSISTENCE_OPEN, expiry 2026-12-21. G0 PARTIAL, G1 BLOCKED, G2 OPEN. Actions 10/20 used, no new runs, no Library write/delete, no other project, automation, PCB or production changes. Expected-HEAD force:false [skip ci].

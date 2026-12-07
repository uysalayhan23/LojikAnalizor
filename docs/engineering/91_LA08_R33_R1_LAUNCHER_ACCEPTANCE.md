# LA08-R33-R1 — real LA05 launcher acceptance
Base c0973fba2c433068f8bfc1d3182b5ef8d26bf27c, tree bcd155ad6e101f4c31882bc69d90e5ef1f0de0c0, parent b17f44186d4250960f21c64ea9996c5ab94efd69,336 blobs. AGENTS, M1.26 and 88/89/90 devir read; older archive audits not repeated. Live 10 Actions runs/10 attempts, no new runs. Local git DNS and public download unavailable. Reconstructed exact 30 files from pinned connector and previous local sources; actual gui.App restored, no import shims. All 30 local path/blob/mode/size matched source inventory; remaining host test modules and hardware not checked out. First UART GUI line-wrap copy mismatch repaired before test. No production source change.

Actual Python3.13.5 Tk/Xvfb, from host: xvfb-run -a python -m unittest -v test_la08_r33_launcher. First run 1 PASS,4 ERROR at cleanup (root.after_cancel incorrectly deleted Tcl callback belonging to child); 2.042s, first raw log 4209 bytes SHA256 a5617270b3b3b330ecb18f9ad2e04ff0d2a8241084bacbd6a5056f539df872d8, error "can't delete Tcl command", four cleanup traces. Test cleanup repaired by Tcl after cancel without deleting the owning widget command. Final 5/5 PASS,0 FAIL/ERROR/SKIP,2.400s. No production failure detected in exercised paths. Prior15 distinct R33 tests retained without rerun. Actual LA05App menu, all six modal buttons, TR sequence page1 tick131 CH3, R32 response page1 tick130, pulse table/navigation, EN UART 500 nominal baud byte A5 stop tick211 and selected-page decoder byte165, SPI byte A5 + eight-channel context end tick1041, sequence active close thread joined. Synthetic recording only, not physical timing/COM/Windows/full regression; no I2C scan-specific transaction in this acceptance. Test source host/test_la08_r33_launcher.py 8055 bytes blob da983a34ea34e38cd740150362def7af549d0a1c SHA256 e9f735d78a5d805d1ccaaa6f1cf8978ab15008b90d80bbf178edf740196b9655.

Final raw stdout/stderr 612 bytes SHA256 c8134b5260ffb3e85bfd6f6812d3cc3df532f48be51b06ffe1de2b410117c0c6:
```
test_actual_app_menu (test_la08_r33_launcher.LauncherTests.test_actual_app_menu) ... ok
test_close_active_sequence (test_la08_r33_launcher.LauncherTests.test_close_active_sequence) ... ok
test_real_spi_and_context (test_la08_r33_launcher.LauncherTests.test_real_spi_and_context) ... ok
test_real_uart_and_page_decoder (test_la08_r33_launcher.LauncherTests.test_real_uart_and_page_decoder) ... ok
test_sequence_response_pulse_routes (test_la08_r33_launcher.LauncherTests.test_sequence_response_pulse_routes) ... ok

----------------------------------------------------------------------
Ran 5 tests in 2.400s

OK
```

Local exact inventory (name, blob, chmod, bytes):
```
analysis_core.py a0506da101d73e0d91c7f46d2d80dc3a7c3da350 644 2183
capture.py 1cd113cf717384655ea3ad4c44e0e39dbf21eb30 644 1522
decoder_export.py 1e980ea56e88155ba98007945765447485600e79 644 2256
decoder_gui.py 1dc92099f06174b7cff387b77f7fa8dee753ae4e 644 3323
decoder_pages.py 3bf228f754bc4a152de9a48b8a51e6f19efdcddc 644 2220
decoder_scan.py 7c3bcd6c96b56c965dfdfd9dfcf8037a9a83e59f 644 8978
decoder_scan_gui.py 51576a2bff798ec62826d5e78dcf8dd52a541e62 644 20719
diagnostic_context.py f02dbfb60b39af4e3b0e825136b52e21e2ceab46 644 2722
event_core.py 243b07bca5471eaec9e6bf8f4b92f68760f2e2d2 644 4041
gui.py 96b91f38415f28f8412980e3fdbed0e8665cf2df 644 13237
gui_la04.py abd7a8e2635945188aa19eaba0245c5c853dd7fe 644 8535
gui_la05.py e08f421fc662cc0007f08587d4f73893860d7eab 644 4310
protocol_core.py d6aa39fc44d6cb1b38a01cad67178d4927c8e4ab 644 5455
pulse_export.py 74119d15368f0f283627e1ca698bf9bb490d81e4 644 2922
pulse_pages.py b4c2505f8eec6c365fcba21ff65fc5e9d96c987b 644 1837
pulse_panel.py fcca8b738d7b5f0f4cefcc743342741cc298a504 644 18411
pulse_search.py 6f58590236e2aae8494e9ffedeee61415916b518 644 7310
response_core.py 8acffc892b6ac58b308fcfde6d14cadcbec7ddb7 644 4372
response_gui.py 1ed608575583b56393b443e132de91493e02880f 644 9541
sequence_core.py bf9e31f1f504bd374b68af9575eaeb1c5543decf 644 2122
session_index.py c59ce077382bf5b09fdf7d76c35d640d1d0095ee 644 6171
signal_order.py 40b3ce308284dde04259c08543260cf9a45a5230 644 5436
signal_order_gui.py 0361929daf7634fa67da729d35f7da3bceeb5612 644 9980
test_signal_order.py 11e6851e17379b87805f9efc5f17aed626ca3ba9 644 2583
test_signal_order_gui.py 027df58de580535ecbd2537c9af631609daa245d 644 3303
test_signal_order_record.py a3ecfd08868495a9c4f40ad3b751f6b4c314979c 644 2895
timing_core.py 3a1995b28f02c37e60f01066e471751f0ab6e10d 644 2017
uart_report.py 41dc72a072003635b628dddc6251bb5a20983e26 644 3738
uart_scan.py 8d40f365dc7b4389e763516b0f04f48a2fa1bcf7 644 5016
uart_scan_gui.py 7f6ce14945e0cf917d4396affa094ec189601086 644 13107
```

Next R34 actual G5 product feature: observed multi-channel level interlock and dwell rule analysis, not hardware safety validation; build separate core and GUI. R24–R33 retained, G0 PARTIAL G1 BLOCKED G2 OPEN. P03 unchanged 50/50 historical commits,24 ZIP/22 unique,1019 CRC/997 manifest,45957 R16–R21 and47628 Run10 bytes; full R10–R14 originals/full Run10 PERSISTENCE_OPEN,expiry2026-12-21. No Actions, Library, physical tests, PCB/Gerber, other projects/automation. Expected-HEAD force:false [skip ci].

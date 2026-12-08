# R39-R1 — dwell modal adapter (PARTIAL; LA05 launcher NOT_RUN)
Base f7bcb5575202e426e2364c11b8d970765a3b110f, tree 3ee6bf96385dabe6eb60007405680662430ad214, parent 00817cadb1dee1917c8cc51b7a35de45f581f5ac,376 blobs. AGENTS,103/104 full devir, M1.40 current entries and rules 4A/4B read; entire historical manifesto not reread. /tmp/la39 nine Python sources copied with modes to /tmp/la40, each exact live Git blob and byte count. Actual direct API curl failed DNS. Library search found no newer relevant source archive. No Library mutations. Full LA05 dependency tree not recovered; actual launcher unchanged. No import shim. 
New standalone adapter host/dwell_workbench.py accepts the existing Workbench interface (window/index/worker/tr), opens actual DwellApp modal with active recording path, restores former local grab. Native Tk test uses SimpleNamespace interface fixture (not real LA05 Workbench), real SessionIndex and Tk widgets. Busy and missing index guards. 2/2 PASS, Python3.13.5 xvfb-run -a python -m unittest -v test_dwell_workbench,0.196s,268 bytes SHA256 ce8e1d2cd0a16495b26014f02d50473aa153e9b48960c24bde12279d52d84999. R39 10/10 and R38 31/31 historical unchanged, not rerun. 
- host/dwell_workbench.py 735 bytes blob f9ef51c05a1b3560063e0259d78916ec14f07b85 SHA256 e31c2640dfd5d0578422b2121e2710885768b0673609236a5e6d4e33f8841ea0
- host/test_dwell_workbench.py 2107 bytes blob 6fc6aa60c0a7600535cdf1b28fc4d60198ac80f4 SHA256 a13cd43b9ded3e75ae26a28e3ebe94fd81b74153e018e51b67a828017af607ef
Raw log:
```
test_actual_modal_tr_en_and_grab (test_dwell_workbench.ModalTests.test_actual_modal_tr_en_and_grab) ... ok
test_guard (test_dwell_workbench.ModalTests.test_guard) ... ok

----------------------------------------------------------------------
Ran 2 tests in 0.196s

OK
```
Planned minimal launcher patch after true dependencies recovered: from dwell_workbench import open_dwell, add TR/EN button on new row of ProtocolWorkbench.__init__ before selection frame, command=lambda:open_dwell(self), append to self.controls. Actual LA05 and affected neighboring panels MUST pass before main launcher edit. Do not classify adapter tests as launcher acceptance. Independent R40 cycle engine can advance while preserving active code. G0 PARTIAL G1 BLOCKED G2 OPEN. Full regression/Windows/COM/physical NOT_RUN. P03 historical 50/50,24 ZIP/22 unique,1019 CRC/997 manifest,45957 R16–R21 and47628 Run10 selected bytes; R10–R14 originals/full Run10 PERSISTENCE_OPEN expiry2026-12-21. Actions10 runs/10 attempts, no new Actions/Library writes/deletes/PCB/production/other projects/automation. Expected-HEAD force:false [skip ci].

# P02 — Verified recovery and restart point
Base 595e5e179fc5ef83dcd22eaeacf7346e3da7ae74, tree e25d1f1d79c380605cfb99e0ff8571e9c19441c0, parent 5dde2127ef4172c5739a55621d73c21eab3c2a8b, 264 blobs. Prior P01 historical audit traversed all 50 commits from LA01 root 6d0bdd100b2a to M1.9; no historical path missing; changed versions remain in reachable Git history. Current base retains all 262 old paths, only manifesto changed, 2 new P01 recovery files. No new technical model or test run.

## Original evidence recovery
R21 remote fetch_file encoding=base64 at pinned P01 returned 4673 actual bytes, independent SHA256 23722c463651fcf6644f0c798cbdffb260197a5f0f7ce38904ffd6d1ca9a2b93, matching original gzip, blob 55e38c27e63f8b3930ffee48c62bae9465a620e8. SHA256 implementation checked against abc vector. Prior UTF-8-only limitation resolved. Original local 27980 bytes SHA256 8db373b059602279c7009036d561c991b3e0a7d2881e68b75991bf7e7ea78370, recorded R21 evidence. Restore by gzip decompress, then verify hash.
Original R16–R20 actual local reports from prior engineering runs: five files with SHA256 matching historical devir, not newly generated. Combined JSON mapping original filenames to exact UTF-8 report strings, gzip level9 mtime0, 3491 bytes SHA256 10b03a3d6f92def44c6c2811f7ced69ce7d1e1a63c558fb15e0b951f50565d2b, Git blob 5599a7c6eda5d61bd0b7cf4efa3cdfea331b74de. Local decompression and per-file byte equality verified 5/5. GitHub create_blob returned exact local blob. Restore:
```python
import gzip,json,pathlib,hashlib
p=pathlib.Path('docs/artifacts/LA08_R16_R20_ORIGINAL.json.gz')
assert hashlib.sha256(p.read_bytes()).hexdigest()=='10b03a3d6f92def44c6c2811f7ced69ce7d1e1a63c558fb15e0b951f50565d2b'
out=pathlib.Path('recovered-evidence')
out.mkdir(exist_ok=True)
for name,data in json.loads(gzip.decompress(p.read_bytes())).items():
    b=data.encode('utf-8')
    (out/name).write_bytes(b)
    print(name,len(b),hashlib.sha256(b).hexdigest())
```
| File | Bytes | SHA256 |
|---|---:|---|
| r16-evidence.json |8437|9b983868edc8ecbd942be304bc0342d737746dbe1567f8d08a0db7c27cecec2b|
| r17-evidence.json |2119|0343aa87ff11d6ec31d0b9a59e5843154e6014aa7e65006515883c3cf0ba015c|
| r18-evidence.json |2613|a9495496d8231a3d2c695c97538ab2c032f88f97e2a075a282e934f1c4a9678e|
| r19-evidence.json |1852|74c9eaeb8f6660fad174dfe2ad931103b3f20502e14051f50633be44b2ed1ad4|
| r20-evidence.json |2956|8e61e4f8a6df67753f9df6d74c487d4b51e7a62b33621b9b5fcfdb482aeaa83a|

## Remaining archive risk
Run10 original Actions artifact16050300943, local 5200250 bytes SHA256 b1d74eff2a343d400b1f42ac32e8b3c5e7fe346c570d10a48d4b3c8824441d0e and zip testzip None verified again. Prior P01 materialized 23 existing Library archives (Run1–9 among them); no Library write/delete. Prior P01 reported 24 archives total,22 distinct,1019 CRC and919 manifest entries PASS; detailed per-archive hashes to persist in next compact registry. All 10 Actions artifacts expire 2026-12-21; Run10 has no verified permanent original archive in GitHub main, so PERSISTENCE_OPEN despite download; do not claim archive closure. R10–R14 combined original ZIPs still not located in prior searches. R14 original ZIP remains PERSISTENCE_OPEN. Large binary file transfer from container to GitHub connector is not presently available as a direct file-reference operation, do not split/base64-text bloat. Preserve necessary unique compact evidence and existing verified copies first. G1 BLOCKED, G2 OPEN, no physical acceptance.

## Restart decision
Do not reset project or repeatedly retest historical matrices. Preserve R21 technical baseline and checkpointed originals. P03: compact durable inventory of available old archive identities and original Run10 unique evidence (prioritize actual ERC/DRC/test logs and source provenance; do not claim full archive recovery); keep unrecovered original binaries open. After bounded recovery, proceed R22 independent G5 concrete host product improvement when actual G2 hardware evidence is unavailable. No new G1 variant/PCB/production, no Actions (10 used/10 left), no Library uploads/deletes, no user device installation, no other project or automation changes.

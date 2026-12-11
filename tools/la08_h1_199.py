"""Run new 199 graph repair on actual pinned source composition in CI, no physical release."""
import os, sys, shutil, subprocess, json, hashlib
from pathlib import Path
repo=Path(__file__).resolve().parents[1]
out=Path(os.environ['RUNNER_TEMP'])/'la08-h1-199'
out.mkdir()
root=out/'work';root.mkdir();base=root/'base';base.mkdir()
paths={"candidate.py":"hardware/H1-P5/candidate.py","protection.py":"hardware/H1-P3/protection.py","inherited_interface.json":"hardware/H1-P3/inherited_interface.json","refinement.py":"hardware/H1-P4/refinement.py","field_template.json":"hardware/H1-P4/field_template.json","power_buck.py":"hardware/H1-P5-PWR2/power_buck.py","ov_review.py":"hardware/H1-P5-OV3/ov_review.py","precision_review.py":"hardware/H1-P5-OV4/precision_review.py","rx_sink.py":"hardware/H1-P5-RX2/rx_sink.py","p2_interface.json":"hardware/H1-P2/inherited_interface.json","disconnect_review.py":"hardware/H1-P5-OV5/disconnect_review.py"}
for name,path in paths.items():shutil.copyfile(repo/path,base/name)
(root/'original_chain').symlink_to(repo,target_is_directory=True)
(root/'r19a_audit').mkdir()
shutil.copyfile(repo/'hardware/H1-P5/R19A_SOURCE_AUDIT_M1.131.json',root/'r19a_audit/SOURCE_AUDIT.json')
shutil.copyfile(repo/'hardware/H1-P5-OV5-CONTROL/control_review.py',root/'control_review.py')
env=dict(os.environ,PYTHONPATH=str(base))
subprocess.run([sys.executable,'-B',str(repo/'hardware/H1-P5/source_bridge.py'),str(repo),str(base),str(root/'r19a_model')],env=env,check=True)
subprocess.run([sys.executable,'-B',str(repo/'hardware/H1-P5-INTEGRATION/integrate_r19a.py'),str(root),str(root/'baseline')],env=env,check=True)
source=root/'baseline/INTEGRATED_REVIEW.json'
if hashlib.sha256(source.read_bytes()).hexdigest()!='79de071f1422d08fb830a2ab350c93bf7190936a51a6653775adf3d7673dbd22':
    raise RuntimeError('M1.132 integrated model SHA256 mismatch')
dest=out/'INTEGRATED_REVIEW_199.json'
subprocess.run(['node',str(repo/'hardware/H1-P5-INTEGRATION/apply199.mjs'),str(source),str(dest)],check=True)
data=json.loads(dest.read_text());evidence=dict(status=data['status'],checks=data['checks199'],delta=data['delta199'],baseline_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),candidate_sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),physical=False,production='BLOCKED')
(out/'GRAPH_ACCEPTANCE.json').write_text(json.dumps(evidence,indent=2)+'\n')
print(json.dumps(evidence,indent=2))

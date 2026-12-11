"""Reproducible portable Windows build from the pinned original 98 blobs."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
BASE="7e15eb60a86522b603fefb97e84068b9f3b77c16"
repo=Path(__file__).resolve().parents[1]
out=Path(os.environ["RUNNER_TEMP"])/"la08-windows"
out.mkdir(parents=True,exist_ok=True)
evidence=out/"evidence";evidence.mkdir(exist_ok=True)
src=out/"source";src.mkdir(exist_ok=True)
def git(*args):
    return subprocess.check_output(["git",*args],cwd=repo)
rows=[]
for record in git("ls-tree","-r","-z",BASE).split(b"\0"):
    if not record:continue
    meta,path=record.split(b"\t",1)
    mode,kind,sha=meta.decode().split()
    name=path.decode()
    if kind!="blob" or not ((name.startswith("host/") and name.count("/")==1 and name.endswith(".py") and not name.startswith("host/test_")) or name=="firmware/LA04/LA04.ino"):continue
    data=git("show",BASE+":"+name)
    assert hashlib.sha1(("blob %d\0"%len(data)).encode()+data).hexdigest()==sha
    p=src/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
    rows.append({"path":name,"blob":sha,"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()})
assert len(rows)==98 and sum(r["bytes"] for r in rows)==774429
(evidence/"source-lock.json").write_text(json.dumps(rows,indent=2),encoding="utf-8")
(evidence/"python-version.txt").write_text(sys.version,encoding="utf-8")
(evidence/"dependencies.txt").write_bytes(subprocess.check_output([sys.executable,"-m","pip","freeze"]))
args=[sys.executable,"-m","PyInstaller","--noconfirm","--clean","--onedir","--windowed","--noupx","--name","LA08","--paths",str(src/"host"),"--distpath",str(out/"dist"),"--workpath",str(out/"build"),"--specpath",str(out),"--collect-submodules","serial"]
for p in sorted((src/"host").glob("*.py")):args.extend(["--hidden-import",p.stem])
args.append(str(repo/"tools/la08_windows_entry.py"))
subprocess.run(args,check=True,cwd=repo)
app=out/"dist"/"LA08"
exe=app/"LA08.exe"
assert exe.is_file() and exe.read_bytes()[:2]==b"MZ"
# Copy exact source lock and the synthetic recording; no hardware is connected.
testpath=out/"portable acceptance"
shutil.copytree(app,testpath)
env=os.environ.copy();env.pop("PYTHONPATH",None);env.pop("PYTHONHOME",None)
subprocess.run([str(testpath/"LA08.exe"),"--self-test",str(evidence)],cwd=testpath,env=env,check=True,timeout=120)
result=json.loads((evidence/"acceptance.json").read_text(encoding="utf-8"))
assert result["status"]=="PASS" and all(result["checks"].values())
shutil.copy2(evidence/"synthetic.jsonl",app/"ORNEK_SENTETIK.jsonl")
shutil.copy2(evidence/"source-lock.json",app/"SOURCE_LOCK.json")
(app/"OKU.txt").write_text("LA08 V1.0 Windows x64 portable host. ZIP dosyasinin tamamini ayri klasore cikartin; LA08.exe calistirin. _internal klasorunu silmeyin. Python kurulumu gerekmez. ORNEK_SENTETIK.jsonl fiziksel olcum degildir. COM fiziksel cihaz ve AVR HEX NOT_RUN. Donanim guvenlik kapilari acik; fiziksel baglanti veya uretim onayi degildir.\n",encoding="utf-8")
# Preserve third-party package license texts in the portable distribution.
import importlib.metadata as md
licenses=app/"LICENSES";licenses.mkdir()
for dist in ("pyinstaller","pyserial","Pillow"):
    d=md.distribution(dist)
    for f in d.files or []:
        if "license" in f.name.lower() or "copying" in f.name.lower():
            p=Path(d.locate_file(f))
            if p.is_file():shutil.copy2(p,licenses/(dist+"-"+f.name))
for p in (Path(sys.base_prefix)/"LICENSE.txt",):
    if p.is_file():shutil.copy2(p,licenses/"Python-LICENSE.txt")
files=sorted(p for p in app.rglob("*") if p.is_file())
(app/"SHA256SUMS.txt").write_text("".join(hashlib.sha256(p.read_bytes()).hexdigest()+"  "+p.relative_to(app).as_posix()+"\n" for p in files),encoding="utf-8")
archive=out/"LA08-V1.0-Windows-x64-Portable.zip"
with zipfile.ZipFile(archive,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for p in sorted(app.rglob("*")):
        if p.is_file():z.write(p,"LA08/"+p.relative_to(app).as_posix())
with zipfile.ZipFile(archive) as z:assert z.testzip() is None
(evidence/"distribution.json").write_text(json.dumps({"base":BASE,"sha256":hashlib.sha256(archive.read_bytes()).hexdigest(),"bytes":archive.stat().st_size,"files":len(files)+1,"exe_sha256":hashlib.sha256(exe.read_bytes()).hexdigest(),"physical":"NOT_RUN"},indent=2),encoding="utf-8")
print((evidence/"distribution.json").read_text(encoding="utf-8"))

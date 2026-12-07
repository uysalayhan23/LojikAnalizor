"""Run reproducible LA08 software/model checks; missing tools are never PASS."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]

def run(name, args, cwd, require=None, marker=None):
    if require and not shutil.which(require):
        return {'name':name,'status':'BLOCKED','reason':require+' unavailable'}
    try:
        p = subprocess.run(args,cwd=cwd,text=True,encoding='utf-8',errors='replace',
                           stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=120)
        passed = p.returncode == 0 and (marker is None or marker in p.stdout)
        return {'name':name,'status':'PASS' if passed else 'FAIL','exit':p.returncode,'output':p.stdout}
    except (OSError,subprocess.TimeoutExpired) as e:
        return {'name':name,'status':'BLOCKED','reason':str(e)}

def main():
    py=sys.executable
    host=[py,'-m','unittest','discover','-v']
    if sys.platform.startswith('linux') and (shutil.which('xvfb-run') or not os.environ.get('DISPLAY')):
        host=['xvfb-run','-a']+host
    results=[run('host',host,ROOT/'host',require=host[0] if host[0]=='xvfb-run' else None,marker='Ran 76 tests'),
             run('R1',['node','audit.mjs'],ROOT/'hardware/R1',require='node'),
             run('R2',[py,'-m','unittest','-v'],ROOT/'hardware/R2',marker='Ran 4 tests'),
             run('risk',[py,'-m','unittest','-v'],ROOT/'hardware/qualification',marker='Ran 4 tests')]
    # A test skipped for missing Tk/display is not a full host pass.
    if 'skipped=' in results[0].get('output',''):
        results[0]['status']='BLOCKED'
    with tempfile.TemporaryDirectory() as d:
        exe=str(Path(d)/('model.exe' if os.name=='nt' else 'model'))
        build=run('native build',['g++','-std=c++17','-Wall','-Wextra','-pedantic',
                  '-Itests/firmware_model','-Ifirmware/LA04','tests/firmware_model/model_test.cpp','-o',exe],ROOT,require='g++')
        results.append(build)
        if build['status']=='PASS':results.append(run('native model',[exe],ROOT,marker='10/10 native firmware model groups PASS'))
    tools={name:shutil.which(name) for name in ('avr-g++','arduino-cli','kicad-cli','ngspice','openscad','xvfb-run')}
    print(json.dumps({'checks':results,'tool_inventory':tools,
        'not_executed':['AVR build','KiCad import/ERC/DRC','physical COM','Windows hardware acceptance']},indent=2,ensure_ascii=False))
    return 0 if all(r['status']=='PASS' for r in results) else 1

if __name__=='__main__':sys.exit(main())

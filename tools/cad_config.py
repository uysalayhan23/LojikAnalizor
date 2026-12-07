"""Register generated libraries in isolated KiCad 9 configuration, not user settings."""
import json
from pathlib import Path
import sys

native=Path(sys.argv[1]).resolve()
config=Path(sys.argv[2]).resolve()
q=lambda s:json.dumps(str(s))
entries=[]
for rev in ('R0','R1','R2'):
    path=native/rev/(rev+'Draft.kicad_sym')
    assert path.is_file(),path
    entries.append(f'(lib (name "{rev}Draft") (type "KiCad") (uri {q(path)}) (options "") (descr "LA draft generated library"))')
for dest in (config,config/'9.0'):
    dest.mkdir(parents=True,exist_ok=True)
    (dest/'sym-lib-table').write_text('(sym_lib_table (version 7)\n'+'\n'.join(entries)+'\n)\n')
    template=Path('/usr/share/kicad/template/fp-lib-table')
    if template.exists():(dest/'fp-lib-table').write_bytes(template.read_bytes())
print('Registered 3 native symbol libraries in isolated config:',config)

"""Create small explicitly synthetic LA04 examples without overwriting files."""
import json
from pathlib import Path
from event_core import Event, BASE, CHANGE, HEART, STOP, event_row
from session_index import SessionIndex

EXAMPLES = {
    'referans_A.jsonl': [2,0,1,0,1,1,0,3,0,3,3,0,2],
    'referans_B.jsonl': [2,0,1,1,1,0,2],
    'hedef.jsonl': [2,0,1,1,1,1,0,3,0,1,3,0,2],
}

def content(states):
    events = [Event(BASE,1,states[0])]
    for tick,state in enumerate(states[1:],2):
        events.append(Event(CHANGE if state != events[-1].state else HEART,tick,state))
    events.append(Event(STOP,len(states)+1,states[-1]))
    rows = [dict(type='session',version='LA04',period_us=100,clock='device_nominal',origin='synthetic_training')]
    rows.extend(dict(event_row(e),sequence=i) for i,e in enumerate(events))
    return ''.join(json.dumps(r,sort_keys=True,separators=(',',':'))+'\n' for r in rows).encode('utf-8')

def create(destination):
    dest=Path(destination);dest.mkdir(parents=True,exist_ok=True)
    if any((dest/n).exists() or (dest/n).is_symlink() for n in EXAMPLES):raise FileExistsError('Example already exists; choose an empty destination')
    for name,states in EXAMPLES.items():
        path=dest/name
        with path.open('xb') as f:f.write(content(states))
        idx=SessionIndex(path)
        if idx.error or idx.terminal!=STOP or sum(b-a for p in range(len(idx.offsets)) for a,b,_ in idx.page(p))!=len(states):raise ValueError('Generated example is invalid')
    return dest

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('destination');print(create(p.parse_args().destination))

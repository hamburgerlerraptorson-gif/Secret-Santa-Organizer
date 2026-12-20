import json, os, secrets, tempfile
from pathlib import Path

def folder():
    p=Path(os.environ.get('LOCALAPPDATA',Path.home()/'AppData'/'Local'))/'SecretSantaOrganizer'; p.mkdir(parents=True,exist_ok=True); return p

def load():
    p=folder()/'state.json'
    if not p.exists(): return secrets.token_bytes(32),set()
    try:
        d=json.loads(p.read_text(encoding='utf-8')); key=bytes.fromhex(d['key']); used=set(d.get('used',[]))
        if len(key)<32: raise ValueError()
        return key,used
    except Exception: raise RuntimeError('Local draw history is damaged. Back it up before resetting it.') from None

def save(key,used):
    p=folder()/'state.json'; fd,tmp=tempfile.mkstemp(dir=p.parent,prefix='state_',suffix='.tmp')
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f: json.dump({'key':key.hex(),'used':sorted(used)},f,indent=2)
        os.replace(tmp,p)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

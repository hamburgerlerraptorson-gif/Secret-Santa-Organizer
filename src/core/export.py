from datetime import datetime
from pathlib import Path
import re, shutil
from .assignment import participants_from_docs, draw

def safe_name(name):
    s=re.sub(r'[<>:"/\\|?*\x00-\x1f]','_',name).strip().rstrip('. ')
    if not s: raise ValueError('A participant name cannot be used as a Windows filename.')
    return s

def create_draw(docs,rules,outroot,used,key):
    people=participants_from_docs(docs,rules); mapping,fp=draw(people,used,key)
    filenames=[f'for {safe_name(p.name)}.txt'.casefold() for p in people]
    if len(set(filenames)) != len(filenames): raise ValueError('Participant names create colliding output filenames.')
    outroot=Path(outroot); outroot.mkdir(parents=True,exist_ok=True)
    dest=outroot/('Draw_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f')); dest.mkdir()
    text={p.name:p.text for p in people}
    try:
        for recipient,owner in mapping.items(): (dest/f'for {safe_name(recipient)}.txt').write_text(text[owner],encoding='utf-8',newline='')
    except Exception: shutil.rmtree(dest,ignore_errors=True); raise
    return dest,fp

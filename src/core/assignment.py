from dataclasses import dataclass, field
import hashlib, hmac, json, secrets

class AssignmentError(Exception): pass
@dataclass
class Participant:
    name: str
    text: str
    cannot_receive: set = field(default_factory=set)

def participants_from_docs(docs, rules):
    names=[d.name for d in docs]
    if len({n.casefold() for n in names}) != len(names): raise AssignmentError('Participant names must be unique (ignoring capitalization).')
    blocked={n:set() for n in names}
    for recipient, owner, mutual in rules:
        if recipient not in blocked or owner not in blocked: raise AssignmentError('An exclusion references a participant that is no longer imported.')
        if recipient == owner: raise AssignmentError('Self-exclusions are unnecessary; self-assignment is already prohibited.')
        blocked[recipient].add(owner)
        if mutual: blocked[owner].add(recipient)
    return [Participant(d.name,d.text,blocked[d.name]) for d in docs]

def fingerprint(mapping,key):
    raw=json.dumps(mapping,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
    return hmac.new(key,raw,hashlib.sha256).hexdigest()

def draw(people, used, key, attempts_limit=15000):
    names=[p.name for p in people]
    if len(names)<2: raise AssignmentError('At least two participants are required.')
    if len({n.casefold() for n in names}) != len(names): raise AssignmentError('Participant names must be unique (ignoring capitalization).')
    by={p.name:p for p in people}; order=sorted(names,key=lambda n:len(names)-1-len(by[n].cannot_receive))
    attempts=0
    while attempts < attempts_limit:
        remaining=set(names); result={}
        def visit(i):
            nonlocal attempts
            if i==len(order): return True
            recipient=order[i]
            choices=[x for x in remaining if x != recipient and x not in by[recipient].cannot_receive]
            secrets.SystemRandom().shuffle(choices)
            for owner in choices:
                attempts+=1
                if attempts>attempts_limit: return False
                result[recipient]=owner; remaining.remove(owner)
                if visit(i+1): return True
                remaining.add(owner); del result[recipient]
            return False
        if not visit(0): break
        fp=fingerprint(result,key)
        if fp not in used: return result,fp
        # Force a fresh randomized search on the next iteration.
    raise AssignmentError('No unused valid draw could be found. Check the exclusions; there may be very few possible assignments left.')

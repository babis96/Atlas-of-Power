"""Persistent event ledger, with canonical content-based deduplication."""
import json
import hashlib

def event_id(event):
    return hashlib.sha256(json.dumps(event,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()

def append_event(state,event):
    ledger=state.setdefault("event_ledger",{})
    key=event_id(event)
    if key in ledger:
        return False
    ledger[key]=event
    return True

def migrate(state):
    for event in state.get("events",[]):
        append_event(state,event)
    return state

def merge_ledgers(a,b):
    result=dict(a)
    for key,event in b.items():
        if key!=event_id(event) or (key in result and result[key]!=event):
            raise ValueError("invalid ledger event")
        result[key]=event
    return result

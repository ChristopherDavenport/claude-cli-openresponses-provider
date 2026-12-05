import json, sys
def find(o):
    if isinstance(o, dict):
        if isinstance(o.get("tools"), list): return o["tools"]
        for v in o.values():
            r = find(v)
            if r is not None: return r
    elif isinstance(o, list):
        for v in o:
            r = find(v)
            if r is not None: return r
sid = None
for l in open(sys.argv[1]):
    m = json.loads(l.split("\t", 1)[1])
    if m.get("session_id"): sid = m["session_id"]; break
import glob, os
f = glob.glob(os.path.expanduser("~/.claude/projects/*/%s.jsonl" % sid))[0]
for l in open(f):
    m = json.loads(l)
    if m.get("type", "").startswith("api-request"):
        t = find(m)
        if t is not None: print([x.get("name") for x in t]); break

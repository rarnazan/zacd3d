"""Update the film status file:  python3 scripts/elevator/status.py <shot|phase|step> <value> [state]"""
import json, os, sys
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "renders", "previews", "elevator", "status.json")
d = json.load(open(P)) if os.path.exists(P) else {}
kind, val = sys.argv[1], sys.argv[2]
if kind == "shot":
    d.setdefault("shots", {}).setdefault(val, {})["state"] = sys.argv[3]
else:
    d[kind] = val
json.dump(d, open(P, "w"), ensure_ascii=False)

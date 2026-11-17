"""Print only key names / event counts of one run dir (never values). Usage: py -3.11 b013_schema_probe.py <run_dir>"""
import json, sys, collections
d = sys.argv[1]
ev = collections.Counter(); keys = {}
for l in open(d + "/log_events.jsonl", encoding="utf-8"):
    e = json.loads(l); ev[e["event"]] += 1; keys.setdefault(e["event"], sorted(e))
print(dict(ev))
for k in ("final_emitted", "translate_done", "message_sent", "speech_end"):
    print(k, keys.get(k))
print("resource keys", sorted(json.loads(open(d + "/resource_samples.jsonl").readline())))
m = json.load(open(d + "/run_manifest.json"))
print("manifest keys", sorted(m))
co = m.get("clip_offsets")
print("clip_offsets", type(co).__name__, sorted(co[0]) if isinstance(co, list) and co else None)

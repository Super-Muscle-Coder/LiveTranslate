import re, sys, subprocess, yaml, pathlib
root = pathlib.Path(r"E:\LiveTranslate")
files = subprocess.check_output(["git","ls-files","bench"],cwd=root,text=True).split()
for f in files:
    p = root/f
    try: t = p.read_text(encoding="utf-8")
    except Exception: continue
    n = t.count("===WCA-CHECKPOINT-START===")
    if n==0:
        if f.endswith(("services.py","adapters.py","routers.py","entities.py")) : print(f"{f}: no block")
        continue
    m = re.search(r"^# ===WCA-CHECKPOINT-START===\n(.*?)^# ===WCA-CHECKPOINT-END===", t, re.S|re.M)
    line = t[:m.start()].count("\n")+1 if m else None
    if not m: print(f, "MALFORMED tags"); continue
    body = "\n".join(l[2:] if l.startswith("# ") else l[1:] for l in m.group(1).splitlines())
    badprefix=[l for l in m.group(1).splitlines() if not (l.startswith("# ") or l=="#")]
    try: d = yaml.safe_load(body)
    except Exception as e: print(f, "YAML FAIL", str(e)[:100]); continue
    keys = ["workflow","clause","component","last_updated_by","last_updated_at"]
    miss=[k for k in keys if k not in d]
    sec=[k for k in ["EXPERIENCES","UNSOLVED_PROBLEMS","EVIDENCE","NOTES"] if k not in d]
    nl = t[:m.start()].count("\n")
    print(f"{f}: blocks={n} startline={line} n={n} wf={d.get('workflow')} clause={d.get('clause')} comp={d.get('component')} by={d.get('last_updated_by')} at={d.get('last_updated_at')} miss={miss} missec={sec} badprefix={len(badprefix)} exp={len(d.get('EXPERIENCES') or [])} prob={len(d.get('UNSOLVED_PROBLEMS') or [])} ev={len(d.get('EVIDENCE') or [])} notes={len(d.get('NOTES') or [])}")

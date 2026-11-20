import re, subprocess, yaml, pathlib
root = pathlib.Path(r"E:\LiveTranslate")
files = [f for f in subprocess.check_output(["git","ls-files","bench"],cwd=root,text=True).split() if f.endswith((".py",".toml")) and "/tests/" not in f]
for f in files:
    t=(root/f).read_text(encoding="utf-8")
    m=re.search(r"^# ===WCA-CHECKPOINT-START===\n(.*?)^# ===WCA-CHECKPOINT-END===",t,re.S|re.M)
    if not m: continue
    body="\n".join(l[2:] if l.startswith("# ") else l[1:] for l in m.group(1).splitlines())
    d=yaml.safe_load(body); name=d["workflow"]; probs=[]
    for i,e in enumerate(d.get("EXPERIENCES") or []):
        if not isinstance(e,dict): probs.append(f"EXP[{i}] not mapping (str)"); continue
        if "id" not in e or "content" not in e: probs.append(f"EXP[{i}] missing id/content")
        elif not re.fullmatch(re.escape(name)+r"-EXP-\d+",e["id"]): probs.append(f"EXP id {e['id']} != {name}-EXP-n")
    for i,e in enumerate(d.get("EVIDENCE") or []):
        if not isinstance(e,dict): probs.append(f"EVID[{i}] not mapping (str)"); continue
        miss=[k for k in("claim","how","result","recorded_at") if k not in e]
        if miss: probs.append(f"EVID[{i}] missing {miss}")
    for i,e in enumerate(d.get("NOTES") or []):
        if not isinstance(e,dict) or "written_at" not in e: probs.append(f"NOTE[{i}] no written_at")
    ids=[e.get("id") for e in (d.get("EXPERIENCES") or []) if isinstance(e,dict)]
    if len(ids)!=len(set(ids)): probs.append("dup ids")
    newest=max([str(e.get("written_at")) for e in (d.get("NOTES") or []) if isinstance(e,dict)]+[str(e.get("recorded_at"))[:10] for e in (d.get("EVIDENCE") or []) if isinstance(e,dict)]+["0"])
    print(f, "| last_updated_at", str(d["last_updated_at"])[:10], "| newest note/evid", newest, "|", probs or "ok")

import tomllib, pathlib, re
root=pathlib.Path(r"E:\LiveTranslate\bench")
def flat(d,pre=""):
    for k,v in d.items():
        if isinstance(v,dict): yield from flat(v,pre+k+".")
        else: yield pre+k
for wf in sorted((root/"workflows").iterdir()):
    t=wf/"configs.toml"
    if not t.exists(): continue
    keys=list(flat(tomllib.load(open(t,"rb"))))
    code="\n".join(p.read_text(encoding="utf-8") for p in wf.glob("*.py"))
    main=(root/"main.py").read_text(encoding="utf-8")
    unused=[]
    for k in keys:
        leaf=k.split(".")[-1]
        # tables like [engine_types.<x>] or [issue_codes] have arbitrary leaf names; check leaf or parent
        parent=k.split(".")[0]
        if not re.search(r'["\']'+re.escape(leaf)+r'["\']|\b'+re.escape(leaf)+r'\b',code+main):
            unused.append(k)
    print(wf.name, "keys",len(keys),"unreferenced-by-name:",unused)
bt=tomllib.load(open(root/"configs"/"bench.toml","rb"))
print("bench.toml keys:", list(flat(bt)))

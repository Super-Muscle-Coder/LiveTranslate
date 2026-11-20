import ast, re, subprocess, pathlib, collections
root=pathlib.Path(r"E:\LiveTranslate")
files=[f for f in subprocess.check_output(["git","ls-files","bench"],cwd=root,text=True).split() if f.endswith((".py",".toml",".md",".json",".txt",".ini"))]
text={f:(root/f).read_text(encoding="utf-8",errors="replace") for f in files}
src=[f for f in files if f.endswith(".py") and "/tests/" not in f]
tests=[f for f in files if f.endswith(".py") and "/tests/" in f]
def refs(name, exclude_def=None):
    pat=re.compile(r"(?<![\w])"+re.escape(name)+r"(?![\w])")
    cs=ts=0
    for f in files:
        n=len(pat.findall(text[f]))
        if f==exclude_def[0]: n-=exclude_def[1]  # defining occurrences
        if n<=0: continue
        if f in tests: ts+=n
        elif f in src or f.endswith(".toml") or f.endswith(".md"): cs+=n
    return cs,ts
out=[]
for f in src:
    tree=ast.parse(text[f])
    defs=[]
    for node in tree.body:
        if isinstance(node,(ast.FunctionDef,ast.ClassDef)): defs.append(node.name)
        elif isinstance(node,ast.Assign):
            for t in node.targets:
                if isinstance(t,ast.Name): defs.append(t.id)
        if isinstance(node,ast.ClassDef):
            for sub in node.body:
                if isinstance(sub,ast.FunctionDef) and not sub.name.startswith("__"): defs.append(node.name+"."+sub.name)
    for d in defs:
        short=d.split(".")[-1]
        pat=re.compile(r"(?<![\w])"+re.escape(short)+r"(?![\w])")
        total_src=sum(len(pat.findall(text[g])) for g in src)
        in_tests=sum(len(pat.findall(text[g])) for g in tests)
        # count occurrences in own file (def counts as 1)
        own=len(pat.findall(text[f]))
        other_src=sum(len(pat.findall(text[g])) for g in src if g!=f)
        if other_src==0 and own<=1:
            out.append((f,d,own,in_tests))
for o in out: print("UNUSED-IN-SRC",*o)
print(len(out))

import ast, pathlib, subprocess
root=pathlib.Path(r"E:\LiveTranslate\bench")
mods={}
for p in root.rglob("*.py"):
    if ".venv" in p.parts or "__pycache__" in p.parts or "tests" in p.parts: continue
    rel=p.relative_to(root).with_suffix("")
    mods[".".join(rel.parts)]=p
def imports(p, name):
    tree=ast.parse(p.read_text(encoding="utf-8")); out=set()
    pkg=name.rsplit(".",1)[0] if "." in name else ""
    for n in ast.walk(tree):
        if isinstance(n,ast.ImportFrom):
            if n.level: base=pkg.split(".")[:len(pkg.split("."))-(n.level-1)]; mod=".".join(base+([n.module] if n.module else []))
            else: mod=n.module or ""
            out.add(mod)
            for a in n.names: out.add(mod+"."+a.name)
        elif isinstance(n,ast.Import):
            for a in n.names: out.add(a.name)
    return out
seen=set(); todo=["main"]
while todo:
    m=todo.pop()
    if m in seen or m not in mods: continue
    seen.add(m)
    for i in imports(mods[m],m):
        if i in mods and i not in seen: todo.append(i)
        parent=i.rsplit(".",1)[0]
        if parent in mods and parent not in seen: todo.append(parent)
print("unreachable from main via imports:", sorted(set(mods)-seen))

#!/usr/bin/env python3
"""Kiểm tra hợp đồng WCA: data_schema.yaml + api_contract.yaml.

Công cụ của Orchestrator (không phải mã sản phẩm). Chạy: python check_contract.py [thư_mục_hợp_đồng]
Mã thoát 0 = không có lỗi; 1 = có lỗi.
"""
import re
import sys
from pathlib import Path

import yaml

PRIMS = {"string", "integer", "number", "boolean", "bytes", "timestamp", "date", "resource", "none"}
FROM_SPECIAL = {"end_user", "storage_layer", "environment_config", "third_party", "main"}
errors = []


def err(msg):
    errors.append(msg)


def split_top(s, sep):
    """Tách theo sep ở độ sâu 0 (ngoài {} [] () và nháy đơn)."""
    parts, depth, cur, q = [], 0, "", False
    i = 0
    while i < len(s):
        c = s[i]
        if c == "'":
            q = not q
        elif not q:
            if c in "{[(":
                depth += 1
            elif c in "}])":
                depth -= 1
            elif depth == 0 and s.startswith(sep, i):
                parts.append(cur)
                cur = ""
                i += len(sep)
                continue
        cur += c
        i += 1
    parts.append(cur)
    return parts


def strip_desc(t):
    return split_top(t, " — ")[0].strip()


def check_type(t, names, where):
    t = strip_desc(t)
    for alt in split_top(t, "|"):
        alt = alt.strip()
        if not alt:
            err(f"{where}: nhánh rỗng trong '{t}'")
            continue
        # bỏ ràng buộc (...) ở cuối
        m = re.match(r"^(.*?)\s*\((.*)\)$", alt, re.S)
        base = m.group(1).strip() if m and not alt.startswith(("object", "list")) else alt
        if alt.startswith("'") and alt.endswith("'"):
            continue
        if base == "null":
            continue
        if base.startswith("object"):
            mm = re.match(r"^object\s*\{(.*)\}$", base, re.S)
            if not mm:
                err(f"{where}: object sai cú pháp: {base[:60]}")
                continue
            for f in split_top(mm.group(1), ","):
                f = f.strip()
                if not f:
                    continue
                if ":" not in f:
                    err(f"{where}: trường thiếu ':' trong {f[:50]}")
                    continue
                fname, ftype = f.split(":", 1)
                if not re.match(r"^[a-z_][a-z0-9_]*$", fname.strip()):
                    err(f"{where}: tên trường lạ '{fname}'")
                check_type(ftype.strip(), names, f"{where}.{fname.strip()}")
        elif base.startswith("list"):
            mm = re.match(r"^list\[(.*)\]$", base, re.S)
            if not mm:
                err(f"{where}: list sai cú pháp: {base[:60]}")
            else:
                check_type(mm.group(1), names, where)
        elif base in PRIMS or base in names:
            pass
        else:
            err(f"{where}: kiểu không xác định '{base}'")


def _base(t):
    """Kiểu gốc để so input với output: bỏ list[...] (input có thể là danh sách của kiểu output)."""
    m = re.match(r"^list\[(.*)\]$", str(t).strip())
    return m.group(1) if m else str(t).strip()


def main(d):
    ds = yaml.safe_load(Path(d, "data_schema.yaml").read_text(encoding="utf-8"))
    api = yaml.safe_load(Path(d, "api_contract.yaml").read_text(encoding="utf-8"))
    for f, doc, ver in (("data_schema", ds, "schema_version"), ("api_contract", api, "api_version")):
        if not re.match(r"^\d+\.\d+\.\d+$", str(doc.get(ver, ""))):
            err(f"{f}: {ver} sai")
        if doc.get("contract_state") not in ("draft", "approved"):
            err(f"{f}: contract_state sai")

    types = ds["clause_a_common"]["types"]
    names = set(types)
    for n, t in types.items():
        check_type(t, names, f"type {n}")

    clauses = [k for k in ds if k.startswith("clause_") and k != "clause_a_common"]
    wf = {}  # tên -> (clause, mục)
    for c in clauses:
        if ds[c].get("lock_status") not in ("open", "locked"):
            err(f"{c}: lock_status")
        for k, v in ds[c].items():
            if k == "lock_status":
                continue
            if k in wf:
                err(f"workflow trùng tên: {k}")
            wf[k] = (c, v)
            for req in ("tag", "workflow_type", "status", "description", "input_expected", "output_guaranteed"):
                if req not in v:
                    err(f"{k}: thiếu {req}")
            extra = set(v) - {"tag", "workflow_type", "status", "description", "input_expected", "output_guaranteed"}
            if extra:
                err(f"{k}: trường ngoài khung {extra}")

    outputs = {}  # tên output -> workflow
    for w, (c, v) in wf.items():
        for o, spec in v["output_guaranteed"].items():
            if o in outputs:
                err(f"output trùng tên toàn tệp: {o} ({w} và {outputs[o]})")
            outputs[o] = w
            check_type(str(spec["type"]), names, f"{w}.out.{o}")
            cb = spec["consumed_by"]
            if cb != "none":
                for x in cb:
                    if x not in wf:
                        err(f"{w}.{o}: consumed_by '{x}' không tồn tại")
        inp = v["input_expected"]
        if inp != "none":
            for i, spec in inp.items():
                check_type(str(spec["type"]), names, f"{w}.in.{i}")
                frm = spec["from"]
                for x in (frm if isinstance(frm, list) else [frm]):
                    if x not in wf and x not in FROM_SPECIAL:
                        err(f"{w}.in.{i}: from '{x}' không hợp lệ")
                if spec["type"] == "resource" and False:
                    pass

    # from <-> consumed_by hai chiều
    for w, (c, v) in wf.items():
        inp = v["input_expected"]
        inp = {} if inp == "none" else inp
        for i, spec in inp.items():
            frm = spec["from"]
            for x in (frm if isinstance(frm, list) else [frm]):
                if x in wf:
                    ok = any(
                        s["consumed_by"] != "none" and w in s["consumed_by"]
                        for s in wf[x][1]["output_guaranteed"].values()
                    )
                    if not ok:
                        err(f"{w}.in.{i}: from {x} nhưng {x} không có output consumed_by {w}")
                    elif spec["type"] != "resource" and not any(
                        s["consumed_by"] != "none" and w in s["consumed_by"] and _base(s["type"]) == _base(spec["type"])
                        for s in wf[x][1]["output_guaranteed"].values()
                    ):
                        err(f"{w}.in.{i}: from {x} nhưng {x} không có output kiểu {spec['type']} consumed_by {w}")
        for o, s in v["output_guaranteed"].items():
            if s["consumed_by"] == "none":
                continue
            for x in s["consumed_by"]:
                inp2 = wf[x][1]["input_expected"]
                inp2 = {} if inp2 == "none" else inp2
                ok = any(
                    w in (sp["from"] if isinstance(sp["from"], list) else [sp["from"]]) for sp in inp2.values()
                )
                if not ok:
                    err(f"{w}.{o}: consumed_by {x} nhưng {x} không có input from {w}")

    # API
    aclauses = [k for k in api if k.startswith("clause_") and k != "clause_a_common"]
    if set(aclauses) != set(clauses):
        err(f"Điều khoản API {aclauses} khác Data Schema {clauses}")
    a = api["clause_a_common"]
    forms = set(a["endpoint_forms"])
    codes = {e["code"] for e in a["error_codes"]}
    cross = a.get("cross_cutting", {})
    check_type(a["error_body"], names, "error_body")
    for cn, cc in cross.items():
        if cc["layer"] not in clauses:
            err(f"cross_cutting.{cn}: layer sai")
        for en, e in cc.get("entries", {}).items():
            if e["form"] not in forms:
                err(f"{cn}.{en}: form")
            if e["called_by"] != ["external"]:
                err(f"{cn}.{en}: entries chỉ cho external")
            if e["input"] != "none":
                for k, t in e["input"].items():
                    check_type(t, names, f"{cn}.{en}.in.{k}")
            for lab, r in e["output"].items():
                if "type" in r and r["type"] not in ("none", None):
                    check_type(r["type"], names, f"{cn}.{en}.out.{lab}")
                if "code" in r and r["code"] not in codes:
                    err(f"{cn}.{en}: mã lỗi {r['code']}")
    callers_ok = set(wf) | set(cross) | {"external"}

    eps = {}  # (workflow, ep) -> spec
    present = set()
    for c in aclauses:
        for k, v in api[c].items():
            if k == "lock_status":
                continue
            present.add(k)
            if k not in wf:
                err(f"API: workflow '{k}' không có trong Data Schema")
                continue
            if wf[k][0] != c:
                err(f"API: {k} nằm sai Điều khoản")
            for en, e in v["endpoints"].items():
                eps[(k, en)] = e
                if e["form"] not in forms:
                    err(f"{k}.{en}: form '{e['form']}'")
                for cb in e["called_by"]:
                    if cb == "main":
                        err(f"{k}.{en}: called_by main")
                    if cb not in callers_ok:
                        err(f"{k}.{en}: called_by '{cb}' không tồn tại")
                ins = e["input"]
                if ins != "none":
                    for i in ins:
                        if i not in wf[k][1]["input_expected"]:
                            err(f"{k}.{en}: input '{i}' không có trong input_expected")
                        else:
                            fr = wf[k][1]["input_expected"][i]["from"]
                            fr = fr if isinstance(fr, list) else [fr]
                            if all(x in ("environment_config", "main", "storage_layer") for x in fr):
                                err(f"{k}.{en}: input '{i}' (from {fr}) không phải thứ bên gọi mang tới")
                for lab, r in e["output"].items():
                    if "code" in r:
                        if r["code"] not in codes:
                            err(f"{k}.{en}: mã lỗi {r['code']}")
                    else:
                        ref = r["ref"]
                        if ref != "none":
                            mm = re.match(r"^list\[(.*)\]$", str(ref))
                            base = mm.group(1) if mm else ref
                            if base not in wf[k][1]["output_guaranteed"]:
                                err(f"{k}.{en}: ref '{ref}' không phải output của {k}")
    for w, (c, v) in wf.items():
        if w not in present:
            if v["workflow_type"] != "nền_tảng":
                err(f"{w}: workflow nghiệp vụ vắng mặt trong API Contract")

    # input bắt buộc xuất hiện trong endpoint: end_user / push / third_party
    for w, (c, v) in wf.items():
        inp = {} if v["input_expected"] == "none" else v["input_expected"]
        for i, spec in inp.items():
            fr = spec["from"]
            fr = fr if isinstance(fr, list) else [fr]
            listed = any(
                k[0] == w and e["input"] != "none" and i in e["input"] for k, e in eps.items()
            )
            if "end_user" in fr or "third_party" in fr:
                if not listed:
                    err(f"{w}.in.{i}: from {fr} nhưng không endpoint nào liệt kê trong input")
            for x in fr:
                if x in wf and wf[x][1]["workflow_type"] == "nghiệp_vụ":
                    # cần pull (x có endpoint called_by w, ref output tương ứng) hoặc push (w có endpoint input i, called_by x)
                    pull = any(
                        k[0] == x and w in e["called_by"] and any(
                            "ref" in r and re.sub(r"^list\[(.*)\]$", r"\1", str(r["ref"])) in
                            [o for o, s in wf[x][1]["output_guaranteed"].items()
                             if s["consumed_by"] != "none" and w in s["consumed_by"]]
                            for r in e["output"].values()
                        )
                        for k, e in eps.items()
                    )
                    push = any(
                        k[0] == w and x in e["called_by"] and e["input"] != "none" and i in e["input"]
                        for k, e in eps.items()
                    )
                    if not (pull or push):
                        err(f"{w}.in.{i}: không có đường pull/push từ {x}")
                if x in wf and wf[x][1]["workflow_type"] == "nền_tảng":
                    if spec["type"] != "resource":
                        err(f"{w}.in.{i}: from nền tảng {x} nhưng type không phải resource")

    # output nền tảng phải là resource
    for w, (c, v) in wf.items():
        if v["workflow_type"] == "nền_tảng":
            for o, s in v["output_guaranteed"].items():
                if not str(s["type"]).startswith("resource"):
                    err(f"{w}.{o}: output nền tảng phải là resource")

    # shared_values
    for n, s in ds["clause_a_common"]["shared_values"].items():
        for u in s["used_by"]:
            if u not in clauses:
                err(f"shared_values.{n}: used_by {u}")

    print(f"workflow: {len(wf)} | điểm giao tiếp: {len(eps)} | kiểu có tên: {len(types)} | output: {len(outputs)}")
    if errors:
        print(f"LỖI ({len(errors)}):")
        for e in errors:
            print("  -", e)
        return 1
    print("OK — không có lỗi")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "."))

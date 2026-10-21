"""Read per-logical-CPU EfficiencyClass via GetSystemCpuSetInformation (ctypes).

Higher EfficiencyClass = performance core (P); lowest = efficiency core (E).
"""
import ctypes
from ctypes import wintypes

AFFINITY_SETS_DEFAULT = {
    "E4": [8, 9, 10, 11],
    "P4": [0, 2, 4, 6],
    "full": list(range(12)),
}


def read_topology():
    """Return list of dicts {logical, core, efficiency_class} or None if API unavailable."""
    try:
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        fn = k32.GetSystemCpuSetInformation
    except (OSError, AttributeError):
        return None
    fn.argtypes = [ctypes.c_void_p, wintypes.ULONG, ctypes.POINTER(wintypes.ULONG),
                   wintypes.HANDLE, wintypes.ULONG]
    fn.restype = wintypes.BOOL
    needed = wintypes.ULONG(0)
    fn(None, 0, ctypes.byref(needed), None, 0)
    if needed.value == 0:
        return None
    buf = ctypes.create_string_buffer(needed.value)
    if not fn(buf, needed.value, ctypes.byref(needed), None, 0):
        return None
    raw = buf.raw[:needed.value]
    out, off = [], 0
    while off + 8 <= len(raw):
        size = int.from_bytes(raw[off:off + 4], "little")
        typ = int.from_bytes(raw[off + 4:off + 8], "little")
        if size == 0:
            break
        if typ == 0:  # CpuSetInformation
            out.append({
                "logical": raw[off + 14],
                "core": raw[off + 15],
                "efficiency_class": raw[off + 18],
            })
        off += size
    return out


def derive_sets(topo):
    """Derive E4/P4/full from measured topology. Returns (sets, verified)."""
    if not topo:
        return AFFINITY_SETS_DEFAULT, False
    topo = sorted(topo, key=lambda t: t["logical"])
    classes = sorted({t["efficiency_class"] for t in topo})
    full = [t["logical"] for t in topo]
    if len(classes) < 2:
        return {"E4": full[:4], "P4": full[:4], "full": full}, True
    e_cls, p_cls = classes[0], classes[-1]
    e = [t["logical"] for t in topo if t["efficiency_class"] == e_cls][:4]
    seen, p = set(), []
    for t in topo:  # one logical CPU per physical P core
        if t["efficiency_class"] == p_cls and t["core"] not in seen:
            seen.add(t["core"])
            p.append(t["logical"])
    return {"E4": e, "P4": p[:4], "full": full}, True


if __name__ == "__main__":
    import json
    t = read_topology()
    print(json.dumps({"topology": t, "sets": derive_sets(t)}, indent=1))

# ===WCA-CHECKPOINT-START===
# workflow: tests.memprobe
# clause: clause_b_engine
# component: adapters
# last_updated_by: coding-agent@2026-10-31#E009g
# last_updated_at: 2026-10-31T21:00:00+07:00
#
# EXPERIENCES: []
# UNSOLVED_PROBLEMS: []
# EVIDENCE: []
#
# NOTES:
#   - content: >
#       Công cụ phát triển (E-009g), KHÔNG nằm trong đường import của sản phẩm. Chạm Windows qua ctypes: GetProcessMemoryInfo (private/working set/commit),
#       Toolhelp32 (cây tiến trình), VirtualQueryEx + QueryWorkingSetEx + GetMappedFileNameW (phân loại vùng nhớ). Chỉ đọc; không đụng tiến trình nào
#       ngoài các pid được trao vào. "Đã vào working set" (Valid) khác "chưa chạm": trang commit mà không nằm trong working set là chưa chạm HOẶC đã bị cắt;
#       API không phân biệt được hai trường hợp, nên báo cáo gọi tên là "không nằm trong working set".
#     written_at: 2026-10-31
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import ctypes
import sys
from ctypes import wintypes

IS_WINDOWS = sys.platform == "win32"
MEM_COMMIT = 0x1000
MEM_PRIVATE, MEM_MAPPED, MEM_IMAGE = 0x20000, 0x40000, 0x1000000
TYPE_NAMES = {MEM_PRIVATE: "private", MEM_MAPPED: "mapped", MEM_IMAGE: "image"}
PROCESS_QUERY_INFORMATION, PROCESS_VM_READ = 0x0400, 0x0010
TH32CS_SNAPPROCESS = 0x2
PAGE_SIZE = 4096
WS_BATCH_PAGES = 1 << 16
TOP_REGIONS = 15
PATH_CHARS = 1024
USER_ADDRESS_LIMIT = 1 << 47


class _CountersEx(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD), ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t), ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t), ("PrivateUsage", ctypes.c_size_t),
    ]


class _MemInfo(ctypes.Structure):
    _fields_ = [
        ("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p), ("AllocationProtect", wintypes.DWORD),
        ("PartitionId", wintypes.WORD), ("RegionSize", ctypes.c_size_t), ("State", wintypes.DWORD), ("Protect", wintypes.DWORD),
        ("Type", wintypes.DWORD),
    ]


class _WsEx(ctypes.Structure):
    _fields_ = [("VirtualAddress", ctypes.c_void_p), ("VirtualAttributes", ctypes.c_size_t)]


class _ProcEntry(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD), ("th32DefaultHeapID", ctypes.c_size_t),
        ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD), ("th32ParentProcessID", wintypes.DWORD),
        ("pcPriClassBase", ctypes.c_long), ("dwFlags", wintypes.DWORD), ("szExeFile", ctypes.c_wchar * 260),
    ]


class _MemStatus(ctypes.Structure):
    _fields_ = [
        ("dwLength", wintypes.DWORD), ("dwMemoryLoad", wintypes.DWORD), ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong), ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong), ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def _kernel32():
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.OpenProcess.restype = wintypes.HANDLE
    k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    k.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(_CountersEx), wintypes.DWORD]
    k.VirtualQueryEx.restype = ctypes.c_size_t
    k.VirtualQueryEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.POINTER(_MemInfo), ctypes.c_size_t]
    k.K32QueryWorkingSetEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
    k.K32GetMappedFileNameW.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_wchar_p, wintypes.DWORD]
    k.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    k.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    k.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_ProcEntry)]
    k.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_ProcEntry)]
    k.GlobalMemoryStatusEx.argtypes = [ctypes.POINTER(_MemStatus)]
    return k


def process_counters(pid: int) -> dict | None:
    """Số đếm bộ nhớ của một tiến trình (byte); None nếu không mở được (đã thoát)."""
    k = _kernel32()
    handle = k.OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, False, pid)
    if not handle:
        return None
    try:
        c = _CountersEx()
        c.cb = ctypes.sizeof(c)
        if not k.K32GetProcessMemoryInfo(handle, ctypes.byref(c), c.cb):
            return None
        return {
            "private": c.PrivateUsage, "working_set": c.WorkingSetSize, "peak_working_set": c.PeakWorkingSetSize,
            "commit": c.PagefileUsage, "peak_commit": c.PeakPagefileUsage,
        }
    finally:
        k.CloseHandle(handle)


def descendants(root_pid: int) -> list[int]:
    """pid con cháu của root_pid (không gồm chính nó), qua ảnh chụp Toolhelp32."""
    k = _kernel32()
    snap = k.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    pairs: list[tuple[int, int]] = []
    try:
        entry = _ProcEntry()
        entry.dwSize = ctypes.sizeof(entry)
        ok = k.Process32FirstW(snap, ctypes.byref(entry))
        while ok:
            pairs.append((entry.th32ProcessID, entry.th32ParentProcessID))
            ok = k.Process32NextW(snap, ctypes.byref(entry))
    finally:
        k.CloseHandle(snap)
    found: list[int] = []
    frontier = [root_pid]
    while frontier:
        parent = frontier.pop()
        for pid, ppid in pairs:
            if ppid == parent and pid not in found and pid != root_pid:
                found.append(pid)
                frontier.append(pid)
    return found


def thread_counts() -> dict[int, int]:
    """pid -> số luồng, từ cùng ảnh chụp Toolhelp32."""
    k = _kernel32()
    snap = k.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    counts: dict[int, int] = {}
    try:
        entry = _ProcEntry()
        entry.dwSize = ctypes.sizeof(entry)
        ok = k.Process32FirstW(snap, ctypes.byref(entry))
        while ok:
            counts[entry.th32ProcessID] = entry.cntThreads
            ok = k.Process32NextW(snap, ctypes.byref(entry))
    finally:
        k.CloseHandle(snap)
    return counts


def system_memory() -> dict:
    k = _kernel32()
    s = _MemStatus()
    s.dwLength = ctypes.sizeof(s)
    k.GlobalMemoryStatusEx(ctypes.byref(s))
    return {"total_phys": s.ullTotalPhys, "avail_phys": s.ullAvailPhys, "total_commit_limit": s.ullTotalPageFile, "avail_commit": s.ullAvailPageFile}


def _resident_bytes(k, handle, base: int, size: int) -> int:
    pages = size // PAGE_SIZE
    resident = 0
    done = 0
    while done < pages:
        count = min(WS_BATCH_PAGES, pages - done)
        buf = (_WsEx * count)()
        for i in range(count):
            buf[i].VirtualAddress = base + (done + i) * PAGE_SIZE
        if not k.K32QueryWorkingSetEx(handle, ctypes.byref(buf), ctypes.sizeof(buf)):
            return -1
        resident += sum(1 for i in range(count) if buf[i].VirtualAttributes & 1)
        done += count
    return resident * PAGE_SIZE


def size_bucket(commit: int) -> str:
    """Nhóm cấp phát private theo kích thước commit. 32 MB đúng (31-33 MB) tách riêng vì là cỡ bộ đệm theo luồng của OpenBLAS."""
    mb = commit / (1024 * 1024)
    if 31 <= mb <= 33:
        return "32MB"
    for limit, name in ((1, "<1MB"), (8, "1-8MB"), (31, "8-31MB"), (64, "33-64MB"), (256, "64-256MB")):
        if mb < limit:
            return name
    return ">=256MB"


def scan_regions(pid: int, *, top: int = TOP_REGIONS) -> dict | None:
    """Duyệt toàn bộ vùng MEM_COMMIT. Trả tổng theo loại (commit, trong working set) và `top` nhóm lớn nhất theo AllocationBase."""
    k = _kernel32()
    handle = k.OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, False, pid)
    if not handle:
        return None
    try:
        totals = {name: {"commit": 0, "resident": 0} for name in TYPE_NAMES.values()}
        groups: dict[int, dict] = {}
        address = 0
        info = _MemInfo()
        while k.VirtualQueryEx(handle, ctypes.c_void_p(address), ctypes.byref(info), ctypes.sizeof(info)):
            size = info.RegionSize
            if info.State == MEM_COMMIT and size:
                kind = TYPE_NAMES.get(info.Type, "other")
                base = info.BaseAddress or 0
                resident = _resident_bytes(k, handle, base, size)
                totals.setdefault(kind, {"commit": 0, "resident": 0})
                totals[kind]["commit"] += size
                if resident >= 0:
                    totals[kind]["resident"] += resident
                alloc = info.AllocationBase or base
                group = groups.setdefault(alloc, {"commit": 0, "resident": 0, "type": kind, "protect": info.Protect, "regions": 0, "base": alloc})
                group["commit"] += size
                group["resident"] += max(resident, 0)
                group["regions"] += 1
            address = (info.BaseAddress or 0) + size
            if address >= USER_ADDRESS_LIMIT or not size:
                break
        hist: dict[str, dict] = {}
        for g in groups.values():
            if g["type"] != "private":
                continue
            bucket = size_bucket(g["commit"])
            h = hist.setdefault(bucket, {"groups": 0, "commit": 0, "resident": 0})
            h["groups"] += 1
            h["commit"] += g["commit"]
            h["resident"] += g["resident"]
        ranked = sorted(groups.values(), key=lambda g: -g["commit"])[:top]
        for group in ranked:
            group["file"] = None
            if group["type"] in ("mapped", "image"):
                name = ctypes.create_unicode_buffer(PATH_CHARS)
                if k.K32GetMappedFileNameW(handle, ctypes.c_void_p(group["base"]), name, PATH_CHARS):
                    group["file"] = name.value.rsplit("\\", 1)[-1]
            group["base"] = hex(group["base"])
        sizes = sorted((round(g["commit"] / (1024 * 1024), 1), round(g["resident"] / (1024 * 1024), 1)) for g in groups.values() if g["type"] == "private")
        return {"by_type": totals, "top": ranked, "private_size_hist": hist, "private_group_sizes_mb": sizes}
    finally:
        k.CloseHandle(handle)

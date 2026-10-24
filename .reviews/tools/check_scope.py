#!/usr/bin/env python3
"""check_scope.py — kiểm phạm vi ghi của các làn (phiên coding chạy song song).

Công cụ của Orchestrator (O-6). Chỉ dùng thư viện chuẩn, Python >= 3.11.

Cách dùng (chạy từ bất kỳ đâu trong kho):
  py -3.11 .reviews\\tools\\check_scope.py snapshot            # chụp trạng thái TRƯỚC khi mở các phiên
  py -3.11 .reviews\\tools\\check_scope.py check               # sau khi các phiên xong: ai ghi chỗ nào, có vi phạm không
  py -3.11 .reviews\\tools\\check_scope.py paths --lane E-002  # danh sách tệp đã đổi thuộc làn E-002 (để git add)
  py -3.11 .reviews\\tools\\check_scope.py lint                # kiểm cấu hình lanes.toml tự nó

Nguồn cấu hình: .plans/lanes.toml. Ảnh chụp: <kho>/.git/lane_baseline.json (không bao giờ vào git).
Mã thoát: 0 = sạch; 1 = có vi phạm; 2 = lỗi dùng/cấu hình.
"""
from __future__ import annotations

import argparse
import fnmatch  # noqa: F401  (giữ để rõ ràng: ta tự dịch glob, không dùng fnmatch)
import hashlib
import json
import os
import re
import sys
import tomllib
from pathlib import Path

BASELINE_NAME = "lane_baseline.json"


# --------------------------------------------------------------------------- glob

def glob_to_regex(pattern: str) -> re.Pattern[str]:
    """`**/` = nhiều thư mục (kể cả không), `**` = mọi thứ, `*` = trong một đoạn đường dẫn, `?` = một ký tự."""
    i, n, out = 0, len(pattern), []
    while i < n:
        c = pattern[i]
        if pattern.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif pattern.startswith("**", i):
            out.append(".*")
            i += 2
        elif c == "*":
            out.append("[^/]*")
            i += 1
        elif c == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(c))
            i += 1
    return re.compile("^" + "".join(out) + "$")


class Matcher:
    def __init__(self, patterns: list[str]):
        self.patterns = list(patterns)
        self._res = [glob_to_regex(p) for p in patterns]

    def __call__(self, rel: str) -> bool:
        return any(r.match(rel) for r in self._res)


# --------------------------------------------------------------------------- cấu hình

class Config:
    def __init__(self, root: Path, data: dict):
        self.root = root
        repo = data.get("repo", {})
        self.ignore = Matcher(repo.get("ignore", []))
        self.forbidden = Matcher(repo.get("always_forbidden", []))
        self.orchestrator_zone = Matcher(repo.get("orchestrator_zone", []))
        self.lanes: dict[str, dict] = {}
        for lane_id, spec in data.get("lanes", {}).items():
            for key in ("title", "allow"):
                if key not in spec:
                    raise ConfigError(f"Làn {lane_id} thiếu khóa '{key}'")
            self.lanes[lane_id] = {
                "title": spec["title"],
                "allow": Matcher(spec["allow"]),
                "allow_patterns": list(spec["allow"]),
                "shared_owner_of": list(spec.get("shared_owner_of", [])),
            }

    def lanes_for(self, rel: str) -> list[str]:
        return [lid for lid, s in self.lanes.items() if s["allow"](rel)]


class ConfigError(Exception):
    pass


def find_root(start: Path) -> Path:
    p = start.resolve()
    for cand in [p, *p.parents]:
        if (cand / ".git").exists() and (cand / ".plans").is_dir():
            return cand
    raise ConfigError("Không tìm thấy gốc kho (thư mục có .git và .plans). Chạy trong kho LiveTranslate.")


def load_config(root: Path, lanes_file: Path | None = None) -> Config:
    path = lanes_file or (root / ".plans" / "lanes.toml")
    try:
        with open(path, "rb") as f:
            data = tomllib.load(f)
    except OSError as e:
        raise ConfigError(f"Không đọc được {path}: {e}") from e
    except tomllib.TOMLDecodeError as e:
        raise ConfigError(f"{path} không phải TOML hợp lệ: {e}") from e
    return Config(root, data)


# --------------------------------------------------------------------------- chụp và so sánh

def file_hash(p: Path) -> str:
    h = hashlib.sha1()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def scan(cfg: Config) -> dict[str, str]:
    out: dict[str, str] = {}
    root = cfg.root
    for dirpath, dirnames, filenames in os.walk(root):
        rel_dir = Path(dirpath).relative_to(root).as_posix()
        rel_dir = "" if rel_dir == "." else rel_dir
        # cắt sớm các thư mục bị bỏ qua để không duyệt .venv, .git, node_modules
        keep = []
        for d in dirnames:
            rel = f"{rel_dir}/{d}" if rel_dir else d
            if d == ".git" or cfg.ignore(rel + "/x"):
                continue
            keep.append(d)
        dirnames[:] = keep
        for name in filenames:
            rel = f"{rel_dir}/{name}" if rel_dir else name
            if cfg.ignore(rel):
                continue
            try:
                out[rel] = file_hash(Path(dirpath) / name)
            except OSError:
                out[rel] = "unreadable"
    return out


def baseline_path(root: Path) -> Path:
    return root / ".git" / BASELINE_NAME


def diff(base: dict[str, str], now: dict[str, str]) -> dict[str, list[str]]:
    added = sorted(set(now) - set(base))
    deleted = sorted(set(base) - set(now))
    modified = sorted(p for p in set(base) & set(now) if base[p] != now[p])
    return {"added": added, "modified": modified, "deleted": deleted}


def classify(cfg: Config, changes: dict[str, list[str]]) -> dict:
    per_lane: dict[str, list[str]] = {lid: [] for lid in cfg.lanes}
    outside: list[str] = []
    forbidden: list[str] = []
    zone: list[str] = []
    ambiguous: list[dict] = []
    kinds = {p: k for k, ps in changes.items() for p in ps}
    for rel in sorted(kinds):
        owners = cfg.lanes_for(rel)
        if cfg.forbidden(rel):
            forbidden.append(rel)
            continue
        if len(owners) > 1:
            ambiguous.append({"path": rel, "lanes": owners})
            continue
        if len(owners) == 1:
            per_lane[owners[0]].append(rel)
        elif cfg.orchestrator_zone(rel):
            zone.append(rel)
        else:
            outside.append(rel)
    return {"per_lane": per_lane, "outside": outside, "forbidden": forbidden,
            "orchestrator_zone": zone, "ambiguous": ambiguous, "kinds": kinds}


# --------------------------------------------------------------------------- lệnh

def cmd_snapshot(cfg: Config, args) -> int:
    base = scan(cfg)
    bp = baseline_path(cfg.root)
    with open(bp, "w", encoding="utf-8") as f:
        json.dump({"files": base}, f, ensure_ascii=False)
    print(json.dumps({"ok": True, "files": len(base), "baseline": str(bp)}, ensure_ascii=False))
    return 0


def _load_base(cfg: Config) -> dict[str, str]:
    bp = baseline_path(cfg.root)
    if not bp.is_file():
        raise ConfigError(f"Chưa có ảnh chụp ({bp}). Chạy 'snapshot' trước khi mở các phiên.")
    with open(bp, encoding="utf-8") as f:
        return json.load(f)["files"]


def cmd_check(cfg: Config, args) -> int:
    changes = diff(_load_base(cfg), scan(cfg))
    res = classify(cfg, changes)
    violations = bool(res["outside"] or res["forbidden"] or res["ambiguous"])
    summary = {
        "ok": not violations,
        "per_lane": {lid: len(v) for lid, v in res["per_lane"].items()},
        "outside_lanes": res["outside"],
        "forbidden": res["forbidden"],
        "ambiguous": res["ambiguous"],
        "orchestrator_zone": res["orchestrator_zone"],
    }
    print(json.dumps(summary, ensure_ascii=False))
    for lid, files in res["per_lane"].items():
        print(f"\n[{lid}] {cfg.lanes[lid]['title']}: {len(files)} tệp đổi")
        for p in files:
            print(f"  {res['kinds'][p][0].upper():<1} {p}")
    if res["outside"]:
        print("\nVI PHẠM — tệp đổi nằm ngoài mọi làn (agent ghi ra ngoài phạm vi):")
        for p in res["outside"]:
            print(f"  {p}")
    if res["forbidden"]:
        print("\nVI PHẠM — tệp cấm tuyệt đối đã đổi:")
        for p in res["forbidden"]:
            print(f"  {p}")
    if res["ambiguous"]:
        print("\nLỖI CẤU HÌNH — tệp thuộc hơn một làn (sửa lanes.toml):")
        for a in res["ambiguous"]:
            print(f"  {a['path']} -> {', '.join(a['lanes'])}")
    if res["orchestrator_zone"]:
        print("\nVùng của Orchestrator có đổi (đúng nếu chính Orchestrator vừa ghi; nếu không thì là vi phạm):")
        for p in res["orchestrator_zone"]:
            print(f"  {p}")
    return 1 if violations else 0


def cmd_paths(cfg: Config, args) -> int:
    if args.lane not in cfg.lanes:
        raise ConfigError(f"Không có làn '{args.lane}'. Có: {', '.join(cfg.lanes)}")
    res = classify(cfg, diff(_load_base(cfg), scan(cfg)))
    for p in res["per_lane"][args.lane]:
        if res["kinds"][p] != "deleted":
            print(p)
    return 0


def cmd_lint(cfg: Config, args) -> int:
    """Kiểm lanes.toml: hai làn trùng mẫu giống hệt nhau, mẫu rỗng, làn không có shared_owner_of trùng tệp chung."""
    problems: list[str] = []
    seen: dict[str, str] = {}
    for lid, s in cfg.lanes.items():
        if not s["allow_patterns"]:
            problems.append(f"Làn {lid}: 'allow' rỗng")
        for pat in s["allow_patterns"]:
            if pat in seen and seen[pat] != lid:
                problems.append(f"Mẫu '{pat}' có ở cả {seen[pat]} và {lid}")
            seen[pat] = lid
    # tệp thật đang có mà thuộc hơn một làn
    for rel in sorted(scan(cfg)):
        owners = cfg.lanes_for(rel)
        if len(owners) > 1:
            problems.append(f"Tệp {rel} thuộc nhiều làn: {', '.join(owners)}")
    print(json.dumps({"ok": not problems, "lanes": list(cfg.lanes), "problems": problems}, ensure_ascii=False))
    return 1 if problems else 0


def main(argv: list[str] | None = None) -> int:
    # Bảng mã console Windows (cp1258, cp437...) không in được tiếng Việt: luôn in UTF-8 (U-001 báo UnicodeEncodeError).
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description="Kiểm phạm vi ghi của các làn song song")
    ap.add_argument("--root", help="Gốc kho (mặc định: tự tìm)")
    ap.add_argument("--lanes-file", help="Tệp lanes.toml (mặc định: .plans/lanes.toml)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("snapshot")
    sub.add_parser("check")
    sub.add_parser("lint")
    p = sub.add_parser("paths")
    p.add_argument("--lane", required=True)
    args = ap.parse_args(argv)
    try:
        root = Path(args.root).resolve() if args.root else find_root(Path.cwd())
        cfg = load_config(root, Path(args.lanes_file) if args.lanes_file else None)
        return {"snapshot": cmd_snapshot, "check": cmd_check, "paths": cmd_paths, "lint": cmd_lint}[args.cmd](cfg, args)
    except ConfigError as e:
        print(json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

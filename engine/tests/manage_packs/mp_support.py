from __future__ import annotations

import hashlib
import json
import tomllib
import zipfile
from dataclasses import dataclass
from pathlib import Path

from workflows.manage_packs.adapters import PackFiles, SystemClock, ZipOpener
from workflows.manage_packs.entities import ManagePacksConfig
from workflows.manage_packs.routers import ManagePacksRouter
from workflows.manage_packs.services import ManagePacksService

ENGINE_DIR = Path(__file__).resolve().parents[2]
ENGINE_VERSION = "0.1.0"
SYMLINK_ATTR = 0o120777 << 16


def load_config(packs_dir: Path, **overrides) -> ManagePacksConfig:
    with open(ENGINE_DIR / "workflows" / "manage_packs" / "configs.toml", "rb") as f:
        raw = tomllib.load(f)
    raw.update(overrides)
    return ManagePacksConfig.from_toml(str(packs_dir), ENGINE_VERSION, raw)


class Events:
    def __init__(self) -> None:
        self.items: list[tuple[str, str, dict]] = []

    def emit(self, stage, event, **fields) -> None:
        self.items.append((stage, event, fields))

    def names(self) -> list[str]:
        return [e for _, e, _ in self.items]


class QuickClock(SystemClock):
    def sleep_ms(self, ms: int) -> None:
        pass


def make_stack(packs_dir: Path, *, files: PackFiles | None = None, events: Events | None = None, packs_in_use=None, **overrides):
    config = load_config(packs_dir, **overrides)
    service = ManagePacksService(config, files or PackFiles(), ZipOpener(), QuickClock(), events, packs_in_use)
    return service, ManagePacksRouter(service, config), config


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@dataclass
class PackZip:
    path: Path
    manifest: dict
    contents: dict[str, bytes]


def default_contents(glossary: bool) -> dict[str, bytes]:
    contents = {"model.bin": b"model-bytes-" * 20, "sub/extra.dat": b"extra", "LICENSE.txt": b"License text. \xc3\xa9"}
    if glossary:
        contents["glossary.json"] = b"{}"
    return contents


def make_manifest(pack_id: str, version: str, kind: str, contents: dict[str, bytes], **over) -> dict:
    manifest = {
        "manifest_version": 1, "pack_id": pack_id, "version": version, "kind": kind,
        "languages": [], "directions": [], "engine_type": "silero_vad", "commit_mode": None,
        "needs_punctuation": False, "min_tier": "minimum", "recommended_threads": 2,
        "min_engine_version": "0.1.0",
        "files": [{"path": p, "sha256": sha(b), "size_bytes": len(b)} for p, b in contents.items()],
        "license": {"name": "Test-License", "attribution_text": "Made for tests", "license_text_file": "LICENSE.txt",
                    "upstream_url": "https://example.invalid/x", "upstream_revision": "r1"},
        "glossary_file": "glossary.json" if "glossary.json" in contents else None,
    }
    manifest.update(over)
    return manifest


def make_pack(tmp: Path, pack_id: str = "pk-one", version: str = "1.0.0", kind: str = "vad", *,
              languages=(), directions=(), commit_mode=None, glossary: bool = False, contents=None,
              root: str | None = None, tamper: dict | None = None, omit=(), extra=(), mutate=None,
              zip_name: str | None = None, dir_entries: bool = False, **over) -> PackZip:
    contents = dict(contents) if contents is not None else default_contents(glossary)
    engine_types = {"vad": "silero_vad", "asr": "sherpa_offline_transducer", "mt": "ct2_seq2seq", "punct": "onnx_token_classifier"}
    dirs = [{"source_lang": a, "target_lang": b} for a, b in directions]
    langs = list(languages)
    if kind == "mt" and not langs:
        langs = sorted({x for pair in directions for x in pair})
    if kind == "asr" and commit_mode is None:
        commit_mode = "final_only"
    manifest = make_manifest(pack_id, version, kind, contents, languages=langs, directions=dirs,
                             engine_type=engine_types[kind], commit_mode=commit_mode, **over)
    if mutate:
        mutate(manifest)
    zip_dir = tmp / "zips"
    zip_dir.mkdir(parents=True, exist_ok=True)
    path = zip_dir / (zip_name or f"{pack_id}-{version}.zip")
    write_zip(path, manifest, {**contents, **(tamper or {})}, root=root if root is not None else f"{pack_id}-{version}",
              omit=omit, extra=extra, dir_entries=dir_entries)
    return PackZip(path, manifest, contents)


def write_zip(path: Path, manifest: dict, contents: dict[str, bytes], *, root: str | None, omit=(), extra=(),
              dir_entries: bool = False) -> None:
    prefix = f"{root}/" if root else ""
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        if dir_entries:
            dirs = [prefix] if prefix else []
            for name in contents:
                parts = name.split("/")[:-1]
                dirs += [prefix + "/".join(parts[:i + 1]) + "/" for i in range(len(parts))]
            for d in dict.fromkeys(dirs):
                z.writestr(d, b"")
        z.writestr(prefix + "manifest.json", json.dumps(manifest))
        for name, data in contents.items():
            if name not in omit:
                z.writestr(prefix + name, data)
        for item in extra:
            if isinstance(item, zipfile.ZipInfo):
                z.writestr(item, b"x")
            else:
                z.writestr(item[0], item[1])


def tree(root: Path) -> dict[str, bytes | None]:
    """Cây thư mục (không tính `.staging`) -> nội dung tệp, để so trước/sau."""
    found: dict[str, bytes | None] = {}
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root).as_posix()
        if rel == ".staging" or rel.startswith(".staging/"):
            continue
        found[rel] = p.read_bytes() if p.is_file() else None
    return found


def staging_is_clean(packs_dir: Path) -> bool:
    staging = packs_dir / ".staging"
    return not staging.exists() or not any(staging.iterdir())

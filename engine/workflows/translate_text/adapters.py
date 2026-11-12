from __future__ import annotations

import json
import os
import time
import tomllib
from pathlib import Path

from .entities import PackInvalid, PackRuntimeInfo

CONFIGS_TOML = Path(__file__).with_name("configs.toml")
JSON_ENCODING = "utf-8"
# Vai trò tệp trong gói dịch, nhận biết theo phần tên (stem) của tên tệp trong pack_file_layouts.
ROLE_SOURCE_SPM = "source"
ROLE_TARGET_SPM = "target"
ROLE_CT2_OPTIONS = "ct2_options"
COMPUTE_TYPE = "int8"
DEVICE = "cpu"


def read_workflow_configs(path: Path | None = None) -> dict:
    with open(path or CONFIGS_TOML, "rb") as f:
        return tomllib.load(f)


class SystemClock:
    """Đồng hồ đơn điệu (quy ước 7)."""

    def now(self) -> float:
        return time.monotonic()


def _ctranslate2():
    # Import lười: test không cần mô hình vẫn chạy được, và thiếu thư viện không làm sập việc import module.
    import ctranslate2

    return ctranslate2


def _sentencepiece():
    import sentencepiece

    return sentencepiece


def role_file(required_files: list[str], role: str) -> str:
    """Tên tệp (theo pack_file_layouts) có phần tên khớp vai trò; thiếu thì PackInvalid."""
    match = next((name for name in required_files if Path(name).stem == role), None)
    if match is None:
        raise PackInvalid(f"layout has no {role} file")
    return match


def missing_files(files_dir: str, required_files: list[str]) -> list[str]:
    """Tên các tệp bắt buộc chưa có trong thư mục gói (chỉ tên tệp, không đường dẫn đầy đủ)."""
    return [name for name in required_files if not os.path.isfile(os.path.join(files_dir, name))]


def read_json_in_pack(files_dir: str, relative_path: str):
    """Đọc một tệp JSON nằm trong thư mục gói; đường dẫn thoát ra ngoài thư mục gói thì PackInvalid."""
    root = os.path.realpath(files_dir)
    path = os.path.realpath(os.path.join(root, relative_path))
    if os.path.commonpath([root, path]) != root:
        raise PackInvalid("pack file path leaves the pack directory")
    try:
        with open(path, "r", encoding=JSON_ENCODING) as f:
            return json.load(f)
    except (OSError, ValueError) as exc:
        raise PackInvalid(f"cannot read {os.path.basename(relative_path)} ({type(exc).__name__})") from exc


def _load_spm(spm, path: str, role: str):
    """Nạp một mô hình SentencePiece bằng bytes; lỗi đọc hoặc nội dung hỏng thì PackInvalid (không kèm đường dẫn đầy đủ)."""
    try:
        with open(path, "rb") as f:
            proto = f.read()
    except OSError as exc:
        raise PackInvalid(f"cannot read {role} sentencepiece model ({type(exc).__name__})") from exc
    try:
        return spm.SentencePieceProcessor(model_proto=proto)
    except Exception as exc:
        raise PackInvalid(f"cannot load {role} sentencepiece model ({type(exc).__name__})") from exc


class Ct2Translator:
    """Bộ dịch của một gói ct2_seq2seq: CTranslate2 (CPU, int8) cùng hai mô hình SentencePiece."""

    def __init__(self, translator, sp_source, sp_target, beam_size: int, max_decoding_length: int):
        self._translator = translator
        self._sp_source = sp_source
        self._sp_target = sp_target
        self._beam_size = beam_size
        self._max_decoding_length = max_decoding_length

    @classmethod
    def load(cls, pack: PackRuntimeInfo, required_files: list[str], threads: int, beam_size: int,
             max_decoding_length: int) -> "Ct2Translator":
        spm = _sentencepiece()
        source_name = role_file(required_files, ROLE_SOURCE_SPM)
        target_name = role_file(required_files, ROLE_TARGET_SPM)
        # sentencepiece trên Windows không mở được đường dẫn không ASCII: Python đọc bytes, thư viện nhận nội dung.
        sp_source = _load_spm(spm, os.path.join(pack.files_dir, source_name), ROLE_SOURCE_SPM)
        sp_target = _load_spm(spm, os.path.join(pack.files_dir, target_name), ROLE_TARGET_SPM)
        translator = _ctranslate2().Translator(
            pack.files_dir, device=DEVICE, compute_type=COMPUTE_TYPE, intra_threads=threads, inter_threads=1,
        )
        return cls(translator, sp_source, sp_target, beam_size, max_decoding_length)

    def encode(self, text: str) -> list[str]:
        return self._sp_source.encode(text, out_type=str)

    def translate_tokens(self, tokens: list[str], beam_size: int | None = None) -> list[str]:
        result = self._translator.translate_batch(
            [tokens], beam_size=beam_size or self._beam_size, max_decoding_length=self._max_decoding_length,
        )
        return list(result[0].hypotheses[0])

    def decode(self, tokens: list[str]) -> str:
        return self._sp_target.decode(tokens)

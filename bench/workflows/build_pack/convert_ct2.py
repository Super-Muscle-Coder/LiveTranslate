"""Chuyển một mô hình Hugging Face (seq2seq dùng SentencePiece) sang CTranslate2. Chạy trong tiến trình con riêng.

    python -m workflows.build_pack.convert_ct2 <thư_mục_nguồn> <thư_mục_đích> <none|int8> <tệp_sentencepiece>

transformers 5.x không dựng được tokenizer T5 từ tokenizer.json của một số repo ('dict' is not a Sequence), mà bộ
chuyển đổi của CTranslate2 chỉ cần từ vựng và token đặc biệt. Nên trao cho nó một shim dựng từ tệp SentencePiece
của chính repo (cách phiên khảo sát S-001 đã chạy thật, thư mục scripts/survey). Trọng số mô hình không bị đụng.

Hai đường chuyển đổi, chọn theo `model_type` trong config.json của nguồn:
  - `marian` (OPUS-MT): bộ chuyển Marian chuẩn của CTranslate2, từ vựng lấy từ `vocab.json` của mô hình (một từ vựng
    chung hơn 61 000 mục, source.spm/target.spm là hai SentencePiece khác nhau) như `ct2-transformers-converter`.
    Không dùng shim: shim chỉ biết một tệp SentencePiece nên dựng từ vựng sai kích thước (D-2).
  - khác (T5/envit5): đường cũ với shim SentencePiece.
Đây là nơi duy nhất của bench nạp torch/transformers; mô-đun này không bao giờ được nhập từ tiến trình chính.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

EOS_TOKEN, PAD_TOKEN, UNK_TOKEN = "</s>", "<pad>", "<unk>"  # quy ước token đặc biệt của T5
MODEL_TYPE_MARIAN = "marian"
CONFIG_FILE = "config.json"


class SentencePieceShim:
    def __init__(self, model_path: Path) -> None:
        import sentencepiece

        self.sp = sentencepiece.SentencePieceProcessor(model_file=str(model_path))
        self.eos_token, self.pad_token, self.unk_token = EOS_TOKEN, PAD_TOKEN, UNK_TOKEN
        self.bos_token = None

    def get_vocab(self) -> dict[str, int]:
        return {self.sp.id_to_piece(i): i for i in range(self.sp.get_piece_size())}

    def convert_ids_to_tokens(self, index: int) -> str:
        return self.sp.id_to_piece(index)


def read_model_type(source_dir: Path) -> str:
    """`model_type` trong config.json của nguồn; thiếu tệp hoặc thiếu khóa thì trả chuỗi rỗng (đi đường shim cũ)."""
    try:
        config = json.loads((source_dir / CONFIG_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    value = config.get("model_type", "") if isinstance(config, dict) else ""
    return value if isinstance(value, str) else ""


def convert_marian(source_dir: Path, destination_dir: Path, quantization: str) -> None:
    import ctranslate2

    converter = ctranslate2.converters.TransformersConverter(str(source_dir), copy_files=[])
    converter.convert(str(destination_dir), quantization=None if quantization == "none" else quantization, force=False)


def convert_with_shim(source_dir: Path, destination_dir: Path, quantization: str, tokenizer_file: str) -> None:
    import ctranslate2
    import transformers

    model_path = source_dir / tokenizer_file

    class ShimAutoTokenizer:
        @staticmethod
        def from_pretrained(*_args, **_kwargs):
            return SentencePieceShim(model_path)

    transformers.AutoTokenizer = ShimAutoTokenizer
    converter = ctranslate2.converters.TransformersConverter(str(source_dir), copy_files=[])
    converter.convert(str(destination_dir), quantization=None if quantization == "none" else quantization, force=False)


def convert(source_dir: Path, destination_dir: Path, quantization: str, tokenizer_file: str) -> None:
    if read_model_type(source_dir) == MODEL_TYPE_MARIAN:
        convert_marian(source_dir, destination_dir, quantization)
    else:
        convert_with_shim(source_dir, destination_dir, quantization, tokenizer_file)


def main(argv: list[str]) -> int:
    if len(argv) != 4:
        sys.stderr.write("usage: convert_ct2 <source_dir> <destination_dir> <none|int8> <sentencepiece_file>\n")
        return 2
    source, destination, quantization, tokenizer_file = argv
    convert(Path(source), Path(destination), quantization, tokenizer_file)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

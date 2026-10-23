"""Chuyển một mô hình Hugging Face (seq2seq dùng SentencePiece) sang CTranslate2. Chạy trong tiến trình con riêng.

    python -m workflows.build_pack.convert_ct2 <thư_mục_nguồn> <thư_mục_đích> <none|int8> <tệp_sentencepiece>

transformers 5.x không dựng được tokenizer T5 từ tokenizer.json của một số repo ('dict' is not a Sequence), mà bộ
chuyển đổi của CTranslate2 chỉ cần từ vựng và token đặc biệt. Nên trao cho nó một shim dựng từ tệp SentencePiece
của chính repo (cách phiên khảo sát S-001 đã chạy thật, thư mục scripts/survey). Trọng số mô hình không bị đụng.
Đây là nơi duy nhất của bench nạp torch/transformers; mô-đun này không bao giờ được nhập từ tiến trình chính.
"""
from __future__ import annotations

import sys
from pathlib import Path

EOS_TOKEN, PAD_TOKEN, UNK_TOKEN = "</s>", "<pad>", "<unk>"  # quy ước token đặc biệt của T5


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


def convert(source_dir: Path, destination_dir: Path, quantization: str, tokenizer_file: str) -> None:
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


def main(argv: list[str]) -> int:
    if len(argv) != 4:
        sys.stderr.write("usage: convert_ct2 <source_dir> <destination_dir> <none|int8> <sentencepiece_file>\n")
        return 2
    source, destination, quantization, tokenizer_file = argv
    convert(Path(source), Path(destination), quantization, tokenizer_file)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

"""Tải một lần mô hình COMET về thư mục ngoài kho (chạy bằng bench\\comet\\.venv, không bằng bench\\.venv).

    bench\\comet\\.venv\\Scripts\\python bench\\comet\\download_model.py <thư mục đích> [--revision <commit>]

Tải `Unbabel/wmt22-comet-da` (nguồn tài liệu 02 Bảng 5.3) vào <thư mục đích>\\wmt22-comet-da, và các tệp cấu hình + bộ tách từ
của `xlm-roberta-large` (COMET gọi theo tên này) vào <thư mục đích>\\xlm-roberta-large; trọng số của bộ mã hóa nằm sẵn trong điểm kiểm
nên không tải. Thư mục thật (không liên kết tượng trưng của bộ nhớ đệm), để score_comet.py chạy offline. In ra commit đã tải để ghi vào NOTES.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

MODEL_REPO = "Unbabel/wmt22-comet-da"
MODEL_DIR_NAME = "wmt22-comet-da"
ENCODER_REPO = "xlm-roberta-large"        # tên COMET dùng (pretrained_model trong hparams); Hub chuyển hướng sang FacebookAI/xlm-roberta-large
ENCODER_DIR_NAME = "xlm-roberta-large"
ENCODER_FILES = ["config.json", "sentencepiece.bpe.model", "tokenizer.json", "tokenizer_config.json"]


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("target_dir")
    parser.add_argument("--revision", default=None)
    args = parser.parse_args(argv)
    from huggingface_hub import HfApi, hf_hub_download, snapshot_download

    api = HfApi()
    model_sha = args.revision or api.model_info(MODEL_REPO).sha
    encoder_sha = api.model_info(ENCODER_REPO).sha
    model_dir = os.path.join(args.target_dir, MODEL_DIR_NAME)
    encoder_dir = os.path.join(args.target_dir, ENCODER_DIR_NAME)
    snapshot_download(MODEL_REPO, revision=model_sha, local_dir=model_dir)
    for name in ENCODER_FILES:
        hf_hub_download(ENCODER_REPO, name, revision=encoder_sha, local_dir=encoder_dir)
    print(json.dumps({"model_repo": MODEL_REPO, "model_commit": model_sha, "model_dir": model_dir,
                      "encoder_repo": ENCODER_REPO, "encoder_commit": encoder_sha, "encoder_dir": encoder_dir}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

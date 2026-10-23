"""Tiến trình con chấm COMET (chạy bằng bench\\comet\\.venv, chỉ CPU). Đọc tệp JSON vào, ghi tệp JSON ra.

    bench\\comet\\.venv\\Scripts\\python bench\\comet\\score_comet.py <vào.json> <ra.json>

vào: {"comet_dir": "<thư mục có wmt22-comet-da\\ và xlm-roberta-large\\ do download_model.py tải>", "batch_size": 8,
      "threads": 0, "items": [{"src": "...", "mt": "...", "ref": "..."}, ...]}
ra:  {"scores": [số, ...]} cùng thứ tự `items`. Lỗi: thoát khác 0, thông báo ra stderr.
Chạy offline: COMET gọi bộ tách từ theo tên "xlm-roberta-large"; tiến trình đặt thư mục làm việc là comet_dir để tên đó
trỏ vào thư mục đã tải (transformers ưu tiên thư mục cục bộ trùng tên), không có truy cập mạng.
"""
from __future__ import annotations

import json
import os
import sys

CHECKPOINT_PARTS = ("wmt22-comet-da", "checkpoints", "model.ckpt")


def main(argv: list[str]) -> int:
    with open(argv[0], encoding="utf-8") as handle:
        job = json.load(handle)
    comet_dir = os.path.abspath(job["comet_dir"])
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["CUDA_VISIBLE_DEVICES"] = ""          # COMET chỉ chạy CPU
    os.chdir(comet_dir)
    import torch

    if job["threads"] > 0:
        torch.set_num_threads(job["threads"])
    from comet import load_from_checkpoint

    model = load_from_checkpoint(os.path.join(comet_dir, *CHECKPOINT_PARTS), local_files_only=True)
    output = model.predict(job["items"], batch_size=job["batch_size"], gpus=0, progress_bar=False, num_workers=1)
    scores = [float(score) for score in output.scores]
    if len(scores) != len(job["items"]):
        sys.stderr.write("comet returned a different number of scores\n")
        return 2
    with open(argv[1], "w", encoding="utf-8") as handle:
        json.dump({"scores": scores}, handle)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

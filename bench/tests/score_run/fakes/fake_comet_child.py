"""DỤNG CỤ TEST — tiến trình con COMET giả. KHÔNG phải COMET: điểm = độ dài bản dịch / 100, chỉ để kiểm giao thức tệp JSON."""
import json
import os
import sys

with open(sys.argv[1], encoding="utf-8") as handle:
    job = json.load(handle)
mode = os.environ.get("FAKE_COMET_MODE", "ok")
if mode == "fail":
    sys.stderr.write("fake comet failure\n")
    sys.exit(3)
scores = [len(item["mt"]) / 100 for item in job["items"]]
if mode == "short":
    scores = scores[:-1]
if mode == "echo_job":
    scores = [float(job["batch_size"]), float(job["threads"]), float(len(job["comet_dir"]))] + scores[3:]
with open(sys.argv[2], "w", encoding="utf-8") as handle:
    json.dump({"scores": scores}, handle)

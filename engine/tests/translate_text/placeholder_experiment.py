"""Việc 4 của E-005: thử bốn mẫu ký hiệu giữ chỗ trên gói dịch thật, cả hai chiều.

Chạy tay (cần gói đã giải nén):
    engine\\.venv\\Scripts\\python engine\\tests\\translate_text\\placeholder_experiment.py <thư mục gói đã giải nén>
Đo tỷ lệ câu mà mọi ký hiệu còn nguyên đúng một lần sau khi dịch. Số để chọn thiết kế, không phải số đo chất lượng dịch.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ENGINE_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ENGINE_DIR))

from workflows.translate_text.adapters import Ct2Translator, read_workflow_configs  # noqa: E402
from workflows.translate_text.entities import (  # noqa: E402
    Direction,
    count_broken_placeholders,
    mask_terms,
    placeholder_regex,
    strip_output_prefix,
    expand_template,
)

TEMPLATES = ["<T{n}>", "[{n}]", "#{n}#", "TERM{n}"]
SENTENCES = Path(__file__).with_name("placeholder_sentences.json")
LAYOUT = ["model.bin", "config.json", "source.spm", "target.spm", "ct2_options.json"]


def main(pack_dir: str) -> None:
    internal = read_workflow_configs()
    options = json.loads((Path(pack_dir) / "ct2_options.json").read_text(encoding="utf-8"))

    class Pack:
        files_dir = pack_dir

    model = Ct2Translator.load(Pack, LAYOUT, 2, internal["beam_size"], internal["max_decoding_length"])
    data = json.loads(SENTENCES.read_text(encoding="utf-8"))
    pairs = {"vi_to_en": Direction("vi", "en"), "en_to_vi": Direction("en", "vi")}
    print("template | direction | kept/total | piece count of an example")
    for template in TEMPLATES:
        regex = placeholder_regex(template)
        for key, direction in pairs.items():
            prefix = expand_template(options["source_prefix_template"], direction.source_lang, direction.target_lang)
            strips = tuple(expand_template(t, direction.source_lang, direction.target_lang)
                           for t in options["strip_output_prefix_templates"])
            kept = 0
            pieces = 0
            failures = []
            for item in data[key]:
                terms = tuple((a, b) for a, b in item["terms"])
                masked = mask_terms(item["text"], terms, template)
                tokens = model.encode(prefix + masked.text) + [internal["end_of_sequence"]]
                out = strip_output_prefix(model.decode(model.translate_tokens(tokens)), strips, internal["max_prefix_strips"])
                pieces += len(model.encode(template.replace("{n}", "1")))
                if count_broken_placeholders(out, len(masked.targets), regex) == 0:
                    kept += 1
                else:
                    failures.append((masked.text, out))
            print(f"{template:8} | {key} | {kept}/{len(data[key])} | avg pieces per symbol {pieces / len(data[key]):.1f}")
            for source, out in failures:
                print(f"    FAIL: {source!r} -> {out!r}")


if __name__ == "__main__":
    main(sys.argv[1])

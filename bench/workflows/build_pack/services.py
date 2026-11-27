# ===WCA-CHECKPOINT-START===
# workflow: build_pack
# clause: clause_c_bench
# component: services
# last_updated_by: coding-agent@2026-11-22#B-018
# last_updated_at: 2026-11-22T12:00:00+07:00
#
# EXPERIENCES:
#   - id: build_pack-EXP-001
#     content: >
#       zipfile của Python trên Windows đổi dấu gạch ngược thành '/' cả khi ghi (ZipInfo.__init__) lẫn khi đọc
#       (ZipInfo.filename). Muốn thấy tên mục đúng như lưu trong tệp phải đọc ZipInfo.orig_filename (ZipInspector.names).
#       Không có cách nào tạo mục '\' qua ZipInfo(...) bình thường, nên test P8 tạo zip xấu bằng cách thay byte
#       cùng độ dài sau khi ghi.
#   - id: build_pack-EXP-002
#     content: >
#       Bố cục tệp theo engine_type nằm ở cấu hình, không ở mã: configs.toml (role_files, plain_files, ct2) cho
#       biết tệp nguồn nào thành tệp đích nào; shared_values.pack_file_layouts (Main trao vào BuildPackConfig) cho
#       biết tệp bắt buộc. Thêm engine_type mới là thêm một bảng [engine_types.<tên>] và, nếu cần, một nhánh Services
#       cho cách đặt tệp mới; test hợp đồng bắt khi hai bảng lệch nhau.
#
#   - id: build_pack-EXP-003
#     content: >
#       convert_ct2.py chọn đường chuyển đổi theo model_type của config.json nguồn (D-2): marian dùng bộ chuyển chuẩn
#       của CTranslate2 với từ vựng vocab.json (không shim, vì Marian có từ vựng chung hơn 61 000 mục và hai
#       SentencePiece khác nhau); loại khác giữ shim một tệp SentencePiece. Dựng lại từ nguồn cho zip trùng byte
#       với gói B-014 (mt-opus-en-ru, mt-opus-ru-en) và mt-envit5-1.0.0. Nguồn Marian cần thêm ct2_options.json vào
#       bản sao nguồn (repo HF không có).
#
#   - id: build_pack-EXP-004
#     content: >
#       Gói punct (hợp đồng 2.6.0, B-018): kind 'punct' + engine_type 'onnx_token_classifier'. Ràng buộc ở _check_order: languages không rỗng,
#       directions rỗng, commit_mode null, needs_punctuation false, convert_from 'none' (glossary đã bị chặn cho kind khác mt); sai thì 400
#       ERR_VALIDATION. role_files.pattern nay có thể chứa thư mục con (onnx/model_quantized.onnx -> model.onnx). Khóa cấu hình mới tùy chọn
#       extra_files (EngineTypeSpec.extra_files): tệp nguồn phải có và đi kèm gói ngoài bố cục bắt buộc (NOTICE); không đặt vào plain_files vì test hợp đồng
#       đòi role+plain == required_files. Hợp đồng 2.6.0 cũng đổi shared_values.log_event_names (pack_load_failed, sentence_committed, punct_applied):
#       bản sao ở bench/configs/shared_values.toml phải đồng bộ, test nguyên văn bắt lệch.
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE:
#   - claim: >
#       build-pack dựng đủ bốn gói tạm từ mô hình S-001 và engine nhập được cả bốn.
#     how: >
#       bench\.venv\Scripts\python bench\main.py build-pack --input bench\orders\<pack_id>.json (bốn lần), rồi
#       engine\.venv\Scripts\python engine\main.py --mode cli --data-root <tạm> import-pack --archive_path <zip>.
#     result: >
#       sha256 zip: gói VAD 7ce8f6f8...07e82 (645493 B); gói ASR tiếng Việt 67ec3717...1dd245 (77091093 B);
#       gói ASR tiếng Anh 4eb1210e...c16c8e (661193581 B); gói dịch 502c83e1...d63d3c5 (277709435 B). import-pack
#       cả bốn mã thoát 0, files_verified 2, 5, 5, 7.
#     recorded_at: 2026-10-23T13:46:00+07:00
#   - claim: >
#       Hai lần dựng cho cùng nguồn cho cùng sha256 zip; chuyển đổi gói dịch trong phiên trùng bản S-001.
#     how: >
#       build-pack gói VAD hai lần, sha256sum hai zip; sha256 model.bin trong gói dịch so với
#       model.bin của bản chuyển đổi S-001 (results/survey/s001_models.jsonl).
#     result: >
#       vad-silero 7ce8f6f8314f903d9e72073c405f3dca9ef76566124f3a4095bc4934d3307e82 cả hai lần;
#       model.bin e8a3d9be0fc077668972ed89c351cc4c911a09e9e3c6d8966478c113fc85ff8e cả hai nơi.
#     recorded_at: 2026-10-23T13:47:00+07:00
#   - claim: >
#       Test của build_pack xanh (cập nhật 20/11/2026, thay số 163 của 23/10); năm phép cắn của B-001 (23/10) đều bị bắt.
#     how: >
#       bench\.venv\Scripts\python -m pytest bench\tests\build_pack -q; bench\.venv\Scripts\python -m pytest bench\tests\contract bench\tests\build_pack -q;
#       bench\.venv\Scripts\python -m pytest bench\tests -q (Python 3.11.9, Windows, mỗi lệnh một lần chạy). Phép cắn: sửa mã theo từng phép trong báo cáo B-001 (ghi 23/10, không chạy lại).
#     result: >
#       tests/build_pack: 142 passed. contract + build_pack: 228 passed. Cả bộ bench: 861 passed, 11 skipped. Phép cắn (23/10): M1 2 đỏ, M2 40 đỏ,
#       M3 2 đỏ, M4 1 đỏ, M5 6 đỏ (5 là test chéo engine); khôi phục xong lại xanh.
#     recorded_at: 2026-11-20T11:40:00+07:00
#   - claim: >
#       B-018: build-pack dựng gói punct-horizon-small-1.0.0; test xanh (cập nhật 22/11/2026, thay số 228 của 20/11).
#     how: >
#       bench\.venv\Scripts\python bench\main.py build-pack --input bench\orders\punct-horizon-small.json (hai lần); kiểm ngoài engine bằng onnxruntime ở scripts\survey\.venv
#       (logits model.onnx của gói so với onnx/model_quantized.onnx nguồn, 3 câu vi/en/ru); pytest bench\tests\contract bench\tests\build_pack; pytest bench\tests.
#     result: >
#       sha256 zip b13657af5d95294a6657ba8a12995b78368188d64656fbb5f54ebfe1e5a55caf (273897506 B, hai lần trùng); logits trùng từng bit; contract + build_pack:
#       247 passed (x3); cả bộ bench 906 passed, 11 skipped (x3). Phép cắn: bỏ ràng buộc directions rỗng -> 1 test đỏ.
#     recorded_at: 2026-11-22T12:00:00+07:00
#
# NOTES:
#   - content: >
#       Quyết định P1-P9 của plan B-001 (đã làm đúng như plan). Chỗ plan để mở, đã chọn: (a) tệp bắt buộc không có
#       trong source_dir (tokens.txt, model.bin, ct2_options.json, tệp giấy phép) -> 404, còn tệp có nhưng chọn không
#       ra (0, 3+ ứng viên cho một vai, hai ứng viên không phải cặp int8/thường; thiếu hoặc nửa cặp SentencePiece) ->
#       400; (b) glossary_source_file khác null chỉ hợp lệ với kind 'mt' (hợp đồng nói glossary_file là của gói
#       dịch); (c) tên tệp giấy phép phải qua luật tên của engine, không trùng không phân biệt hoa thường với tệp
#       khác của gói hay manifest.json; (d) có cả cặp source.spm/target.spm lẫn spiece.model thì dùng cặp; (e) kiểm
#       lại P8 xong mới đổi tên zip vào output_dir, nên kiểm lại hỏng thì zip cũ (nếu có) còn nguyên và không có zip
#       nửa vời; (f) dựng trong thư mục .build-<ngẫu nhiên> dưới output_dir (cùng ổ đĩa để đổi tên nguyên tử), luôn xóa
#       khi xong; (g) cấu hình đường dẫn license_text_file/glossary_source_file tương đối được hiểu so với source_dir.
#     written_at: 2026-10-23
#   - content: >
#       Tiến trình chuyển đổi: Ct2Converter chạy `<python của bench> -m workflows.build_pack.convert_ct2 ...` với
#       cwd là thư mục bench; mã chuyển đổi (shim SentencePiece từ spiece.model, như scripts/survey của S-001)
#       ở convert_ct2.py cạnh năm lớp, torch và transformers chỉ nạp trong tiến trình con đó. Tên tệp SentencePiece
#       truyền qua đối số từ configs.toml. Hạn chế: shim chỉ phù hợp mô hình T5-like có spiece.model; mô hình khác
#       cần nhánh chuyển đổi riêng (thêm một engine_type/convert_from là thay đổi mở rộng hợp đồng).
#     written_at: 2026-10-23
#   - content: >
#       Nhập thử và kiểm sâu: tests/engine (cờ engine, chạy mặc định) dựng gói giả rồi gọi engine import-pack bằng
#       engine\.venv; tests/models (cờ models, bỏ qua mặc định, bật bằng LT_PACKS_DIR) kiểm hash từng tệp của mọi gói
#       đã nhập trong LT_PACKS_DIR (từ B-021 danh sách lấy từ manifest.json, không còn cứng bốn gói; lúc viết là bốn gói) và dịch
#       câu mẫu mỗi chiều bằng gói dịch; không có kiểm VAD/ASR vì bench venv không có
#       sherpa-onnx (thuộc E-004).
#     written_at: 2026-10-23
#   - content: >
#       Cần từ Orchestrator: gói vad-silero có upstream_revision không phải commit. Bản chụp S-001 chỉ có URL của
#       tệp ONNX (bản phát hành asr-models của k2-fsa/sherpa-onnx, không ghim commit) và LICENSE của snakers4 tại
#       nhánh master. Đã ghi upstream_url là URL tệp ONNX và upstream_revision là 'asr-models (sha256 <hash tệp>)'.
#       Đề xuất: chấp nhận cho gói tạm, hoặc chỉ định commit/phiên bản Silero chính thức rồi dựng lại (sửa một
#       trường trong bench/orders/vad-silero.json).
#     written_at: 2026-10-23
#   - content: >
#       B-003 Việc 0b: gói ct2_seq2seq cần tệp từ vựng thì CTranslate2 mới nạp được (shared_vocabulary.*, hoặc đủ cặp source_vocabulary.*
#       và target_vocabulary.*) nhưng required_files của hợp đồng không liệt kê (E-005 phát hiện). Hợp đồng không đổi; _check_vocabulary
#       (sau khi chép nguồn/chuyển đổi, trước khi dựng zip) từ chối bằng 400 ERR_VALIDATION, không tạo zip. Mẫu tên là cấu hình
#       configs.toml (shared_vocabulary_pattern, pair_vocabulary_patterns; extra_patterns vẫn quyết định tệp nào được chép).
#     written_at: 2026-10-23
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import json
import os
import re

from .adapters import BuildFiles, Ct2Converter, ZipArchiver, ZipEntrySpec, ZipInspector
from .entities import (
    BuildFailed,
    BuildPackConfig,
    ConversionFailed,
    Direction,
    EngineTypeSpec,
    OrderInvalid,
    PackArchive,
    PackBuildOrder,
    PackFile,
    PackLicense,
    PackManifest,
    RoleFile,
    SourceMissing,
)

KIND_VAD = "vad"
KIND_ASR = "asr"
KIND_MT = "mt"
KIND_PUNCT = "punct"
CONVERT_CT2_FROM_HF = "ctranslate2_from_hf"
QUANTIZATION_INT8 = "int8"
CT2_DIR_NAME = "ct2"
PLACEHOLDER_PATTERN = re.compile(r"\{([^{}]*)\}")
MANIFEST_KEYS = (
    "manifest_version", "pack_id", "version", "kind", "languages", "directions", "engine_type", "commit_mode",
    "needs_punctuation", "min_tier", "recommended_threads", "min_engine_version", "files", "license",
    "glossary_file",
)


class BuildPackService:
    def __init__(self, config: BuildPackConfig, files: BuildFiles, archiver: ZipArchiver, inspector: ZipInspector,
                 converter: Ct2Converter) -> None:
        self._c = config
        self._files = files
        self._archiver = archiver
        self._inspector = inspector
        self._converter = converter
        self._path_re = re.compile(config.path_pattern)
        self._reserved = frozenset(n.upper() for n in config.windows_reserved_names)

    # ------------------------------------------------------------------ điều phối
    def build(self, order: PackBuildOrder) -> PackArchive:
        self._check_order(order)
        source = self._require_dir(order.source_dir, "source_dir")
        license_source = self._require_file(self._resolve(order.license.license_text_file, source), "license_text_file")
        glossary_bytes = self._load_glossary(order, source)

        self._files.make_dirs(order.output_dir)
        work = self._files.make_temp_dir(order.output_dir, self._c.work_dir_prefix)
        try:
            root_name = f"{order.pack_id}-{order.version}"
            pack_dir = os.path.join(work, root_name)
            self._files.make_dirs(pack_dir)
            placed: set[str] = set()
            self._place_model_files(order, source, pack_dir, work, placed)
            license_name = self._place_license(license_source, pack_dir, placed)
            glossary_name = None
            if glossary_bytes is not None:
                glossary_name = self._c.glossary_name
                self._put(pack_dir, glossary_name, placed, data=glossary_bytes)
            self._check_required(order.engine_type, placed)
            manifest = self._write_manifest(order, pack_dir, license_name, glossary_name)
            zip_partial = os.path.join(work, root_name + self._c.zip_suffix)
            self._pack(pack_dir, root_name, zip_partial)
            self._verify(zip_partial, root_name, manifest)
            zip_final = os.path.join(order.output_dir, root_name + self._c.zip_suffix)
            self._files.replace(zip_partial, zip_final)
            sha256, size = self._files.hash_file(zip_final, self._c.hash_chunk_bytes)
            return PackArchive(zip_final, order.pack_id, order.version, sha256, size)
        finally:
            self._files.remove_tree(work)

    # ------------------------------------------------------------------ P1 kiểm lệnh (ràng buộc giữa các trường)
    def _check_order(self, order: PackBuildOrder) -> None:
        c = self._c
        if order.engine_type not in c.kind_engine_types[order.kind]:
            raise OrderInvalid("engine_type does not match kind", "engine_type")
        languages, directions = order.languages, order.directions
        if order.kind == KIND_VAD:
            if languages or directions or order.commit_mode is not None:
                raise OrderInvalid("vad pack must have no languages, directions or commit_mode", "kind")
        elif order.kind == KIND_PUNCT:
            if (not languages or directions or order.commit_mode is not None or order.needs_punctuation
                    or order.convert_from != "none"):
                raise OrderInvalid("punct pack needs languages, no directions, no commit_mode, needs_punctuation false "
                                   "and convert_from none", "kind")
        elif order.kind == KIND_ASR:
            if not languages or directions or order.commit_mode is None:
                raise OrderInvalid("asr pack needs languages and commit_mode and no directions", "kind")
        else:
            if not directions or order.commit_mode is not None:
                raise OrderInvalid("mt pack needs directions and no commit_mode", "kind")
            used = {d.source_lang for d in directions} | {d.target_lang for d in directions}
            if set(languages) != used:
                raise OrderInvalid("mt languages must equal the languages used in directions", "languages")
        for direction in directions:
            if direction.source_lang == direction.target_lang:
                raise OrderInvalid("direction source and target are equal", "directions")
        if order.convert_from == CONVERT_CT2_FROM_HF and c.engine_types[order.engine_type].ct2 is None:
            raise OrderInvalid("convert_from needs an engine_type that converts to CTranslate2", "convert_from")
        if order.glossary_source_file is not None and order.kind != KIND_MT:
            raise OrderInvalid("only a translation pack has a glossary", "glossary_source_file")
        if not order.license.attribution_text or not order.license.license_text_file:
            raise OrderInvalid("attribution_text and license_text_file must not be empty", "license")

    # ------------------------------------------------------------------ P2 đường dẫn
    @staticmethod
    def _resolve(path: str, source_dir: str) -> str:
        return path if os.path.isabs(path) else os.path.join(source_dir, path)

    def _short(self, text: str) -> str:
        return text[: self._c.details_max_chars]

    def _require_dir(self, path: str, field_name: str) -> str:
        if not self._files.is_dir(path):
            raise SourceMissing("directory not found", f"{field_name}: {self._short(os.path.basename(path))}")
        return path

    def _require_file(self, path: str, field_name: str) -> str:
        if not self._files.is_file(path):
            raise SourceMissing("file not found", f"{field_name}: {self._short(os.path.basename(path))}")
        return path

    # ------------------------------------------------------------------ đặt tệp vào thư mục gói
    def _check_name(self, name: str) -> None:
        if not self._path_re.match(name) or "/" in name:
            raise OrderInvalid("file name has characters the engine rejects", self._short(name))
        if name.endswith(".") or name.split(".")[0].upper() in self._reserved:
            raise OrderInvalid("file name is not allowed", self._short(name))
        if name.casefold() == self._c.manifest_name.casefold():
            raise OrderInvalid("file name collides with the manifest", self._short(name))

    def _put(self, pack_dir: str, name: str, placed: set[str], *, source: str | None = None,
             data: bytes | None = None) -> None:
        self._check_name(name)
        if name.casefold() in {p.casefold() for p in placed}:
            raise OrderInvalid("two files would get the same name in the pack", self._short(name))
        target = os.path.join(pack_dir, name)
        if data is not None:
            self._files.write_bytes(target, data)
        else:
            self._files.copy_file(source, target)
        placed.add(name)

    def _place_model_files(self, order: PackBuildOrder, source: str, pack_dir: str, work: str,
                           placed: set[str]) -> None:
        spec = self._c.engine_types[order.engine_type]
        for role in spec.role_files:
            sub, _, pattern = role.pattern.rpartition("/")  # pattern có thể nằm trong thư mục con của nguồn
            folder = os.path.join(source, *sub.split("/")) if sub else source
            chosen = self._pick(role, self._files.list_matching(folder, pattern), order.quantization)
            self._put(pack_dir, role.target, placed, source=os.path.join(folder, chosen))
        for name in (*spec.plain_files, *spec.extra_files):
            self._put(pack_dir, name, placed, source=self._require_file(os.path.join(source, name), name))
        if spec.ct2 is not None:
            self._place_ct2(order, spec, source, pack_dir, work, placed)

    def _pick(self, role: RoleFile, candidates: list[str], quantization: str) -> str:
        """P3: một ứng viên thì dùng; hai ứng viên (một int8, một không) thì chọn theo `quantization`; khác thì lỗi."""
        if len(candidates) == 1:
            return candidates[0]
        marker = self._c.quantized_marker
        quantized = [n for n in candidates if marker in n.lower()]
        plain = [n for n in candidates if marker not in n.lower()]
        if len(candidates) == 2 and len(quantized) == 1 and len(plain) == 1:
            return quantized[0] if quantization == QUANTIZATION_INT8 else plain[0]
        raise OrderInvalid("cannot choose the source file for a role", self._short(f"{role.target}: {candidates}"))

    def _place_ct2(self, order: PackBuildOrder, spec: EngineTypeSpec, source: str, pack_dir: str, work: str,
                   placed: set[str]) -> None:
        ct2 = spec.ct2
        if order.convert_from == CONVERT_CT2_FROM_HF:
            ct2_dir = os.path.join(work, CT2_DIR_NAME)
            try:
                self._converter.convert(self._c.converter_module, source, ct2_dir, order.quantization,
                                        ct2.sentencepiece_single, self._c.converter_timeout_seconds)
            except ConversionFailed as exc:
                raise BuildFailed("model conversion failed", self._short(str(exc))) from exc
            from_source = False
        else:
            ct2_dir = source
            from_source = True
        for name in ct2.model_files:
            path = os.path.join(ct2_dir, name)
            if not self._files.is_file(path):
                if from_source:
                    raise SourceMissing("file not found", self._short(name))
                raise BuildFailed("converter did not produce a required file", self._short(name))
            self._put(pack_dir, name, placed, source=path)
        found: dict[str, list[str]] = {}
        for pattern in ct2.extra_patterns:
            found[pattern] = self._files.list_matching(ct2_dir, pattern)
            for name in found[pattern]:
                self._put(pack_dir, name, placed, source=os.path.join(ct2_dir, name))
        self._check_vocabulary(ct2, found)
        self._place_sentencepiece(ct2, source, pack_dir, placed)
        self._place_options(order, ct2.options_file, source, pack_dir, placed)

    def _check_vocabulary(self, ct2, found: dict[str, list[str]]) -> None:
        """CTranslate2 cần từ vựng chung, hoặc đủ cặp nguồn và đích; thiếu thì từ chối trước khi dựng zip."""
        shared = bool(found.get(ct2.shared_vocabulary_pattern))
        pair = all(found.get(pattern) for pattern in ct2.pair_vocabulary_patterns)
        if not shared and not pair:
            wanted = f"{ct2.shared_vocabulary_pattern} or {' + '.join(ct2.pair_vocabulary_patterns)}"
            raise OrderInvalid("model has no vocabulary file CTranslate2 can load", self._short(f"need {wanted}"))

    def _place_sentencepiece(self, ct2, source: str, pack_dir: str, placed: set[str]) -> None:
        """P4: có đủ cặp (source.spm, target.spm) thì dùng; không thì đúng một tệp chung được chép thành cả hai."""
        first, second = ct2.sentencepiece_pair
        single = ct2.sentencepiece_single
        has = {name: self._files.is_file(os.path.join(source, name)) for name in (first, second, single)}
        if has[first] and has[second]:
            for name in (first, second):
                self._put(pack_dir, name, placed, source=os.path.join(source, name))
        elif not has[first] and not has[second] and has[single]:
            for name in (first, second):
                self._put(pack_dir, name, placed, source=os.path.join(source, single))
        else:
            raise OrderInvalid("need the SentencePiece pair or exactly one shared SentencePiece file",
                               self._short(f"{first}, {second}, {single}"))

    def _place_options(self, order: PackBuildOrder, name: str, source: str, pack_dir: str, placed: set[str]) -> None:
        path = self._require_file(os.path.join(source, name), name)
        data = self._files.read_bytes(path)
        try:
            options = json.loads(data.decode("utf-8-sig"))
        except (UnicodeDecodeError, ValueError) as exc:
            raise OrderInvalid("options file is not UTF-8 JSON", name) from exc
        self._check_options(options, name)
        self._put(pack_dir, name, placed, data=data)

    def _check_options(self, options: object, name: str) -> None:
        if not isinstance(options, dict) or set(options) != {"source_prefix_template", "strip_output_prefix_templates"}:
            raise OrderInvalid("options file has wrong keys", name)
        prefix, strips = options["source_prefix_template"], options["strip_output_prefix_templates"]
        if not isinstance(prefix, str) or not isinstance(strips, list) or not all(isinstance(s, str) for s in strips):
            raise OrderInvalid("options file has wrong value types", name)
        for template in [prefix, *strips]:
            leftover = PLACEHOLDER_PATTERN.sub(
                lambda m: "" if m.group(1) in self._c.ct2_placeholders else m.group(0), template)
            if "{" in leftover or "}" in leftover:
                raise OrderInvalid("options file has an unknown placeholder", name)

    # ------------------------------------------------------------------ P5 giấy phép và thuật ngữ
    def _place_license(self, license_source: str, pack_dir: str, placed: set[str]) -> str:
        name = os.path.basename(license_source)
        self._put(pack_dir, name, placed, source=license_source)
        return name

    def _load_glossary(self, order: PackBuildOrder, source: str) -> bytes | None:
        if order.glossary_source_file is None:
            return None
        path = self._require_file(self._resolve(order.glossary_source_file, source), "glossary_source_file")
        data = self._files.read_bytes(path)
        try:
            tables = json.loads(data.decode("utf-8"))
        except (UnicodeDecodeError, ValueError) as exc:
            raise OrderInvalid("glossary is not UTF-8 JSON", "glossary_source_file") from exc
        self._check_glossary(tables, order.directions)
        return data

    @staticmethod
    def _check_glossary(tables: object, directions: tuple[Direction, ...]) -> None:
        allowed = {(d.source_lang, d.target_lang) for d in directions}
        if not isinstance(tables, list):
            raise OrderInvalid("glossary must be a list of tables", "glossary_source_file")
        for table in tables:
            if not isinstance(table, dict) or set(table) != {"direction", "entries"}:
                raise OrderInvalid("glossary table has wrong keys", "glossary_source_file")
            direction, entries = table["direction"], table["entries"]
            if not isinstance(direction, dict) or set(direction) != {"source_lang", "target_lang"}:
                raise OrderInvalid("glossary direction has wrong keys", "glossary_source_file")
            if (direction["source_lang"], direction["target_lang"]) not in allowed:
                raise OrderInvalid("glossary direction is not a direction of the pack", "glossary_source_file")
            if not isinstance(entries, list):
                raise OrderInvalid("glossary entries must be a list", "glossary_source_file")
            for entry in entries:
                if (not isinstance(entry, dict) or set(entry) != {"source_term", "target_term"}
                        or not all(isinstance(v, str) for v in entry.values())):
                    raise OrderInvalid("glossary entry has wrong keys or types", "glossary_source_file")

    def _check_required(self, engine_type: str, placed: set[str]) -> None:
        missing = [n for n in self._c.engine_types[engine_type].required_files if n not in placed]
        if missing:
            raise BuildFailed("pack is missing required files of its layout", self._short(", ".join(missing)))

    # ------------------------------------------------------------------ P6 manifest
    def _write_manifest(self, order: PackBuildOrder, pack_dir: str, license_name: str,
                        glossary_name: str | None) -> PackManifest:
        entries = []
        for rel in self._files.list_tree(pack_dir):
            sha256, size = self._files.hash_file(os.path.join(pack_dir, rel), self._c.hash_chunk_bytes)
            entries.append(PackFile(rel, sha256, size))
        manifest = PackManifest(
            manifest_version=self._c.manifest_version, pack_id=order.pack_id, version=order.version, kind=order.kind,
            languages=order.languages, directions=order.directions, engine_type=order.engine_type,
            commit_mode=order.commit_mode, needs_punctuation=order.needs_punctuation, min_tier=order.min_tier,
            recommended_threads=order.recommended_threads, min_engine_version=order.min_engine_version,
            files=tuple(sorted(entries, key=lambda f: f.path)),
            license=PackLicense(order.license.name, order.license.attribution_text, license_name,
                                order.license.upstream_url, order.license.upstream_revision),
            glossary_file=glossary_name,
        )
        text = json.dumps(manifest_dict(manifest), ensure_ascii=False, indent=2) + "\n"
        self._files.write_bytes(os.path.join(pack_dir, self._c.manifest_name), text.encode("utf-8"))
        return manifest

    # ------------------------------------------------------------------ P7 zip, P8 kiểm lại
    def _pack(self, pack_dir: str, root_name: str, zip_path: str) -> None:
        names = self._files.list_tree(pack_dir)
        entries = [
            ZipEntrySpec(f"{root_name}/{name}", os.path.join(pack_dir, name),
                         name.lower().endswith(self._c.stored_suffixes))
            for name in names
        ]
        self._archiver.write(zip_path, entries, self._c.zip_entry_timestamp)

    def _verify(self, zip_path: str, root_name: str, manifest: PackManifest) -> None:
        names = self._inspector.names(zip_path)
        prefix = root_name + "/"
        manifest_member = prefix + self._c.manifest_name
        expected = {manifest_member} | {prefix + f.path for f in manifest.files}
        if any("\\" in n or not n.startswith(prefix) or n.endswith("/") for n in names):
            raise BuildFailed("zip has an entry outside the single root directory or with a bad name")
        if len(names) != len(set(names)) or set(names) != expected:
            raise BuildFailed("zip entries differ from the manifest file list")
        written = json.loads(self._inspector.read_member(zip_path, manifest_member).decode("utf-8"))
        if written != manifest_dict(manifest):
            raise BuildFailed("manifest inside the zip differs from the one built")
        for entry in manifest.files:
            sha256, size = self._inspector.hash_member(zip_path, prefix + entry.path, self._c.hash_chunk_bytes)
            if sha256 != entry.sha256 or size != entry.size_bytes:
                raise BuildFailed("file inside the zip does not match its manifest hash", self._short(entry.path))


def manifest_dict(manifest: PackManifest) -> dict:
    """Từ điển manifest.json theo thứ tự khóa của hợp đồng (pack_manifest)."""
    data = {
        "manifest_version": manifest.manifest_version,
        "pack_id": manifest.pack_id,
        "version": manifest.version,
        "kind": manifest.kind,
        "languages": list(manifest.languages),
        "directions": [{"source_lang": d.source_lang, "target_lang": d.target_lang} for d in manifest.directions],
        "engine_type": manifest.engine_type,
        "commit_mode": manifest.commit_mode,
        "needs_punctuation": manifest.needs_punctuation,
        "min_tier": manifest.min_tier,
        "recommended_threads": manifest.recommended_threads,
        "min_engine_version": manifest.min_engine_version,
        "files": [{"path": f.path, "sha256": f.sha256, "size_bytes": f.size_bytes} for f in manifest.files],
        "license": {
            "name": manifest.license.name,
            "attribution_text": manifest.license.attribution_text,
            "license_text_file": manifest.license.license_text_file,
            "upstream_url": manifest.license.upstream_url,
            "upstream_revision": manifest.license.upstream_revision,
        },
        "glossary_file": manifest.glossary_file,
    }
    assert tuple(data) == MANIFEST_KEYS
    return data

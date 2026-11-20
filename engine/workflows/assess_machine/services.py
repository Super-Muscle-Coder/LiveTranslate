# ===WCA-CHECKPOINT-START===
# workflow: assess_machine
# clause: clause_b_engine
# component: services
# last_updated_by: coding-agent@2026-11-20#C001
# last_updated_at: 2026-11-20T11:29:28+07:00
#
# EXPERIENCES:
#   - id: assess_machine-EXP-001
#     content: >
#       Đường khởi động bình thường: giao diện gọi POST /machine/assess một lần sau mỗi lần engine khởi động. Hồ sơ đã lưu còn hợp
#       lệ (pack_fingerprint khớp, hình dạng đúng) thì KHÔNG hiệu chuẩn lại nhưng VẪN apply_machine_profile, nếu không translate_live
#       không có hồ sơ và POST /session/start trả 503. Main không gọi assess lúc khởi động (Main không gọi workflow lúc chạy).
#   - id: assess_machine-EXP-002
#     content: >
#       Một khóa không chờ (_busy) bao assess và set_tier: hai lời gọi đồng thời -> lời gọi sau 409 ERR_CONFLICT thay vì xếp hàng
#       (hiệu chuẩn mất 20-25 s theo thời gian thực). Khóa phiên/hiệu chuẩn nằm ở translate_live (run_calibration trả 409 khi có phiên).
#   - id: assess_machine-EXP-003
#     content: >
#       Hồ sơ hỏng (JSON sai, thiếu khóa, sai kiểu) = chưa có hồ sơ; không tự ghi đè cho tới khi có hồ sơ mới. Ghi nguyên tử: tệp tạm
#       cùng thư mục + fsync + os.replace. Thứ tự assess có hiệu chuẩn: hiệu chuẩn -> ghi -> áp dụng -> trả.
#   - id: assess_machine-EXP-004
#     content: >
#       E-012 (hợp đồng 1.3.0): hồ sơ hợp lệ tier=below_minimum, tier_source=calibration, chưa đánh dấu với pack_fingerprint này thì assess()
#       hiệu chuẩn lại ĐÚNG MỘT LẦN trong cùng lời gọi (không nền, không đụng start_session), giữ mức cao hơn (bằng nhau: hồ sơ mới), rồi
#       đánh dấu. Dấu = tệp RemeasureMarker cạnh profile_file (profile_file + remeasure_marker_suffix), không vào machine_profile. Đo lại
#       lỗi (PortFailure 404/409/422): giữ và áp dụng hồ sơ cũ, không đánh dấu, assess vẫn 200. Thứ hạng mức theo TIER_NAMES.
#       manual không đo lại. tier_chosen ghi mức cuối (không thêm tên sự kiện).
#   - id: assess_machine-EXP-005
#     content: >
#       E-015 (N-2): _remeasure bắt `except Exception` RỘNG là CHỦ Ý. Đo lại chỉ là việc phụ trong assess(); mọi hỏng hóc của nó (PortFailure
#       nhãn bất kỳ, kết quả hiệu chuẩn sai hình dạng -> ValueError, cổng ném lỗi lạ) đều giữ và áp dụng hồ sơ cũ, không đánh dấu, ghi một cảnh
#       báo stderr, assess vẫn 200 (trước đó lỗi ngoài PortFailure thành 500). Không dùng cho lần hiệu chuẩn đầu (lỗi ở đó vẫn lên Router).
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE:
#   - claim: >
#       Bảng quyết định A6 và lời khuyên A7 chạy với số thật; hồ sơ lưu, dùng lại khi khởi động, áp dụng cho translate_live, mở khóa POST /session/start.
#     how: >
#       engine\.venv\Scripts\python -m pytest engine\tests\e2e\test_e2e_web.py engine\tests\e2e\test_e2e_subtitles_ws.py -m e2e -s -q (LT_PACKS_DIR, LT_MODELS_DIR đặt)
#     result: >
#       7 passed (112 s). Máy: i5-12450HX 8 nhân/12 luồng, 31,7 GB (2 thanh), Windows 11 (bản dựng 26300), Python 3.11.9, sherpa-onnx 1.13.8, ctranslate2 4.8.3, numpy 1.26.4, không giới hạn nhân (KHÔNG phải số giả lập), máy yên. POST /machine/assess -> 200 sau 28,3 s: measurements {asr_rtf 0.4397, finalize_ms 897, translate_ms 142}
#       -> A6: finalize 897 <= 1000, translate 142 <= 300, rtf 0.44 <= 1.0 => 'recommended' (tuning asr 1 / dịch 2 / chữ tạm 300-800 ms), advice [] (2 thanh RAM,
#       cắm điện, AVX2, 32 GB). Lần gọi thứ hai <= 5 s, trả đúng hồ sơ, không hiệu chuẩn. Trước assess: POST /session/start 503; sau: phiên tệp vi->en
#       qua HTTP: source_ended, 3 câu chốt, 3 bản dịch, 0 khối rơi.
#     recorded_at: 2026-10-24T20:00:00+07:00
#   - claim: >
#       E-015 N-2: đo lại hỏng kiểu bất kỳ giữ hồ sơ cũ, assess 200, không đánh dấu; lần sau thử lại.
#     how: >
#       engine\.venv\Scripts\python -m pytest engine\tests\assess_machine\test_remeasure.py -q (5 tham số mới: clips-not-list, no-clips, bad-clip,
#       label-500, runtime-error); phép cắn: đổi `except Exception` thành `except KeyboardInterrupt`; pytest toàn bộ ×3 (LT_PACKS_DIR, LT_MODELS_DIR đặt)
#     result: >
#       test_remeasure xanh; phép cắn: 1 failed; toàn bộ ×3: 2424 passed, 3 skipped mỗi lần (results/engine/e015_report.md). Máy: i5-12450HX, Windows 11, không giới hạn nhân.
#     recorded_at: 2026-11-06T18:00:00+07:00
#
#   - claim: >
#       D-1: máy chuẩn không bị xếp below_minimum do cách tính asr_rtf; below_minimum ở hai test e2e do finalize_ms của câu đầu đoạn en ghép từ test_wavs (1000-1560 ms), lần gọi thứ hai là đo lại E-012.
#     how: >
#       results\engine\d1_probe.py (bọc _measure_clip/_clip_final từ ngoài), engine\tests\e2e\test_e2e_calibration.py và test_e2e_web.py, assess_machine+contract ×3 (LT_PACKS_DIR, LT_MODELS_DIR đặt)
#     result: >
#       asr_rtf 0,16-0,55 ở mọi lần đo (CPU nền 14-26 % do làn D-2, KHÔNG phải máy yên); đoạn sản phẩm en finalize 836-1273 ms; test_e2e_calibration sau sửa 2 passed; assess_machine+contract 204 passed ×3;
#       test_e2e_web (chưa sửa, ngoài phạm vi) 2 failed + 3 errors cùng nguyên nhân (results/engine/d1_report.md). Không đổi mã assess_machine. Chưa kiểm: máy yên, máy tối thiểu thật.
#     recorded_at: 2026-11-17T00:00:00+07:00
#   - claim: >
#       D-3: ngưỡng chốt câu theo ngôn ngữ của đoạn hiệu chuẩn (en: 1500/2500 ms, bảng finalize_overrides trong configs.toml); mỗi đoạn xếp mức theo ngưỡng của nó, máy lấy mức thấp nhất.
#     how: >
#       engine\.venv\Scripts\python -m pytest engine\tests\assess_machine engine\tests\contract -q ×3; phép cắn: bỏ tra bảng ghi đè (8 failed), lấy mức cao nhất (9 failed). e2e: xem results/engine/d3_report.md
#     result: >
#       232 passed ×3 (28 test mới ở test_d3_finalize_overrides.py). Số e2e và mức hồ sơ: results/engine/d3_report.md.
#     recorded_at: 2026-11-18T00:00:00+07:00
#
# NOTES:
#   - content: >
#       D-3: choose_tier(measurements, config, language=None) vẫn nhận số đo gộp (language None = ngưỡng chung); đường đánh giá dùng choose_tier_for_clips (theo đoạn).
#       Bỏ mức tay (PUT tier null): số đo gộp không đủ để tính lại theo ngưỡng từng ngôn ngữ, nên lần đầu chuyển từ hồ sơ calibration sang mức tay, hồ sơ calibration được ghi vào
#       profile_file + calibrated_note_suffix (không thuộc machine_profile); bỏ mức tay dùng lại nó nếu cùng pack_fingerprint, measurements, calibrated_wall_ms; thiếu/không khớp thì
#       tính lại theo ngưỡng CHUNG (cách cũ). Bắt lỗi ở e2e: en 2352 ms (minimum) từng quay về below_minimum.
#     written_at: 2026-11-18
#   - content: >
#       Quyết định ghi lại: (a) rtf_recommended_max = rtf_minimum_max = 1.0 là giá trị của Orchestrator (plan A6), không có trong tài liệu,
#       chờ S-002/B-004. (b) Bảng 4.9 cho nhận dạng 2-4 luồng nhưng R1 (S-001b) nói nhận dạng 1 luồng khi chạy cùng dịch: dùng R1 làm
#       trần (asr_threads_with_mt_cap = 1 trong Configs), Bảng 4.9 chỉ còn là cận trên của dịch. (c) 422 từ run_calibration -> 500
#       ERR_INTERNAL (hợp đồng run_assessment chỉ có 400/404/409). (d) PUT /machine/tier không phát hiện phiên đang chạy (hợp đồng không
#       cho assess_machine gọi GET /session/current; apply_machine_profile không có nhãn 409): hồ sơ mới chỉ tác dụng với phiên kế tiếp.
#       (e) Chưa có hồ sơ -> PUT tier 409 theo plan A8, dù hợp đồng cho phép tier_source manual với measurements null.
#     written_at: 2026-10-24
#   - content: >
#       E-009b A5: Router chuyển nguyên nhãn 422 của run_calibration (ASSESS_PASSTHROUGH = 404, 409, 422); trước đó 422 thành 500
#       (ghi chú cũ của E-008 hết hiệu lực). details do translate_live tạo: tên tệp đoạn (404) hoặc tên tệp/ngôn ngữ + lý do ngắn
#       (422), không đường dẫn đầy đủ. Test cũ đổi: test_assess_machine.py::test_other_port_labels_become_500 (bỏ 422 khỏi danh sách,
#       thêm test 422 chuyển nguyên).
#     written_at: 2026-10-27
#   - content: >
#       Header bumped 2026-11-20 (C-001, wave 59, text only): the body already recorded D-1 and D-3 (2026-11-18) and matches the code; only last_updated_by/at were stale.
#     written_at: 2026-11-20
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import sys
import threading

from .entities import (
    SOURCE_CALIBRATION,
    SOURCE_MANUAL,
    TIER_BELOW,
    TIER_NAMES,
    AssessConflict,
    AssessMachineConfig,
    PortFailure,
    ProfileInvalid,
    ProfileNotFound,
    advice_for,
    aggregate_measurements,
    choose_tier,
    choose_tier_for_clips,
    pack_fingerprint,
    parse_calibration_result,
    parse_hardware,
    tuning_for_tier,
    validate_profile,
)

STAGE_MACHINE = "machine"
EVENT_TIER_CHOSEN = "tier_chosen"


def _warn(message: str) -> None:
    print(f"assess_machine: {message}", file=sys.stderr)


class AssessMachineService:
    def __init__(self, config: AssessMachineConfig, ports, store, clock, event_log, marker, calibrated_store=None) -> None:
        self._calibrated = calibrated_store
        self._config = config
        self._ports = ports
        self._store = store
        self._clock = clock
        self._events = event_log
        self._marker = marker
        self._busy = threading.Lock()
        self._warned = False

    # ---- điểm giao tiếp ----

    def assess(self, force_recalibration: bool) -> dict:
        with self._exclusive():
            hardware = parse_hardware(self._ports.get_hardware_report())
            fingerprint = pack_fingerprint(self._ports.list_installed_packs())
            stored = self._load_valid(fingerprint)
            if stored is not None and not force_recalibration:
                if self._needs_remeasure(stored, fingerprint):
                    stored = self._remeasure(stored, hardware, fingerprint)
                self._ports.apply_machine_profile(stored)
                return stored
            profile = self._build_by_calibration(hardware, fingerprint)
            self._store.write_atomic(profile)
            self._ports.apply_machine_profile(profile)
            self._log_tier(profile)
            return profile

    # ---- đo lại một lần (E-012, hợp đồng 1.3.0) ----

    def _needs_remeasure(self, stored: dict, fingerprint: str) -> bool:
        return (
            stored["tier"] == TIER_BELOW and stored["tier_source"] == SOURCE_CALIBRATION
            and not self._marker.is_marked(fingerprint)
        )

    def _remeasure(self, stored: dict, hardware: dict, fingerprint: str) -> dict:
        """Hiệu chuẩn lại đúng một lần cho pack_fingerprint này; giữ hồ sơ có mức cao hơn (bằng nhau: hồ sơ mới).
        Đo lại lỗi (cổng ra trả nhãn khác 200) thì giữ hồ sơ cũ và KHÔNG đánh dấu để lần sau thử lại."""
        try:
            fresh = self._build_by_calibration(hardware, fingerprint)
        except PortFailure:
            return stored
        except Exception as exc:  # E-015 (N-2): malformed result / unexpected port error -> keep the old profile, never 500
            _warn(f"remeasure failed ({type(exc).__name__}); keeping the stored profile")
            return stored
        if TIER_NAMES.index(fresh["tier"]) >= TIER_NAMES.index(stored["tier"]):
            self._store.write_atomic(fresh)
            stored = fresh
        self._mark_remeasured(fingerprint)
        self._log_tier(stored)
        return stored

    def _mark_remeasured(self, fingerprint: str) -> None:
        try:
            self._marker.mark(fingerprint)
        except OSError as exc:
            if not self._warned:
                self._warned = True
                _warn(f"cannot write the remeasure marker ({type(exc).__name__}); further failures are silent")

    def get_profile(self) -> dict:
        fingerprint = pack_fingerprint(self._ports.list_installed_packs())
        stored = self._load_valid(fingerprint)
        if stored is None:
            raise ProfileNotFound("no valid machine profile")
        return stored

    def set_tier(self, tier: str | None) -> dict:
        with self._exclusive():
            fingerprint = pack_fingerprint(self._ports.list_installed_packs())
            stored = self._load_valid(fingerprint)
            if stored is None:
                raise AssessConflict("no valid machine profile; assess the machine first")
            hardware = parse_hardware(self._ports.get_hardware_report())
            if tier is None:
                profile = self._revert_to_calibration(stored, hardware)
            else:
                if stored["tier_source"] == SOURCE_CALIBRATION:
                    self._remember_calibrated(stored)
                profile = dict(stored)
                profile.update({
                    "tier": tier, "tier_source": SOURCE_MANUAL,
                    "tuning": tuning_for_tier(tier, hardware["cpu_logical_threads"], self._config),
                })
            self._store.write_atomic(profile)
            self._ports.apply_machine_profile(profile)
            self._log_tier(profile)
            return profile

    # ---- dựng hồ sơ ----

    def _build_by_calibration(self, hardware: dict, fingerprint: str) -> dict:
        threads = hardware["cpu_logical_threads"]
        if not hardware["cpu_has_avx2"]:
            # A7: không AVX2 thì bộ nhận dạng sẽ lỗi; không hiệu chuẩn, trả mức thấp nhất.
            return self._profile(TIER_BELOW, None, hardware, fingerprint)
        request = {"tuning": tuning_for_tier(self._config.calibration_tier, threads, self._config)}
        clips = parse_calibration_result(self._ports.run_calibration(request))
        measurements = aggregate_measurements(clips)
        tier, minimum_max = choose_tier_for_clips(clips, self._config)  # D-3: mỗi đoạn theo ngưỡng của nó, lấy mức thấp nhất
        return self._profile(tier, measurements, hardware, fingerprint, minimum_max)

    def _profile(self, tier: str, measurements: dict | None, hardware: dict, fingerprint: str,
                 finalize_minimum_max_ms: int | None = None) -> dict:
        return validate_profile({
            "tier": tier, "tier_source": SOURCE_CALIBRATION,
            "tuning": tuning_for_tier(tier, hardware["cpu_logical_threads"], self._config),
            "measurements": measurements,
            "advice": advice_for(tier, measurements, hardware, self._config, finalize_minimum_max_ms),
            "calibrated_wall_ms": self._clock.wall_ms(), "pack_fingerprint": fingerprint,
        })

    def _revert_to_calibration(self, stored: dict, hardware: dict) -> dict:
        if stored["tier_source"] == SOURCE_CALIBRATION:
            return stored
        measurements = stored["measurements"]
        if measurements is None:
            raise AssessConflict("no calibration measurements to return to")
        remembered = self._recall_calibrated(stored)
        if remembered is not None:
            return remembered
        tier = choose_tier(measurements, self._config)  # không còn ghi chú hiệu chuẩn: chỉ có số đo gộp, nên dùng ngưỡng chung
        profile = dict(stored)
        profile.update({
            "tier": tier, "tier_source": SOURCE_CALIBRATION,
            "tuning": tuning_for_tier(tier, hardware["cpu_logical_threads"], self._config),
            "advice": advice_for(tier, measurements, hardware, self._config),
        })
        return validate_profile(profile)

    # ---- ghi chú hồ sơ hiệu chuẩn (D-3) ----

    def _remember_calibrated(self, profile: dict) -> None:
        """Lưu hồ sơ do hiệu chuẩn trước khi ghi đè bằng mức tay (số đo gộp không đủ để tính lại mức theo ngưỡng từng ngôn ngữ). Lỗi ghi: bỏ qua, quay về cách cũ."""
        if self._calibrated is None:
            return
        try:
            self._calibrated.write_atomic(profile)
        except OSError as exc:
            _warn(f"cannot write the calibrated-profile note ({type(exc).__name__}); reverting will use the general thresholds")

    def _recall_calibrated(self, manual: dict) -> dict | None:
        """Hồ sơ hiệu chuẩn đã nhớ, chỉ khi cùng gói, cùng số đo và cùng thời điểm hiệu chuẩn với hồ sơ tay hiện tại; không thì None."""
        if self._calibrated is None:
            return None
        try:
            raw = self._calibrated.read()
            if raw is None:
                return None
            note = validate_profile(raw)
        except (OSError, ValueError, ProfileInvalid):
            return None
        same = all(note[key] == manual[key] for key in ("pack_fingerprint", "measurements", "calibrated_wall_ms"))
        return note if same and note["tier_source"] == SOURCE_CALIBRATION else None

    # ---- hồ sơ đã lưu (A1, A2) ----

    def _load_valid(self, fingerprint: str) -> dict | None:
        try:
            raw = self._store.read()
        except (OSError, ValueError):
            return None
        if raw is None:
            return None
        try:
            profile = validate_profile(raw)
        except ProfileInvalid:
            return None
        return profile if profile["pack_fingerprint"] == fingerprint else None

    # ---- tiện ích ----

    def _exclusive(self):
        service = self

        class _Guard:
            def __enter__(self):
                if not service._busy.acquire(blocking=False):
                    raise AssessConflict("an assessment is already running")

            def __exit__(self, *exc):
                service._busy.release()
                return False

        return _Guard()

    def _log_tier(self, profile: dict) -> None:
        try:
            self._events.emit(STAGE_MACHINE, EVENT_TIER_CHOSEN, detail=f"tier={profile['tier']};source={profile['tier_source']}")
        except Exception as exc:
            if not self._warned:
                self._warned = True
                _warn(f"event log failed ({type(exc).__name__}); further failures are silent")


__all__ = ["AssessMachineService", "PortFailure"]

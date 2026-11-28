# ===WCA-CHECKPOINT-START===
# workflow: inspect_audio_input
# clause: clause_b_engine
# component: services
# last_updated_by: coding-agent@2026-11-28#E033
# last_updated_at: 2026-11-28T12:00:00+07:00
#
# EXPERIENCES:
#   - id: inspect_audio_input-EXP-001
#     content: >
#       Làm tròn rms_dbfs 1 chữ số thập phân không phân biệt được 32767 với 32768 (chênh 0,0003 dB), nên cơ
#       sở công thức được khóa bằng test thẳng vào dbfs_full_scale (= 2**15), không bằng test đầu ra.
#   - id: inspect_audio_input-EXP-002
#     content: >
#       Phân loại: bỏ probe_discard_head_ms đầu RỒI mới xét; mọi mẫu bằng 0 -> digital_silence (rms_dbfs null,
#       không dùng ngưỡng RMS); ngược lại RMS dBFS (fs = 32768) < too_quiet_rms_dbfs -> too_quiet (so sánh trên
#       số chưa làm tròn); còn lại ok. Không có dữ liệu trong duration_ms + probe_open_timeout_ms -> open_failed
#       và KHÔNG thử lại kênh khác (tránh chờ gấp đôi); mở bị từ chối -> thử min(max,2) kênh.
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE:
#   - claim: >
#       list_devices và probe_device qua Routers với backend giả (và adapter sounddevice thật với module giả):
#       50 test xanh (+1 phần cứng bỏ qua) cùng 6 test hợp đồng; 7 phép cắn của workflow bị bắt (I1-I6, I3a/I3b).
#     how: >
#       engine\.venv\Scripts\python -m pytest engine\tests\inspect_audio_input
#       engine\tests\contract\test_inspect_audio_input_contract.py -q
#     result: >
#       inspect_audio_input 50 passed + 1 phần cứng bỏ qua, hợp đồng 6 passed (3 lần liên tiếp, 23/10/2026).
#     recorded_at: 2026-10-23T10:12:00+07:00
#   - claim: >
#       Thiết bị thu thật (Windows 11, Realtek Microphone Array): list_devices liệt kê 10 thiết bị có cờ mặc định
#       đúng; probe_device(null, null, 1500) trả 200 (kết quả ở mục result).
#     how: >
#       $env:LT_HARDWARE_TESTS="1"; engine\.venv\Scripts\python -m pytest
#       engine\tests\inspect_audio_input\test_inspect_audio_input_hardware.py -q
#     result: >
#       Mặc định (MME, 44100 Hz): {"status":"too_quiet","rms_dbfs":-96.7,"native_sample_rate":44100,
#       "low_quality_bluetooth_suspected":false}. WASAPI "Microphone Array (Realtek(R) Audio)": digital_silence,
#       rate 48000. Tên không tồn tại: 424 ERR_DEVICE_UNAVAILABLE. Phòng yên, không nói.
#     recorded_at: 2026-10-23T10:09:00+07:00
#
# NOTES:
#   - content: >
#       Không nhận event_log (C13): hợp đồng không có tên sự kiện nhật ký cho thăm dò. list_devices lỗi PortAudio
#       -> (200, []) kèm cảnh báo stderr (C14, hợp đồng chỉ cho nhãn 200); probe_device với tên/host API không có
#       trong danh sách -> 424, thiết bị có nhưng mở/đọc lỗi -> 200 open_failed (C15; chờ Orchestrator xác nhận).
#       too_quiet_rms_dbfs = -70.0 là giá trị TẠM trong configs.toml (C16). duration_ms là tổng thời gian thu;
#       phân tích bỏ probe_discard_head_ms đầu của đoạn đó (còn >= probe_min_ms - probe_discard_head_ms).
#     written_at: 2026-10-23
#   - content: >
#       Việc để lại (đã làm ở E-007): ráp Main khi E-007 có máy chủ HTTP; kiểm token/Host/Origin của GET /audio/devices và
#       POST /audio/probe thuộc E-007. Ngưỡng too_quiet chỉnh sau số đo micro thật (D-1): trên máy phát triển, micro
#       mặc định đo được -96,7 dBFS khi phòng yên (có thể micro đang tắt tiếng hoặc bị chặn quyền).
#     written_at: 2026-10-23
#   - content: >
#       E-009b A8: _listed lọc danh sách từ backend: max_input_channels >= 1, host_api trong listed_host_apis (configs.toml: MME,
#       Windows WASAPI), tên không bắt đầu bằng hidden_name_prefix ('@'); list_devices và probe cùng dùng nó nên thăm dò thiết bị
#       ngoài danh sách là 424. capture_audio không đổi. Test cũ đổi: dữ liệu giả dùng host_api 'Windows WASAPI' (chuỗi thật của
#       sounddevice) thay 'WASAPI' trong tests/inspect_audio_input và tests/contract/test_inspect_audio_input_contract.py (tiền đề dữ
#       liệu, hành vi được bảo vệ giữ nguyên).
#     written_at: 2026-10-27
#   - content: >
#       E-033 (2026-11-28): sửa câu lỗi thời hoặc sai đường dẫn (không đổi mã): ghi chú 'việc để lại' (Main, máy chủ HTTP) đã làm ở E-007.
#     written_at: 2026-11-28
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import math
import sys
import traceback

import numpy as np

from .entities import (
    STATUS_DIGITAL_SILENCE,
    STATUS_OK,
    STATUS_OPEN_FAILED,
    STATUS_TOO_QUIET,
    DeviceInfo,
    DeviceUnavailable,
    InspectAudioInputConfig,
    ProbeNoData,
    ProbeOpenFailed,
    make_probe_result,
)


def select_input_device(devices: list[DeviceInfo], name: str | None, host_api: str | None) -> DeviceInfo:
    """Chọn theo tên + host API khớp chính xác, không theo số thứ tự (cùng quy tắc C8 của capture_audio)."""
    default = next((d for d in devices if d.is_default), None)
    if name is None:
        if default is None:
            raise DeviceUnavailable("no default input device")
        if host_api is not None and default.host_api != host_api:
            raise DeviceUnavailable("default input device uses a different host api")
        return default
    candidates = [d for d in devices if d.name == name]
    if host_api is not None:
        candidates = [d for d in candidates if d.host_api == host_api]
    elif default is not None:
        candidates.sort(key=lambda d: d.host_api != default.host_api)
    if not candidates:
        raise DeviceUnavailable("input device not found")
    return candidates[0]


def mix_to_mono(data: bytes, channels: int) -> np.ndarray:
    samples = np.frombuffer(data, dtype="<i2")
    if channels == 1:
        return samples
    usable = len(samples) // channels * channels
    wide = samples[:usable].reshape(-1, channels).astype(np.int32)
    return ((wide.sum(axis=1) + channels // 2) // channels).astype(np.int16)


class InspectAudioInputService:
    def __init__(self, config: InspectAudioInputConfig, backend):
        self._config = config
        self._backend = backend

    def _listed(self) -> list[DeviceInfo]:
        return [d for d in self._backend.list_input_devices() if self._config.lists(d)]

    def list_devices(self) -> list[DeviceInfo]:
        try:
            return self._listed()
        except DeviceUnavailable:
            # Hợp đồng chỉ cho nhãn 200 ở điểm này: danh sách rỗng là câu trả lời trung thực "không thấy thiết bị".
            print("inspect_audio_input: cannot list input devices:", file=sys.stderr)
            traceback.print_exc(file=sys.stderr)
            return []

    def probe(self, device_name: str | None, host_api: str | None, duration_ms: int) -> dict:
        cfg = self._config
        device = select_input_device(self._listed(), device_name, host_api)
        rate = int(round(device.default_samplerate))
        low_quality = rate <= cfg.low_quality_native_rate_hz
        channel_options = [1]
        if device.max_input_channels > 1:
            channel_options.append(min(device.max_input_channels, cfg.mono_fallback_max_channels))
        frames = rate * duration_ms // 1000
        timeout_s = (duration_ms + cfg.probe_open_timeout_ms) / 1000
        data, channels = None, 1
        for channels in dict.fromkeys(channel_options):
            try:
                data = self._backend.record(device.index, rate, channels, frames, timeout_s)
                break
            except ProbeNoData:
                break
            except ProbeOpenFailed:
                continue
        if data is None:
            return make_probe_result(STATUS_OPEN_FAILED, None, rate, low_quality)
        return self._classify(mix_to_mono(data, channels), rate, low_quality)

    def _classify(self, samples: np.ndarray, rate: int, low_quality: bool) -> dict:
        cfg = self._config
        body = samples[rate * cfg.probe_discard_head_ms // 1000 :]
        if body.size == 0:
            return make_probe_result(STATUS_OPEN_FAILED, None, rate, low_quality)
        if not body.any():
            return make_probe_result(STATUS_DIGITAL_SILENCE, None, rate, low_quality)
        rms = math.sqrt(float(np.mean(body.astype(np.float64) ** 2)))
        dbfs = 20 * math.log10(rms / cfg.dbfs_full_scale)
        status = STATUS_TOO_QUIET if dbfs < cfg.too_quiet_rms_dbfs else STATUS_OK
        return make_probe_result(status, round(dbfs, cfg.dbfs_decimals), rate, low_quality)

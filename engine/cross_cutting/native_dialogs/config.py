# ===WCA-CHECKPOINT-START===
# workflow: cross_cutting.native_dialogs
# clause: clause_b_engine
# component: config
# last_updated_by: coding-agent@2026-10-31#E010
# last_updated_at: 2026-10-31T19:30:00+07:00
#
# EXPERIENCES: []
# UNSOLVED_PROBLEMS: []
# EVIDENCE: []
#
# NOTES:
#   - content: >
#       Giá trị bảng [native_dialogs] của engine.toml, do Main đọc và trao xuống. system_settings_targets là bảng giá trị `target` hợp đồng ->
#       địa chỉ ms-settings (hiện chỉ microphone_privacy); khóa phải khớp đúng tập giá trị input của open_system_settings.
#     written_at: 2026-10-31
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

from dataclasses import dataclass

KEYS = (
    "pack_filter_label", "pack_filter_pattern", "default_save_name", "max_save_name_chars", "forbidden_name_chars",
    "system_settings_targets",
)


@dataclass(frozen=True)
class NativeDialogsConfig:
    pack_filter_label: str
    pack_filter_pattern: str
    default_save_name: str
    max_save_name_chars: int
    forbidden_name_chars: str
    system_settings_targets: dict

    @classmethod
    def from_values(cls, values: dict) -> "NativeDialogsConfig":
        if set(values) != set(KEYS):
            raise ValueError(f"[native_dialogs] must have exactly the keys {', '.join(KEYS)}")
        return cls(**{key: values[key] for key in KEYS})

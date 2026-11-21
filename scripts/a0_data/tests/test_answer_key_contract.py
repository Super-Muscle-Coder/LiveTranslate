"""S-020b: answer_key.json của các bộ v5dev-* đúng tập trường của longform_answer_key (hợp đồng 2.4.0).
Chỉ mở bộ v5dev-*; bộ v5test-* không bao giờ được mở."""
import copy
import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import a0_build as b  # noqa: E402

CFG = b.load_config()
SCHEMA = Path(__file__).resolve().parents[3] / ".contracts" / "data_schema.yaml"
DEV_SETS = ["v5dev-en-l2vi-longform", "v5dev-en-longform", "v5dev-ru-longform", "v5dev-vi-longform"]


def contract_types() -> dict[str, dict[str, str]]:
    out = {}
    for m in re.finditer(r'^\s{4}(longform_\w+): "object \{ (.*?) \}"\s*$', SCHEMA.read_text(encoding="utf-8"), re.M):
        out[m.group(1)] = {f.split(":", 1)[0].strip(): f.split(":", 1)[1].strip() for f in re.split(r",\s(?=\w+:)", m.group(2))}
    return out


TYPES = contract_types()


def check(value, typ: str, path: str, errs: list[str]) -> None:
    if typ.endswith("|null"):
        if value is None:
            return
        typ = typ[:-5]
    lst = re.fullmatch(r"list\[(\w+)\]", typ)
    if lst:
        if not isinstance(value, list):
            errs.append(f"{path}: not a list")
            return
        for i, v in enumerate(value):
            check(v, lst.group(1), f"{path}[{i}]", errs)
    elif typ in TYPES:
        check_obj(value, typ, path, errs)
    elif typ == "string":
        if not isinstance(value, str):
            errs.append(f"{path}: not a string")
    elif typ == "integer":
        if not isinstance(value, int) or isinstance(value, bool):
            errs.append(f"{path}: not an integer")
    else:
        raise AssertionError(f"unhandled contract type {typ}")


def check_obj(value, typ: str, path: str, errs: list[str]) -> None:
    fields = TYPES[typ]
    if not isinstance(value, dict):
        errs.append(f"{path}: not an object")
        return
    if set(value) != set(fields):  # quy ước 4: đúng khóa, không thừa, không thiếu
        errs.append(f"{path}: keys {sorted(set(value) ^ set(fields))} differ from contract")
        return
    for k, t in fields.items():
        check(value[k], t, f"{path}.{k}", errs)


def validate(key) -> list[str]:
    errs: list[str] = []
    check_obj(key, "longform_answer_key", "key", errs)
    return errs


def load(ds: str):
    p = Path(CFG["datasets_root"]) / ds / CFG["answer_name"]
    if not p.exists():
        pytest.skip("dataset not on this machine")
    return json.loads(p.read_text(encoding="utf-8"))


def test_contract_types_found():
    assert set(TYPES["longform_answer_clip"]) == set(b.CLIP_FIELDS)


@pytest.mark.parametrize("ds", DEV_SETS)
def test_answer_key_matches_contract(ds):
    assert validate(load(ds)) == []


def test_l2_gender_null_and_speaker_kept_in_speaker_id():
    for c in load("v5dev-en-l2vi-longform")["clips"]:
        assert c["gender"] is None and c["speaker_id"] in {"hqtv", "pnv", "thv", "tlv"}


def test_bite_old_shapes_rejected():
    key = load("v5dev-en-l2vi-longform")
    assert validate(key) == []
    old = copy.deepcopy(key)
    c = old["clips"][0]
    c["speaker"] = c["speaker_id"].upper()
    del c["gender"]
    assert any("clips[0]" in e for e in validate(old))
    extra = copy.deepcopy(key)
    extra["clips"][1]["gender"] = 3  # tên đúng, kiểu sai
    assert any("gender" in e for e in validate(extra))


def test_normalizer_old_l2_shape_to_contract():
    utt, bd = [], []
    old = {"dataset_id": "d", "label": "l", "answer_key_note": "n", "seed": 1, "source": "s", "speaker_overlap": "o",
           "clips": [{"clip_id": "c", "speaker_id": "hqtv", "speaker": "HQTV", "utterances": utt, "boundaries": bd}]}
    new = b.normalize_answer_key(old)
    assert validate(new) == [] and new["clips"][0]["gender"] is None
    old["clips"][0]["speaker"] = "PNV"
    with pytest.raises(SystemExit):
        b.normalize_answer_key(old)


def test_v5test_refused():
    with pytest.raises(SystemExit):
        b.normalize_answer_key_file(CFG, "v5test-en-longform")

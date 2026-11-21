"""S-022 runner registry: name -> (factory, files that would ship with the model, language support note)."""
from pathlib import Path

from models import MODELS, HorizonRunner, SherpaPunctRunner

HZ_SHIP = ["onnx/model_quantized.onnx", "tokenizer.json", "config.json", "special_tokens_map.json", "tokenizer_config.json"]

REGISTRY = {
    "horizon_small": {"dir": "punct_horizon_small", "ship": HZ_SHIP,
                      "make": lambda: HorizonRunner("horizon_small"), "langs": "88 (card): incl. vi ru de en"},
    "horizon_base": {"dir": "punct_horizon_base", "ship": HZ_SHIP,
                     "make": lambda: HorizonRunner("horizon_base"), "langs": "88 (card): incl. vi ru de en"},
    "sherpa_online_punct_en": {"dir": "punct_sherpa_online_punct_en/sherpa-onnx-online-punct-en-2024-08-06",
                               "ship": ["model.int8.onnx", "bpe.vocab"],
                               "make": lambda: SherpaPunctRunner("sherpa_online_punct_en"), "langs": "en only"},
    "sherpa_ct_transformer_zh_en_int8": {
        "dir": "punct_sherpa_ct_transformer_zh_en_int8/sherpa-onnx-punct-ct-transformer-zh-en-vocab272727-2024-04-12-int8",
        "ship": ["model.int8.onnx", "tokens.json"],
        "make": lambda: SherpaPunctRunner("sherpa_ct_transformer_zh_en_int8"), "langs": "zh + en"},
}


def _register_xlmr():
    from models_xlmr import XlmrBadCodeRunner
    REGISTRY["xlmr47_bad_code"] = {"dir": "punct_xlmr47_bad_code", "ship": ["model.onnx", "sp.model", "config.yaml"],
                                   "make": lambda: XlmrBadCodeRunner(), "langs": "47 (card): ru de en, NOT vi"}


try:
    _register_xlmr()
except ImportError:  # models_xlmr.py not written yet
    pass


def make_runner(name: str):
    return REGISTRY[name]["make"]()


def ship_files(name: str) -> list[Path]:
    base = MODELS / REGISTRY[name]["dir"]
    return [base / f for f in REGISTRY[name]["ship"]]

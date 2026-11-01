"""E-009g: main đặt OPENBLAS_NUM_THREADS=1 trước khi numpy được import (đệm 32 MB mỗi luồng của OpenBLAS), và không đè giá trị người vận hành đã đặt."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ENGINE_DIR = Path(__file__).resolve().parents[2]
CODE = "import sys, os; sys.path.insert(0, r'%s'); import main; print(os.environ.get('OPENBLAS_NUM_THREADS'), 'numpy' in sys.modules)"


def run(extra_env: dict, drop: bool = False) -> list[str]:
    env = dict(os.environ, **extra_env)
    env.pop("PYTHONPATH", None)
    if drop:
        env.pop("OPENBLAS_NUM_THREADS", None)
    out = subprocess.run([sys.executable, "-c", CODE % ENGINE_DIR], capture_output=True, text=True, env=env, timeout=120, cwd=str(ENGINE_DIR))
    assert out.returncode == 0, out.stderr[-1500:]
    return out.stdout.split()


def test_main_sets_one_openblas_thread_by_default():
    assert run({}, drop=True)[0] == "1"


def test_operator_value_is_kept():
    assert run({"OPENBLAS_NUM_THREADS": "3"})[0] == "3"


def test_the_variable_is_set_before_any_numpy_import_in_main_itself():
    text = (ENGINE_DIR / "main.py").read_text(encoding="utf-8")
    assert text.index("os.environ.setdefault(OPENBLAS_THREADS_ENV") < text.index("from cross_cutting import process_qos")

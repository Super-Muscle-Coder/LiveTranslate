from __future__ import annotations


def pytest_configure(config):
    config.addinivalue_line("markers", "models: needs the real packs under LT_PACKS_DIR (skipped by default)")

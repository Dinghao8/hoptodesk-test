"""YAML 加载：统一入口，带缓存；dump 后清缓存保证读到新数据。"""
from functools import lru_cache
from pathlib import Path

import yaml


@lru_cache(maxsize=256)
def _load(path_str: str):
    path = Path(path_str)
    if not path.exists():
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_yaml(path) -> dict:
    return _load(str(Path(path).resolve()))


def dump_yaml(path, data: dict) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        yaml.safe_dump(data, f, allow_unicode=True, sort_keys=False)
    _load.cache_clear()

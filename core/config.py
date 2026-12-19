"""全局配置：唯一数据源 conf/env.yaml，任何模块不得硬编码环境参数。"""
import copy
from pathlib import Path

from utils.yaml_loader import load_yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONF_FILE = PROJECT_ROOT / "conf" / "env.yaml"


class Config:
    """点路径读取配置；单例，测试需要刷新时调用 Config.reload()。"""

    _instance = None

    def __init__(self):
        self._data = load_yaml(CONF_FILE) or {}

    @classmethod
    def instance(cls) -> "Config":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @classmethod
    def reload(cls) -> "Config":
        cls._instance = None
        return cls.instance()

    @property
    def raw(self) -> dict:
        return self._data

    def get(self, *keys, default=None):
        node = self._data
        for key in keys:
            if not isinstance(node, dict) or key not in node:
                return default
            node = node[key]
        return copy.deepcopy(node)

    @property
    def server(self) -> str:
        return self.get("appium", "server", default="http://127.0.0.1:4723")

    @property
    def caps(self) -> dict:
        return self.get("caps", default={})


config = Config.instance()

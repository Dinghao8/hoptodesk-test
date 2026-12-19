"""元素仓库：加载 locators/*.yaml 为 {页名: {元素名: locator}}。

数据驱动步骤里的 "login_page.username_input" 引用即由此解析。
新增页面元素 = 新增一个 locators/<模块>.yaml，无需改代码。
"""
from pathlib import Path

from utils.yaml_loader import load_yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent
LOCATOR_DIR = PROJECT_ROOT / "locators"


def load_all() -> dict:
    registry = {}
    for file in sorted(LOCATOR_DIR.glob("*.yaml")):
        registry.update(load_yaml(file) or {})
    return registry

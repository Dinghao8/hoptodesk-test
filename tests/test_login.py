"""登录模块：纯数据驱动。

- 数据: data/login/data.yaml（每条用例一个顶层键）
- 元素: locators/login_page.yaml
- 逻辑: keywords/actions.py 的关键字
本文件不含任何业务逻辑与硬编码数据，新增用例只加 yaml。
"""
from pathlib import Path

import allure
import pytest

from core.config import config
from keywords.actions import run_steps
from utils.vars import resolve
from utils.yaml_loader import load_yaml

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "login" / "data.yaml"
CASES = load_yaml(DATA_FILE)


@pytest.mark.parametrize("case_id", sorted(CASES.keys()))
def test_login(ctx, case_id):
    case = CASES[case_id]
    allure.dynamic.title(case.get("title", case_id))
    if case.get("desc"):
        allure.dynamic.description(case["desc"])
    steps = resolve(case.get("steps", []), config.raw)  # ${user.name} 等变量插值
    run_steps(ctx, steps)

"""探针测试：正式用例前先跑，采集页面元素清单。

用法: pytest -m probe
页面清单与导航描述在 conf/env.yaml 的 probe.pages 配置。
"""
import pytest

from core.config import config
from probe.probe_runner import probe_page

PAGES = config.get("probe", "pages", default=[]) or []


@pytest.mark.probe
@pytest.mark.parametrize("page", PAGES, ids=[p.get("name", "?") for p in PAGES])
def test_probe_page(driver, page):
    """采集当前前台页面元素。多页面时先手工/自动导航到目标页再采集。"""
    probe_page(driver, page["name"], page.get("desc", ""))

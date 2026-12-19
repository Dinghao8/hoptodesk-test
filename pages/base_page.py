"""页面基类：持有 DriverProxy，按页名从元素仓库取定位器。

简单交互直接走数据驱动（data/*.yaml），只有跨步骤业务流才写在页面类里。
"""
from core.proxy import DriverProxy
from utils.locator_registry import load_all


class BasePage:
    page_name = None  # 子类必须声明，对应 locators/<模块>.yaml 的顶层键

    def __init__(self, proxy: DriverProxy, registry: dict = None):
        self.proxy = proxy
        self._registry = registry if registry is not None else load_all()
        self.L = self._registry.get(self.page_name, {})

    def _loc(self, name: str) -> dict:
        locator = self.L.get(name)
        if locator is None:
            raise KeyError(f"页面 {self.page_name} 缺少元素 {name}，请检查 locators/")
        return locator

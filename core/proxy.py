"""DriverProxy：所有 driver 操作的唯一入口（代理层）。

职责边界：
- 只做：显式等待、幂等重试、统一日志
- 不做：熔断计数、失败取证（那是 keywords 层的策略职责）

pages / tests 层禁止绕过本类直连 driver；probe 与环境检查是仅有的例外。
"""
from __future__ import annotations

from appium.webdriver.common.appiumby import AppiumBy
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.support.ui import WebDriverWait

from core.config import config
from core.exceptions import ActionFailed, LocatorTimeout
from core.logger import logger
from core.retry import idempotent_retry

BY_MAP = {
    "id": AppiumBy.ID,
    "accessibility_id": AppiumBy.ACCESSIBILITY_ID,
    "uiautomator": AppiumBy.ANDROID_UIAUTOMATOR,
    "xpath": AppiumBy.XPATH,
    "class": AppiumBy.CLASS_NAME,
}

_WAIT = float(config.get("robust", "wait", default=15))


class DriverProxy:
    def __init__(self, driver):
        self.driver = driver

    @property
    def raw(self):
        """原始 driver，仅 probe / 环境层可使用，业务代码禁止。"""
        return self.driver

    @staticmethod
    def _by(locator: dict):
        if locator.get("by") not in BY_MAP:
            raise ActionFailed(f"未知定位方式: {locator.get('by')}，可用: {list(BY_MAP)}")
        return BY_MAP[locator["by"]], locator["value"]

    def _wait_for(self, locator: dict, timeout: float | None = None):
        by, value = self._by(locator)
        try:
            return WebDriverWait(self.driver, timeout or _WAIT).until(
                lambda d: d.find_element(by, value))
        except TimeoutException as exc:
            raise LocatorTimeout(
                f"元素未出现({timeout or _WAIT}s): {locator}") from exc

    @staticmethod
    def _name(locator: dict) -> str:
        return locator.get("desc") or locator.get("value", "?")

    # ---------- 幂等操作（带重试） ----------

    @idempotent_retry
    def find(self, locator: dict, timeout: float | None = None):
        return self._wait_for(locator, timeout)

    @idempotent_retry
    def click(self, locator: dict, timeout: float | None = None):
        el = self._wait_for(locator, timeout)
        logger.info(f"click -> {self._name(locator)}")
        try:
            el.click()
        except WebDriverException as exc:
            raise ActionFailed(f"点击失败: {locator}") from exc

    @idempotent_retry
    def input_text(self, locator: dict, text: str, timeout: float | None = None):
        el = self._wait_for(locator, timeout)
        logger.info(f"input -> {self._name(locator)}: {text}")
        try:
            el.clear()
            el.send_keys(text)  # 先清空再输入，保证幂等可重试
        except WebDriverException as exc:
            raise ActionFailed(f"输入失败: {locator}") from exc

    @idempotent_retry
    def swipe(self, direction: str = "up", scale: float = 0.6, duration: int = 800):
        size = self.driver.get_window_size()
        w, h = size["width"], size["height"]
        cx = w // 2
        paths = {
            "up": (cx, int(h * (0.5 + scale / 2)), cx, int(h * (0.5 - scale / 2))),
            "down": (cx, int(h * (0.5 - scale / 2)), cx, int(h * (0.5 + scale / 2))),
            "left": (int(w * (0.5 + scale / 2)), h // 2, int(w * (0.5 - scale / 2)), h // 2),
            "right": (int(w * (0.5 - scale / 2)), h // 2, int(w * (0.5 + scale / 2)), h // 2),
        }
        if direction not in paths:
            raise ActionFailed(f"未知滑动方向: {direction}")
        x1, y1, x2, y2 = paths[direction]
        logger.info(f"swipe {direction}")
        try:
            self.driver.swipe(x1, y1, x2, y2, duration)
        except WebDriverException as exc:
            raise ActionFailed(f"滑动失败: {direction}") from exc

    @idempotent_retry
    def scroll_to_text(self, text: str):
        """UiScrollable 滚动查找包含指定文本的元素。"""
        selector = (
            'new UiScrollable(new UiSelector().scrollable(true).instance(0))'
            f'.scrollIntoView(new UiSelector().textContains("{text}").instance(0))'
        )
        logger.info(f"scroll_to_text: {text}")
        try:
            return self.driver.find_element(AppiumBy.ANDROID_UIAUTOMATOR, selector)
        except WebDriverException as exc:
            raise LocatorTimeout(f"滚动未找到文本: {text}") from exc

    @idempotent_retry
    def tap_element_center(self, locator: dict, timeout: float | None = None):
        """坐标点按：Flutter 控件对 el.click() 常无响应时的兜底。
        uiautomator2 7.x 用 mobile: clickGesture，8.x 改名 tapGesture，双版本兼容。"""
        el = self._wait_for(locator, timeout)
        loc, size = el.location, el.size
        x = loc["x"] + size["width"] // 2
        y = loc["y"] + size["height"] // 2
        logger.info(f"tap_point -> {self._name(locator)} ({x}, {y})")
        cmd = "mobile: tapGesture" if "tapGesture" in str(self.driver.command_executor._commands) else "mobile: clickGesture"
        try:
            self.driver.execute_script(cmd, {"x": x, "y": y})
        except WebDriverException as exc:
            raise ActionFailed(f"坐标点按失败: {locator} ({x}, {y})") from exc

    @idempotent_retry
    def back(self):
        logger.info("press back")
        self.driver.back()

    # ---------- 只读操作 ----------

    def get_text(self, locator: dict, timeout: float | None = None) -> str:
        return self.find(locator, timeout).text

    def attribute(self, locator: dict, name: str, timeout: float | None = None) -> str:
        return self.find(locator, timeout).get_attribute(name)

    # ---------- 应用与会话 ----------

    def launch_app(self):
        package = config.get("caps", "appium:appPackage", default="")
        logger.info(f"activate app: {package}")
        self.driver.activate_app(package)

    def screenshot_png(self) -> bytes:
        return self.driver.get_screenshot_as_png()

    def page_source(self) -> str:
        return self.driver.page_source

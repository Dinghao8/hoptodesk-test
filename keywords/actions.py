"""关键字层：数据驱动步骤执行器。

职责边界：
- 本层做策略：熔断计数、失败取证（截图 + page_source + 日志尾）、allure step
- proxy 层做机制：显式等待、幂等重试、统一日志

新增关键字的步骤：实现 def xxx(ctx, step) 函数 -> 注册进 ACTION_MAP -> 完成。
用例数据里即可使用 {action: xxx}。
"""
import time

import allure

from core.breaker import CircuitBreaker
from core.config import config
from core.exceptions import FrameworkError
from core.logger import attach_log_tail, logger
from utils import allure_helper

_robust = config.get("robust", default={}) or {}
breaker = CircuitBreaker(
    threshold=int(_robust.get("breaker_threshold", 5)),
    cooldown=int(_robust.get("breaker_cooldown", 120)),
    name="module-default",
)


class StepContext:
    """关键字执行上下文：DriverProxy + 全量元素仓库。"""

    def __init__(self, proxy, locators: dict):
        self.proxy = proxy
        self.locators = locators

    def resolve(self, ref: str) -> dict:
        page, _, element = str(ref).partition(".")
        if not element:  # 引用格式必须是 "页面.元素"，如 share_screen.start_btn
            raise FrameworkError(
                f"元素引用格式错误，应为 '页面.元素': {ref!r}")
        locator = self.locators.get(page, {}).get(element)
        if locator is None:
            raise FrameworkError(f"locators 中不存在元素引用: {ref}，请先跑探针并补元素")
        return locator


# ---------- 关键字实现（全部幂等或只读） ----------

def launch(ctx: StepContext, step: dict) -> None:
    ctx.proxy.launch_app()


def click(ctx: StepContext, step: dict) -> None:
    ctx.proxy.click(ctx.resolve(step["locator"]))


def input(ctx: StepContext, step: dict) -> None:
    ctx.proxy.input_text(ctx.resolve(step["locator"]), str(step.get("data", "")))


def swipe(ctx: StepContext, step: dict) -> None:
    ctx.proxy.swipe(step.get("direction", "up"))


def scroll_to(ctx: StepContext, step: dict) -> None:
    ctx.proxy.scroll_to_text(str(step.get("data", "")))


def tapui(ctx: StepContext, step: dict) -> None:
    """坐标点按：Flutter 等对 el.click() 无响应的控件用这个。"""
    ctx.proxy.tap_element_center(ctx.resolve(step["locator"]))

def back(ctx: StepContext, step: dict) -> None:
    ctx.proxy.back()


def sleep(ctx: StepContext, step: dict) -> None:
    try:
        duration = float(step.get("data", 1))
    except (TypeError, ValueError) as exc:
        raise FrameworkError(f"sleep 的 data 必须是数字，实际: {step.get('data')!r}") from exc
    # 钳制到 [0, 60]：负数会让 time.sleep 抛异常，超大值会卡死会话（newCommandTimeout=300）
    time.sleep(max(0.0, min(duration, 60.0)))


def assert_text(ctx: StepContext, step: dict) -> None:
    actual = ctx.proxy.get_text(ctx.resolve(step["locator"]))
    expect = str(step.get("expect", ""))
    assert expect in (actual or ""), f"断言失败: 期望包含[{expect}]，实际[{actual}]"


def assert_element(ctx: StepContext, step: dict) -> None:
    ctx.proxy.find(ctx.resolve(step["locator"]))


# 布尔类属性做精确比较，文本类属性（content-desc/text）做包含比较
_BOOL_ATTRS = {"checked", "enabled", "selected", "clickable", "displayed", "checkable"}

_WAIT = float(config.get("robust", "wait", default=15))


def assert_attr(ctx: StepContext, step: dict) -> None:
    """断言元素属性：布尔属性精确相等，文本属性包含匹配。

    本 App 为 Flutter 渲染，关键信息都在 content-desc 里，
    用 attr: content-desc 断言（driver 对 name 映射返回空，勿用 name）。
    文本类断言带轮询重查：文案是异步变化的（如 就绪/正在接入...），等到为止。
    """
    locator = ctx.resolve(step["locator"])
    attr = step["attr"]
    expect_raw = step.get("expect")
    if expect_raw is None or str(expect_raw) == "":
        # 空 expect 会让包含断言恒真（"" in 任意文本），测试静默通过，必须 fail-fast
        raise FrameworkError(f"assert_attr 缺少 expect: locator={locator}")
    expect = str(expect_raw)
    if attr in _BOOL_ATTRS:
        actual = ctx.proxy.find(locator).get_attribute(attr)
        assert expect.lower() == str(actual).lower(), \
            f"断言失败: {attr} 期望[{expect}]，实际[{actual}]"
        return
    deadline = time.time() + _WAIT
    last = ""
    while True:
        last = ctx.proxy.find(locator, timeout=5).get_attribute(attr) or ""
        if expect in last:
            return
        if time.time() > deadline:
            break
        time.sleep(1)
    assert False, f"断言失败: {attr} 期望包含[{expect}]，实际[{last}]"


ACTION_MAP = {
    "launch": launch,
    "click": click,
    "input": input,
    "swipe": swipe,
    "scroll_to": scroll_to,
    "back": back,
    "tapui": tapui,
    "sleep": sleep,
    "assert_text": assert_text,
    "assert_element": assert_element,
    "assert_attr": assert_attr,
}


# ---------- 执行器 ----------

def run_step(ctx: StepContext, step: dict) -> None:
    """执行单步：熔断检查 -> 关键字 -> 成功/失败计数与取证。"""
    action = step.get("action")
    if action not in ACTION_MAP:
        raise FrameworkError(f"未注册的关键字: {action}，可用: {sorted(ACTION_MAP)}")
    breaker.check()
    desc = step.get("desc") or f"{action} {step.get('locator', '')}".strip()
    try:
        with allure.step(desc):
            ACTION_MAP[action](ctx, step)
        breaker.record_success()
    except Exception as exc:
        if not isinstance(exc, AssertionError):  # 业务断言失败不算环境失败，不进熔断计数
            breaker.record_failure()
        logger.error(f"步骤失败 [{desc}]: {exc}")
        allure_helper.attach_screenshot(ctx.proxy.raw, tag=str(action))
        allure_helper.attach_page_source(ctx.proxy.raw, tag=str(action))
        attach_log_tail()
        raise


def run_steps(ctx: StepContext, steps: list) -> None:
    for step in steps:
        run_step(ctx, step)

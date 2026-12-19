"""异常分类：定位失败 / 操作失败 / 环境错误 / 熔断。

RETRYABLE 中的异常才会被重试；业务断言失败（AssertionError）不属于框架异常，
绝不重试——环境抖动要容忍，业务缺陷要立刻暴露。
"""


class FrameworkError(Exception):
    """框架统一异常基类。"""


class EnvError(FrameworkError):
    """环境问题：adb / appium server / 设备不可用。"""


class LocatorTimeout(FrameworkError):
    """元素在显式等待窗口内未出现。"""


class ActionFailed(FrameworkError):
    """操作执行失败（点击 / 输入 / 滑动等）。"""


class BreakerOpenError(FrameworkError):
    """熔断器处于 OPEN 状态，操作被 fail-fast 拦截。"""


RETRYABLE = (LocatorTimeout, ActionFailed)

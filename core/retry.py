"""重试策略：tenacity 指数退避 + 抖动，只重试幂等操作。

- 适用于：元素查找（重新等待）、点击（重等待重点）、断言重查、滑动
- 禁止用于：非幂等操作（如不清空的追加输入）——重复执行会产生副作用
- 业务断言失败不在此重试范围（AssertionError 不属于 RETRYABLE）
"""
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential_jitter,
)

from core.config import config
from core.exceptions import RETRYABLE
from core.logger import logger

_robust = config.get("robust", default={}) or {}
_RETRY_MAX = int(_robust.get("retry_max", 3))
_BACKOFF = float(_robust.get("backoff", 1.5))


def _before_sleep(retry_state):
    logger.warning(
        f"第 {retry_state.attempt_number} 次尝试失败，退避后重试: "
        f"{retry_state.outcome.exception()}")


def idempotent_retry(func):
    """幂等操作重试装饰器：显式等待已内置在 proxy 的每个操作里。"""

    @retry(
        retry=retry_if_exception_type(RETRYABLE),
        stop=stop_after_attempt(_RETRY_MAX),
        wait=wait_exponential_jitter(initial=_BACKOFF, jitter=_BACKOFF),
        before_sleep=_before_sleep,
        reraise=True,
    )
    def wrapper(*args, **kwargs):
        return func(*args, **kwargs)

    return wrapper

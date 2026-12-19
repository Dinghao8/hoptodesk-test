"""熔断器：模块级连续失败达到阈值后 OPEN，冷却期过半开试探，成功一次即恢复。

用途：环境挂掉（模拟器卡死 / server 掉线 / app 崩溃）时避免剩余用例
全部跑满超时——OPEN 期间的用例在 conftest 的 fixture 里直接 skip（fail-fast）。
"""
import time

from core.exceptions import BreakerOpenError
from core.logger import logger

CLOSED, OPEN, HALF_OPEN = "CLOSED", "OPEN", "HALF_OPEN"


class CircuitBreaker:
    def __init__(self, threshold: int = 5, cooldown: int = 120, name: str = "default"):
        self.threshold = threshold
        self.cooldown = cooldown
        self.name = name
        self.state = CLOSED
        self.failures = 0
        self._opened_at = 0.0

    def check(self) -> bool:
        """操作前调用：OPEN 且未到冷却期则抛 BreakerOpenError；到期转 HALF_OPEN 放行试探。"""
        if self.state == OPEN:
            elapsed = time.time() - self._opened_at
            if elapsed >= self.cooldown:
                self.state = HALF_OPEN
                logger.info(f"[breaker:{self.name}] 冷却结束，转 HALF_OPEN 试探")
            else:
                remain = int(self.cooldown - elapsed)
                raise BreakerOpenError(
                    f"熔断 OPEN：连续失败 {self.failures} 次，{remain}s 后自动半开试探")
        return True

    def record_success(self) -> None:
        if self.state != CLOSED:
            logger.info(f"[breaker:{self.name}] 试探成功，恢复 CLOSED")
        self.state = CLOSED
        self.failures = 0

    def record_failure(self) -> None:
        self.failures += 1
        if self.state == HALF_OPEN or self.failures >= self.threshold:
            self.state = OPEN
            self._opened_at = time.time()
            logger.warning(f"[breaker:{self.name}] 熔断 OPEN（连续失败 {self.failures} 次）")
        else:
            logger.warning(
                f"[breaker:{self.name}] 连续失败 {self.failures}/{self.threshold}")

    @property
    def is_open(self) -> bool:
        try:
            self.check()
        except BreakerOpenError:
            return True
        return False

    def snapshot(self) -> dict:
        return {"name": self.name, "state": self.state, "failures": self.failures}

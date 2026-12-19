"""全局 fixtures：会话管理、执行上下文、熔断 fail-fast。

driver 为 session 级（配合 noReset 提速）；如需每用例冷启动，
把 conf/env.yaml 里 driver 相关配置调整后改为 function 级即可。
"""
import pytest

from core import driver as driver_factory
from core.appium_service import service as appium_service
from core.logger import RUN_DIR, logger
from core.proxy import DriverProxy
from keywords.actions import StepContext
from utils.locator_registry import load_all


@pytest.fixture(scope="session", autouse=True)
def env_gate():
    """会话级环境门禁：driver 创建失败（EnvError）会在此暴露，不会跑到用例层。"""
    logger.info(f"run 目录: {RUN_DIR}")


@pytest.fixture(scope="session")
def driver():
    drv = driver_factory.create_driver()
    yield drv
    try:
        drv.quit()
    except Exception as exc:  # noqa: BLE001 - 收尾异常不掩盖用例结果
        logger.warning(f"关闭会话异常: {exc}")
    finally:
        appium_service.stop()  # 只停框架自己拉起的 server，复用的外部 server 不动


@pytest.fixture(scope="session")
def proxy(driver) -> DriverProxy:
    return DriverProxy(driver)


@pytest.fixture(scope="session")
def locator_registry() -> dict:
    return load_all()


@pytest.fixture
def ctx(proxy, locator_registry) -> StepContext:
    """每条用例独立的执行上下文。"""
    return StepContext(proxy, locator_registry)


@pytest.fixture(autouse=True)
def breaker_gate():
    """熔断 fail-fast：模块连续失败达到阈值后，剩余用例直接跳过，不浪费时间。"""
    from keywords import actions

    if actions.breaker.is_open:
        pytest.skip(f"熔断 OPEN，fail-fast: {actions.breaker.snapshot()}")

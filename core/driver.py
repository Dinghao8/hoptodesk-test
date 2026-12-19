"""会话工厂与环境门禁：建连前先过环境检查，用例层不感知环境细节。

门禁顺序：adb connect -> AppiumService（复用或内嵌拉起 server）-> 设备在线 -> 创建会话。
任何一步失败抛 EnvError，给出可执行的排查指引。
"""
try:
    from appium.options.android import UiAutomator2Options  # python-client 5.x
except ImportError:  # python-client 4.x 兼容
    from appium.options.android.support import UiAutomator2Options
from appium.webdriver.client_config import AppiumClientConfig
from appium.webdriver.webdriver import WebDriver

from core.appium_service import service as appium_service
from core.config import config
from core.exceptions import EnvError
from core.logger import logger
from utils import adb_helper


def create_driver() -> WebDriver:
    server = config.server
    udid = config.get("device", "udid", default="127.0.0.1:62001")

    if config.get("device", "auto_connect_adb", default=True):
        adb_helper.connect(udid)
    appium_service.ensure_running()  # 已有 server 复用；没有则内嵌拉起并等就绪
    if not adb_helper.is_online(udid):
        raise EnvError(f"设备 {udid} 不在线，请确认夜神模拟器已启动")

    caps = dict(config.caps)
    caps.setdefault("appium:udid", udid)  # 单一数据源：device.udid 自动注入，多设备并存时必配
    options = UiAutomator2Options()
    options.load_capabilities(caps)
    client_config = AppiumClientConfig(remote_server_addr=server, direct_connection=True)
    logger.info(f"创建会话: device={udid}")
    return WebDriver(options=options, client_config=client_config)

"""adb 工具：夜神连接与在线检查。仅环境门禁（core/driver.py）使用。"""
import shutil
import subprocess

from core.logger import logger


def _adb(*args, timeout: int = 15) -> subprocess.CompletedProcess:
    adb = shutil.which("adb") or "adb"
    return subprocess.run(
        [adb, *args], capture_output=True, text=True, check=False,
        timeout=timeout, encoding="utf-8", errors="ignore")


def connect(udid: str) -> None:
    if ":" not in udid:
        return
    result = _adb("connect", udid)
    logger.info(f"adb connect {udid}: {(result.stdout or result.stderr).strip()}")


def is_online(udid: str) -> bool:
    result = _adb("devices")
    lines = (result.stdout or "").splitlines()
    online = [line for line in lines
              if line.startswith(udid) and line.strip().endswith("device")]
    if not online:
        logger.error(f"设备 {udid} 不在线。adb devices 输出:\n{result.stdout}")
        logger.error("常见原因: 夜神未启动 / adb 版本冲突（见 skill troubleshooting 文档）")
        return False
    return True

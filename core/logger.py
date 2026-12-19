"""日志：loguru 双通道输出。

- 控制台 INFO（简洁），文件 DEBUG（含代码定位，10MB 轮转保留 7 天）
- 每次运行生成 run_id 独立目录：reports/logs/<run_id>/
- 失败时 attach_log_tail() 把日志尾附到 allure，排查不用翻终端
"""
import sys
from datetime import datetime
from pathlib import Path

from loguru import logger

PROJECT_ROOT = Path(__file__).resolve().parent.parent
LOG_ROOT = PROJECT_ROOT / "reports" / "logs"
RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S")
RUN_DIR = LOG_ROOT / RUN_ID
_LOGFILE = RUN_DIR / "run.log"

logger.remove()
logger.add(
    sys.stderr, level="INFO",
    format="<green>{time:HH:mm:ss}</green> | <level>{level: <7}</level> | {message}",
)
logger.add(
    _LOGFILE, level="DEBUG", rotation="10 MB", retention="7 days", enqueue=True,
    format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <7} | {name}:{function}:{line} | {message}",
)


def attach_log_tail(max_chars: int = 4000) -> None:
    """失败取证：把日志尾部附到 allure（allure 不存在时静默跳过）。"""
    try:
        import allure

        if _LOGFILE.exists():
            text = _LOGFILE.read_text(encoding="utf-8", errors="ignore")[-max_chars:]
            allure.attach(text, name="log_tail", attachment_type=allure.attachment_type.TEXT)
    except Exception:  # noqa: BLE001, S110 - 取证失败不能影响主流程
        pass


__all__ = ["RUN_DIR", "RUN_ID", "attach_log_tail", "logger"]

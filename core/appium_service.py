"""AppiumService：内嵌启动并托管 Appium 服务端进程。

策略：
- 复用优先：本地已有 server（手动起的或上轮未退干净的）直接复用，不重复拉起
- 只管自己拉起的进程：外部已运行的 server 绝不主动停，退出零干扰
- server 日志固定写 reports/logs/<run_id>/appium-server.log，与框架日志同目录好排查

用法（driver.py 已接线，业务代码无需直接调用）：
    AppiumService().ensure_running()   # 有则复用，无则按 conf/env.yaml 拉起并等就绪
    AppiumService().stop()             # 只停自己拉起的，复用的不动
"""
import json
import shutil
import subprocess
import time
import urllib.request

from core.config import config
from core.exceptions import EnvError
from core.logger import RUN_DIR, logger


class AppiumService:
    def __init__(self):
        self.server_url = config.server.rstrip("/")
        service = config.get("appium", "service", default={}) or {}
        self.auto_start = bool(service.get("auto_start", True))
        self.port = int(service.get("port", 4723))
        self.log_level = service.get("log_level", "info")
        self.relaxed_security = bool(service.get("relaxed_security", True))
        self.startup_timeout = int(service.get("startup_timeout", 60))
        self.appium_path = service.get("appium_path", "") or None
        self._proc = None

    @property
    def managed(self) -> bool:
        """当前 server 是否由本服务拉起（决定 stop 是否有动作）。"""
        return self._proc is not None

    def is_running(self, timeout: float = 3) -> bool:
        try:
            with urllib.request.urlopen(f"{self.server_url}/status", timeout=timeout) as resp:
                ready = json.loads(resp.read().decode("utf-8"))
                return bool(ready.get("value", {}).get("ready"))
        except Exception:  # noqa: BLE001 - 探活失败按未就绪处理
            return False

    def _resolve_executable(self) -> str:
        if self.appium_path:
            return self.appium_path
        exe = shutil.which("appium") or shutil.which("appium.cmd")
        if exe is None:
            raise EnvError(
                "PATH 中找不到 appium 可执行文件。请先 npm install -g appium，"
                "或在 conf/env.yaml 的 appium.service.appium_path 显式指定路径")
        return exe

    def ensure_running(self) -> None:
        """入口：已有 server 复用；没有则按配置内嵌拉起并等就绪。"""
        if self.is_running():
            logger.info(f"Appium server 已在运行，直接复用: {self.server_url}")
            return
        if not self.auto_start:
            raise EnvError(
                f"Appium server 不可达 {self.server_url}，且未开启内嵌启动"
                "（conf/env.yaml -> appium.service.auto_start）")
        self.start()

    def start(self) -> None:
        exe = self._resolve_executable()
        RUN_DIR.mkdir(parents=True, exist_ok=True)
        log_file = RUN_DIR / "appium-server.log"
        args = [
            exe,
            "--port", str(self.port),
            "--log-level", self.log_level,
            "--log", str(log_file),
        ]
        if self.relaxed_security:
            args.append("--relaxed-security")

        logger.info(f"内嵌启动 Appium server: {' '.join(args)}")
        popen_kwargs = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
        if hasattr(subprocess, "CREATE_NO_WINDOW"):  # Windows 下不弹黑窗
            popen_kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
        self._proc = subprocess.Popen(args, **popen_kwargs)

        deadline = time.time() + self.startup_timeout
        while time.time() < deadline:
            if self._proc.poll() is not None:
                code = self._proc.returncode
                self._proc = None
                raise EnvError(
                    f"Appium server 进程异常退出(code={code})，"
                    f"详见 {log_file}")
            if self.is_running():
                logger.info(f"Appium server 就绪: {self.server_url}（日志: {log_file}）")
                return
            time.sleep(1)
        self.stop()
        raise EnvError(f"Appium server {self.startup_timeout}s 内未就绪，详见 {log_file}")

    def stop(self) -> None:
        """只停自己拉起的进程；复用的外部 server 不动。"""
        if self._proc is None:
            return
        logger.info("停止内嵌 Appium server")
        if self._proc.poll() is None:
            self._proc.terminate()
            try:
                self._proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self._proc.kill()
        self._proc = None


service = AppiumService()

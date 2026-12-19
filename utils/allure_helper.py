"""allure 附件：截图 / page_source / 文本。失败取证统一走这里，附加失败不影响主流程。"""
from core.logger import logger


def _safe_attach(data, name: str, kind: str) -> None:
    try:
        import allure

        types = {"png": allure.attachment_type.PNG,
                 "text": allure.attachment_type.TEXT,
                 "xml": allure.attachment_type.XML}
        allure.attach(data, name=name, attachment_type=types[kind])
    except Exception as exc:  # noqa: BLE001 - 取证失败不能影响主流程
        logger.debug(f"allure 附件失败 {name}: {exc}")


def attach_screenshot(driver, tag: str = "failure") -> None:
    try:
        _safe_attach(driver.get_screenshot_as_png(), f"screenshot_{tag}", "png")
    except Exception as exc:  # noqa: BLE001
        logger.debug(f"截图失败: {exc}")


def attach_page_source(driver, tag: str = "failure") -> None:
    try:
        _safe_attach(driver.page_source.encode("utf-8"), f"page_source_{tag}", "xml")
    except Exception as exc:  # noqa: BLE001
        logger.debug(f"page_source 采集失败: {exc}")

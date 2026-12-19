"""探针：抓取页面源 -> 元素清单 + 稳定性评分 + 推荐定位器。

正式写用例前必须先跑（pytest -m probe），产物在 reports/probe/：
- <page>.yaml：机器可读，可直接摘取进 locators/
- <page>.md：人读表格，用于评审确认

评分规则与定位优先级保持一致：accessibility_id(100) > 唯一 resource-id(95)
> text(80) > 重复 resource-id(70)；无稳定特征的元素不入清单。
"""
import xml.etree.ElementTree as ET
from pathlib import Path

import allure

from core.logger import logger
from utils.yaml_loader import dump_yaml

PROBE_DIR = Path(__file__).resolve().parent.parent / "reports" / "probe"


def _recommend(attrs: dict, id_counts: dict, desc_counts: dict) -> dict:
    rid = attrs.get("resource-id", "")
    desc = attrs.get("content-desc", "")
    text = attrs.get("text", "")
    if desc and desc_counts.get(desc, 0) == 1:
        return {"by": "accessibility_id", "value": desc, "score": 100}
    if rid and id_counts.get(rid, 0) == 1:
        return {"by": "id", "value": rid, "score": 95}
    if text:
        return {"by": "uiautomator",
                "value": f'new UiSelector().textContains("{text}")', "score": 80}
    if rid:
        return {"by": "uiautomator",
                "value": f'new UiSelector().resourceId("{rid}").instance(0)',
                "score": 70}
    return {"by": "xpath", "value": None, "score": 40}


def probe_page(driver, page_name: str, desc: str = "") -> list:
    """采集当前前台页面。driver 为原始 driver（探针是代理层唯一豁免方）。"""
    source = driver.page_source
    root = ET.fromstring(source)

    id_counts, desc_counts, nodes = {}, {}, []
    for node in root.iter():  # 兼容两种格式：uiautomator dump 的 <node> 与控件类名标签
        if node.tag == "hierarchy":
            continue
        attrs = node.attrib
        rid, d = attrs.get("resource-id", ""), attrs.get("content-desc", "")
        if rid:
            id_counts[rid] = id_counts.get(rid, 0) + 1
        if d:
            desc_counts[d] = desc_counts.get(d, 0) + 1
        nodes.append(attrs)

    elements = []
    for attrs in nodes:
        if not (attrs.get("resource-id") or attrs.get("content-desc") or attrs.get("text")):
            continue
        rec = _recommend(attrs, id_counts, desc_counts)
        if rec["by"] == "xpath":
            continue  # 无稳定特征，不推荐
        elements.append({
            "class": attrs.get("class", ""),
            "resource_id": attrs.get("resource-id", ""),
            "content_desc": attrs.get("content-desc", ""),
            "text": attrs.get("text", ""),
            "clickable": attrs.get("clickable", ""),
            "bounds": attrs.get("bounds", ""),
            "recommend": {"by": rec["by"], "value": rec["value"]},
            "score": rec["score"],
        })
    elements.sort(key=lambda e: -e["score"])

    PROBE_DIR.mkdir(parents=True, exist_ok=True)
    dump_yaml(PROBE_DIR / f"{page_name}.yaml",
              {"page": page_name, "desc": desc, "elements": elements})

    lines = [
        f"# {page_name} 元素清单", "",
        f"共 {len(elements)} 个稳定元素（{desc}）", "",
        "| 分数 | 推荐 by | 推荐 value | class | text | clickable |",
        "|---|---|---|---|---|---|",
    ]
    for e in elements:
        lines.append(
            f"| {e['score']} | {e['recommend']['by']} | `{e['recommend']['value']}` "
            f"| {e['class'].split('.')[-1]} | {e['text'][:20]} | {e['clickable']} |")
    (PROBE_DIR / f"{page_name}.md").write_text("\n".join(lines), encoding="utf-8")

    allure.attach(source, name=f"page_source_{page_name}",
                  attachment_type=allure.attachment_type.XML)
    logger.info(f"[probe] {page_name}: 采集 {len(elements)} 个稳定元素 -> {PROBE_DIR}")
    return elements

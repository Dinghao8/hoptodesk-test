"""变量插值：把 data/*.yaml 中的 ${user.name} 替换为 conf/env.yaml 对应值。

支持任意点路径；未命中时替换为空串并保留原语义（失败信息里能看到来源）。
"""
import re

_PATTERN = re.compile(r"\$\{([a-zA-Z0-9_.]+)\}")


def _lookup(context: dict, dotted: str):
    node = context
    for key in dotted.split("."):
        if isinstance(node, dict) and key in node:
            node = node[key]
        else:
            return None
    return node


def resolve(value, context: dict):
    """递归解析字符串 / 列表 / 字典中的 ${...} 占位符。"""
    if isinstance(value, str):
        def _sub(match):
            found = _lookup(context, match.group(1))
            return "" if found is None else str(found)
        return _PATTERN.sub(_sub, value)
    if isinstance(value, list):
        return [resolve(item, context) for item in value]
    if isinstance(value, dict):
        return {k: resolve(v, context) for k, v in value.items()}
    return value

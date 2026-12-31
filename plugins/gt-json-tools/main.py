#!/usr/bin/env python3
"""Custom GT JSON formatting transformations for the Winc gt-json-tools plugin."""

from __future__ import annotations

import json
import re
import sys


class ToolError(Exception):
    """An error that is reported to the user without replacing the text."""


_TRAILING_NEWLINES = re.compile(r"(?:\r?\n)+$")
_MAX_LINE_LENGTH = 150
_KEY_PRIORITY: dict[str, float] = {
    "servers": 11,
    "servers_": 11,
    "commRules": 10,
    "servers_t": 10,
    "servers_d": 10,
    "servers_by": 10,
    "fileVersion": 10,
    "command": 10,
    "if": 9.1,
    "rules": 9,
    "else_rules": 8,
    "localKey": 5,
    "httpKey": 4,
    "servers_test": 0,
}


def _restore_trailing_newlines(output: str, original: str) -> str:
    match = _TRAILING_NEWLINES.search(original)
    if match and not output.endswith(("\n", "\r")):
        return output + match.group(0)
    return output


def _parse_json(text: str) -> object:
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise ToolError(
            f"invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}"
        ) from exc


def _indent(level: int) -> str:
    """生成指定层级的制表符缩进。"""
    return "\t" * level


def _sort_keys(keys: list[str]) -> list[str]:
    """按 GT 业务键优先级降序与字母序排列键名。"""
    return sorted(keys, key=lambda k: (-_KEY_PRIORITY.get(k, 0.0), k.lower(), k))


def _is_scalar_value(value: object) -> bool:
    """判断是否为非 null 的基本标量类型（字符串、数字或布尔）。"""
    return isinstance(value, (str, int, float, bool))


def _is_primitive(value: object) -> bool:
    """判断是否为基本类型（含 null）。"""
    return value is None or isinstance(value, (str, int, float, bool))


def _count_length(value: object, max_len: int) -> int:
    """估算单行格式化后的字符长度，用于判断是否折叠为单行。"""
    if isinstance(value, list):
        length = 2
        for item in value:
            length += _count_length(item, max_len) + 1
            if length > max_len:
                break
        return length
    if isinstance(value, str):
        return len(value) + 2
    if isinstance(value, bool):
        return 4 if value else 5
    if isinstance(value, (int, float)):
        return len(json.dumps(value)) + 2
    if value is None:
        return 0
    if isinstance(value, dict):
        length = 2
        for k, v in value.items():
            length += _count_length(k, max_len) + _count_length(v, max_len) + 2
        return length
    return 0


def _is_single_line(value: object) -> bool:
    """判断节点是否满足单行紧凑排版条件（长度不超过 150）。"""
    if _is_primitive(value):
        return True
    if isinstance(value, list):
        return (
            all(_is_primitive(item) for item in value)
            and _count_length(value, _MAX_LINE_LENGTH) <= _MAX_LINE_LENGTH
        )
    if isinstance(value, dict):
        return (
            all(isinstance(v, str) for v in value.values())
            and _count_length(value, _MAX_LINE_LENGTH) <= _MAX_LINE_LENGTH
        )
    return False


def _format_single_line(value: object) -> str:
    """将基本类型或单行对象/数组序列化为单行紧凑 JSON 文本。"""
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return json.dumps(value)
    if value is None:
        return "null"
    if isinstance(value, list):
        return "[" + ", ".join(_format_single_line(item) for item in value) + "]"
    if isinstance(value, dict):
        keys = _sort_keys(list(value.keys()))
        if not keys:
            return "{}"
        pairs = ",".join(
            f" {json.dumps(k, ensure_ascii=False)}:{_format_single_line(value[k])}"
            for k in keys
        )
        return "{" + pairs + "}"
    return json.dumps(value, ensure_ascii=False)


def _format_array(arr: list[object], level: int) -> str:
    """按单行或制表符缩进格式排版 JSON 数组。"""
    if _is_single_line(arr):
        items = ",".join(_format_single_line(item) for item in arr)
        return f"{_indent(level)}[{items}]"

    formatted_items: list[str] = []
    for item in arr:
        if _is_primitive(item):
            formatted_items.append(f"{_indent(level + 1)}{_format_single_line(item)}")
        elif isinstance(item, list):
            formatted_items.append(_format_array(item, level + 1))
        elif isinstance(item, dict):
            formatted_items.append(_format_dict(item, level + 1))
    body = ",\n".join(formatted_items)
    return f"{_indent(level)}[\n{body}\n{_indent(level)}]"


def _format_rule_list(items: list[object], level: int) -> str:
    """排版 command==if 对象中的 rules 或 else_rules 列表项。"""
    formatted: list[str] = []
    for item in items:
        if _is_single_line(item):
            formatted.append(f"{_indent(level)}{_format_single_line(item)}")
        elif isinstance(item, list):
            formatted.append(_format_array(item, level))
        elif isinstance(item, dict):
            formatted.append(_format_dict(item, level))
    return ",\n".join(formatted)


def _format_dict(dic: dict[str, object], level: int) -> str:
    """按 GT 规则排版 JSON 对象（含 command==if 专属结构）。"""
    if _is_single_line(dic):
        return f"{_indent(level)}{_format_single_line(dic)}"

    is_command_if = dic.get("command") == "if" and dic.get("if") is not None
    if not is_command_if:
        scalar_keys = _sort_keys(
            [k for k, v in dic.items() if _is_scalar_value(v)]
        )
        obj_keys = _sort_keys(
            [k for k, v in dic.items() if not _is_scalar_value(v)]
        )
        lines: list[str] = []
        for k in scalar_keys:
            lines.append(
                f"{_indent(level + 1)}{json.dumps(k, ensure_ascii=False)}:{_format_single_line(dic[k])}"
            )
        for k in obj_keys:
            v = dic[k]
            if _is_single_line(v):
                lines.append(
                    f"{_indent(level + 1)}{json.dumps(k, ensure_ascii=False)}:{_format_single_line(v)}"
                )
            else:
                nested = (
                    _format_array(v, level + 1)
                    if isinstance(v, list)
                    else _format_dict(v, level + 1)
                )
                lines.append(
                    f"{_indent(level + 1)}{json.dumps(k, ensure_ascii=False)}:\n{nested}"
                )
        body = ",\n".join(lines)
        return f"{_indent(level)}{{\n{body}\n{_indent(level)}}}"

    # 针对 command == "if" 对象的专属排版分支
    other_keys = _sort_keys(
        [k for k in dic if k not in ("command", "if", "rules", "else_rules")]
    )
    result = f"{_indent(level)}{{"
    if other_keys:
        for k in other_keys:
            v = dic[k]
            if _is_single_line(v):
                result += (
                    f"\n{_indent(level + 1)}"
                    f"{json.dumps(k, ensure_ascii=False)}:{_format_single_line(v)},"
                )
            else:
                nested = (
                    _format_array(v, level + 2)
                    if isinstance(v, list)
                    else _format_dict(v, level + 2)
                )
                result += (
                    f"\n{_indent(level + 1)}"
                    f"{json.dumps(k, ensure_ascii=False)}:\n{nested},"
                )
        result += f'\n{_indent(level + 1)}"command":"if","if":'
    else:
        result += ' "command":"if","if":'

    result += _format_single_line(dic["if"])

    if "rules" in dic:
        rules = dic["rules"]
        if rules is None:
            result += ', "rules" : null'
        elif isinstance(rules, list):
            if len(rules) == 0:
                result += ', "rules" : [] '
            else:
                result += (
                    ', "rules" : [\n'
                    + _format_rule_list(rules, level + 2)
                    + f"\n{_indent(level + 1)}]"
                )
        else:
            result += ', "rules" : ' + _format_single_line(rules)

    if "else_rules" in dic:
        else_rules = dic["else_rules"]
        if else_rules is None:
            result += f',\n{_indent(level + 1)}"else_rules" : null'
        elif isinstance(else_rules, list):
            if len(else_rules) == 0:
                result += f',\n{_indent(level + 1)}"else_rules" : []'
            else:
                result += (
                    f',\n{_indent(level + 1)}"else_rules" : [\n'
                    + _format_rule_list(else_rules, level + 2)
                    + f"\n{_indent(level + 1)}]"
                )
        else:
            result += f',\n{_indent(level + 1)}"else_rules" : ' + _format_single_line(
                else_rules
            )

    result += f"\n{_indent(level)}}}"
    return result


def gt_json_fmt(text: str) -> str:
    """使用 GT 定制规则格式化 JSON 文本。"""
    parsed = _parse_json(text)
    if isinstance(parsed, list):
        formatted = _format_array(parsed, 0)
    elif isinstance(parsed, dict):
        formatted = _format_dict(parsed, 0)
    else:
        formatted = _format_single_line(parsed)
    return _restore_trailing_newlines(formatted, text)


OPERATIONS = {
    "gtJsonFmt": gt_json_fmt,
}


def _configure_stdio() -> None:
    for stream in (sys.stdin, sys.stdout):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", newline="")


def main(argv: list[str]) -> int:
    _configure_stdio()
    if len(argv) != 2:
        print("textTools: expected one operation name", file=sys.stderr)
        return 2

    operation = OPERATIONS.get(argv[1])
    if operation is None:
        print(f"textTools: unknown operation {argv[1]!r}", file=sys.stderr)
        return 2

    text = sys.stdin.read()
    if text == "":
        return 0

    try:
        result = operation(text)
    except ToolError as exc:
        print(f"textTools: {exc}", file=sys.stderr)
        return 1

    sys.stdout.write(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

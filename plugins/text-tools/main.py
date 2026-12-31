#!/usr/bin/env python3
"""Text transformations for the Winc textTools plugin."""

from __future__ import annotations

import base64
import binascii
import html
import json
import re
import sys
from urllib.parse import quote, unquote_plus
from xml.dom import minidom
from xml.parsers.expat import ExpatError
from xml.sax.saxutils import escape as xml_escape_text
from xml.sax.saxutils import unescape as xml_unescape_text


class ToolError(Exception):
    """An error that is reported to the user without replacing the text."""


_TRAILING_NEWLINES = re.compile(r"(?:\r?\n)+$")
_XML_DECLARATION = re.compile(r"^\s*(<\?xml[^?]*\?>)")
_SERIALIZED_XML_DECLARATION = re.compile(r"^<\?xml[^?]*\?>\s*")
_DEEP_JSON_SUFFIX = "[____STR_OBJ____]"
_GT_MAX_LINE_LENGTH = 150
_GT_KEY_PRIORITY: dict[str, float] = {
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


def base64_encode(text: str) -> str:
    return base64.b64encode(text.encode("utf-8")).decode("ascii")


def base64_decode(text: str) -> str:
    return _decode_base64_text(text, "Base64")


def base64_url_encode(text: str) -> str:
    encoded = base64.urlsafe_b64encode(text.encode("utf-8")).decode("ascii")
    return encoded.rstrip("=")


def base64_url_decode(text: str) -> str:
    return _decode_base64_text(text, "Base64 URL")


def _decode_base64_text(text: str, label: str) -> str:
    cleaned = re.sub(r"\s+", "", text).replace("-", "+").replace("_", "/")
    if not cleaned:
        return ""
    cleaned += "=" * (-len(cleaned) % 4)
    try:
        raw = base64.b64decode(cleaned, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ToolError(f"invalid {label} input ({exc})") from exc
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ToolError(f"{label} data is not valid UTF-8 text") from exc


def url_encode(text: str) -> str:
    return quote(text, safe="")


def url_decode(text: str) -> str:
    try:
        return unquote_plus(text, encoding="utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise ToolError("URL-encoded data is not valid UTF-8 text") from exc


def hex_encode(text: str) -> str:
    return text.encode("utf-8").hex()


def hex_decode(text: str) -> str:
    stripped = re.sub(r"(?i)\\x", "", text)
    tokens = re.split(r"[\s,:;\-_]+", stripped.strip())
    cleaned = "".join(
        token[2:] if token.lower().startswith("0x") else token
        for token in tokens
        if token
    )
    if not cleaned:
        return ""
    if len(cleaned) % 2 != 0:
        raise ToolError("hex input must contain an even number of digits")
    if not re.fullmatch(r"[0-9A-Fa-f]+", cleaned):
        raise ToolError("hex input contains non-hexadecimal characters")
    try:
        raw = bytes.fromhex(cleaned)
    except ValueError as exc:
        raise ToolError(f"invalid hex input ({exc})") from exc
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ToolError("hex data is not valid UTF-8 text") from exc


def html_encode(text: str) -> str:
    return html.escape(text, quote=True)


def html_decode(text: str) -> str:
    return html.unescape(text)


_STRING_ESCAPES = {
    "\\": "\\\\",
    '"': '\\"',
    "\b": "\\b",
    "\f": "\\f",
    "\n": "\\n",
    "\r": "\\r",
    "\t": "\\t",
}
_UNESCAPED_CHARS = {
    "\\": "\\",
    '"': '"',
    "'": "'",
    "/": "/",
    "b": "\b",
    "f": "\f",
    "n": "\n",
    "r": "\r",
    "t": "\t",
    "v": "\v",
    "0": "\0",
}
_HEX_DIGITS = frozenset("0123456789abcdefABCDEF")


def string_escape(text: str) -> str:
    result = []
    for character in text:
        if character in _STRING_ESCAPES:
            result.append(_STRING_ESCAPES[character])
        elif ord(character) < 0x20:
            result.append(f"\\u{ord(character):04x}")
        else:
            result.append(character)
    return "".join(result)


def string_unescape(text: str) -> str:
    result = []
    index = 0
    length = len(text)
    while index < length:
        character = text[index]
        if character != "\\":
            result.append(character)
            index += 1
            continue
        if index + 1 >= length:
            raise ToolError("incomplete escape sequence at the end of the text")
        escape = text[index + 1]
        if escape in _UNESCAPED_CHARS:
            result.append(_UNESCAPED_CHARS[escape])
            index += 2
            continue
        if escape == "u":
            value, index = _read_unicode_escape(text, index)
            result.append(value)
            continue
        if escape == "x":
            if index + 4 > length:
                raise ToolError("incomplete \\xXX escape sequence")
            digits = text[index + 2 : index + 4]
            if any(digit not in _HEX_DIGITS for digit in digits):
                raise ToolError(f"invalid escape sequence \\x{digits}")
            result.append(chr(int(digits, 16)))
            index += 4
            continue
        raise ToolError(f"unknown escape sequence \\{escape}")
    return "".join(result)


def _read_unicode_escape(text: str, index: int) -> tuple[str, int]:
    if index + 6 > len(text):
        raise ToolError("incomplete \\uXXXX escape sequence")
    digits = text[index + 2 : index + 6]
    if any(digit not in _HEX_DIGITS for digit in digits):
        raise ToolError(f"invalid escape sequence \\u{digits}")
    value = int(digits, 16)
    index += 6
    if 0xD800 <= value <= 0xDBFF:
        if not text.startswith("\\u", index) or index + 6 > len(text):
            raise ToolError("unpaired high surrogate in \\u escape sequence")
        low_digits = text[index + 2 : index + 6]
        if any(digit not in _HEX_DIGITS for digit in low_digits):
            raise ToolError(f"invalid escape sequence \\u{low_digits}")
        low = int(low_digits, 16)
        if not 0xDC00 <= low <= 0xDFFF:
            raise ToolError("unpaired high surrogate in \\u escape sequence")
        value = 0x10000 + ((value - 0xD800) << 10) + (low - 0xDC00)
        index += 6
    elif 0xDC00 <= value <= 0xDFFF:
        raise ToolError("unpaired low surrogate in \\u escape sequence")
    return chr(value), index


def json_format(text: str) -> str:
    return _restore_trailing_newlines(
        json.dumps(_parse_json(text), ensure_ascii=False, indent=2), text
    )


def json_minify(text: str) -> str:
    return _restore_trailing_newlines(
        json.dumps(_parse_json(text), ensure_ascii=False, separators=(",", ":")), text
    )


def _parse_json(text: str) -> object:
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise ToolError(
            f"invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}"
        ) from exc


def json_deep_format(text: str) -> str:
    """递归解析 JSON 中的内嵌 JSON 字符串并格式化。"""
    return _restore_trailing_newlines(
        json.dumps(_deep_convert(_parse_json(text)), ensure_ascii=False, indent=2),
        text,
    )


def json_deep_restore(text: str) -> str:
    """将深度格式化展开的 JSON 节点还原为紧凑 JSON 字符串，外层保持缩进格式。"""
    return _restore_trailing_newlines(
        json.dumps(_deep_restore(_parse_json(text)), ensure_ascii=False, indent=2),
        text,
    )


def jwt_decode(text: str) -> str:
    token = text.strip()
    if token.lower().startswith("bearer "):
        token = token[7:].strip()
    parts = token.split(".")
    if len(parts) != 3:
        raise ToolError("invalid JWT: expected three dot-separated segments")
    header = _decode_jwt_json(parts[0], "header")
    payload = _decode_jwt_json(parts[1], "payload")
    output = json.dumps(
        {"header": header, "payload": payload}, ensure_ascii=False, indent=2
    )
    return _restore_trailing_newlines(output, text)


def _decode_jwt_json(segment: str, name: str) -> object:
    cleaned = segment.strip().replace("-", "+").replace("_", "/")
    if not cleaned:
        raise ToolError(f"invalid JWT: empty {name}")
    cleaned += "=" * (-len(cleaned) % 4)
    try:
        raw = base64.b64decode(cleaned, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ToolError(f"invalid JWT {name} encoding ({exc})") from exc
    try:
        decoded = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ToolError(f"JWT {name} is not valid UTF-8 text") from exc
    try:
        return json.loads(decoded)
    except json.JSONDecodeError as exc:
        raise ToolError(f"invalid JSON in JWT {name}: {exc.msg}") from exc


def _parse_nested_json_string(text: str) -> tuple[object, bool]:
    """尝试将字符串解析为 JSON 对象或数组，并递归展开其内部结构。"""
    if text == _DEEP_JSON_SUFFIX:
        return text, False
    stripped = text.lstrip()
    if not stripped.startswith(("{", "[")):
        return text, False
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        return text, False
    if not isinstance(parsed, (dict, list)):
        return text, False
    return _deep_convert(parsed), True


def _deep_convert(value: object) -> object:
    """递归将对象、数组或根字符串中的内嵌 JSON 字符串转换为结构化节点。"""
    if isinstance(value, dict):
        result: dict[str, object] = {}
        for key, element in value.items():
            if isinstance(element, str):
                converted, changed = _parse_nested_json_string(element)
                if changed:
                    result[f"{key}{_DEEP_JSON_SUFFIX}"] = converted
                else:
                    result[key] = element
            else:
                result[key] = _deep_convert(element)
        return result

    if isinstance(value, list):
        result_list: list[object] = []
        for element in value:
            if isinstance(element, str):
                converted, changed = _parse_nested_json_string(element)
                if changed:
                    result_list.append(_DEEP_JSON_SUFFIX)
                    result_list.append(converted)
                else:
                    result_list.append(element)
            else:
                result_list.append(_deep_convert(element))
        return result_list

    if isinstance(value, str):
        converted, _ = _parse_nested_json_string(value)
        return converted

    return value


def _deep_restore(value: object) -> object:
    """递归将带有标记后缀或数组哨兵的节点还原为紧凑 JSON 字符串。"""
    if isinstance(value, list):
        result_list: list[object] = []
        pending_stringify = False
        for element in value:
            if element == _DEEP_JSON_SUFFIX and not pending_stringify:
                pending_stringify = True
                continue
            restored = _deep_restore(element)
            if pending_stringify:
                result_list.append(
                    json.dumps(restored, ensure_ascii=False, separators=(",", ":"))
                )
                pending_stringify = False
            else:
                result_list.append(restored)
        # 保留末尾孤立的标记，避免无意丢失数据
        if pending_stringify:
            result_list.append(_DEEP_JSON_SUFFIX)
        return result_list

    if isinstance(value, dict):
        result_obj: dict[str, object] = {}
        for key, element in value.items():
            restored = _deep_restore(element)
            if key.endswith(_DEEP_JSON_SUFFIX):
                original_key = key[: -len(_DEEP_JSON_SUFFIX)]
                result_obj[original_key] = json.dumps(
                    restored, ensure_ascii=False, separators=(",", ":")
                )
            else:
                result_obj[key] = restored
        return result_obj

    return value


def _gt_indent(level: int) -> str:
    """生成指定层级的制表符缩进。"""
    return "\t" * level


def _gt_sort_keys(keys: list[str]) -> list[str]:
    """按 GT 业务键优先级降序与字母序排列键名。"""
    return sorted(keys, key=lambda k: (-_GT_KEY_PRIORITY.get(k, 0.0), k.lower(), k))


def _gt_is_scalar_value(value: object) -> bool:
    """判断是否为非 null 的基本标量类型（字符串、数字或布尔）。"""
    return isinstance(value, (str, int, float, bool))


def _gt_is_primitive(value: object) -> bool:
    """判断是否为基本类型（含 null）。"""
    return value is None or isinstance(value, (str, int, float, bool))


def _gt_count_length(value: object, max_len: int) -> int:
    """估算单行格式化后的字符长度，用于判断是否折叠为单行。"""
    if isinstance(value, list):
        length = 2
        for item in value:
            length += _gt_count_length(item, max_len) + 1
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
            length += _gt_count_length(k, max_len) + _gt_count_length(v, max_len) + 2
        return length
    return 0


def _gt_is_single_line(value: object) -> bool:
    """判断节点是否满足单行紧凑排版条件（长度不超过 150）。"""
    if _gt_is_primitive(value):
        return True
    if isinstance(value, list):
        return (
            all(_gt_is_primitive(item) for item in value)
            and _gt_count_length(value, _GT_MAX_LINE_LENGTH) <= _GT_MAX_LINE_LENGTH
        )
    if isinstance(value, dict):
        return (
            all(isinstance(v, str) for v in value.values())
            and _gt_count_length(value, _GT_MAX_LINE_LENGTH) <= _GT_MAX_LINE_LENGTH
        )
    return False


def _gt_format_single_line(value: object) -> str:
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
        return "[" + ", ".join(_gt_format_single_line(item) for item in value) + "]"
    if isinstance(value, dict):
        keys = _gt_sort_keys(list(value.keys()))
        if not keys:
            return "{}"
        pairs = ",".join(
            f" {json.dumps(k, ensure_ascii=False)}:{_gt_format_single_line(value[k])}"
            for k in keys
        )
        return "{" + pairs + "}"
    return json.dumps(value, ensure_ascii=False)


def _gt_format_array(arr: list[object], level: int) -> str:
    """按单行或制表符缩进格式排版 JSON 数组。"""
    if _gt_is_single_line(arr):
        items = ",".join(_gt_format_single_line(item) for item in arr)
        return f"{_gt_indent(level)}[{items}]"

    formatted_items: list[str] = []
    for item in arr:
        if _gt_is_primitive(item):
            formatted_items.append(
                f"{_gt_indent(level + 1)}{_gt_format_single_line(item)}"
            )
        elif isinstance(item, list):
            formatted_items.append(_gt_format_array(item, level + 1))
        elif isinstance(item, dict):
            formatted_items.append(_gt_format_dict(item, level + 1))
    body = ",\n".join(formatted_items)
    return f"{_gt_indent(level)}[\n{body}\n{_gt_indent(level)}]"


def _gt_format_rule_list(items: list[object], level: int) -> str:
    """排版 command==if 对象中的 rules 或 else_rules 列表项。"""
    formatted: list[str] = []
    for item in items:
        if _gt_is_single_line(item):
            formatted.append(f"{_gt_indent(level)}{_gt_format_single_line(item)}")
        elif isinstance(item, list):
            formatted.append(_gt_format_array(item, level))
        elif isinstance(item, dict):
            formatted.append(_gt_format_dict(item, level))
    return ",\n".join(formatted)


def _gt_format_dict(dic: dict[str, object], level: int) -> str:
    """按 GT 规则排版 JSON 对象（含 command==if 专属结构）。"""
    if _gt_is_single_line(dic):
        return f"{_gt_indent(level)}{_gt_format_single_line(dic)}"

    is_command_if = dic.get("command") == "if" and dic.get("if") is not None
    if not is_command_if:
        scalar_keys = _gt_sort_keys(
            [k for k, v in dic.items() if _gt_is_scalar_value(v)]
        )
        obj_keys = _gt_sort_keys(
            [k for k, v in dic.items() if not _gt_is_scalar_value(v)]
        )
        lines: list[str] = []
        for k in scalar_keys:
            lines.append(
                f"{_gt_indent(level + 1)}{json.dumps(k, ensure_ascii=False)}:{_gt_format_single_line(dic[k])}"
            )
        for k in obj_keys:
            v = dic[k]
            if _gt_is_single_line(v):
                lines.append(
                    f"{_gt_indent(level + 1)}{json.dumps(k, ensure_ascii=False)}:{_gt_format_single_line(v)}"
                )
            else:
                nested = (
                    _gt_format_array(v, level + 1)
                    if isinstance(v, list)
                    else _gt_format_dict(v, level + 1)
                )
                lines.append(
                    f"{_gt_indent(level + 1)}{json.dumps(k, ensure_ascii=False)}:\n{nested}"
                )
        body = ",\n".join(lines)
        return f"{_gt_indent(level)}{{\n{body}\n{_gt_indent(level)}}}"

    # 针对 command == "if" 对象的专属排版分支
    other_keys = _gt_sort_keys(
        [k for k in dic if k not in ("command", "if", "rules", "else_rules")]
    )
    result = f"{_gt_indent(level)}{{"
    if other_keys:
        for k in other_keys:
            v = dic[k]
            if _gt_is_single_line(v):
                result += (
                    f"\n{_gt_indent(level + 1)}"
                    f"{json.dumps(k, ensure_ascii=False)}:{_gt_format_single_line(v)},"
                )
            else:
                nested = (
                    _gt_format_array(v, level + 2)
                    if isinstance(v, list)
                    else _gt_format_dict(v, level + 2)
                )
                result += (
                    f"\n{_gt_indent(level + 1)}"
                    f"{json.dumps(k, ensure_ascii=False)}:\n{nested},"
                )
        result += f'\n{_gt_indent(level + 1)}"command":"if","if":'
    else:
        result += ' "command":"if","if":'

    result += _gt_format_single_line(dic["if"])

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
                    + _gt_format_rule_list(rules, level + 2)
                    + f"\n{_gt_indent(level + 1)}]"
                )
        else:
            result += ', "rules" : ' + _gt_format_single_line(rules)

    if "else_rules" in dic:
        else_rules = dic["else_rules"]
        if else_rules is None:
            result += f',\n{_gt_indent(level + 1)}"else_rules" : null'
        elif isinstance(else_rules, list):
            if len(else_rules) == 0:
                result += f',\n{_gt_indent(level + 1)}"else_rules" : []'
            else:
                result += (
                    f',\n{_gt_indent(level + 1)}"else_rules" : [\n'
                    + _gt_format_rule_list(else_rules, level + 2)
                    + f"\n{_gt_indent(level + 1)}]"
                )
        else:
            result += f',\n{_gt_indent(level + 1)}"else_rules" : ' + _gt_format_single_line(
                else_rules
            )

    result += f"\n{_gt_indent(level)}}}"
    return result


def gt_json_fmt(text: str) -> str:
    """使用 GT 定制规则格式化 JSON 文本。"""
    parsed = _parse_json(text)
    if isinstance(parsed, list):
        formatted = _gt_format_array(parsed, 0)
    elif isinstance(parsed, dict):
        formatted = _gt_format_dict(parsed, 0)
    else:
        formatted = _gt_format_single_line(parsed)
    return _restore_trailing_newlines(formatted, text)


def xml_format(text: str) -> str:
    doc = _parse_xml(text)
    for child in doc.childNodes:
        if child.nodeType == child.ELEMENT_NODE:
            _indent_element(doc, child, 0)
    return _restore_trailing_newlines(_xml_body(doc, text), text)


def xml_minify(text: str) -> str:
    doc = _parse_xml(text)
    _minify_node(doc)
    return _restore_trailing_newlines(_xml_body(doc, text), text)


def xml_escape(text: str) -> str:
    return xml_escape_text(text, {'"': "&quot;", "'": "&apos;"})


def xml_unescape(text: str) -> str:
    return xml_unescape_text(text, {"&quot;": '"', "&apos;": "'"})


def _parse_xml(text: str) -> minidom.Document:
    try:
        return minidom.parseString(text)
    except ExpatError as exc:
        raise ToolError(f"invalid XML ({exc})") from exc


def _has_text_content(element: minidom.Element) -> bool:
    for child in element.childNodes:
        if child.nodeType in (
            child.CDATA_SECTION_NODE,
            child.ENTITY_REFERENCE_NODE,
        ):
            return True
        if child.nodeType == child.TEXT_NODE and child.data.strip():
            return True
    return False


def _indent_element(
    doc: minidom.Document, element: minidom.Element, level: int
) -> None:
    if _has_text_content(element):
        return

    for child in list(element.childNodes):
        if child.nodeType == child.TEXT_NODE and not child.data.strip():
            element.removeChild(child)

    children = list(element.childNodes)
    if not children:
        return

    indent = "  "
    for child in children:
        if child.nodeType in (
            child.ELEMENT_NODE,
            child.COMMENT_NODE,
            child.PROCESSING_INSTRUCTION_NODE,
        ):
            element.insertBefore(
                doc.createTextNode("\n" + indent * (level + 1)), child
            )
    element.appendChild(doc.createTextNode("\n" + indent * level))

    for child in children:
        if child.nodeType == child.ELEMENT_NODE:
            _indent_element(doc, child, level + 1)


def _minify_node(node: minidom.Node) -> None:
    if node.nodeType == node.DOCUMENT_NODE:
        remove_whitespace = True
    else:
        remove_whitespace = any(
            child.nodeType
            in (
                child.ELEMENT_NODE,
                child.COMMENT_NODE,
                child.PROCESSING_INSTRUCTION_NODE,
            )
            for child in node.childNodes
        )

    if remove_whitespace:
        for child in list(node.childNodes):
            if child.nodeType == child.TEXT_NODE and not child.data.strip():
                node.removeChild(child)

    for child in list(node.childNodes):
        if child.nodeType == child.ELEMENT_NODE:
            _minify_node(child)


def _xml_body(doc: minidom.Document, original: str) -> str:
    serialized = doc.toxml()
    match = _SERIALIZED_XML_DECLARATION.match(serialized)
    body = serialized[match.end() :] if match else serialized
    body = body.strip()

    declaration = _XML_DECLARATION.match(original)
    if declaration:
        return f"{declaration.group(1)}\n{body}"
    return body


OPERATIONS = {
    "base64Encode": base64_encode,
    "base64Decode": base64_decode,
    "base64UrlEncode": base64_url_encode,
    "base64UrlDecode": base64_url_decode,
    "urlencode": url_encode,
    "urldecode": url_decode,
    "hexEncode": hex_encode,
    "hexDecode": hex_decode,
    "htmlEncode": html_encode,
    "htmlDecode": html_decode,
    "jwtDecode": jwt_decode,
    "stringEscape": string_escape,
    "stringUnescape": string_unescape,
    "jsonformat": json_format,
    "jsonminify": json_minify,
    "jsondeepformat": json_deep_format,
    "jsondeeprestore": json_deep_restore,
    "gtJsonFmt": gt_json_fmt,
    "xmlformat": xml_format,
    "xmlminify": xml_minify,
    "xmlescape": xml_escape,
    "xmlunescape": xml_unescape,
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

from __future__ import annotations

import importlib.util
import json
import pathlib
import re
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
PLUGIN_DIR = ROOT / "plugins" / "text-tools"
MAIN_PATH = PLUGIN_DIR / "main.py"
MANIFEST_PATH = PLUGIN_DIR / "plugin.json"
SNIPPET_PATH = PLUGIN_DIR / "snippet.json"


def load_main():
    spec = importlib.util.spec_from_file_location("text_tools_main", MAIN_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


main = load_main()


class Base64Tests(unittest.TestCase):
    def test_round_trip(self):
        text = "hello 世界\n"
        self.assertEqual(main.base64_decode(main.base64_encode(text)), text)

    def test_decode_accepts_url_safe_and_whitespace(self):
        self.assertEqual(main.base64_decode("Pz8-"), "??>")
        self.assertEqual(main.base64_decode("Pz8_"), "???")
        self.assertEqual(main.base64_decode("aGVs\nbG8g5LiW 55WM"), "hello 世界")

    def test_decode_adds_missing_padding(self):
        self.assertEqual(main.base64_decode("YQ"), "a")

    def test_decode_rejects_invalid_input(self):
        with self.assertRaises(main.ToolError):
            main.base64_decode("not base64!!")
        with self.assertRaises(main.ToolError):
            main.base64_decode("/w==")


class Base64UrlTests(unittest.TestCase):
    def test_encode_is_url_safe_without_padding(self):
        self.assertEqual(main.base64_url_encode("hello 世界"), "aGVsbG8g5LiW55WM")
        self.assertEqual(main.base64_url_encode("???"), "Pz8_")
        self.assertEqual(main.base64_url_encode("??>"), "Pz8-")

    def test_round_trip_and_standard_input(self):
        text = "hello 世界\n"
        encoded = main.base64_url_encode(text)
        self.assertEqual(main.base64_url_decode(encoded), text)
        self.assertEqual(main.base64_url_decode(main.base64_encode(text)), text)

    def test_decode_rejects_invalid_input(self):
        with self.assertRaises(main.ToolError):
            main.base64_url_decode("not base64!!")


class UrlTests(unittest.TestCase):
    def test_round_trip(self):
        text = "a b&c=中文/?#"
        encoded = main.url_encode(text)
        self.assertEqual(
            encoded, "a%20b%26c%3D%E4%B8%AD%E6%96%87%2F%3F%23"
        )
        self.assertEqual(main.url_decode(encoded), text)

    def test_decode_also_accepts_plus_as_space(self):
        self.assertEqual(main.url_decode("a+b%20c"), "a b c")

    def test_decode_rejects_invalid_utf8(self):
        with self.assertRaises(main.ToolError):
            main.url_decode("%E4%B8")


class HexTests(unittest.TestCase):
    def test_round_trip(self):
        text = "hello 世界"
        encoded = main.hex_encode(text)
        self.assertEqual(encoded, "68656c6c6f20e4b896e7958c")
        self.assertEqual(main.hex_decode(encoded), text)

    def test_decode_accepts_common_formats(self):
        self.assertEqual(main.hex_decode("68 65 6c 6C 6f"), "hello")
        self.assertEqual(main.hex_decode("0x68 0x65"), "he")
        self.assertEqual(main.hex_decode("\\x68\\x65"), "he")
        self.assertEqual(main.hex_decode("68:65-6c6c6f"), "hello")

    def test_decode_rejects_invalid_input(self):
        for text in ("68 6", "zz", "ff"):
            with self.subTest(text=text), self.assertRaises(main.ToolError):
                main.hex_decode(text)


class HtmlTests(unittest.TestCase):
    def test_escape_and_unescape(self):
        text = '<p title="x">a & b \'c\'</p>'
        escaped = main.html_encode(text)
        self.assertEqual(
            escaped,
            "&lt;p title=&quot;x&quot;&gt;a &amp; b &#x27;c&#x27;&lt;/p&gt;",
        )
        self.assertEqual(main.html_decode(escaped), text)

    def test_decode_named_and_numeric_entities(self):
        self.assertEqual(
            main.html_decode("&lt;b&gt;&nbsp;&#169;&#x1F600;&lt;/b&gt;"),
            "<b>\u00a0©😀</b>",
        )


class StringEscapeTests(unittest.TestCase):
    def test_round_trip(self):
        text = 'a\\b"c\n\r\t\b\f\x01 中文'
        escaped = main.string_escape(text)
        self.assertEqual(escaped, 'a\\\\b\\"c\\n\\r\\t\\b\\f\\u0001 中文')
        self.assertEqual(main.string_unescape(escaped), text)

    def test_unescape_unicode_escapes_and_surrogates(self):
        self.assertEqual(main.string_unescape("\\u4e2d\\u6587"), "中文")
        self.assertEqual(main.string_unescape("\\ud83d\\ude00"), "😀")
        self.assertEqual(main.string_unescape("\\x41\\/\\'"), "A/'")

    def test_unescape_rejects_invalid_escapes(self):
        for text in ("abc\\", "\\q", "\\u12", "\\u12xz", "\\ud83d", "\\ude00"):
            with self.subTest(text=text), self.assertRaises(main.ToolError):
                main.string_unescape(text)


class JsonTests(unittest.TestCase):
    def test_format_preserves_order_unicode_and_trailing_newline(self):
        source = '{"name":"中文","items":[1,true]}\r\n'
        expected = (
            '{\n  "name": "中文",\n  "items": [\n    1,\n    true\n  ]\n}\r\n'
        )
        self.assertEqual(main.json_format(source), expected)

    def test_minify(self):
        source = '{\n  "a": 1,\n  "b": [true]\n}'
        self.assertEqual(main.json_minify(source), '{"a":1,"b":[true]}')

    def test_rejects_invalid_json(self):
        with self.assertRaises(main.ToolError):
            main.json_format("{bad")

    def test_deep_format_and_restore_nested_objects(self):
        inner_b = json.dumps({"key": "a string "}, separators=(",", ":"))
        inner_c = json.dumps(
            {"key": "a string ", "b": inner_b}, separators=(",", ":")
        )
        source = json.dumps(
            {
                "key": "a string ",
                "b": inner_b,
                "c": inner_c,
                "d": {"a": {"a": inner_c}},
                "zh": "中文",
            },
            ensure_ascii=False,
            indent=2,
        )
        deep = main.json_deep_format(source)
        parsed = json.loads(deep)
        self.assertNotIn("b", parsed)
        self.assertEqual(parsed["b[____STR_OBJ____]"], {"key": "a string "})
        self.assertEqual(
            parsed["d"]["a"]["a[____STR_OBJ____]"]["b[____STR_OBJ____]"],
            {"key": "a string "},
        )
        self.assertEqual(main.json_deep_format(deep), deep)
        self.assertEqual(main.json_deep_restore(deep), source)

    def test_deep_format_and_restore_arrays_and_edge_cases(self):
        source = json.dumps(
            {
                "nullVal": None,
                "boolVal": True,
                "numVal": 42.5,
                "emptyObj": {},
                "emptyArr": [],
                "invalid1": "{not json}",
                "invalid2": "[abc]",
                "mid[____STR_OBJ____]key": "keep",
                "arr": [
                    1,
                    None,
                    json.dumps(
                        {"x": "中文\n换行"}, ensure_ascii=False, separators=(",", ":")
                    ),
                    json.dumps(
                        [
                            json.dumps({"inner": [1, 2]}, separators=(",", ":")),
                            {"nested": json.dumps({"k": "v"}, separators=(",", ":"))},
                            None,
                        ],
                        separators=(",", ":"),
                    ),
                    "plain",
                ],
            },
            ensure_ascii=False,
            indent=2,
        ) + "\r\n"
        deep = main.json_deep_format(source)
        self.assertTrue(deep.endswith("\r\n"))
        parsed = json.loads(deep)
        self.assertEqual(parsed["arr"][2], "[____STR_OBJ____]")
        self.assertEqual(parsed["arr"][3], {"x": "中文\n换行"})
        self.assertEqual(parsed["arr"][4], "[____STR_OBJ____]")
        self.assertEqual(parsed["arr"][5][0], "[____STR_OBJ____]")
        self.assertEqual(parsed["arr"][5][1], {"inner": [1, 2]})
        self.assertEqual(parsed["arr"][5][2], {"nested[____STR_OBJ____]": {"k": "v"}})
        self.assertIsNone(parsed["arr"][5][3])
        self.assertEqual(main.json_deep_restore(deep), source)

        # 根字符串与孤立标记边界处理
        root_str = json.dumps(json.dumps({"a": 1}, separators=(",", ":")))
        self.assertEqual(json.loads(main.json_deep_format(root_str)), {"a": 1})
        dangling = json.dumps(["[____STR_OBJ____]"])
        self.assertEqual(
            json.loads(main.json_deep_restore(dangling)), ["[____STR_OBJ____]"]
        )

    def test_deep_format_and_restore_reject_invalid_json(self):
        for fn in (main.json_deep_format, main.json_deep_restore):
            with self.assertRaises(main.ToolError):
                fn("{bad")


class GtJsonFmtTests(unittest.TestCase):
    def test_key_priority_and_scalar_before_object_ordering(self):
        source = json.dumps(
            {
                "z_extra": "last",
                "httpKey": "h",
                "localKey": "l",
                "servers_test": {"a": "1"},
                "servers": {"url": "https://example.com", "name": "prod"},
                "commRules": [
                    {"command": "var_to_var", "in": "a", "out": "b"},
                    {"command": "debug", "in": "c"},
                ],
                "fileVersion": "1.0",
            }
        )
        formatted = main.gt_json_fmt(source)
        self.assertEqual(json.loads(formatted), json.loads(source))
        file_ver_idx = formatted.index('"fileVersion"')
        local_idx = formatted.index('"localKey"')
        http_idx = formatted.index('"httpKey"')
        extra_idx = formatted.index('"z_extra"')
        servers_idx = formatted.index('"servers"')
        comm_idx = formatted.index('"commRules"')
        test_idx = formatted.index('"servers_test"')
        self.assertTrue(
            file_ver_idx < local_idx < http_idx < extra_idx < servers_idx < comm_idx < test_idx
        )

    def test_single_line_compaction_and_length_threshold(self):
        short_obj = '{"out":"b","in":"a","command":"var_to_var"}'
        self.assertEqual(
            main.gt_json_fmt(short_obj),
            '{ "command":"var_to_var", "in":"a", "out":"b"}',
        )

        long_val = "x" * 140
        long_obj = json.dumps({"command": "var_to_var", "in": long_val})
        long_out = main.gt_json_fmt(long_obj)
        self.assertIn("\n\t", long_out)
        self.assertEqual(json.loads(long_out), json.loads(long_obj))

        short_arr = '[1, "two", true, null]'
        self.assertEqual(main.gt_json_fmt(short_arr), '[1,"two",true,null]')

    def test_command_if_formatting(self):
        source = json.dumps(
            {
                "comment": "check",
                "command": "if",
                "if": ["obj1", "=", "@obj2"],
                "rules": [
                    {"command": "var_to_var", "in": "a", "out": "b"},
                    {
                        "command": "if",
                        "if": ["x", "=", "@1"],
                        "rules": [],
                        "else_rules": [],
                    },
                ],
                "else_rules": [{"command": "debug", "in": "err"}],
            }
        )
        formatted = main.gt_json_fmt(source)
        self.assertEqual(json.loads(formatted), json.loads(source))
        self.assertIn('"command":"if","if":["obj1", "=", "@obj2"], "rules" : [', formatted)
        self.assertIn(
            '"command":"if","if":["x", "=", "@1"], "rules" : [] ,\n\t\t\t"else_rules" : []',
            formatted,
        )
        self.assertIn('"else_rules" : [', formatted)

    def test_multiline_array_preserves_null_and_escapes(self):
        long_str = '中文"引号\\\n换行' + ("a" * 145)
        source = json.dumps([None, long_str, {"k": "v"}], ensure_ascii=False)
        formatted = main.gt_json_fmt(source)
        self.assertIn("\n\tnull,\n", formatted)
        self.assertEqual(json.loads(formatted), json.loads(source))

    def test_root_primitives_empty_containers_and_trailing_newlines(self):
        self.assertEqual(main.gt_json_fmt("{}"), "{}")
        self.assertEqual(main.gt_json_fmt("[]"), "[]")
        self.assertEqual(main.gt_json_fmt('"hello"'), '"hello"')
        self.assertEqual(main.gt_json_fmt("42"), "42")
        self.assertEqual(main.gt_json_fmt("true"), "true")
        self.assertEqual(main.gt_json_fmt("null"), "null")
        self.assertEqual(main.gt_json_fmt('{"a":"1"}\r\n'), '{ "a":"1"}\r\n')

    def test_rejects_invalid_json(self):
        with self.assertRaises(main.ToolError):
            main.gt_json_fmt("{bad")


class JwtTests(unittest.TestCase):
    TOKEN = (
        "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9."
        "eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiaWF0IjoxNTE2MjM5MDIyfQ."
        "SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c"
    )

    def test_decode_pretty_prints_header_and_payload(self):
        decoded = main.jwt_decode(self.TOKEN)
        parsed = json.loads(decoded)
        self.assertEqual(parsed["header"], {"alg": "HS256", "typ": "JWT"})
        self.assertEqual(parsed["payload"]["name"], "John Doe")
        self.assertIn('\n  "header": {', decoded)

    def test_accepts_bearer_prefix_and_preserves_trailing_newline(self):
        decoded = main.jwt_decode(f"Bearer {self.TOKEN}\n")
        self.assertTrue(decoded.endswith("\n"))
        self.assertEqual(json.loads(decoded)["payload"]["sub"], "1234567890")

    def test_payload_with_unicode(self):
        header = main.base64_url_encode('{"alg":"none"}')
        payload = main.base64_url_encode('{"name":"中文"}')
        decoded = json.loads(main.jwt_decode(f"{header}.{payload}."))
        self.assertEqual(decoded["payload"], {"name": "中文"})

    def test_rejects_invalid_tokens(self):
        for token in ("a.b", "a.b.c", "!!!.e30.", "e30.!!!."):
            with self.subTest(token=token), self.assertRaises(main.ToolError):
                main.jwt_decode(token)


class XmlTests(unittest.TestCase):
    def test_format(self):
        source = '<root><a>1</a><b x="y">中文</b></root>'
        expected = '<root>\n  <a>1</a>\n  <b x="y">中文</b>\n</root>'
        self.assertEqual(main.xml_format(source), expected)

    def test_format_preserves_declaration_comments_cdata_and_newline(self):
        source = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            "<root><!-- c --><a><![CDATA[ x  y ]]></a></root>\n"
        )
        expected = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            "<root>\n"
            "  <!-- c -->\n"
            "  <a><![CDATA[ x  y ]]></a>\n"
            "</root>\n"
        )
        self.assertEqual(main.xml_format(source), expected)

    def test_format_preserves_mixed_content(self):
        source = "<p>hello <b>bold</b> world</p>"
        self.assertEqual(main.xml_format(source), source)

    def test_minify(self):
        source = "<root>\n  <a> 1 </a>\n  <!-- c -->\n</root>\n"
        expected = "<root><a> 1 </a><!-- c --></root>\n"
        self.assertEqual(main.xml_minify(source), expected)

    def test_escape_round_trip(self):
        text = '<a href="x">&\'</a>'
        escaped = main.xml_escape(text)
        self.assertEqual(
            escaped,
            "&lt;a href=&quot;x&quot;&gt;&amp;&apos;&lt;/a&gt;",
        )
        self.assertEqual(main.xml_unescape(escaped), text)

    def test_rejects_invalid_xml(self):
        with self.assertRaises(main.ToolError):
            main.xml_format("<root><a></root>")


class CliTests(unittest.TestCase):
    def run_cli(self, operation: str, text: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(MAIN_PATH), operation],
            input=text.encode("utf-8"),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )

    def test_cli_round_trip(self):
        encoded = self.run_cli("base64Encode", "hello 世界")
        self.assertEqual(encoded.returncode, 0)
        self.assertEqual(encoded.stdout.decode("utf-8"), "aGVsbG8g5LiW55WM")

        decoded = self.run_cli("base64Decode", "aGVsbG8g5LiW55WM")
        self.assertEqual(decoded.returncode, 0)
        self.assertEqual(decoded.stdout.decode("utf-8"), "hello 世界")

    def test_empty_selection_is_noop(self):
        for operation in (
            "jsonformat",
            "jsondeepformat",
            "jsondeeprestore",
            "gtJsonFmt",
            "xmlformat",
            "base64Decode",
            "base64UrlDecode",
            "hexDecode",
            "jwtDecode",
            "stringUnescape",
        ):
            result = self.run_cli(operation, "")
            self.assertEqual(result.returncode, 0)
            self.assertEqual(result.stdout, b"")

    def test_errors_do_not_write_output(self):
        cases = (
            ("jsonformat", "{bad"),
            ("jsondeepformat", "{bad"),
            ("jsondeeprestore", "{bad"),
            ("gtJsonFmt", "{bad"),
            ("xmlformat", "<a>"),
            ("base64Decode", "!!"),
            ("base64UrlDecode", "!!"),
            ("hexDecode", "zz"),
            ("urldecode", "%E4%B8"),
            ("jwtDecode", "a.b"),
            ("stringUnescape", "\\q"),
        )
        for operation, text in cases:
            with self.subTest(operation=operation):
                result = self.run_cli(operation, text)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, b"")
                self.assertIn(b"textTools:", result.stderr)

    def test_unknown_operation(self):
        result = self.run_cli("nope", "x")
        self.assertEqual(result.returncode, 2)


SAMPLE_COMMANDS = {
    "base64-encode": ("hello 世界", "aGVsbG8g5LiW55WM"),
    "base64-decode": ("aGVsbG8g5LiW55WM", "hello 世界"),
    "base64url-encode": ("hello 世界", "aGVsbG8g5LiW55WM"),
    "base64url-decode": ("aGVsbG8g5LiW55WM", "hello 世界"),
    "url-encode": ("a b&c", "a%20b%26c"),
    "url-decode": ("a+b%26c", "a b&c"),
    "hex-encode": ("hello 世界", "68656c6c6f20e4b896e7958c"),
    "hex-decode": ("68656c6c6f20e4b896e7958c", "hello 世界"),
    "html-encode": ("<a>", "&lt;a&gt;"),
    "html-decode": ("&lt;a&gt;", "<a>"),
    "jwt-decode": (
        "eyJhbGciOiJub25lIn0.eyJhIjoxfQ.",
        '{\n  "header": {\n    "alg": "none"\n  },\n  "payload": {\n    "a": 1\n  }\n}',
    ),
    "json-format": ('{"a":1}', '{\n  "a": 1\n}'),
    "json-minify": ('{"a": 1}', '{"a":1}'),
    "json-deep-format": (
        '{"a":"{\\"b\\":1}"}',
        '{\n  "a[____STR_OBJ____]": {\n    "b": 1\n  }\n}',
    ),
    "json-deep-restore": (
        '{"a[____STR_OBJ____]":{"b":1}}',
        '{\n  "a": "{\\"b\\":1}"\n}',
    ),
    "json-gt-format": (
        '{"in":"a","command":"debug"}',
        '{ "command":"debug", "in":"a"}',
    ),
    "xml-format": ("<root><a>1</a></root>", "<root>\n  <a>1</a>\n</root>"),
    "xml-minify": ("<root>\n  <a>1</a>\n</root>", "<root><a>1</a></root>"),
    "xml-escape": ("<a>", "&lt;a&gt;"),
    "xml-unescape": ("&lt;a&gt;", "<a>"),
    "string-escape": ("a\nb", "a\\nb"),
    "string-unescape": ("a\\nb", "a\nb"),
}


class ManifestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest_text = MANIFEST_PATH.read_text(encoding="utf-8")
        cls.manifest = json.loads(cls.manifest_text)
        cls.commands = cls.manifest["contributes"]["commands"]

    def test_registry_identity_and_license(self):
        self.assertEqual(self.manifest["id"], "joyangs-cn.text-tools")
        self.assertEqual(self.manifest["license"], "MIT")
        self.assertEqual(self.manifest["version"], "0.1.0")
        self.assertEqual(self.manifest["type"], "declarative")

    def test_commands_use_selection_and_keep_it_selected(self):
        ids = [command["id"] for command in self.commands]
        self.assertEqual(set(ids), set(SAMPLE_COMMANDS))
        self.assertEqual(len(ids), len(set(ids)))
        for command in self.commands:
            with self.subTest(command=command["id"]):
                self.assertEqual(command["in"], "background")
                self.assertFalse(command["shell"])
                self.assertEqual(command["stdin"], "selection")
                self.assertEqual(command["output"], "replaceSelectionAndKeep")

    def test_every_command_runs(self):
        for command in self.commands:
            source, expected = SAMPLE_COMMANDS[command["id"]]
            args = [
                arg.replace("${plugin:dir}", str(PLUGIN_DIR))
                for arg in command["args"]
            ]
            with self.subTest(command=command["id"]):
                result = subprocess.run(
                    [sys.executable, *args],
                    input=source.encode("utf-8"),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    cwd=PLUGIN_DIR,
                    check=False,
                )
                self.assertEqual(
                    result.returncode,
                    0,
                    result.stderr.decode("utf-8", "replace"),
                )
                self.assertEqual(result.stdout.decode("utf-8"), expected)

    def test_locale_keys_cover_manifest_references(self):
        references = set(re.findall(r"%([A-Za-z][A-Za-z0-9._-]*)%", self.manifest_text))
        self.assertIn("plugin.name", references)
        self.assertIn("plugin.description", references)
        for locale in ("en-US", "zh-CN"):
            table = json.loads(
                (PLUGIN_DIR / "locales" / f"{locale}.json").read_text(encoding="utf-8")
            )
            self.assertTrue(references <= set(table), locale)

    def test_snippets_manifest_and_file_valid(self):
        snippets_cfg = self.manifest["contributes"]["snippets"]
        self.assertEqual(snippets_cfg, [{"language": "json", "path": "snippet.json"}])
        for entry in snippets_cfg:
            self.assertFalse(entry["path"].startswith(("./", "/", "..")))

        snippets = json.loads(SNIPPET_PATH.read_text(encoding="utf-8"))
        self.assertEqual(len(snippets), 34)
        for name, item in snippets.items():
            with self.subTest(snippet=name):
                self.assertIn("prefix", item)
                self.assertTrue(item["prefix"])
                self.assertIn("body", item)
                self.assertTrue(item["body"])


if __name__ == "__main__":
    unittest.main()

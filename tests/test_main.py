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


class UrlTests(unittest.TestCase):
    def test_round_trip(self):
        text = "a b&c=中文/?#"
        encoded = main.url_encode(text)
        self.assertEqual(
            encoded, "a+b%26c%3D%E4%B8%AD%E6%96%87%2F%3F%23"
        )
        self.assertEqual(main.url_decode(encoded), text)

    def test_decode_rejects_invalid_utf8(self):
        with self.assertRaises(main.ToolError):
            main.url_decode("%E4%B8")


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
        for operation in ("jsonformat", "xmlformat", "base64Decode"):
            result = self.run_cli(operation, "")
            self.assertEqual(result.returncode, 0)
            self.assertEqual(result.stdout, b"")

    def test_errors_do_not_write_output(self):
        cases = (
            ("jsonformat", "{bad"),
            ("xmlformat", "<a>"),
            ("base64Decode", "!!"),
            ("urldecode", "%E4%B8"),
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
    "url-encode": ("a b&c", "a+b%26c"),
    "url-decode": ("a+b%26c", "a b&c"),
    "json-format": ('{"a":1}', '{\n  "a": 1\n}'),
    "json-minify": ('{"a": 1}', '{"a":1}'),
    "xml-format": ("<root><a>1</a></root>", "<root>\n  <a>1</a>\n</root>"),
    "xml-minify": ("<root>\n  <a>1</a>\n</root>", "<root><a>1</a></root>"),
    "xml-escape": ("<a>", "&lt;a&gt;"),
    "xml-unescape": ("&lt;a&gt;", "<a>"),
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


if __name__ == "__main__":
    unittest.main()

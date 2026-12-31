from __future__ import annotations

import importlib.util
import json
import pathlib
import re
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
PLUGIN_DIR = ROOT / "plugins" / "gt-json-tools"
MAIN_PATH = PLUGIN_DIR / "main.py"
MANIFEST_PATH = PLUGIN_DIR / "plugin.json"
SNIPPET_PATH = PLUGIN_DIR / "snippet.json"


def load_main():
    spec = importlib.util.spec_from_file_location("gt_json_tools_main", MAIN_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


main = load_main()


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
        # 验证标量键排在前面且按优先级排序
        file_ver_idx = formatted.index('"fileVersion"')
        local_idx = formatted.index('"localKey"')
        http_idx = formatted.index('"httpKey"')
        extra_idx = formatted.index('"z_extra"')
        servers_idx = formatted.index('"servers"')
        comm_idx = formatted.index('"commRules"')
        test_idx = formatted.index('"servers_test"')
        self.assertTrue(file_ver_idx < local_idx < http_idx < extra_idx < servers_idx < comm_idx < test_idx)

    def test_single_line_compaction_and_length_threshold(self):
        short_obj = '{"out":"b","in":"a","command":"var_to_var"}'
        self.assertEqual(
            main.gt_json_fmt(short_obj),
            '{ "command":"var_to_var", "in":"a", "out":"b"}',
        )

        # 超过 150 字符的纯字符串对象应展开为多行并使用制表符缩进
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
        self.assertIn('"command":"if","if":["x", "=", "@1"], "rules" : [] ,\n\t\t\t"else_rules" : []', formatted)
        self.assertIn('"else_rules" : [', formatted)

    def test_multiline_array_preserves_null_and_escapes(self):
        long_str = "中文\"引号\\\n换行" + ("a" * 145)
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
        self.assertEqual(
            main.gt_json_fmt('{"a":"1"}\r\n'),
            '{ "a":"1"}\r\n',
        )

    def test_rejects_invalid_json(self):
        with self.assertRaises(main.ToolError):
            main.gt_json_fmt("{bad")


class GtJsonCliTests(unittest.TestCase):
    def run_cli(self, operation: str, text: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(MAIN_PATH), operation],
            input=text.encode("utf-8"),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )

    def test_cli_valid(self):
        res = self.run_cli("gtJsonFmt", '{"in":"a","command":"debug"}')
        self.assertEqual(res.returncode, 0)
        self.assertEqual(res.stdout.decode("utf-8"), '{ "command":"debug", "in":"a"}')

    def test_empty_selection_is_noop(self):
        res = self.run_cli("gtJsonFmt", "")
        self.assertEqual(res.returncode, 0)
        self.assertEqual(res.stdout, b"")

    def test_invalid_json_writes_stderr_only(self):
        res = self.run_cli("gtJsonFmt", "{bad")
        self.assertEqual(res.returncode, 1)
        self.assertEqual(res.stdout, b"")
        self.assertIn(b"textTools:", res.stderr)

    def test_unknown_operation(self):
        res = self.run_cli("nope", "x")
        self.assertEqual(res.returncode, 2)


class GtJsonManifestAndSnippetsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest_text = MANIFEST_PATH.read_text(encoding="utf-8")
        cls.manifest = json.loads(cls.manifest_text)

    def test_manifest_and_locales(self):
        self.assertEqual(self.manifest["manifestVersion"], 1)
        self.assertEqual(self.manifest["type"], "declarative")
        self.assertEqual(self.manifest["id"], "lorem3.gt-json-tools")
        self.assertEqual(self.manifest["license"], "MIT")

        commands = self.manifest["contributes"]["commands"]
        self.assertEqual(len(commands), 1)
        cmd = commands[0]
        self.assertEqual(cmd["id"], "json-gt-format")
        self.assertEqual(cmd["args"], ["${plugin:dir}/main.py", "gtJsonFmt"])
        self.assertFalse(cmd["shell"])
        self.assertEqual(cmd["stdin"], "selection")
        self.assertEqual(cmd["output"], "replaceSelectionAndKeep")

        snippets = self.manifest["contributes"]["snippets"]
        self.assertEqual(snippets, [{"language": "json", "path": "snippet.json"}])
        for entry in snippets:
            self.assertFalse(entry["path"].startswith(("./", "/", "..")))

        refs = set(re.findall(r"%([A-Za-z][A-Za-z0-9._-]*)%", self.manifest_text))
        for locale in ("en-US", "zh-CN"):
            table = json.loads(
                (PLUGIN_DIR / "locales" / f"{locale}.json").read_text(encoding="utf-8")
            )
            self.assertTrue(refs <= set(table), locale)

    def test_snippets_file_valid(self):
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

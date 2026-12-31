#!/usr/bin/env python3
"""Validate the textTools plugin against Winc Registry requirements."""

from __future__ import annotations

import importlib.util
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
PLUGIN_DIR = ROOT / "plugins" / "text-tools"
MANIFEST_PATH = PLUGIN_DIR / "plugin.json"

SEMVER_BODY = (
    r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)"
    r"(?:-(?:0|[1-9][0-9]*|[0-9]*[A-Za-z-][0-9A-Za-z-]*)"
    r"(?:\.(?:0|[1-9][0-9]*|[0-9]*[A-Za-z-][0-9A-Za-z-]*))*)?"
    r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?"
)
SEMVER = re.compile("^" + SEMVER_BODY + "$")
WINC_BOUND = re.compile(r"^\s*(?:>=|>|<=|<|=)?\s*" + SEMVER_BODY + r"\s*$")
PLUGIN_ID = re.compile(r"^[a-z0-9_-]+(?:\.[a-z0-9_-]+)+$")
README_LOCALE = re.compile(r"^README\.([^./]+)\.md$")
LOCALE_TAG = re.compile(
    r"^[a-z]{2,3}(?:-[A-Z][a-z]{3})?(?:-(?:[A-Z]{2}|[0-9]{3}))?$"
)
PLACEHOLDER = re.compile(r"%([A-Za-z][A-Za-z0-9._-]*)%")
PLATFORMS = ("macos", "linux", "windows")
CATEGORIES = {
    "languages",
    "localizations",
    "themes",
    "snippets",
    "formatters",
    "debuggers",
    "source-control",
    "viewers",
    "databases",
    "ai",
    "tools",
}

errors: list[str] = []


def check(condition: bool, message: str) -> None:
    if not condition:
        errors.append(message)


def read_text(path: pathlib.Path) -> str | None:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        errors.append(f"{path.name}: {exc}")
        return None
    check(bool(text.strip()), f"{path.name}: file is empty")
    check(path.stat().st_size <= 1024 * 1024, f"{path.name}: file is larger than 1 MiB")
    return text


def strict_json(text: str, name: str) -> object | None:
    def no_duplicates(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate key {key!r}")
            result[key] = value
        return result

    try:
        return json.loads(text, object_pairs_hook=no_duplicates)
    except json.JSONDecodeError as exc:
        errors.append(f"{name}: invalid JSON ({exc})")
        return None


def strings_in(value: object):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from strings_in(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings_in(item)


def per_platform(value: object, platform: str):
    if isinstance(value, dict):
        if platform in value:
            return value[platform]
        return value.get("default")
    return value


def covered_by_permissions(
    permissions: list[object],
    program: str,
    args: list[str],
    platform: str,
) -> bool:
    for permission in permissions:
        if permission == "process":
            return True
        if not isinstance(permission, dict):
            continue
        if permission.get("kind") != "process":
            continue
        command = permission.get("command", "")
        same_program = command.casefold() == program.casefold()
        if not same_program:
            continue
        required_args = permission.get("args")
        if required_args is None:
            return True
        if isinstance(required_args, list) and args[: len(required_args)] == required_args:
            return True
    return False


def validate_manifest() -> None:
    manifest_text = read_text(MANIFEST_PATH)
    if manifest_text is None:
        return
    manifest = strict_json(manifest_text, "plugin.json")
    if not isinstance(manifest, dict):
        errors.append("plugin.json: root must be an object")
        return

    check(PLUGIN_DIR.parent.name == "plugins", "plugin folder must be under plugins/<dir>")
    for key in ("id", "name", "version", "winc", "manifestVersion", "type", "license"):
        check(key in manifest, f"plugin.json: missing required field {key!r}")

    check(manifest.get("manifestVersion") == 1, "plugin.json: manifestVersion must be 1")
    check(manifest.get("type") == "declarative", "plugin.json: type must be declarative")
    check("main" not in manifest, "plugin.json: declarative plugin cannot declare main")

    plugin_id = manifest.get("id")
    check(
        isinstance(plugin_id, str)
        and bool(PLUGIN_ID.fullmatch(plugin_id))
        and not plugin_id.startswith("winc."),
        "plugin.json: id must be a dotted community identifier such as joyangs-cn.text-tools",
    )
    version = manifest.get("version")
    check(
        isinstance(version, str) and bool(SEMVER.fullmatch(version)),
        "plugin.json: version must be SemVer",
    )
    winc = manifest.get("winc")
    check(
        isinstance(winc, str)
        and bool(winc.strip())
        and all(WINC_BOUND.fullmatch(part) for part in winc.split(",")),
        "plugin.json: winc must be a comma-separated list of SemVer bounds",
    )
    for key in ("name", "description", "license"):
        value = manifest.get(key)
        check(isinstance(value, str) and bool(value.strip()), f"plugin.json: {key} is required")

    categories = manifest.get("categories", [])
    check(
        isinstance(categories, list)
        and bool(categories)
        and all(category in CATEGORIES for category in categories),
        "plugin.json: categories must use Winc Registry category names",
    )
    platforms = manifest.get("platforms", list(PLATFORMS))
    check(
        isinstance(platforms, list)
        and bool(platforms)
        and all(platform in PLATFORMS for platform in platforms),
        "plugin.json: platforms must contain macos, linux or windows",
    )

    main_path = PLUGIN_DIR / "main.py"
    try:
        spec = importlib.util.spec_from_file_location("text_tools_main", main_path)
        if spec is None or spec.loader is None:
            raise ImportError("cannot load module")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        operations = module.OPERATIONS
    except Exception as exc:  # noqa: BLE001 - report any import failure
        errors.append(f"main.py: {exc}")
        operations = {}

    contributions = manifest.get("contributes", {})
    commands = contributions.get("commands", [])
    check(isinstance(commands, list) and bool(commands), "plugin.json: commands are required")
    permissions = manifest.get("permissions", [])
    seen_ids: set[str] = set()
    for index, command in enumerate(commands):
        label = f"commands[{index}]"
        if not isinstance(command, dict):
            errors.append(f"{label}: must be an object")
            continue
        command_id = command.get("id")
        label = f"command {command_id!r}"
        check(isinstance(command_id, str) and bool(command_id), f"{label}: missing id")
        check(command_id not in seen_ids, f"{label}: duplicate id")
        if isinstance(command_id, str):
            seen_ids.add(command_id)
        check(command.get("in") == "background", f"{label}: must run in background")
        check(command.get("shell") is False, f"{label}: must set shell to false")
        check(command.get("stdin") == "selection", f"{label}: must read the selection")
        check(
            command.get("output") == "replaceSelectionAndKeep",
            f"{label}: must replace and keep the selection",
        )

        for platform in platforms:
            program = per_platform(command.get("command"), platform)
            args = per_platform(command.get("args", []), platform)
            if not isinstance(program, str) or not isinstance(args, list):
                errors.append(f"{label}: invalid command for {platform}")
                continue
            check(
                covered_by_permissions(permissions, program, args, platform),
                f"{label}: permissions do not cover {program} on {platform}",
            )
            check(
                len(args) > 1 and args[0] == "${plugin:dir}/main.py",
                f"{label}: args must start with ${{plugin:dir}}/main.py",
            )
            operation = args[1] if len(args) > 1 else None
            check(operation in operations, f"{label}: unknown operation {operation!r}")

    for entry in PLUGIN_DIR.iterdir():
        match = README_LOCALE.match(entry.name)
        if match:
            locale = match.group(1)
            check(
                bool(LOCALE_TAG.fullmatch(locale)),
                f"{entry.name}: invalid README locale tag",
            )

    references = set(PLACEHOLDER.findall(manifest_text))
    locale_dir = PLUGIN_DIR / "locales"
    locale_tables: dict[str, dict[str, str]] = {}
    for entry in sorted(locale_dir.glob("*.json")):
        text = read_text(entry)
        if text is None:
            continue
        table = strict_json(text, entry.name)
        if not isinstance(table, dict) or any(
            not isinstance(key, str) or not isinstance(value, str)
            for key, value in table.items()
        ):
            errors.append(f"locales/{entry.name}: must be an object of strings")
            continue
        locale_tables[entry.stem] = table
        missing = sorted(references - set(table))
        check(not missing, f"locales/{entry.name}: missing keys {missing}")
    check(
        {"en-US", "zh-CN"} <= set(locale_tables),
        "locales: en-US.json and zh-CN.json are required",
    )

    changelog = read_text(PLUGIN_DIR / "CHANGELOG.md")
    if changelog is not None and isinstance(version, str):
        heading = f"## {version}"
        found = any(
            line.startswith(heading)
            and not (line[len(heading) : len(heading) + 1].isalnum() or line[len(heading) : len(heading) + 1] == ".")
            for line in changelog.splitlines()
        )
        check(found, f"CHANGELOG.md: no section for version {version}")

    read_text(PLUGIN_DIR / "README.md")
    read_text(PLUGIN_DIR / "LICENSE")


def main(argv: list[str]) -> int:
    global PLUGIN_DIR, MANIFEST_PATH
    if len(argv) > 2:
        print("usage: validate_plugin.py [PLUGIN_DIR]", file=sys.stderr)
        return 2
    if len(argv) == 2:
        PLUGIN_DIR = pathlib.Path(argv[1]).resolve()
        MANIFEST_PATH = PLUGIN_DIR / "plugin.json"

    validate_manifest()
    if errors:
        for error in errors:
            print(f"error: {error}", file=sys.stderr)
        return 1
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    commands = manifest.get("contributes", {}).get("commands", [])
    print(f"OK: {manifest['id']} {manifest['version']} ({len(commands)} commands)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

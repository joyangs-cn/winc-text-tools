# textTools for Winc

Transform the selected text in [Winc](https://winc.si) with Base64, URL, JSON and XML tools. Every command runs from the command palette, replaces the selection, and keeps it selected so transformations can be chained.

## Commands

| Command | Description |
| --- | --- |
| `textTools: Base64 Encode` | Encode selected UTF-8 text as standard Base64 |
| `textTools: Base64 Decode` | Decode Base64; accepts URL-safe input and ignores whitespace |
| `textTools: URL Encode` | Form URL encoding (spaces become `+`) |
| `textTools: URL Decode` | Decode form URL encoding (`+` becomes a space) |
| `textTools: JSON Format` | Pretty-print JSON with two-space indentation |
| `textTools: JSON Minify` | Compress JSON to a single line |
| `textTools: JSON Deep Format` | Recursively expand embedded JSON strings using `[____STR_OBJ____]` markers and pretty-print |
| `textTools: JSON Deep Restore` | Restore `[____STR_OBJ____]`-marked nodes back to compact JSON strings while keeping two-space outer indentation |
| `textTools: XML Format` | Pretty-print XML with two-space indentation |
| `textTools: XML Minify` | Remove formatting whitespace between elements |
| `textTools: XML Escape` | Escape `&`, `<`, `>`, `"` and `'` |
| `textTools: XML Unescape` | Decode those XML entities |

## Usage

1. Select the text to transform in an editor.
2. Press `Cmd+P` on macOS (`Ctrl+P` on Windows and Linux), type `>`, then type `textTools`.
3. Choose a transformation.

Winc declarative plugins have no nested command-palette menus, so every command shares the `textTools:` prefix. Typing `>textTools` filters the palette to this plugin.

## Installation

### Winc marketplace

Install **Text Tools** from **Settings → Plugins → Browse**, enable it, and click **Allow** when Winc asks to approve the two scoped process permissions.

### Development

Add the `plugins/text-tools` folder as a development plugin in Winc, enable it, and approve the permission prompt. If the plugin page reports "Permission doesn't cover", approve the pending process permissions in **Settings → Plugins → Text Tools** and reload.

## Requirements

- Winc 0.4.0 or later
- Python 3 on `PATH` (`python3` on macOS and Linux, `python` on Windows)

The plugin uses only the Python standard library. It does not need network access.

## Permissions

The plugin requests two narrow process permissions and no file or network permissions:

- `{"kind": "process", "command": "python3", "args": ["${plugin:dir}/main.py"]}`
- `{"kind": "process", "command": "python", "args": ["${plugin:dir}/main.py"]}`

The script reads the selection from standard input and writes the converted text to standard output.

## Behaviour

- JSON formatting keeps key order and non-ASCII characters. Formatting and minification preserve trailing newlines.
- `JSON Deep Format` and `JSON Deep Restore` use `[____STR_OBJ____]` as an object key suffix or array sentinel element to recursively expand nested JSON strings and restore them back to compact JSON strings while keeping two-space outer indentation.
- XML formatting preserves the XML declaration, comments, CDATA sections and mixed-content elements. XML minification only removes formatting whitespace between elements.
- Base64 decoding accepts the standard and URL-safe alphabets and ignores whitespace. The decoded bytes must be valid UTF-8 text.
- URL encoding follows `application/x-www-form-urlencoded` rules: spaces become `+` and `+` decodes to a space.
- Invalid input leaves the selection unchanged and Winc shows the error message.
- An empty selection is a no-op.

## Development

Run the checks from the repository root:

```sh
python3 scripts/validate_plugin.py
python3 -m unittest discover -s tests -v
npx -y winc-wp check plugins/text-tools
```

To add an operation, implement it in `main.py`, add it to `OPERATIONS`, add the command to `plugin.json`, and update both locale files.

## License

[MIT](LICENSE)

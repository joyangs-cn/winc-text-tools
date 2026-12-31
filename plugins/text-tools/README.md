# textTools for Winc

Transform the selected text in [Winc](https://winc.si) with Base64, Base64 URL, URL, Hex, HTML, JWT, JSON, String Escape and XML tools. Every command runs from the command palette, replaces the selection, and keeps it selected so transformations can be chained.

## Commands

| Command | Description |
| --- | --- |
| `textTools: Base64 Encode` | Encode selected UTF-8 text as standard Base64 |
| `textTools: Base64 Decode` | Decode Base64; accepts URL-safe input and ignores whitespace |
| `textTools: Base64 URL Encode` | Encode UTF-8 text as URL-safe Base64 without padding |
| `textTools: Base64 URL Decode` | Decode Base64URL; accepts standard and URL-safe alphabets |
| `textTools: URL Encode` | Percent-encode for URL components (spaces become `%20`) |
| `textTools: URL Decode` | Decode percent escapes (`%20` and `+` become spaces) |
| `textTools: Hex Encode` | Encode UTF-8 text as lowercase hexadecimal |
| `textTools: Hex Decode` | Decode hexadecimal back to UTF-8 text |
| `textTools: HTML Encode` | Escape HTML special characters as entities |
| `textTools: HTML Decode` | Decode named and numeric HTML entities |
| `textTools: JWT Decode` | Decode JWT header and payload and pretty-print them as JSON |
| `textTools: JSON Format` | Pretty-print JSON with two-space indentation |
| `textTools: JSON Minify` | Compress JSON to a single line |
| `textTools: JSON Deep Format` | Recursively expand embedded JSON strings using `[____STR_OBJ____]` markers and pretty-print |
| `textTools: JSON Deep Restore` | Restore `[____STR_OBJ____]`-marked nodes back to compact JSON strings while keeping two-space outer indentation |
| `textTools: JSON GT Format` | Format JSON with GT custom rules (tab indentation, key priority, single-line compaction and `command=="if"` layout) |
| `textTools: XML Format` | Pretty-print XML with two-space indentation |
| `textTools: XML Minify` | Remove formatting whitespace between elements |
| `textTools: XML Escape` | Escape `&`, `<`, `>`, `"` and `'` |
| `textTools: XML Unescape` | Decode those XML entities |
| `textTools: String Escape` | Escape backslashes, quotes and control characters using JSON/C-style escapes |
| `textTools: String Unescape` | Decode backslash escapes, including `\uXXXX`, surrogate pairs and `\xXX` |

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
- `JSON GT Format` (`gtJsonFmt`) formats JSON with tab indentation, GT key-priority sorting, single-line compaction for short string objects or primitive arrays (<= 150 chars), and dedicated layout for `"command": "if"` objects; the plugin also contributes 34 JSON rule snippets via `snippet.json`.
- XML formatting preserves the XML declaration, comments, CDATA sections and mixed-content elements. XML minification only removes formatting whitespace between elements.
- Base64 decoding accepts the standard and URL-safe alphabets and ignores whitespace. The decoded bytes must be valid UTF-8 text.
- Base64 URL encoding uses the URL-safe alphabet without padding. Decoding ignores whitespace and accepts both standard and URL-safe input.
- URL encoding uses RFC 3986 percent-encoding, so spaces become `%20`. URL decoding also treats `+` as a space for form-encoded input.
- Hex encoding produces lowercase hexadecimal for UTF-8 bytes. Decoding accepts whitespace, `:`, `,`, `;` and `-` separators, optional `0x` or `\x` prefixes, and requires an even number of digits and valid UTF-8 output.
- HTML encoding escapes `&`, `<`, `>`, `"` and `'`; HTML decoding supports named and numeric entities such as `&nbsp;`, `&#169;` and `&#x1F600;`.
- `JWT Decode` strips an optional `Bearer ` prefix, decodes the header and payload with Base64URL, and pretty-prints both as JSON. It does not verify the signature; never use it as an authentication check.
- `String Escape` produces JSON/C-style escapes (`\\`, `\"`, `\n`, `\r`, `\t`, `\b`, `\f`, with other control characters as `\uXXXX`). `String Unescape` also supports `\uXXXX` surrogate pairs, `\xXX`, `\'`, `\/`, `\v` and `\0`.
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

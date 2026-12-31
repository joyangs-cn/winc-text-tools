# textTools for Winc

Transform the selected text in [Winc](https://winc.si). Results replace the selection and stay selected, so transformations can be chained.

## Usage

Select text, press `Cmd+P` (`Ctrl+P` on Windows/Linux), type `>textTools`, then choose a command. All commands appear in the palette with the `textTools:` prefix.

## Commands

- **Base64**: `Base64 Encode`, `Base64 Decode`, `Base64 URL Encode`, `Base64 URL Decode`
- **URL**: `URL Encode` (RFC 3986, `%20`), `URL Decode` (`%20` and `+`)
- **Hex / HTML**: `Hex Encode`, `Hex Decode`, `HTML Encode`, `HTML Decode`
- **JWT**: `JWT Decode` (decode only; does not verify signatures)
- **JSON**: `JSON Format`, `JSON Minify`, `JSON Deep Format`, `JSON Deep Restore`, `JSON GT Format`
- **XML**: `XML Format`, `XML Minify`, `XML Escape`, `XML Unescape`
- **Strings**: `String Escape`, `String Unescape` (`\n`, `\t`, `\"`, `\uXXXX`, `\xXX`)

The plugin also contributes 34 JSON snippets for GT JSON rules. `JSON Deep Format` expands embedded JSON strings using `[____STR_OBJ____]` markers, and `JSON Deep Restore` converts them back. `JSON GT Format` uses GT rules: tab indentation, key-priority ordering, compact single-line output for short values, and dedicated `"command": "if"` layout.

## Installation

- **Marketplace**: open Winc **Settings → Plugins → Browse**, install **Text Tools**, enable it, and click **Allow** for the Python process permissions.
- **Development**: add `plugins/text-tools` as a development plugin. If Winc reports "Permission doesn't cover", approve the pending permissions in **Settings → Plugins → Text Tools**.

Requires Winc 0.4.0+ and Python 3 (`python3` on macOS/Linux, `python` on Windows). The plugin uses only the Python standard library and requests no file or network permissions.

## Notes

- Empty selections are a no-op; invalid input leaves the selection unchanged and shows an error.
- JSON formatting keeps key order, non-ASCII characters and trailing newlines. XML formatting preserves declarations, comments, CDATA and mixed content.
- Base64 URL encoding omits padding; decoders accept standard and URL-safe input and ignore whitespace.
- URL decoding treats both `%20` and `+` as spaces.
- `JWT Decode` is for inspection only and never verifies signatures.

## License

[MIT](LICENSE)

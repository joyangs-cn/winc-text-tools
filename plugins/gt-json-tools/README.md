# GT JSON Tools for Winc

Custom GT JSON formatting (`gtJsonFmt`) and JSON rule snippets for [Winc](https://winc.si), ported from `myprettyjson`.

## Features

- `textTools: JSON GT Format` (`gtJsonFmt`):
  - Indents with tabs (`\t`) and sorts keys by GT business priority (`servers`, `commRules`, `fileVersion`, `command`, `if`, `rules`, `else_rules`, `localKey`, `httpKey`, etc.) then alphabetically.
  - Collapses short all-string objects and primitive arrays (length <= 150) onto a single line.
  - Applies dedicated formatting for `"command": "if"` rule objects (`if`, `rules`, `else_rules`).
  - Preserves trailing newlines and reports invalid JSON without replacing the selection.
- JSON Snippets:
  - Contributes 34 JSON rule snippets from `snippet.json` for `json` files.

## Development Installation

Add `plugins/gt-json-tools` as a development plugin in Winc (**Settings → Plugins**), enable it, and approve the scoped Python process permissions (`python3` / `python` running `${plugin:dir}/main.py`).

## License

[MIT](LICENSE)

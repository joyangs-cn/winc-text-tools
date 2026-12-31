# Changelog

## 0.1.0

- Add Base64, Base64 URL, URL, Hex, HTML, JWT decode, JSON, String Escape/Unescape and XML text transformations for the current selection.
- Add JSON Deep Format and JSON Deep Restore for recursively expanding and restoring embedded JSON strings.
- Add GT JSON Format (`gtJsonFmt`) and 34 JSON rule snippets.
- URL encoding now uses RFC 3986 percent-encoding (`%20`); URL decoding accepts both `%20` and `+`.
- Keep the replaced selection active so transformations can be chained.
- Add English and Simplified Chinese interface strings.
- Scope process permissions to the bundled `main.py` script.

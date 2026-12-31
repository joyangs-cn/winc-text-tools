# Winc 文本处理工具

对 [Winc](https://winc.si) 编辑器中选中的文本进行快速转换：Base64、Base64 URL、URL、Hex、HTML、JWT、JSON、字符串转义与 XML。所有命令都在命令面板中执行，转换结果直接替换选区并保持选中，方便连续叠加多个操作。

## 功能

| 命令面板命令 | 说明 |
| --- | --- |
| `textTools: Base64 Encode` | 将选中的 UTF-8 文本编码为标准 Base64 |
| `textTools: Base64 Decode` | 解码 Base64；兼容 URL-safe 字母表，忽略空白和换行 |
| `textTools: Base64 URL Encode` | 将 UTF-8 文本编码为不带填充的 URL-safe Base64 |
| `textTools: Base64 URL Decode` | 解码 Base64URL；兼容标准与 URL-safe 字母表 |
| `textTools: URL Encode` | URL 组件百分号编码（空格编码为 `%20`） |
| `textTools: URL Decode` | 解码百分号转义（`%20` 和 `+` 都还原为空格） |
| `textTools: Hex Encode` | 将 UTF-8 文本编码为小写十六进制 |
| `textTools: Hex Decode` | 将十六进制解码回 UTF-8 文本 |
| `textTools: HTML Encode` | 将 HTML 特殊字符转义为实体 |
| `textTools: HTML Decode` | 解码命名和数字 HTML 实体 |
| `textTools: JWT Decode` | 解码 JWT 的 header 和 payload，并格式化为 JSON |
| `textTools: JSON Format` | 以两空格缩进格式化 JSON |
| `textTools: JSON Minify` | 压缩 JSON 为单行 |
| `textTools: JSON Deep Format` | 递归展开 JSON 中的内嵌 JSON 字符串并格式化，使用 `[____STR_OBJ____]` 标记原字符串字段与数组元素 |
| `textTools: JSON Deep Restore` | 根据 `[____STR_OBJ____]` 标记将深度展开的节点还原回紧凑 JSON 字符串，外层保持两空格缩进格式化 |
| `textTools: JSON GT Format` | 使用 GT 定制规则格式化 JSON（制表符缩进、键优先级排序、单行折叠与 `command=="if"` 专属排版） |
| `textTools: XML Format` | 以两空格缩进格式化 XML |
| `textTools: XML Minify` | 移除元素之间用于排版的空白 |
| `textTools: XML Escape` | 转义 `&`、`<`、`>`、`"`、`'` |
| `textTools: XML Unescape` | 还原上述 XML 实体 |
| `textTools: String Escape` | 使用 JSON/C 风格转义反斜杠、引号和控制字符 |
| `textTools: String Unescape` | 解码反斜杠转义，支持 `\uXXXX`、代理对和 `\xXX` |

## 使用

1. 在编辑器中选中要处理的文本。
2. 按 `Cmd+P`（Windows/Linux 为 `Ctrl+P`），输入 `>` 进入命令面板。
3. 输入 `textTools`，选择需要的转换命令。

Winc 的声明式插件没有命令面板内嵌子菜单，因此所有命令都以 `textTools:` 为前缀；输入 `>textTools` 后，命令面板中只会列出这一组命令。

## 安装

### 插件市场

在 Winc 的 **设置 → 插件 → 浏览** 中安装 **文本处理工具**（Text Tools），启用后在权限提示中点击 **允许**。

### 开发模式

将 `plugins/text-tools` 目录添加为开发插件并启用，然后点击权限提示中的 **允许**。如果插件页显示“权限未覆盖”，表示 Python 进程权限尚未授予，请在 **设置 → 插件 → 文本处理工具** 中开启对应权限并重新加载。

## 环境要求

- Winc 0.4.0 或更高版本
- Python 3（macOS/Linux 使用 `python3`，Windows 使用 `python`）

插件只使用 Python 标准库，不需要网络访问。

## 权限

插件只申请两个范围受限的进程权限，不申请文件或网络权限：

- `{"kind": "process", "command": "python3", "args": ["${plugin:dir}/main.py"]}`
- `{"kind": "process", "command": "python", "args": ["${plugin:dir}/main.py"]}`

脚本只通过标准输入读取选区文本、通过标准输出返回转换结果。

## 转换细节

- JSON 格式化保留键的顺序和非 ASCII 字符；JSON 格式化与压缩均保留选区原有的结尾换行。
- `JSON Deep Format` 与 `JSON Deep Restore` 使用固定标记 `[____STR_OBJ____]` 标识由 JSON 字符串展开的对象键后缀或数组哨兵元素，支持多层嵌套并保留非 ASCII 字符与结尾换行；还原时内层序列化为紧凑 JSON 字符串，外层保持两空格缩进。
- `JSON GT Format`（`gtJsonFmt`）采用制表符缩进、GT 业务键优先级排序、150 字符内单行紧凑排版与 `"command": "if"` 专属排版，并通过 `snippet.json` 为 JSON 文件提供 34 条规则代码片段。
- XML 格式化保留 XML 声明、注释、CDATA 及混合内容元素；XML 压缩只移除元素之间的排版空白。
- Base64 解码兼容标准与 URL-safe 字母表，并忽略空白和换行；解码结果必须是有效的 UTF-8 文本。
- Base64 URL 编码使用 URL-safe 字母表且不带 `=` 填充；解码忽略空白，同时兼容标准与 URL-safe 输入。
- URL 编码采用 RFC 3986 百分号编码，空格编码为 `%20`；URL 解码同时把 `+` 视为空格，兼容表单编码输入。
- Hex 编码输出 UTF-8 字节的小写十六进制；解码支持空白、`:`、`,`、`;`、`-` 分隔和可选的 `0x`/`\x` 前缀，要求位数为偶数且结果是有效的 UTF-8 文本。
- HTML 编码转义 `&`、`<`、`>`、`"`、`'`；HTML 解码支持 `&nbsp;`、`&#169;`、`&#x1F600;` 等命名和数字实体。
- `JWT Decode` 会去掉可选的 `Bearer ` 前缀，使用 Base64URL 解码 header 与 payload 并以 JSON 格式化输出；它不校验签名，不能用于鉴权判断。
- `String Escape` 输出 JSON/C 风格转义（`\\`、`\"`、`\n`、`\r`、`\t`、`\b`、`\f`，其它控制字符输出为 `\uXXXX`）；`String Unescape` 还支持 `\uXXXX` 代理对、`\xXX`、`\'`、`\/`、`\v` 和 `\0`。
- 输入无效时不会修改选区，Winc 会显示错误信息。
- 空选区不会执行任何操作。

## 开发

在仓库根目录运行检查：

```sh
python3 scripts/validate_plugin.py
python3 -m unittest discover -s tests -v
npx -y winc-wp check plugins/text-tools
```

新增转换操作时，需要在 `main.py` 中实现转换函数并加入 `OPERATIONS`，在 `plugin.json` 中添加命令，并同步更新两个 locale 文件。

## 许可证

[MIT](LICENSE)

# textTools for Winc

对 [Winc](https://winc.si) 编辑器中选中的文本进行快速转换的声明式插件：Base64、URL、JSON 与 XML。

A declarative [Winc](https://winc.si) plugin for transforming the current selection with Base64, URL, JSON and XML tools.

## 功能

| 命令面板命令 | 说明 |
| --- | --- |
| `textTools: Base64 Encode` | 将选中的 UTF-8 文本编码为标准 Base64 |
| `textTools: Base64 Decode` | 解码 Base64；兼容 URL-safe 字母表，忽略空白和换行 |
| `textTools: URL Encode` | 表单 URL 编码（空格编码为 `+`） |
| `textTools: URL Decode` | 表单 URL 解码（`+` 还原为空格） |
| `textTools: JSON Format` | 以两空格缩进格式化 JSON |
| `textTools: JSON Minify` | 压缩 JSON 为单行 |
| `textTools: JSON Deep Format` | 递归展开 JSON 中的内嵌 JSON 字符串并格式化，使用 `[____STR_OBJ____]` 标记原字符串字段与数组元素 |
| `textTools: JSON Deep Restore` | 根据 `[____STR_OBJ____]` 标记将深度展开的节点还原回紧凑 JSON 字符串，外层保持两空格缩进格式化 |
| `textTools: XML Format` | 以两空格缩进格式化 XML |
| `textTools: XML Minify` | 移除元素之间用于排版的空白 |
| `textTools: XML Escape` | 转义 `&`、`<`、`>`、`"`、`'` |
| `textTools: XML Unescape` | 还原上述 XML 实体 |

转换结果会替换当前选区并保持选中，方便连续叠加多个操作。

## 使用

1. 在编辑器中选中要处理的文本。
2. 按 `Cmd+P`（Windows/Linux 为 `Ctrl+P`），输入 `>` 进入命令面板。
3. 输入 `textTools`，选择需要的转换命令。

Winc 的声明式插件没有命令面板内嵌子菜单，因此所有命令都以 `textTools:` 为前缀；输入 `>textTools` 后，命令面板中只会列出这一组命令。

## 安装

1. 在 Winc 中打开 **设置 → 插件**，将本目录添加为开发插件，或通过 Git 地址安装。
2. 启用 **文本处理工具**（Text Tools）插件。
3. 首次启用或权限变更后，Winc 会提示插件声明了新的进程权限，点击 **允许**。

如果插件页显示“权限未覆盖”，表示 Python 进程权限尚未授予。请点击通知中的 **允许**，或在 **设置 → 插件 → 文本处理工具** 中开启对应权限后重新加载。

## 权限

插件只申请两个范围受限的进程权限，不申请文件或网络权限：

- `{"kind": "process", "command": "python3", "args": ["${plugin:dir}/main.py"]}`
- `{"kind": "process", "command": "python", "args": ["${plugin:dir}/main.py"]}`

脚本只通过标准输入读取选区文本、通过标准输出返回转换结果。

## 环境要求

- Winc 0.4.0 或更高版本
- Python 3（macOS/Linux 使用 `python3`，Windows 使用 `python`）

## 转换细节

- JSON 格式化保留键的顺序和非 ASCII 字符；JSON 格式化与压缩均保留选区原有的结尾换行。
- `JSON Deep Format` 与 `JSON Deep Restore` 使用固定标记 `[____STR_OBJ____]` 标识由 JSON 字符串展开的对象键后缀或数组哨兵元素，支持多层嵌套并保留非 ASCII 字符与结尾换行；还原时内层序列化为紧凑 JSON 字符串，外层保持两空格缩进。
- XML 格式化保留 XML 声明、注释、CDATA 及混合内容元素；XML 压缩只移除元素之间的排版空白。
- Base64 解码要求结果是有效的 UTF-8 文本。
- 输入无效（无效 Base64、JSON、XML 或非 UTF-8 百分号编码）时不会修改选区，Winc 会显示错误信息。
- 空选区不会执行任何操作。

## 开发

```sh
printf '%s' 'hello 世界' | python3 main.py base64Encode
printf '%s' '{"a":1}' | python3 main.py jsonformat
printf '%s' '{"a":"{\"b\":1}"}' | python3 main.py jsondeepformat
printf '%s' '{"a[____STR_OBJ____]":{"b":1}}' | python3 main.py jsondeeprestore
printf '%s' '<root><a>1</a></root>' | python3 main.py xmlformat
```

新增转换操作：

1. 在 `main.py` 中实现转换函数并加入 `OPERATIONS` 映射。
2. 在 `plugin.json` 的 `contributes.commands` 中添加对应命令。
3. 同步更新 `locales/en-US.json` 与 `locales/zh-CN.json` 中的命令标题。

插件清单的 JSON Schema 位于 <https://winc.si/schema/plugin.schema.json>。

## Platforms

macOS, Linux and Windows.

## 发布

发布到 Winc Registry 前，请选择许可证、添加 `LICENSE` 文件，并在 `plugin.json` 中填写 `license` 字段。

## English

Select text, press `Cmd+P` (`Ctrl+P` on Windows/Linux), type `>textTools`, then choose a command. The result replaces the selection and stays selected so transformations can be chained.

Requires Winc >= 0.4.0 and Python 3 (`python3` on macOS/Linux, `python` on Windows). The plugin requests only two narrow process permissions, one per interpreter, each limited to `${plugin:dir}/main.py`. After enabling the plugin or changing its permissions, click **Allow** in the Winc notice; if the plugin page reports "Permission doesn't cover", approve the pending process permissions in **Settings → Plugins → Text Tools**.

Supported commands: `textTools: Base64 Encode`, `textTools: Base64 Decode`, `textTools: URL Encode`, `textTools: URL Decode`, `textTools: JSON Format`, `textTools: JSON Minify`, `textTools: JSON Deep Format`, `textTools: JSON Deep Restore`, `textTools: XML Format`, `textTools: XML Minify`, `textTools: XML Escape`, `textTools: XML Unescape`.

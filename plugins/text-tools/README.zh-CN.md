# Winc 文本处理工具

对 [Winc](https://winc.si) 编辑器中选中的文本进行快速转换：Base64、URL、JSON 与 XML。所有命令都在命令面板中执行，转换结果直接替换选区并保持选中，方便连续叠加多个操作。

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
- XML 格式化保留 XML 声明、注释、CDATA 及混合内容元素；XML 压缩只移除元素之间的排版空白。
- Base64 解码兼容标准与 URL-safe 字母表，并忽略空白和换行；解码结果必须是有效的 UTF-8 文本。
- URL 编解码采用表单编码规则：空格编码为 `+`，解码时 `+` 还原为空格。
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

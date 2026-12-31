# Winc 文本处理工具

对 [Winc](https://winc.si) 中选中的文本进行转换。结果会替换选区并保持选中，方便连续叠加操作。

## 使用

选中文本，按 `Cmd+P`（Windows/Linux 为 `Ctrl+P`），输入 `>textTools`，选择命令即可。命令面板中的标题都以 `textTools:` 开头。

## 命令

- **Base64**：`Base64 编码/解码`、`Base64 URL 编码/解码`
- **URL**：`URL 编码`（RFC 3986，空格为 `%20`）、`URL 解码`（兼容 `%20` 和 `+`）
- **Hex / HTML**：`Hex 编码/解码`、`HTML 编码/解码`
- **JWT**：`JWT 解码`（仅解码，不校验签名）
- **JSON**：`JSON 格式化`、`JSON 压缩`、`JSON 深度格式化`、`JSON 深度还原`、`JSON GT 格式化`
- **XML**：`XML 格式化`、`XML 压缩`、`XML 转义`、`XML 反转义`
- **字符串**：`字符串转义`、`字符串反转义`（`\n`、`\t`、`\"`、`\uXXXX`、`\xXX`）

插件同时为 GT JSON 规则提供 34 条 JSON 代码片段。`JSON 深度格式化` 使用 `[____STR_OBJ____]` 标记展开内嵌 JSON 字符串，`JSON 深度还原` 将其还原；`JSON GT 格式化` 使用制表符缩进、键优先级排序、短值单行折叠及 `"command": "if"` 专属排版。

## 安装

- **插件市场**：Winc **设置 → 插件 → 浏览** 安装 **文本处理工具**，启用后点击 **允许**。
- **开发模式**：将 `plugins/text-tools` 添加为开发插件；若提示“权限未覆盖”，在 **设置 → 插件 → 文本处理工具** 中批准 Python 进程权限。

需要 Winc 0.4.0+ 和 Python 3（macOS/Linux 使用 `python3`，Windows 使用 `python`）。仅使用 Python 标准库，只申请运行 `main.py` 的进程权限，不申请文件或网络权限。

## 说明

- 空选区不执行操作；输入无效时不修改选区并显示错误。
- JSON 格式化保留键顺序、非 ASCII 字符和结尾换行；XML 格式化保留声明、注释、CDATA 和混合内容。
- Base64 URL 编码不带填充；解码兼容标准与 URL-safe 字母表并忽略空白。
- URL 解码同时把 `%20` 和 `+` 还原为空格。
- `JWT 解码` 仅用于查看内容，不校验签名。

## 许可证

[MIT](LICENSE)

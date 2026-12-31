# Winc GT JSON 工具

面向 [Winc](https://winc.si) 编辑器的定制 JSON 格式化（`gtJsonFmt`）与规则代码片段插件，移植自 `myprettyjson`。

## 功能

- `textTools: JSON GT 格式化`（`gtJsonFmt`）：
  - 使用制表符（`\t`）缩进，并按 GT 业务键优先级（`servers`、`commRules`、`fileVersion`、`command`、`if`、`rules`、`else_rules`、`localKey`、`httpKey` 等）结合字母序排列键名。
  - 对长度不超过 150 的纯字符串对象与纯基本类型数组自动折叠为单行。
  - 对 `"command": "if"` 规则对象（`if`、`rules`、`else_rules`）提供专属排版。
  - 保留原有结尾换行；输入为非法 JSON 时不替换选区并提示错误。
- JSON 代码片段：
  - 通过 `snippet.json` 为 `json` 文件提供 34 条常用规则代码片段补全。

## 开发模式安装

在 Winc 的 **设置 → 插件** 中将 `plugins/gt-json-tools` 目录添加为开发插件并启用，随后在权限提示中点击 **允许**（仅申请运行 `${plugin:dir}/main.py` 的 `python3` / `python` 进程权限）。

## 许可证

[MIT](LICENSE)

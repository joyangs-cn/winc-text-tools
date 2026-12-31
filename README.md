# winc-text-tools

[Winc](https://winc.si) 文本处理插件仓库。当前包含：

- [`plugins/text-tools`](plugins/text-tools)：**textTools**，对选中文本进行 Base64、Base64 URL、URL、Hex、HTML、JWT、JSON（含深度格式化与 GT 定制格式化）、字符串转义与 XML 转换，并提供 JSON 代码片段（[English README](plugins/text-tools/README.md) · [中文说明](plugins/text-tools/README.zh-CN.md)）。

## 仓库结构

```text
.github/workflows/    CI 与发布工作流
plugins/              插件目录（text-tools）
scripts/              本地与 CI 校验脚本
tests/                Python 单元测试
```

## 本地检查

```sh
for dir in plugins/*/; do [ -f "$dir/plugin.json" ] && python3 scripts/validate_plugin.py "$dir"; done
python3 -m unittest discover -s tests -v
for dir in plugins/*/; do [ -f "$dir/plugin.json" ] && npx -y winc-wp check "$dir"; done
for dir in plugins/*/; do [ -f "$dir/plugin.json" ] && npx -y winc-wp test "$dir"; done
```

## 持续集成

`.github/workflows/ci.yml` 在推送到 `main` 和 Pull Request 时运行：

- 校验所有插件的 `plugin.json`、本地化文件、许可证和 Registry 结构要求；
- 在 macOS、Linux、Windows 上运行 Python 单元测试；
- 运行 Winc 官方工具 `wp check` 和 `wp test`。

## 发布到 Winc 插件市场

`plugins/text-tools` 的发布由 GitHub Actions 的 **Release** 工作流完成（`.github/workflows/release.yml`）：

1. 运行 `python3 -m unittest` 和 `wp check` / `wp test` 验证插件。
2. 首次发布选择 `bump=none`，直接为当前版本打标签；后续发布选择 `patch`、`minor` 或 `major`，由 `wp release` 更新 `plugin.json`、写入 `CHANGELOG.md`、提交并打标签。
3. 自动创建对应的 GitHub Release。
4. 当 `publish=true` 时运行 `wp publish --yes`，在 `DEEIX-AI/winc-registry` 创建或更新注册 PR，固定本次提交的完整 SHA。
5. Registry 维护者审核并合并 PR 后，GitHub Actions 会重新生成市场索引，插件即出现在 Winc 插件市场中。

### 首次配置

在 GitHub 仓库的 **Settings → Secrets and variables → Actions** 中添加名为 `REGISTRY_TOKEN` 的 Secret（工作流也兼容名为 `PUBLISH` 的 Secret）：

- 使用有权 fork `DEEIX-AI/winc-registry` 并向其提交 Pull Request 的 GitHub 账号；
- 最简便的是该账号的 Classic Personal Access Token，勾选 `repo` 权限；
- 该 Token 只用于 `wp publish`，其它步骤使用仓库自带的 `GITHUB_TOKEN`。

工作流需要 `contents: write` 权限，仓库的 `main` 分支不能阻止 GitHub Actions 推送（或需在分支保护中放行）。

### 发布步骤

1. 进入仓库的 **Actions → Release → Run workflow**。
2. `bump` 选择 `none`（首次发布当前版本）或 `patch` / `minor` / `major`。
3. `publish` 保持勾选，运行工作流。
4. 工作流完成后，在 `DEEIX-AI/winc-registry` 中等待维护者审核并合并自动创建的 PR。

说明：社区插件无法由个人工作流直接改写市场索引；Winc Registry 要求通过注册 PR 审核。本流程会自动完成版本提交、标签、GitHub Release 和注册 PR，审核合并后市场自动更新。

## 许可证

本项目及插件采用 [MIT License](LICENSE)。

# winc-text-tools

[Winc](https://winc.si) 文本处理插件仓库，插件位于 [`plugins/text-tools`](plugins/text-tools)。

- [English README](plugins/text-tools/README.md)
- [中文说明](plugins/text-tools/README.zh-CN.md)

## 本地检查

```sh
python3 scripts/validate_plugin.py plugins/text-tools
python3 -m unittest discover -s tests -v
npx -y winc-wp check plugins/text-tools
npx -y winc-wp test plugins/text-tools
```

CI（`.github/workflows/ci.yml`）会在 Ubuntu、macOS、Windows 上运行测试和 `wp check` / `wp test`。

## 发布

Release 工作流（`.github/workflows/release.yml`）在 **Actions → Release → Run workflow** 手动触发：

- 首次发布选 `bump=none`，后续选 `patch` / `minor` / `major`；
- 自动更新版本与 CHANGELOG、提交、打标签、创建 GitHub Release；
- `publish=true` 时通过 `wp publish` 向 `DEEIX-AI/winc-registry` 创建注册/更新 PR，审核合并后市场自动更新。

需要在仓库 Secrets 中配置 `REGISTRY_TOKEN`（也兼容 `PUBLISH`），值为可 fork `DEEIX-AI/winc-registry` 并提交 PR 的 GitHub PAT（Classic Token 勾选 `repo`）。

## 许可证

[MIT License](LICENSE)

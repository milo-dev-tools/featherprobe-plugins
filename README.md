# FeatherProbe 羽毛探针 · 社区插件

这里接收第三方 Rust 插件的源码与更新。作者提交 GitHub Pull Request，维护者审核源码和权限，通过后从对应提交重新构建并签名。正式安装包由 [FeatherProbe 官方 Releases](https://github.com/milo-dev-tools/featherprobe/releases) 分发。用户在面板的「插件商店」安装，在服务器页运行。

[投稿指南](CONTRIBUTING.md) · [开发标准 v1.1](https://github.com/milo-dev-tools/featherprobe/blob/main/docs/plugin-standard.md) · [Rust 示例](template/) · [查看投稿与检查结果](https://github.com/milo-dev-tools/featherprobe-plugins/pulls)

## 创建第一个插件

先 Fork 并克隆本仓库，在项目根目录执行以下命令。需要 Python 3.10+ 和带 Cargo 的 Rust 工具链。将 `octocat` 换成自己实际提交 PR 的 GitHub 用户名，将 `my-plugin` 换成插件目录名。

```sh
git switch -c plugin/my-plugin
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -I tools/new.py my-plugin octocat
.venv/bin/python -I tools/validate.py --plugin my-plugin --test
```

这会创建 `plugins/my-plugin/`，填写插件 ID、作者、Cargo 包名与示例报告。示例只读取 Linux 系统负载。请把源码、测试、说明、权限和报告样本改成自己的内容，再[提交 PR](CONTRIBUTING.md#提交与更新)。

| 你想做什么 | 对应入口 |
| --- | --- |
| 设计参数、报告或图表 | [清单草稿](template/plugin.draft.json) 和 [脱敏报告样本](template/report.example.json) |
| 仅离线检查数据，不运行插件 | [v1.1 校验器](docs/plugin-v1.1/check.py) 或 `tools/validate.py --plugin my-plugin` |
| 检查 Linux 两种架构 | [本地编译说明](CONTRIBUTING.md#提交前检查) |
| 查看自动检查结果 | 打开 PR 的 Checks 页签，查找 `Validate plugin` |
| 查看上架进度 | 查看[审核进度](CONTRIBUTING.md#跟踪审核进度)、官方版本页和插件商店。自动检查通过后仍需人工审核与签名发布 |

当前社区入口接受单次运行并返回结构化 JSON 的通用插件。沿用已有协议中的 `nodepulse-` 前缀，以兼容现有 Agent。作者无需申请仓库写权限、Cloudflare 凭据或签名私钥。

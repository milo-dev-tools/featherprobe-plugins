# FeatherProbe 羽毛探针 · 社区插件

这里接收第三方 Rust 插件的源码与更新。作者提交 GitHub Pull Request，维护者审核源码和权限，通过后从对应提交重新构建并签名。正式安装包由 [FeatherProbe 官方 Releases](https://github.com/milo-dev-tools/featherprobe/releases) 分发。用户在面板的「插件商店」安装，在服务器页运行。

[投稿指南](CONTRIBUTING.md) · [开发标准 v1.1](https://github.com/milo-dev-tools/featherprobe/blob/main/docs/plugin-standard.md) · [Rust 示例](template/) · [查看投稿与检查结果](https://github.com/milo-dev-tools/featherprobe-plugins/pulls)

## 我的插件可以直接投稿吗？

社区 v1.1 只接收能在**普通权限**沙箱内完成的单次检测。先看需要访问哪些数据，再看会消耗多少资源。

| 功能 | 提交方式 |
| --- | --- |
| 普通权限，如读取公开系统指标、检查 HTTPS 站点、非特权 IPv4 ping | 按[最小权限要求](CONTRIBUTING.md#声明最小权限)声明能力，提交源码 PR |
| 高级权限，如汇总受保护日志、管理容器 | [提交专项审核提案](https://github.com/milo-dev-tools/featherprobe-plugins/issues/new?template=capability-review.yml)，说明具体操作、数据范围与风险 |
| 高消耗，如 CPU 跑分、磁盘写入测试、大流量测速 | 即使无需提权，也请[先提案](https://github.com/milo-dev-tools/featherprobe-plugins/issues/new?template=capability-review.yml)说明单次资源预算 |

**社区投稿仅接受 `system` 和 `network` 分类。** 高级权限和高消耗功能目前只接受提案。以下两项能力由平台限定到审核过的官方插件，社区插件不能通过修改清单或提高最低 Agent 版本来使用。

- Agent 0.10.0 起，`benchmark` 分类仅用于[官方硬件测评 0.1.0](https://github.com/milo-dev-tools/featherprobe/tree/main/plugins/benchmark)。每次运行前，用户都要确认目标服务器、CPU 与内存测试时长和磁盘读写量。详见[运行预算与限制](CONTRIBUTING.md#官方硬件测评的适用范围)。
- Agent 0.11.0 起，官方系统性能诊断与安全巡检 0.2.0 可通过插件商店安装共享的 SSH 统计采集器。安装、卸载与每次统计都需单独验证。详见[权限分级与接入流程](https://github.com/milo-dev-tools/featherprobe/blob/main/docs/plugin-permissions.md)。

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
| 为插件设计独立图标 | 参照 [SVG 示例](template/icon.svg) 和 [图标规范](CONTRIBUTING.md#插件图标)，将可选的 `icon.svg` 放到插件目录 |
| 让用户设置消息通知、定时检测和告警阈值 | [沿用 v1.1 的状态视图和数值字段](CONTRIBUTING.md#接入插件通知)。无需新增清单字段或接入机器人 |
| 仅离线检查数据，不运行插件 | [v1.1 校验器](docs/plugin-v1.1/check.py) 或 `tools/validate.py --plugin my-plugin` |
| 检查 Linux 两种架构 | [本地编译说明](CONTRIBUTING.md#提交前检查) |
| 查看自动检查结果 | 打开 PR 的 Checks 页签，查找 `Validate plugin` |
| 查询源码审核进度 | 使用社区仓库的 PR 编号请求 `GET https://console.featherprobe.com/api/submissions/{PR编号}`，详见[查询示例](CONTRIBUTING.md#跟踪审核进度) |
| 查看是否上架 | 查看[官方发布页](https://github.com/milo-dev-tools/featherprobe/releases)和插件商店。通过源码审核后仍需构建、签名和上架 |

当前社区入口接受单次运行并返回结构化 JSON 的通用插件。沿用已有协议中的 `featherprobe-` 前缀，以兼容现有 Agent。作者无需申请仓库写权限、Cloudflare 凭据或签名私钥。

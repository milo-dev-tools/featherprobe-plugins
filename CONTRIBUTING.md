# 提交社区插件

## 准备源码

按[首页步骤](README.md#创建第一个插件)创建插件。每个 PR 只新增或更新一个 `plugins/<slug>/` 目录。示例目录 `my-plugin` 对应 ID 和 Cargo 包名 `nodepulse-my-plugin`。目录名最多 38 个字符，以小写字母开头，使用小写字母、数字和单个连字符，不能以连字符结尾。官方保留 `agent`、`media`、`load`、`trace`、`backtrace`、`docker` 和 `security`。

| 文件 | 需要填写的内容 |
| --- | --- |
| `Cargo.toml`、`Cargo.lock` | 独立 Rust 二进制包。包名和稳定版本号须与清单一致。只使用 crates.io 的锁定依赖 |
| `src/main.rs`、`src/` | 一次调用完成检测。实现 `--help`、`--version`、`--json`，参数与声明一致 |
| `tests/` | 至少一个 Rust 测试文件，覆盖正常输出、错误参数、数据不可用的情况 |
| `plugin.draft.json` | 按 [v1.1 标准](https://github.com/milo-dev-tools/featherprobe/blob/main/docs/plugin-standard.md) 填写名称、描述、参数、权限、资源上限、行键和视图。将 `metadata.author` 设为提交者的 `@GitHub用户名`，大小写一致 |
| `report.example.json` | 默认参数下的脱敏报告。UTF-8 单行 JSON，以一个 LF 结束。使用虚构样本，去除真实 IP、主机名和凭据 |
| `README.md` | 说明功能、数据来源、参数、出站请求、权限、限制、报告样本与第三方依赖使用条件 |

可附带 `.gitignore` 或 `LICENSE`、`LICENSE.md`、`LICENSE.txt`。源码和测试目录内仅收录 `.rs` 与 `.json` 文件，子目录和文件主名使用字母、数字、下划线或连字符。单文件上限 512 KiB，插件源码上限 4 MiB 和 100 个文件。PR 变更也限制 100 个文件。提交非空 UTF-8 普通文件。请移除可执行权限、符号链接、子模块、编译产物、发布描述、签名、密钥和个人配置，不要修改工作流或校验器。

## 声明最小权限

| 权限 | 在 PR 中说明 |
| --- | --- |
| `system.read` | 读取哪些系统路径，会从中取出哪些字段 |
| `network.https` | 请求哪些主机和路径，发送哪些字段，超时与请求次数上限 |
| `network.icmp` | 目标、次数、超时和权限不足时的行为。仅限网络分类，需独立声明，协议要求 Agent 0.6.0 或更高版本 |

当前通用执行器支持 `system` 和 `network`。请将地址空间限制在 40 MiB 以内。Linux x86_64 和 aarch64 每份静态程序最多 4 MiB。高开销测试、常驻服务、任意脚本或命令、系统配置修改和自行升级均超出此投稿范围。请在 PR 中列出所有外部访问和可识别机器或用户的信息。审阅者会对照源码核实声明。

## 提交前检查

以下示例假定已按首页步骤创建虚拟环境。第一条命令只读取插件文件。第二条开始执行测试和构建，仅对你自己的代码使用本地模式。

```sh
.venv/bin/python -I tools/validate.py --plugin my-plugin --author octocat
.venv/bin/python -I tools/validate.py --plugin my-plugin --test
rustup target add x86_64-unknown-linux-musl aarch64-unknown-linux-musl
.venv/bin/python -I tools/validate.py --plugin my-plugin --build
```

开发时也可以只检查草稿与报告。安装 Python 依赖后，以下命令可离线运行。

```sh
.venv/bin/python -I docs/plugin-v1.1/check.py \
  --draft plugins/my-plugin/plugin.draft.json \
  --report plugins/my-plugin/report.example.json
```

测试和编译使用 `cargo test --locked` 与 `cargo build --release --locked`，缺失的依赖可能需要联网下载。自动检查使用 Rust 1.94.0 和 `rust-lld`。请确保依赖支持两个 musl 目标。实际报告行为、资源峰值、权限边界和对外请求由维护者继续核验。

## 提交与更新

```sh
git add plugins/my-plugin
git diff --cached --stat
git commit -m "Add nodepulse-my-plugin v0.1.0"
git push -u origin plugin/my-plugin
```

1. 在 GitHub 上从自己的分支向 `milo-dev-tools/featherprobe-plugins` 的 `main` 创建 PR，按模板填写说明。
2. 在 PR 的 Checks 页签查看 `Validate plugin`。首次贡献可能需要维护者批准运行工作流。修正时继续推送到原分支。
3. 自动检查通过后，维护者按 PR 编号、提交者和完整提交 SHA 审核源码。追加提交后，需要重新校验和审核。
4. 通过审核后，官方发布环境检出审核过的版本，隔离构建双架构程序，执行验收并签名。管理端同步[官方 Releases](https://github.com/milo-dev-tools/featherprobe/releases)，核实后上架。合并 PR 不会自动向服务器安装插件。

更新已有插件时沿用目录、ID 和作者，递增 `主.次.修订` 版本号，同步更新锁文件、测试、样本和变更说明。若主分支上该插件已有变化，请先同步。更新不得扩大权限、提高资源上限或缩短最小调用间隔。需要作者转交或新增权限时，请先向维护者说明。

## 维护者自检

在仓库根目录执行 `.venv/bin/python -I tools/test_validate.py` 可检查投稿规则。安装 Docker 的 Linux 构建机还可以执行 `FP_TEST_DOCKER=1 .venv/bin/python -I tools/test_validate.py`，通过临时 Git 记录检验模板、PR 校验和双架构产物导出。测试不会提交远端 PR 或签名发布。

[投稿检查](.github/workflows/validate.yml)使用 `pull_request` 事件，取目标提交中的校验工具，只从投稿提交读取指定插件的 Git 文件。独立的容器负责拉取锁定依赖，后续测试和构建容器关闭网络访问，源代码和缓存只读。工作流不配置发布密钥，也不把 CI 产物交给用户安装。合并前请独立复核实际变更范围和提交 SHA，特别留意对工作流与校验工具的修改。参考 [GitHub Actions 安全使用指南](https://docs.github.com/en/actions/reference/security/secure-use)。

## 跟踪审核进度

在 GitHub 查看 PR 的自动检查。维护者同步投稿后，可将下方的 `123` 换成你的 PR 编号，查看最后一次同步的[审核进度](https://nodepulse-console.xiaoyez520.workers.dev/api/submissions/123)。

```sh
curl -fsS https://nodepulse-console.xiaoyez520.workers.dev/api/submissions/123
```

`sha` 应与你当前的提交一致。若不一致，表示新提交还没有同步。`decision` 可能是 `pending`（待审核）、`blocked`（检查受阻）、`changes`（需修改）或 `approved`（已通过源码审核）。404 表示暂无记录。审核备注不公开。发布后可在官方 Releases 和商店查看对应版本，社区插件在线安装需 Agent 0.8.1 或更高版本。

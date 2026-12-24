# 提交社区插件

## 准备源码

按[首页步骤](README.md#创建第一个插件)创建插件。每个 PR 只新增或更新一个 `plugins/<slug>/` 目录。示例目录 `my-plugin` 对应 ID 和 Cargo 包名 `featherprobe-my-plugin`。目录名最多 38 个字符，以小写字母开头，使用小写字母、数字和单个连字符，不能以连字符结尾。官方保留 `agent`、`media`、`load`、`trace`、`backtrace`、`docker`、`security`、`benchmark` 和 `ipquality`。

| 文件 | 需要填写的内容 |
| --- | --- |
| `Cargo.toml`、`Cargo.lock` | 独立 Rust 二进制包。包名和稳定版本号须与清单一致。只使用 crates.io 的锁定依赖 |
| `src/main.rs`、`src/` | 一次调用完成检测。实现 `--help`、`--version`、`--json`，参数与声明一致 |
| `tests/` | 至少一个 Rust 测试文件，覆盖正常输出、错误参数、数据不可用的情况 |
| `plugin.draft.json` | 按 [v1.1 标准](https://github.com/milo-dev-tools/featherprobe/blob/main/docs/plugin-standard.md) 填写名称、描述、参数、权限、资源上限、行键和视图。将 `metadata.author` 设为提交者的 `@GitHub用户名`，大小写一致 |
| `report.example.json` | 默认参数下的脱敏报告。UTF-8 单行 JSON，以一个 LF 结束。使用虚构样本，去除真实 IP、主机名和凭据 |
| `README.md` | 说明功能、数据来源、参数、出站请求、权限、限制、报告样本与第三方依赖使用条件 |
| `icon.svg`（可选） | 在插件目录根部提交[独立图标](#插件图标)，在 PR 说明图案来源与分发许可 |

可附带 `.gitignore` 或 `LICENSE`、`LICENSE.md`、`LICENSE.txt`。源码和测试目录内仅收录 `.rs` 与 `.json` 文件，子目录和文件主名使用字母、数字、下划线或连字符。单文件上限 512 KiB，插件源码上限 4 MiB 和 100 个文件。PR 变更也限制 100 个文件。提交非空 UTF-8 普通文件。请移除可执行权限、符号链接、子模块、编译产物、发布描述、签名、密钥和个人配置，不要修改工作流或校验器。

## 插件图标

新插件默认使用内置图标。需要独立图案时，把自己的 SVG 保存为 `plugins/my-plugin/icon.svg`，与 `plugin.draft.json` 同级。可参考[静态图标示例](template/icon.svg)。建议采用清晰的圆形轮廓和高对比度图形，确认在 28 像素下仍容易辨认。

草稿中的 `metadata.icon` 仍须填写一个内置图标名，供不支持独立图标或无法加载图标的面板使用。可选 `activity`、`network`、`globe`、`cpu`、`hard-drive`、`server`、`gauge`、`puzzle`。不要在草稿里添加图标路径、图片数据或网址。

选择 `puzzle` 时，新版面板会根据分类自动匹配内置图标。例如网络插件显示地球，系统插件显示服务器。

| 项目 | [校验器](docs/plugin-v1.1/icon_svg.py)接受的内容 |
| --- | --- |
| 文件与画布 | 最多 16 KiB，UTF-8 的 ASCII 子集。根元素使用 `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">`。宽高可以同时省略，或使用相同的 1 至 1024 的整数 |
| 元素 | `g`、`path`、`circle`、`ellipse`、`rect`、`line`、`polyline`、`polygon`。至少一个图形，计入根元素后最多 128 个元素、8 层嵌套 |
| 图形和颜色 | 坐标使用无单位的十进制数，绝对值不超过 4096。填色和描边使用 `#RGB`、`#RRGGBB` 或 `none`。可用 `fill-rule`、`stroke-width`（0–64）、`stroke-linecap`、`stroke-linejoin`、`opacity`、`fill-opacity`、`stroke-opacity` |

导出后请移除 XML 声明、注释、实体、编辑器元数据、文字、脚本、事件属性、样式表、动画、变换、引用、外链和嵌入图片。图标用基础形状和纯色绘制。通过 `.venv/bin/python -I tools/validate.py --plugin my-plugin` 同时检查图标和插件。只运行 `check.py` 检查草稿时不会检查图标。

维护者会审核图案和分发许可。审核通过后，发布工具会单独签名图标，由面板托管。Agent 无需下载图标。更新或删除已发布的图标时，按[插件更新流程](#提交与更新)递增版本并提交审核。

## 声明最小权限

**社区 v1.1 仅接受普通权限插件。** 在 `plugin.draft.json` 的 `manifest.permissions` 中只列实际使用的能力，无需权限时填 `[]`。权限档位由平台根据审核结果展示，不要新增档位或授权字段。

| 权限 | 在 PR 中说明 |
| --- | --- |
| `system.read` | 沙箱可读的具体路径、读取的字段与脱敏方式 |
| `network.https` | 请求哪些主机和路径，发送哪些字段，超时与请求次数上限 |
| `network.icmp` | 非特权 IPv4 ping 的目标、次数、超时和权限不足时的行为。仅限 `network` 分类，需独立声明，协议要求 Agent 0.6.0 或更高版本 |

声明 `network.https` 或 `network.icmp` 时，还须在 `metadata.description` 写明外部访问目标和外发数据。请在 PR 中说明哪些字段会返回面板、哪些可以公开。日志和报告不得含密钥、令牌或原始认证日志。数据不可读时，报告应明确标记“未检查”并说明原因，避免误报为零次或安全。请提供相应的失败测试。

社区投稿的 `manifest.category` 只接受 `system` 和 `network`。地址空间上限为 40 MiB，Linux x86_64 和 aarch64 每份静态程序最多 4 MiB。插件不得自行提权、以 root 运行、访问 Docker 套接字、读取受保护日志或绕过沙箱。常驻服务、任意脚本或命令、系统配置修改和自行升级均超出投稿范围。

## 报告展示

按 [v1.1 视图约定](https://github.com/milo-dev-tools/featherprobe/blob/main/docs/plugin-standard.md#52-v11-声明式视图)填写易读的字段标签和单位。报告保留原始枚举值，面板将 `ok`、`notice`、`risk`、`unavailable` 分别显示为「正常」「需要关注」「高风险」「暂无数据」。没有对应文案的合法状态按纯文本显示。告警仍按签名视图和用户规则判断。

面板仅在复合行键中隐藏恒为 0 的占位 `rank`，保留独立行键、实际排名和零值读数。请完整返回行键，并说明触发提醒的原因。分享时文本可能被隐藏，建议将可公开的状态和读数放在独立的枚举列和数值列。

## 接入插件通知

**需使用支持「通知与定时」的面板。** 用户在服务器的插件运行页按节点和插件配置通知与定时检测，两项默认关闭。面板通过用户已配置的 Telegram 或 Webhook 发送摘要。插件只需按 v1.1 返回单次检测报告。清单中不要新增通知、定时或告警字段，也不要在插件中收集令牌、设置回调地址或启动定时任务。

用户可以订阅检测完成、执行失败、检测异常、恢复正常和状态变化。要让面板识别报告中的异常，以下两种方式可供选择。

| 判断方式 | 作者需要提供的内容 |
| --- | --- |
| 按状态判断 | 用 `report.fields` 定义枚举列，在 `views` 中加入 `status` 视图，将正常和异常值分别列入 `positive` 与 `negative`。任一异常值即可触发告警。没有异常但仍有中性值时，面板会保留上次状态 |
| 按数值判断 | 用 `integer` 或 `number` 声明可比较的测量值，写清单位和范围。用户可用枚举行键筛选行，并用数值阈值替代状态判断。任一匹配的有效读数满足条件即触发。缺失值填 `null` 并声明 `nullable: true`，无有效读数时保留上次状态 |

以[模板](template/plugin.draft.json)为例，`window_min` 标识每个采样窗口，`load` 是读数。下方视图使面板可以识别读取失败。若用户改选 `load > 4`，则按负载越线判断，数值从 5 波动到 6 不会重复触发状态变化。

```json
{"type":"status","field":"status","positive":["ok"],"negative":["unavailable"]}
```

保持 `report.row_key` 唯一、稳定，避免把会波动的读数放入行键。行键、PID、AS 编号和自由文本不能用作阈值指标。面板按同一组参数比较报告，首次检测可提醒异常，后续从异常转为正常才会通知恢复。建议用正常、异常、恢复、缺测四组样本测试。

普通插件的定时间隔为 5 至 10080 分钟，同时受 `manifest.limits.min_interval_sec` 限制。请在插件说明中标注单次请求量和建议频率。离线或忙碌时会跳过当次检测。插件停用、卸载或升级后需重新配置。高消耗测评和高级权限操作不能定时运行，高级操作的私有结果也不会进入普通插件通知。详见主仓库的[插件通知与定时说明](https://github.com/milo-dev-tools/featherprobe/blob/main/docs/plugin-automation.md)。

## 哪些需求要先提案？

以下需求请通过 [GitHub Issue 申请专项审核](https://github.com/milo-dev-tools/featherprobe-plugins/issues/new?template=capability-review.yml)。请只用虚构数据说明场景。当前社区尚未开放这些能力的代码投稿。若基础检测可独立运行，可先为普通权限部分提交 PR。

- **高级权限**用于受保护数据或管理操作。说明为何普通权限不足、涉及哪些目标与操作、最少要返回哪些字段、如何脱敏，以及拒绝授权或节点不支持时如何处理。说明逐次确认、操作审计与敏感结果隔离方案。
- **高消耗**按资源用量单独评估。说明单次时长、CPU 线程数、内存峰值、临时文件大小与清理方式、上传和下载总字节上限，以及用户确认预算和取消任务的方式。即使无需特权，也不能在社区投稿中使用 `network.bulk`、`cpu.benchmark`、`disk.temporary` 或 `cost`。

维护者确认提案后仍需实现并审核对应的执行策略。以 [SSH 登录失败统计](https://github.com/milo-dev-tools/featherprobe/blob/main/collectors/ssh-summary/README.md)为例，只有官方系统性能诊断 0.2.0 和安全巡检 0.2.0 支持该操作。Agent 0.11.0 起可在用户确认后，从商店按节点安装或卸载官方采集器。安装、卸载和每次统计均需单独通过 TOTP 或 Telegram 确认，终端授权不能代替。统计结果仅原登录会话可短时查看，禁止导出或分享。社区插件不能调用采集器，也不得在清单中指定采集器、下载地址、校验值或安装命令。

### 官方硬件测评的适用范围

`benchmark` 是官方保留的目录名和分类。Agent 0.10.0 起，只有已签名的 `featherprobe-benchmark` 0.1.0 可使用[硬件测评执行器](https://github.com/milo-dev-tools/featherprobe/blob/main/docs/plugin-standard.md#73-硬件测评逐次确认)。节点还须上报 `plugin_benchmark_v1`。以下预算可供撰写[高消耗提案](https://github.com/milo-dev-tools/featherprobe-plugins/issues/new?template=capability-review.yml)时参考。

- **逐次确认**　服务器页显示节点、版本、所选项目和用量。确认在 60 秒内只能使用一次。切换节点或更改参数后须重新确认。禁止自动运行、自动重试和缓存复用。
- **计算预算**　单线程、禁网，CPU 和内存测试每项 1–5 秒，默认各 2 秒。地址空间上限 32 MiB，总超时 60 秒，两次启动至少间隔 10 分钟。
- **磁盘预算**　选中磁盘时写入 16–256 MiB，再读回同等容量。写入前须确认可用空间至少为写入量的两倍，默认写入 64 MiB 时需 128 MiB。Agent 在专用目录准备临时文件，写入前移除文件名，启动时清扫残留。未选磁盘时不创建测评文件。

[投稿校验器](tools/validate.py)会拒绝保留名称、`benchmark` 分类、高消耗权限和顶层 `cost`。请在专项审核 Issue 中讨论这些需求。[审核进度接口](#跟踪审核进度)只查询源码 PR。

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

测试和编译使用 `cargo test --locked` 与 `cargo build --release --locked`，缺失的依赖可能需要联网下载。自动检查使用 Rust 1.94.0 和 `rust-lld`。请确保依赖支持两个 musl 目标。

草稿校验器检查协议格式。投稿工具还会检查社区允许的权限、资源上限和升级限制。例如，含 `cost` 的草稿即使符合协议格式，也无法通过社区投稿检查。CI 执行测试和双架构构建后，维护者还需核对源码中的实际访问、资源峰值、失败行为与报告字段。

## 提交与更新

```sh
git add plugins/my-plugin
git diff --cached --stat
git commit -m "Add featherprobe-my-plugin v0.1.0"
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

官方审核服务位于 [console.featherprobe.com](https://console.featherprobe.com/)。作者无需登录或提供密钥。将下方的 `123` 换成你在本仓库提交的 PR 编号，即可查询维护者上次同步的审核进度。专项审核 Issue 没有 PR 审核记录。

```sh
curl -i -sS https://console.featherprobe.com/api/submissions/123
```

- **HTTP 200**　先核对 `sha` 是否与 PR 最新提交一致。若不一致，新提交尚未同步。`ci` 是同步时的自动检查结果，最新结果见 GitHub 的 Checks 页签。`decision` 可能是 `pending`（待审核）、`blocked`（检查受阻）、`changes`（需修改）或 `approved`（已通过源码审核）。
- **HTTP 404**　返回“暂未同步该投稿”时，请核对 PR 编号并等待维护者同步。这个响应不代表审核被拒。

审核备注不公开。发布后可在官方 Releases 和商店查看对应版本，社区插件在线安装需 Agent 0.8.1 或更高版本。

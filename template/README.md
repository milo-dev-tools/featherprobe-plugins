# v1.1 Rust 教学模板

在仓库根目录使用 [tools/new.py](../tools/new.py) 创建插件。模板的 `featherprobe-load` 为官方保留 ID，生成器会替换为你选择的 ID。[图标示例](icon.svg)仅供参考，生成器不会自动复制。如需自定义，请按[图标规范](../CONTRIBUTING.md#插件图标)添加自己的 `icon.svg`。以下内容也会写入新插件的 README，请按实际行为修改。

<!-- plugin-readme -->
## 系统负载快照

读取 Linux 最近 1、5、15 分钟的平均负载。`--windows` 可选择其中一个或多个窗口，默认返回全部。每个窗口只能选择一次，结果按请求顺序返回。

## 权限、数据和资源

| 项目 | 行为 |
| --- | --- |
| 普通权限 | 在普通沙箱中以 `system.read` 读取 `/proc/loadavg` 的前三列。不写文件，不请求额外权限 |
| 数据去向 | 不发起网络请求。通过标准输出交给 Agent 的报告包含插件与时间信息，每行仅含窗口、负载值和读取状态。省略原始行、进程计数和最后一个 PID |
| 读取失败 | 文件不可读或数值无效时，保留所选窗口并标记为不可用。例如 1 分钟窗口返回 `{"window_min":1,"load":null,"status":"unavailable"}`。真实的零负载仍为 `0` 和 `ok` |
| 运行上限 | 每次最多 5 秒，地址空间 16 MiB，标准输出 4096 字节，标准错误 1024 字节。最短调用间隔 60 秒，缓存 15 秒 |
| 依赖 | 仅使用 Rust 标准库 |

社区 v1.1 投稿仅支持普通权限。按[权限分级规范](https://github.com/milo-dev-tools/featherprobe/blob/main/docs/plugin-permissions.md)在 `manifest.permissions` 中声明所需能力，不添加档位字段。Agent 0.9.0 的高级权限功能不会授予此示例读取受保护日志的能力。

若需要读取受保护数据、执行管理操作，或进行跑分、带宽测速等高消耗测试，请先[提交专项审核提案](https://github.com/milo-dev-tools/featherprobe-plugins/issues/new?template=capability-review.yml)。高消耗与权限等级分别评估。

## 在插件目录中试跑

```sh
cargo test --locked --offline
cargo run --quiet --locked --offline -- --version
cargo run --quiet --locked --offline -- --json
cargo run --quiet --locked --offline -- --json --windows 15,1
```

可对照[清单草稿](plugin.draft.json)和[虚构报告样本](report.example.json)理解行键和 `coverage`。示例只拼接固定枚举和已校验数值，增加自由文本时请使用 JSON 序列化库。

[返回投稿指南](../CONTRIBUTING.md)

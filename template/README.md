# v1.1 Rust 教学模板

本示例来自 [FeatherProbe 插件标准](https://github.com/milo-dev-tools/featherprobe/tree/0e75ec5e50a4e751863ed6d15ef029ca8cb3fc9d/docs/plugin-v1.1/template)。在仓库根目录使用 [tools/new.py](../tools/new.py) 创建自己的插件。模板的 `nodepulse-load` 为官方保留 ID。

示例读取 Linux 的 `/proc/loadavg` 前三列，用 `system.read` 权限获取 1、5、15 分钟平均负载。文件无法读取时，结果的 `status` 为 `unavailable`，`load` 为 `null`。它不发起网络请求，也不依赖第三方 crate。

在当前目录中可直接试跑。

```sh
cargo test --locked --offline
cargo run --quiet --locked --offline -- --version
cargo run --quiet --locked --offline -- --json
cargo run --quiet --locked --offline -- --json --windows 15,1
```

`windows` 是枚举列表。每个窗口只出现一次，结果按请求顺序返回。可对照[清单草稿](plugin.draft.json)和[固定报告](report.example.json)理解行键和 `coverage`。示例只拼接固定枚举和已校验数值，增加自由文本时请使用 JSON 序列化库。

[返回投稿指南](../CONTRIBUTING.md)

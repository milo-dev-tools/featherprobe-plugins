"""从官方 Rust 示例生成一个新插件目录。"""
import argparse
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate import ROOT, validate_slug


def create(slug, author):
    validate_slug(slug)
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?", author):
        raise ValueError("请填写 GitHub 用户名，不带 @")
    template = ROOT / "template"
    # Keep generated instructions in sync with the example's permissions and limits.
    _, _, readme = (template / "README.md").read_text(encoding="utf-8").partition("<!-- plugin-readme -->")
    if not readme.strip():
        raise ValueError("模板缺少插件说明")
    dest = ROOT / "plugins" / slug
    if dest.parent.is_symlink():
        raise ValueError("plugins 不能是符号链接")
    dest.mkdir(parents=True)
    for name in ("Cargo.toml", "Cargo.lock", ".gitignore", "src/main.rs", "tests/cli.rs",
                 "plugin.draft.json", "report.example.json"):
        path = dest / name
        path.parent.mkdir(parents=True, exist_ok=True)
        data = (template / name).read_text(encoding="utf-8").replace("featherprobe-load", "featherprobe-" + slug)
        if name == "plugin.draft.json":
            doc = json.loads(data)
            doc["metadata"]["author"] = "@" + author
            doc["manifest"]["name"] = slug
            data = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
        path.write_text(data, encoding="utf-8")
    (dest / "README.md").write_text(
        f"# {slug}\n\n作者 @{author}\n\n"
        + readme.lstrip().replace("(../CONTRIBUTING.md)", "(../../CONTRIBUTING.md)"),
        encoding="utf-8")
    print(f"已创建 plugins/{slug}/，请替换示例逻辑、说明和样本。")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("slug", help="例如 my-plugin")
    cli.add_argument("author", help="GitHub 用户名，不带 @")
    args = cli.parse_args()
    try:
        create(args.slug, args.author)
    except (OSError, ValueError) as error:
        sys.exit(f"创建失败　{error}")

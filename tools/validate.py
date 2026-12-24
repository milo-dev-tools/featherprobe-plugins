"""Validate a local authoring directory or one GitHub pull request."""
import argparse
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile

try:
    import tomllib
except ImportError:
    import tomli as tomllib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "docs/plugin-v1.1"))
import check  # Trusted v1.1 checker, loaded from the base commit in CI.
from icon_svg import validate_icon

RESERVED = {"agent", "media", "load", "trace", "backtrace", "docker", "security", "benchmark", "ipquality"}
REQUIRED = {"Cargo.toml", "Cargo.lock", "src/main.rs", "README.md",
            "plugin.draft.json", "report.example.json"}
OPTIONAL = {".gitignore", "LICENSE", "LICENSE.md", "LICENSE.txt", "icon.svg"}
LIMIT = 512 * 1024
TARGETS = ("x86_64-unknown-linux-musl", "aarch64-unknown-linux-musl")
ORDINARY = {"network.https", "network.icmp", "system.read"}
PROPOSAL = "https://github.com/milo-dev-tools/featherprobe-plugins/issues/new?template=capability-review.yml"
require = check.require


def validate_slug(slug):
    require(len(slug) <= 38 and re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", slug),
            "插件目录名必须用小写字母开头，仅含小写字母、数字和单个连字符，最多 38 字符")
    require(slug not in RESERVED, "该名称已由官方保留")


def valid_name(name):
    return name in REQUIRED | OPTIONAL or re.fullmatch(
        r"(?:src|tests)/(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+\.(?:rs|json)", name)


def git(*args):
    return subprocess.check_output(["git", "--no-replace-objects", *args], cwd=ROOT)


def changes(base, head):
    for sha in (base, head):
        require(re.fullmatch("[0-9a-f]{40}", sha), "需要完整的提交 SHA")
    ancestor = git("merge-base", base, head).decode("ascii").strip()
    # No rename detection: moving a file out of another plugin must count twice.
    paths = git("diff", "--no-ext-diff", "--no-renames", "--name-only", "-z",
                ancestor, head, "--").decode("ascii").split("\0")[:-1]
    require(0 < len(paths) <= 100, "每个 PR 仅接受 1 至 100 个文件变更")
    slugs = set()
    for path in paths:
        parts = path.split("/", 2)
        require(len(parts) == 3 and parts[0] == "plugins" and valid_name(parts[2]),
                "变更只能包含 plugins/<slug>/ 下允许的插件文件")
        slugs.add(parts[1])
    require(len(slugs) == 1, "请将多个插件拆分成独立 PR")
    slug = slugs.pop()
    validate_slug(slug)
    require(not git("diff", "--no-ext-diff", "--name-only", ancestor, base,
                    "--", f"plugins/{slug}"), "目标插件已在主分支更新，请同步 main 后重试")
    return slug


def staged_files(head, slug):
    prefix = f"plugins/{slug}/"
    entries = git("ls-tree", "-rlz", head, "--", prefix).split(b"\0")[:-1]
    for row in entries:
        meta, path = row.decode("ascii").split("\t", 1)
        mode, kind, sha, size = meta.split()
        require(kind == "blob" and mode == "100644" and path.startswith(prefix),
                "仅接收普通文本文件，禁止符号链接、可执行文件和子模块")
        require(int(size) <= LIMIT, "单文件大小不得超过 512 KiB")
        yield path[len(prefix):], git("cat-file", "blob", sha)


def local_files(root):
    require(not root.parent.is_symlink() and not root.is_symlink() and root.is_dir(),
            "插件目录缺失或为符号链接")
    for folder, dirs, names in os.walk(root):
        if Path(folder) == root and "target" in dirs:
            dirs.remove("target")  # Local cargo output never enters staging.
        for name in dirs:
            require(not (Path(folder) / name).is_symlink(), "不允许符号链接目录")
        for name in names:
            path = Path(folder) / name
            require(stat.S_ISREG(path.lstat().st_mode) and not path.stat().st_mode & 0o111,
                    "仅接收不可执行的普通文件")
            yield path.relative_to(root).as_posix(), check.read(path, LIMIT)


def stage(files, dest):
    found = set()
    total = 0
    for name, data in files:
        require(valid_name(name) and name not in found, "文件名或文件类型不受支持，详见 CONTRIBUTING.md")
        found.add(name)
        total += len(data)
        require(len(found) <= 100 and total <= 4 * 1024 * 1024, "插件源码超过 100 个文件或 4 MiB")
        if name == "icon.svg":
            validate_icon(data)
        require(b"\x00" not in data and data.decode("utf-8").strip(), "请移除二进制文件或空文件")
        path = dest / name
        path.parent.mkdir(exist_ok=True, parents=True)
        with path.open("xb") as out:
            out.write(data)
    require(REQUIRED <= found, "缺少文件 " + ", ".join(sorted(REQUIRED - found)))
    require(any(n.startswith("tests/") and n.endswith(".rs") for n in found),
            "请在 tests/ 下提供 Rust 测试")


def check_update(old, doc):
    before, now = old["manifest"], doc["manifest"]
    require(old["metadata"]["author"] == doc["metadata"]["author"], "原作者变更需单独审核")
    require(before["id"] == now["id"], "更新不能更换 ID")
    version = lambda m: tuple(map(int, m["version"].split(".")))
    require(version(now) > version(before), "请递增插件版本")
    require(set(now["permissions"]) <= set(before["permissions"]), "更新不能扩大权限")
    for name, previous in before["limits"].items():
        value = now["limits"][name]
        require(value >= previous if name == "min_interval_sec" else value <= previous,
                f"更新不能放宽 {name}")


def check_submission_scope(doc):
    """Explain community restrictions before generic v1.1 schema errors."""
    if not isinstance(doc, dict):
        return  # The schema below checks all types and required fields.
    manifest = doc.get("manifest")
    if not isinstance(manifest, dict):
        return
    flags = {"tier", "permission_tier", "permission_profile", "advanced", "high_cost", "capabilities", "optional"}
    for part in (doc, manifest, doc.get("metadata")):
        require(not isinstance(part, dict) or not flags.intersection(part),
                "清单不能自行声明权限档位、节点能力或高消耗标记。请只在 manifest.permissions 声明具体权限。"
                f"需要专项审核请提交提案 {PROPOSAL}")
    permissions = manifest.get("permissions")
    names = {p for p in permissions if isinstance(p, str)} if isinstance(permissions, list) else set()
    require("cost" not in doc and manifest.get("category") != "benchmark"
            and not names.intersection(check.BUDGETS),
            f"高消耗测试尚未开放投稿。请先说明单次资源预算并提交提案 {PROPOSAL}")
    require(names <= ORDINARY,
            "社区 v1.1 只接受普通权限 system.read、network.https 或单独的 network.icmp。"
            f"如需高级权限请先提交提案 {PROPOSAL}")


def validate_package(folder, slug, author, base):
    validators = check.validators()
    doc = check.parse(check.read(folder / "plugin.draft.json", 32768))
    check_submission_scope(doc)
    check.validate(validators["draft"], doc)
    check.check_descriptor(doc)
    m = doc["manifest"]
    require(m["id"] == "featherprobe-" + slug, "插件 ID 与目录名不符")
    login = doc["metadata"]["author"]
    require(re.fullmatch(r"@[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?", login)
            and (author is None or login == "@" + author),
            "请将 metadata.author 设为提交 PR 的 @GitHub用户名")
    require(m["category"] in ("network", "system") and m["limits"]["memory_mib"] <= 40,
            "仅支持 system 或 network，地址空间上限为 40 MiB")
    check.check_report(doc, folder / "report.example.json", check.parameters(m, {}), validators["report"])
    cargo = tomllib.loads((folder / "Cargo.toml").read_text(encoding="utf-8"))
    package = cargo.get("package")
    require(isinstance(package, dict) and package.get("name") == m["id"]
            and package.get("version") == m["version"], "Cargo 包名和版本须与清单一致")
    require(not {"patch", "replace", "workspace"} & cargo.keys() and not package.get("build"),
            "请使用独立 crate，移除自定义构建钩子和依赖覆盖")
    for target in [cargo, *cargo.get("target", {}).values()]:
        for key in ("dependencies", "dev-dependencies", "build-dependencies", "dev_dependencies", "build_dependencies"):
            for spec in target.get(key, {}).values():
                require(isinstance(spec, str) or isinstance(spec, dict)
                        and not {"git", "path", "registry", "registry-index", "workspace"} & spec.keys(),
                        "只接受来自 crates.io 的锁定依赖")
    lock = tomllib.loads((folder / "Cargo.lock").read_text(encoding="utf-8"))
    roots = []
    for crate in lock.get("package", []):
        if "source" in crate:
            require(crate["source"] == "registry+https://github.com/rust-lang/crates.io-index"
                    and re.fullmatch(r"[0-9a-f]{64}", crate.get("checksum", "")), "依赖源或校验值不符合要求")
        else:
            roots.append((crate["name"], crate["version"]))
    require(roots == [(m["id"], m["version"])], "请更新 Cargo.lock")
    if base:
        previous = f"plugins/{slug}/plugin.draft.json"
        if git("ls-tree", base, "--", previous):
            check_update(check.parse(git("show", f"{base}:{previous}")), doc)
    grants = ", ".join(m["permissions"]) or "无"
    print(f'{m["id"]} v{m["version"]} · {login} · 普通权限 · {grants}', flush=True)
    if (folder / "icon.svg").is_file():
        print("icon.svg 已通过静态检查，请复核图案、来源与分发许可。", flush=True)
    if set(m["permissions"]) & {"network.https", "network.icmp"}:
        print("请核对 metadata.description 中的访问目标和外发数据，并复核权限不足时的处理。", flush=True)
    print("资源限制", m["limits"], flush=True)
    return m["id"]


def validate_binary(data, target):
    require(64 <= len(data) <= 4 * 1024 * 1024, "程序为空或超过 4 MiB")
    machine = 183 if target.startswith("aarch64") else 62
    require(data[:7] == b"\x7fELF\x02\x01\x01" and int.from_bytes(data[18:20], "little") == machine,
            f"{target} 产物的 ELF 架构不符")
    return data


def read_output(command, target):
    # Receive bounded stdout only. No path supplied by the build is opened on the host.
    with subprocess.Popen(command, stdout=subprocess.PIPE) as proc:
        data = proc.stdout.read(4 * 1024 * 1024 + 1)
        proc.stdout.close()
        require(proc.wait(timeout=60) == 0, f"{target} 构建失败")
    return validate_binary(data, target)


def run_cargo(folder, binary, test, build, isolated, output):
    tasks = []
    if test:
        tasks.append(["test", "--locked"])
    if build:
        for target in TARGETS:
            tasks.append(["build", "--locked", "--release", "--target", target, "--bin", binary])
    if not tasks:
        return
    if isolated:
        # Only cargo fetch has network. Neither the repository, workflow environment
        # nor a writable source tree enters any job executing contributor code.
        deps = folder.parent / "registry"
        deps.mkdir()
        image = "featherprobe-check:local"
        with (ROOT / "tools/Dockerfile").open("rb") as context:
            subprocess.run(["docker", "build", "-t", image, "-"], stdin=context, check=True)
        uid, gid = os.getuid() or 65534, os.getgid() or 65534
        if not os.getuid():
            os.chown(deps, uid, gid)
        docker = ["docker", "run", "--rm", "--read-only", "--cap-drop=ALL",
                  "--security-opt=no-new-privileges", "--user", f"{uid}:{gid}",
                  "--memory=4g", "--pids-limit=256", "--tmpfs", "/tmp:rw,exec,nosuid,size=3g,mode=1777",
                  "-v", f"{folder}:/plugin:ro", "-w", "/plugin"]
        subprocess.run([*docker, "-v", f"{deps}:/cargo", "-e", "CARGO_HOME=/cargo", image,
                        "cargo", "fetch", "--locked"], check=True)
        runner = [*docker, "--network=none", "-v", f"{deps}:/cache:ro", image, "sh", "-ec"]
        prepare = 'cp -R /cache /tmp/cargo; '
        results = {}
        for task in tasks:
            if task[0] == "test":
                subprocess.run([*runner, prepare + 'exec cargo "$@" --offline', "cargo", *task], check=True)
                continue
            target = task[task.index("--target") + 1]
            path = f"/tmp/target/{target}/release/{binary}"
            script = prepare + """
                file="$1"
                shift
                cargo "$@" --offline >&2
                test -f "$file"
                test "$(realpath "$file")" = "$file"
                test "$(stat -c %s "$file")" -le 4194304
                head -c 4194305 "$file"
            """
            name = f"{binary}-linux-{target.split('-')[0]}"
            results[name] = read_output([*runner, script, "cargo", path, *task], target)
        if output:
            output.mkdir(mode=0o700)
            for name, data in results.items():
                with (output / name).open("xb") as out:
                    out.write(data)
    else:
        env = {**os.environ, "CARGO_TARGET_DIR": str(folder.parent / "target")}
        for arch in ("X86_64", "AARCH64"):
            env.setdefault(f"CARGO_TARGET_{arch}_UNKNOWN_LINUX_MUSL_LINKER", "rust-lld")
        for task in tasks:
            subprocess.run(["cargo", *task], cwd=folder, env=env, check=True)
            if task[0] == "build":
                target = task[task.index("--target") + 1]
                path = folder.parent / "target" / target / "release" / binary
                validate_binary(check.read(path, 4194304), target)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--plugin", help="开发目录名，不带 plugins/ 前缀")
    mode.add_argument("--base", help="PR 目标分支提交 SHA")
    cli.add_argument("--head", help="PR 提交 SHA")
    cli.add_argument("--author", help="PR 提交者的 GitHub 用户名，不带 @")
    cli.add_argument("--test", action="store_true", help="运行 Rust 测试")
    cli.add_argument("--build", action="store_true", help="编译 Linux 双架构")
    cli.add_argument("--output", type=Path, help="仅在 PR 隔离测试和编译成功后将两个程序写到新目录")
    args = cli.parse_args()
    if args.output:
        require(args.base and args.test and args.build and not os.path.lexists(args.output),
                "--output 需要 PR 模式、--test、--build 和不存在的新目录")
    if args.base is not None:
        require(args.base and args.head and args.author, "PR 需要 --base、--head 和 --author")
        slug = changes(args.base, args.head)
        files = staged_files(args.head, slug)
    else:
        require(args.head is None, "使用 --head 时须指定 --base")
        slug = args.plugin
        validate_slug(slug)
        files = local_files(ROOT / "plugins" / slug)
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp) / "plugin"
        stage(files, folder)
        binary = validate_package(folder, slug, args.author, args.base)
        run_cargo(folder, binary, args.test, args.build, bool(args.base), args.output)
    print("投稿校验通过")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError, AttributeError, RecursionError,
            subprocess.CalledProcessError) as error:
        sys.exit(f"校验失败　{error}")

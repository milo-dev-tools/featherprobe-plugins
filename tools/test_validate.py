"""Local, disposable Git fixtures for submission and CI checks."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "docs/plugin-v1.1"))
from icon_svg import MAX_ICON_BYTES, validate_icon


class IconTests(unittest.TestCase):
    header = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
    shape = b'<circle cx="32" cy="32" r="31" fill="#fF0"/>'

    def wrap(self, children):
        return self.header + children + b"</svg>"

    def test_exact_bytes_for_signing(self):
        data = (ROOT / "template/icon.svg").read_bytes()
        self.assertEqual(validate_icon(data), data)
        shapes = self.wrap(self.shape + b"""
          <g stroke="#345678" fill="none" opacity="0.85" stroke-linejoin="round">
            <rect x="14" y="19" width="16" height="4" rx="1"/>
            <line x1="4" x2="60" y1="50" y2="48"/>
            <ellipse cx="18" cy="24" rx="16" ry="11"/>
            <polygon points="1 2 3 4 5 6"/>
            <polyline points="0,0 32,32 10,20"/>
            <path d="M18 12l8-2Q30 3 34 16Z"/>
          </g>""")
        self.assertEqual(validate_icon(shapes), shapes)
        padded = shapes.ljust(MAX_ICON_BYTES, b" ")
        self.assertEqual(validate_icon(padded), padded)
        with self.assertRaises(ValueError):
            validate_icon(padded + b" ")

    def test_only_static_local_shapes(self):
        for fragment in (
            b"<script/>", b"<foreignObject/>", b"<style/>", b"<animate/>", b"<text>Title</text>",
            b'<image href="https://example.invalid/"/>', b'<use href="#shape"/>',
            b'<path d="M1 1h4" onload="x"/>', b'<g xmlns="urn:test"/>', b'<g xmlns:x="urn:x"/>',
            b'<g fill="url(#a)"/>', b'<g stroke="&#35;fff"/>', b'<g style="fill:red"/>',
            b'<g fill="#fff" fill="#abc"/>', b'<g opacity="2"/>', b'<g opacity="NaN"/>',
            b'<?xml-stylesheet href="test.css"?>', b"<!-- note -->", b"<![CDATA[x]]>", b"txt",
            b'<path d="M1 1L3"/>', b'<path d="M1 1X3 3"/>', b'<path d="M1 2A1 1 0 3 4 8 8"/>',
            b'<path d="M1 1L5000 1"/>', b'<rect width="-2" height="4"/>', b'<polygon points="1 2 3"/>',
            b'<circle r="12"><line/></circle>', b"<svg/>", b"<g>", self.shape * 127,
            b"<g>" * 7 + self.shape + b"</g>" * 7,
        ):
            with self.subTest(fragment=fragment[:40]), self.assertRaisesRegex(ValueError, "icon.svg"):
                validate_icon(self.wrap(self.shape + fragment))

    def test_envelope(self):
        valid = self.wrap(self.shape)
        for data in (b"", self.wrap(b""), valid + valid, b"<!DOCTYPE svg>" + valid,
                     valid.replace(b"0 0 64 64", b"0 0 64 42"), valid.replace(b"xmlns", b"x"),
                     valid.replace(b"<svg ", b'<svg width="64" height="1024" '),
                     valid.decode().encode("utf-16-le"), b"\xef\xbb\xbf" + valid):
            with self.subTest(data=data[:40]), self.assertRaisesRegex(ValueError, "icon.svg"):
                validate_icon(data)


class SubmitTests(unittest.TestCase):
    def command(self, *cmd, ok=True):
        run = subprocess.run(cmd, cwd=self.root, text=True, capture_output=True)
        self.assertEqual(run.returncode == 0, ok, (cmd, run.stdout, run.stderr))
        self.assertNotIn("Traceback", run.stderr)
        return run.stdout.strip() if ok else run.stderr.strip()

    def snapshot(self, parent=None):
        self.command("git", "add", "-A")
        tree = self.command("git", "write-tree")
        args = ["-p", parent] if parent else []
        return self.command("git", "commit-tree", tree, "-m", "test fixture", *args)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        shutil.copyfile(ROOT / ".gitignore", self.root / ".gitignore")
        self.plugin = self.root / "plugins" / "sample"
        for source in ("docs", "template", "tools"):
            shutil.copytree(ROOT / source, self.root / source, ignore=shutil.ignore_patterns("__pycache__"))
        self.command("git", "init", "--quiet")
        self.command("git", "config", "user.email", "fixture@example.invalid")
        self.command("git", "config", "user.name", "Fixture")
        self.command("git", "config", "commit.gpgsign", "false")
        self.base = self.snapshot()
        self.command(sys.executable, "-I", "tools/new.py", "sample", "octocat")

    def check(self, *args, author="octocat", head=None, ok=False):
        return self.command(sys.executable, "-I", "tools/validate.py", "--base", self.base,
                            "--head", head or self.snapshot(self.base), "--author", author, *args, ok=ok)

    def test_valid_and_matching_commit(self):
        sha = self.snapshot(self.base)
        (self.plugin / "plugin.draft.json").write_text("bad")
        self.assertIn("system.read", self.check(head=sha, ok=True))
        self.check(head=sha, author="impostor")

    def test_optional_icon_in_local_and_pr_checks(self):
        path = self.plugin / "icon.svg"
        local = (sys.executable, "-I", "tools/validate.py", "--plugin", "sample")
        self.assertFalse(path.exists())
        self.assertNotIn("icon.svg", self.command(*local))
        shutil.copyfile(ROOT / "template/icon.svg", path)
        self.assertIn("icon.svg", self.command(*local))
        draft = self.plugin / "plugin.draft.json"
        original = draft.read_bytes()
        external = json.loads(original)
        external["metadata"]["icon"] = "https://example.invalid/icon.svg"
        draft.write_text(json.dumps(external))
        self.assertIn("icon", self.command(*local, ok=False))
        draft.write_bytes(original)
        sha = self.snapshot(self.base)
        path.write_text("<svg/>")
        self.assertIn("icon.svg", self.check(head=sha, ok=True))
        self.assertIn("icon.svg", self.command(*local, ok=False))
        self.assertIn("icon.svg", self.check())
        path.rename(self.plugin / "src" / "icon.svg")
        self.check()

    def test_ordinary_permissions_and_example(self):
        readme = (self.plugin / "README.md").read_text(encoding="utf-8")
        for text in ("system.read", "/proc/loadavg", "unavailable", "capability-review.yml"):
            self.assertIn(text, readme)
        path = self.plugin / "plugin.draft.json"
        draft = json.loads(path.read_bytes())
        for permissions in ([], ["system.read"], ["network.https", "system.read"], ["network.icmp"]):
            with self.subTest(permissions=permissions):
                draft["manifest"].update(permissions=permissions, category="network")
                draft["metadata"].update(min_agent_version="0.6.0", description="测试 example.invalid，目标可见出口 IP。")
                path.write_text(json.dumps(draft))
                result = self.check(ok=True)
                self.assertIn("普通权限", result)
                if any(p.startswith("network.") for p in permissions):
                    self.assertIn("metadata.description", result)
        draft["metadata"]["min_agent_version"] = "0.5.0"
        path.write_text(json.dumps(draft))
        self.assertIn("0.6.0", self.check())
        draft["manifest"]["permissions"].append("system.read")
        path.write_text(json.dumps(draft))
        self.check()

    def test_cannot_self_grant_or_request_private_operations(self):
        path = self.plugin / "plugin.draft.json"
        raw = path.read_bytes()
        for section, key, value in [
            (None, "permission_profile", {"tier": "advanced"}),
            ("metadata", "tier", "advanced"),
            ("manifest", "capabilities", ["plugin_ssh_summary_v1"]),
            ("manifest", "permissions", ["ssh_summary"]),
            ("manifest", "permissions", ["system.read", "docker.socket"]),
            ("manifest", "permissions", ["root"]),
        ]:
            with self.subTest(section=section, key=key, value=value):
                draft = json.loads(raw)
                part = draft[section] if section else draft
                part[key] = value
                path.write_text(json.dumps(draft))
                self.assertIn("capability-review.yml", self.check())
        for invalid in (None, "system.read", [{}], [1], ["system.read", "system.read"]):
            draft = json.loads(raw)
            draft["manifest"]["permissions"] = invalid
            path.write_text(json.dumps(draft))
            self.check()

    def test_resource_budgets_are_proposals_even_for_valid_v1_1_drafts(self):
        path = self.plugin / "plugin.draft.json"
        raw = path.read_bytes()
        for permission, budget in (("network.bulk", "network_bytes"), ("cpu.benchmark", "cpu_threads"),
                                   ("disk.temporary", "temporary_bytes")):
            with self.subTest(permission=permission):
                draft = json.loads(raw)
                draft["manifest"].update(permissions=[permission], cache_ttl_sec=0)
                draft["cost"] = {budget: 1}
                path.write_text(json.dumps(draft))
                self.command(sys.executable, "-I", "docs/plugin-v1.1/check.py", "--draft", str(path),
                             "--report", str(self.plugin / "report.example.json"))
                self.assertIn("高消耗", self.check())
                del draft["cost"]
                path.write_text(json.dumps(draft))
                self.assertIn("高消耗", self.check())
        draft = json.loads(raw)
        draft["manifest"]["category"] = "benchmark"
        path.write_text(json.dumps(draft))
        self.assertIn("高消耗", self.check())

    def test_reject_outside_or_multiple(self):
        other = self.root / "tools/validate.py"
        other.write_text(other.read_text(encoding="utf-8") + "\n")
        self.check()
        other.write_bytes((ROOT / "tools/validate.py").read_bytes())
        second = self.root / "plugins/other"
        second.mkdir()
        (second / "README.md").write_text("mixed")
        self.check()

    def test_reject_symlinks_and_binaries(self):
        extra = self.plugin / "src/extra.rs"
        extra.symlink_to("../../tools/validate.py")
        self.check()
        extra.unlink()
        extra.write_bytes(b"abc\0def")
        self.check()
        extra.unlink()
        (self.plugin / "plugin.json").write_text("{}")
        self.check()

    def test_reject_reserved_or_mismatched(self):
        reserved = self.root / "plugins/docker"
        self.plugin.rename(reserved)
        self.assertIn("官方保留", self.check())
        reserved = reserved.rename(self.root / "plugins/security")
        self.assertIn("官方保留", self.check())
        reserved = reserved.rename(self.root / "plugins/benchmark")
        self.assertIn("官方保留", self.check())
        reserved = reserved.rename(self.root / "plugins/ipquality")
        self.assertIn("官方保留", self.check())
        reserved.rename(self.root / "plugins/other")
        self.assertIn("ID 与目录名不符", self.check())

    def test_sample_and_limits(self):
        draft_path = self.plugin / "plugin.draft.json"
        draft = json.loads(draft_path.read_bytes())
        draft["manifest"]["limits"]["memory_mib"] = 41
        draft_path.write_text(json.dumps(draft))
        self.check()
        draft["manifest"]["limits"]["memory_mib"] = 32
        draft_path.write_text(json.dumps(draft))
        (self.plugin / "report.example.json").write_text("{}\n")
        self.check()

    def test_update(self):
        self.base = self.snapshot(self.base)
        (self.plugin / "README.md").write_text("no version bump")
        self.check()
        for f in ("Cargo.toml", "Cargo.lock", "plugin.draft.json", "report.example.json"):
            path = self.plugin / f
            path.write_text(path.read_text().replace("0.1.0", "0.1.1"))
        self.check(ok=True)
        path = self.plugin / "plugin.draft.json"
        path.write_text(path.read_text().replace("system.read", "network.https"))
        self.check()

    def test_refuse_local_exports(self):
        self.command(sys.executable, "-I", "tools/validate.py", "--plugin", "sample", "--output", "bin", ok=False)
        self.check("--test", "--build", "--output", str(self.plugin))
        self.assertFalse((self.root / "bin").exists())

    @unittest.skipUnless(os.environ.get("FP_TEST_DOCKER") == "1", "Set FP_TEST_DOCKER=1 for isolated Linux builds")
    def test_isolated_build(self):
        out = self.root / "output"
        shutil.copyfile(ROOT / "template/icon.svg", self.plugin / "icon.svg")
        report = self.check("--test", "--build", "--output", str(out), ok=True)
        self.assertIn("icon.svg", report)
        print(report)
        names = {"featherprobe-sample-linux-x86_64": 62, "featherprobe-sample-linux-aarch64": 183}
        self.assertEqual(set(p.name for p in out.iterdir()), names.keys())
        for name, cpu in names.items():
            artifact = out / name
            self.assertFalse(artifact.is_symlink())
            self.assertLessEqual(artifact.stat().st_size, 4194304)
            data = artifact.read_bytes()
            self.assertEqual(data[:4], b"\x7fELF")
            self.assertEqual(int.from_bytes(data[18:20], "little"), cpu)


if __name__ == "__main__":
    unittest.main(verbosity=2)

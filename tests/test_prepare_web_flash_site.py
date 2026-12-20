#!/usr/bin/env python3
"""网页刷写站点生成器的离线回归测试。"""

import hashlib
import importlib.util
import json
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
MODULE_PATH = ROOT / "scripts" / "tools" / "prepare_web_flash_site.py"
SPEC = importlib.util.spec_from_file_location("prepare_web_flash_site", MODULE_PATH)
web_flash = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(web_flash)


class WebFlashSiteTest(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.base = Path(self.temp_dir.name)
        self.source = self.base / "source"
        self.source.mkdir()
        (self.source / "ble-monitor.html").write_text(
            "<!doctype html><title>BikePower</title>\n", encoding="utf-8"
        )
        self.assets = self.base / "assets"
        self.assets.mkdir()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_production_site_includes_dialog_adapter(self):
        with patch.object(sys, 'path', [str(ROOT / 'scripts/tools'), *sys.path]):
            site = web_flash.initialize_site(ROOT / "tools/web", self.base / "site")
        self.assertEqual((site / "flash-dialog.js").read_bytes(), (ROOT / "tools/web/flash-dialog.js").read_bytes())
        self.assertIn('<script src="./flash-dialog.js"></script>', (site / "index.html").read_text(encoding="utf-8"))
        self.assertEqual((site / "agent-prompt.js").read_bytes(), (ROOT / "tools/web/agent-prompt.js").read_bytes())
        self.assertIn('./agent-prompt.js', (site / "index.html").read_text(encoding="utf-8"))
        for name in ("listing-share.js", "listing-share.css", "agent-flash.js", "serial-runtime.js", "mobile-agent.js"):
            self.assertFalse((site / name).exists(), f"已移除的模块不得随站点打包: {name}")
        for name in ("zwift.svg", "mywhoosh.png", "onelap.png", "qidou.png"):
            self.assertEqual(
                (site / "platform-logos" / name).read_bytes(),
                (ROOT / "tools/web/platform-logos" / name).read_bytes(),
                "官方 Logo 必须随 Pages 同源打包",
            )
            self.assertIn(f'./platform-logos/{name}', (site / "index.html").read_text(encoding="utf-8"))
        for name in ("usage-demo.mp4", "usage-demo-poster.jpg", "usage-demo-light.mp4", "usage-demo-poster-light.jpg"):
            self.assertEqual(
                (site / name).read_bytes(),
                (ROOT / "tools/web" / name).read_bytes(),
                "使用演示视频与封面必须随 Pages 同源打包",
            )
            self.assertIn(f'./{name}', (site / "index.html").read_text(encoding="utf-8"))

    def test_site_materializes_referenced_canonical_manual_image(self):
        (self.source / "ble-monitor.html").write_text(
            '<img src="manual-images/hardware-pinout.svg">',
            encoding="utf-8",
        )
        site = web_flash.initialize_site(self.source, self.base / "site")
        self.assertEqual(
            (site / "manual-images/hardware-pinout.svg").read_bytes(),
            (ROOT / "docs/images/hardware-pinout.svg").read_bytes(),
        )

    def test_production_site_publishes_flash_skill(self):
        with patch.object(sys, 'path', [str(ROOT / 'scripts/tools'), *sys.path]):
            site = web_flash.initialize_site(ROOT / "tools/web", self.base / "site")
        for rel in ("SKILL.md", "scripts/flash.py"):
            self.assertEqual(
                (site / "skills/bikepower-flash" / rel).read_bytes(),
                (ROOT / ".trae/skills/bikepower-flash" / rel).read_bytes(),
                f"Skill 文件必须随 Pages 同源发布: {rel}",
            )
        self.assertFalse((site / "skills/bikepower-flash/scripts/__pycache__").exists())

    def test_missing_flash_skill_blocks_site_build(self):
        with patch.object(web_flash, "SKILL_DIR", self.base / "missing-skill"):
            with self.assertRaisesRegex(RuntimeError, "刷写 Skill 文件缺失"):
                web_flash.initialize_site(self.source, self.base / "site")

    def test_site_rejects_missing_manual_image(self):
        (self.source / "ble-monitor.html").write_text(
            '<img src="manual-images/missing-image.svg">',
            encoding="utf-8",
        )
        with self.assertRaisesRegex(RuntimeError, "配图不存在"):
            web_flash.initialize_site(self.source, self.base / "site")

    def test_site_records_page_build_separately_from_firmware_release(self):
        with patch.object(web_flash, "utc_now", return_value="2026-11-04T10:56:24Z"):
            site = web_flash.initialize_site(self.source, self.base / "site")
        info = site / "site-info.json"
        self.assertTrue(info.is_file(), "页面构建元数据必须独立生成")
        metadata = json.loads(info.read_text())
        self.assertEqual(metadata["built_at"], "2026-11-04T10:56:24Z")
        self.assertRegex(metadata["commit"], r"^[0-9a-f]{40}$")
        self.assertIsInstance(metadata["dirty"], bool)
        self.assertNotIn("published_at", metadata)

    def make_asset(self, name, payload):
        path = self.assets / name
        path.write_bytes(payload)
        return {"name": name, "browser_download_url": path.as_uri()}

    def make_release(self, bad_board=""):
        assets = []
        for board, payload in (
            ("generic-c3", b"generic merged firmware"),
            ("m5stamp-c3", b"m5stamp merged firmware"),
        ):
            name = f"{board}-v4.1.1.bin"
            assets.append(self.make_asset(name, payload))
            digest = hashlib.sha256(payload).hexdigest()
            if board == bad_board:
                digest = "0" * 64
            assets.append(self.make_asset(name + ".sha256", f"{digest}  {name}\n".encode()))

        old_name = "bikepower-c-generic-c3-v4.1.0-stable-fix-gabcdef0.bin"
        assets.extend(
            [
                self.make_asset(old_name, b"old firmware"),
                self.make_asset(
                    old_name + ".sha256",
                    (hashlib.sha256(b"old firmware").hexdigest() + f"  {old_name}\n").encode(),
                ),
                self.make_asset("bikepower-c-release-v4.1.1.zip", b"not a flash image"),
            ]
        )
        return {
            "_provider": "fixture",
            "tag_name": "v4.1.1",
            "published_at": "2026-08-11T08:00:00Z",
            "html_url": "https://example.invalid/releases/v4.1.1",
            "assets": assets,
        }

    def test_generates_verified_dual_board_manifests(self):
        site = web_flash.initialize_site(self.source, self.base / "site")
        latest = web_flash.materialize_release(
            site, self.make_release(), allow_file=True
        )

        self.assertTrue((site / "index.html").is_file())
        self.assertTrue(latest["available"])
        self.assertEqual(latest["version"], "4.1.1")
        self.assertEqual(set(latest["boards"]), {"generic-c3", "m5stamp-c3"})
        self.assertFalse(any("v4.1.0" in path.name for path in (site / "firmware").iterdir()))

        disk_latest = json.loads((site / "firmware" / "latest.json").read_text())
        self.assertEqual(disk_latest["provider"], "fixture")
        for board in ("generic-c3", "m5stamp-c3"):
            board_info = disk_latest["boards"][board]
            firmware = site / board_info["download"]
            self.assertTrue(firmware.is_file())
            self.assertEqual(hashlib.sha256(firmware.read_bytes()).hexdigest(), board_info["sha256"])
            manifest = json.loads((site / board_info["manifest"]).read_text())
            self.assertEqual(manifest["new_install_improv_wait_time"], 0)
            self.assertFalse(manifest["new_install_prompt_erase"])
            expected_name = "BikePower C 通用版" if board == "generic-c3" else "BikePower C M5Stamp 版"
            self.assertEqual(manifest["name"], expected_name)
            self.assertEqual(manifest["builds"][0]["chipFamily"], "ESP32-C3")
            self.assertEqual(manifest["builds"][0]["parts"][0]["offset"], 0)
            self.assertEqual(manifest["builds"][0]["parts"][0]["path"], firmware.name)

    def make_versioned_release(self, version, boards=("generic-c3",), bad=False, body=""):
        assets = []
        for board in boards:
            payload = f"{board} firmware {version}".encode()
            name = f"bikepower-c-{board}-v{version}-stable-fix-g1234567.bin"
            assets.append(self.make_asset(name, payload))
            digest = "f" * 64 if bad else hashlib.sha256(payload).hexdigest()
            assets.append(self.make_asset(name + ".sha256", f"{digest}  {name}\n".encode()))
        return {
            "_provider": "fixture",
            "tag_name": f"v{version}",
            "published_at": "2026-08-01T08:00:00Z",
            "html_url": f"https://example.invalid/releases/v{version}",
            "body": body,
            "assets": assets,
        }

    def test_history_mirrors_verified_rollback_versions(self):
        site = web_flash.initialize_site(self.source, self.base / "site")
        latest_release = self.make_versioned_release("4.2.0", body="新版说明")
        latest = web_flash.materialize_release(site, latest_release, allow_file=True)
        history = [
            latest_release,  # GitHub 列表里也会包含最新版，必须去重
            self.make_versioned_release("4.1.3", body="x" * 2000),
            self.make_versioned_release("4.1.2", bad=True),
            self.make_versioned_release("4.1.1", boards=("generic-c3", "m5stamp-c3")),
            self.make_versioned_release("4.1.0"),
        ]
        index = web_flash.materialize_history(
            site, latest, latest_release, history, allow_file=True, limit=2
        )

        tags = [entry["tag"] for entry in index["releases"]]
        self.assertEqual(tags, ["v4.2.0", "v4.1.3", "v4.1.1"])
        self.assertTrue(index["releases"][0]["latest"])
        self.assertFalse(any(entry["latest"] for entry in index["releases"][1:]))
        self.assertEqual(index["skipped"][0]["tag"], "v4.1.2")
        self.assertIn("SHA256", index["skipped"][0]["reason"])
        self.assertLessEqual(len(index["releases"][1]["notes"]), web_flash.NOTES_EXCERPT_MAX + 1)
        self.assertEqual(set(index["releases"][2]["boards"]), {"generic-c3", "m5stamp-c3"})
        self.assertFalse((site / "firmware" / "v4.1.0").exists())

        disk = json.loads((site / "firmware" / "releases.json").read_text())
        self.assertEqual(disk["latest"], "v4.2.0")
        for entry in disk["releases"]:
            for board_info in entry["boards"].values():
                self.assertTrue(board_info["download"].startswith("firmware/"))
                self.assertNotIn("..", board_info["download"])
                firmware = site / board_info["download"]
                self.assertEqual(
                    hashlib.sha256(firmware.read_bytes()).hexdigest(), board_info["sha256"]
                )
                manifest = json.loads((site / board_info["manifest"]).read_text())
                self.assertEqual(manifest["version"], entry["version"])
                self.assertEqual(manifest["builds"][0]["parts"][0]["path"], firmware.name)
        # 最新版仍写在 firmware/ 根目录，旧页面 latest.json 保持兼容
        self.assertTrue((site / "firmware" / "latest.json").is_file())
        self.assertEqual(
            json.loads((site / "firmware" / "latest.json").read_text())["tag"], "v4.2.0"
        )

    def test_release_notes_complete_and_version_bound(self):
        release = self.make_versioned_release("4.4.1", body="x" * 2000 + "末尾升级注意")
        info = {"boards": {"generic-c3": {}}, "tag": "v4.4.1", "version": "4.4.1"}
        entry = web_flash.release_entry(info, True, release)
        self.assertTrue(entry["notes_full"].endswith("末尾升级注意"))
        self.assertIn("手机配置页", entry["changes"]["summary"])
        self.assertTrue(entry["changes"]["fixed"])
        self.assertTrue(entry["changes"]["notes"])
        unknown = web_flash.release_entry({**info, "tag": "v99.0.0"}, False, release)
        self.assertEqual(unknown["changes"], {})
        self.assertNotEqual(unknown.get("changes"), entry["changes"])

    def test_all_current_versions_have_sourced_categories(self):
        notes = json.loads((ROOT / "tools/web/firmware-release-notes.json").read_text(encoding="utf-8"))
        self.assertEqual(set(notes["releases"]), {"v4.5.3", "v4.5.2", "v4.5.1", "v4.5.0", "v4.4.1", "v4.4.0", "v4.3.3", "v4.3.0", "v4.2.1", "v4.2.0", "v4.1.3"})
        for tag, item in notes["releases"].items():
            self.assertTrue(item["summary"])
            for key in ("added", "fixed", "improved", "web", "notes"):
                self.assertIsInstance(item[key], list)
            self.assertTrue(item["notes"])
            self.assertTrue(all(tag in url and url.startswith("https://github.com/MengEn-Ink/bikepower-c/") for url in item["sources"]))

    def test_history_rejects_unsafe_destination(self):
        site = web_flash.initialize_site(self.source, self.base / "site")
        with self.assertRaises(web_flash.ReleaseValidationError):
            web_flash.materialize_release(
                site, self.make_versioned_release("4.1.1"), allow_file=True,
                dest_rel="firmware/../escape",
            )

    def test_unavailable_writes_empty_release_index(self):
        site = web_flash.initialize_site(self.source, self.base / "site")
        web_flash.write_unavailable(site, ["none"])
        index = json.loads((site / "firmware" / "releases.json").read_text())
        self.assertEqual(index["releases"], [])

    def test_rejects_sha256_mismatch(self):
        site = web_flash.initialize_site(self.source, self.base / "site")
        with self.assertRaisesRegex(web_flash.ReleaseValidationError, "SHA256 校验失败"):
            web_flash.materialize_release(
                site, self.make_release(bad_board="m5stamp-c3"), allow_file=True
            )

    def test_missing_release_keeps_monitor_and_disables_flash(self):
        site = web_flash.initialize_site(self.source, self.base / "site")
        latest = web_flash.write_unavailable(site, ["GitHub 没有可用 Release"])

        self.assertFalse(latest["available"])
        self.assertTrue((site / "ble-monitor.html").is_file())
        disk_latest = json.loads((site / "firmware" / "latest.json").read_text())
        self.assertEqual(disk_latest["boards"], {})
        self.assertIn("GitHub", disk_latest["reason"])

    def test_cli_is_github_only_and_can_require_firmware(self):
        args = web_flash.parse_args(
            ["--site-dir", str(self.base / "site"), "--require-firmware"]
        )

        self.assertEqual(args.github_repo, "MengEn-Ink/bikepower-c")
        self.assertTrue(args.require_firmware)
        self.assertEqual(
            set(vars(args)),
            {"source_dir", "site_dir", "github_repo", "require_firmware", "release_json", "history"},
        )
        self.assertEqual(args.history, web_flash.DEFAULT_HISTORY)

    def test_rejects_path_traversal_and_nested_output(self):
        with self.assertRaises(web_flash.ReleaseValidationError):
            web_flash.safe_filename("../firmware.bin")
        with self.assertRaises(RuntimeError):
            web_flash.initialize_site(self.source, self.source / "site")

        existing = self.base / "existing-output"
        existing.mkdir()
        sentinel = existing / "keep.txt"
        sentinel.write_text("do not delete", encoding="utf-8")
        with self.assertRaisesRegex(RuntimeError, "拒绝递归覆盖"):
            web_flash.initialize_site(self.source, existing)
        self.assertEqual(sentinel.read_text(encoding="utf-8"), "do not delete")

    def test_allows_single_board_release(self):
        release = self.make_release()
        release["assets"] = [
            asset for asset in release["assets"] if "m5stamp-c3" not in asset["name"]
        ]
        _, _, selected = web_flash.select_firmware_assets(release)
        self.assertEqual(set(selected), {"generic-c3"})

    def test_keeps_previous_prefixed_short_names(self):
        release = self.make_release()
        for asset in release["assets"]:
            if asset["name"].startswith(("generic-c3-", "m5stamp-c3-")):
                asset["name"] = "bikepower-c-" + asset["name"]
        _, _, selected = web_flash.select_firmware_assets(release)
        self.assertEqual(set(selected), {"generic-c3", "m5stamp-c3"})

    def test_rejects_release_without_supported_board(self):
        release = self.make_release()
        release["assets"] = [
            asset for asset in release["assets"] if not any(board in asset["name"] for board in web_flash.BOARD_LABELS)
        ]
        with self.assertRaisesRegex(web_flash.ReleaseUnavailable, "没有受支持的板型"):
            web_flash.select_firmware_assets(release)


if __name__ == "__main__":
    unittest.main(verbosity=2)

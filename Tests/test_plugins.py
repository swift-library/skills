# SPDX-License-Identifier: Apache-2.0 WITH Swift-exception
"""Distribution regressions that could hide skills or change installation identity."""

import importlib.util
import json
from pathlib import Path
import tempfile
import unittest


ROOT = Path(__file__).resolve().parent.parent
CLAUDE_MARKETPLACE = Path(".claude-plugin/marketplace.json")
CODEX_MARKETPLACE = Path(".agents/plugins/marketplace.json")
CURSOR_MARKETPLACE = Path(".cursor-plugin/marketplace.json")
CURSOR_MANIFEST = Path(".cursor-plugin/plugin.json")
PLUGIN_MANIFESTS = ("plugin.json", ".claude-plugin/plugin.json", CURSOR_MANIFEST)
LANGUAGE_PLUGIN = Path("plugins/swift-lang-pm")
spec = importlib.util.spec_from_file_location("plugins", ROOT / "scripts/validate-plugins.py")
plugins = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plugins)


class PluginTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.plugin_roots = sorted(path.relative_to(ROOT) for path in (ROOT / "plugins").iterdir()
                                   if path.is_dir())
        manifests = [path / manifest for path in self.plugin_roots
                     for manifest in PLUGIN_MANIFESTS]
        for path in (CLAUDE_MARKETPLACE, CODEX_MARKETPLACE, CURSOR_MARKETPLACE, *manifests):
            target = self.root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((ROOT / path).read_bytes())
        for plugin in self.plugin_roots:
            self.add_skill(plugin.name, plugin)

    def add_skill(self, name, plugin=LANGUAGE_PLUGIN):
        path = self.root / plugin / "skills" / name
        path.mkdir(parents=True)
        (path / "SKILL.md").write_text(f"---\nname: {name}\ndescription: Test skill.\n---\n")

    def change(self, path, update):
        target = self.root / path
        manifest = json.loads(target.read_text())
        update(manifest)
        target.write_text(json.dumps(manifest))

    def test_published_manifests(self):
        self.assertEqual(plugins.validate(ROOT), sorted(
            path.parent.name for path in (ROOT / "plugins").glob("*/skills/*/SKILL.md")))

    def test_new_skill_is_included_without_a_marketplace_entry(self):
        self.add_skill("extra")
        self.assertEqual(plugins.validate(self.root),
                         sorted(["extra", *(path.name for path in self.plugin_roots)]))

    def test_claude_cannot_publish_skill_roots(self):
        self.change(CLAUDE_MARKETPLACE,
                    lambda m: m["plugins"][0].update(source="./plugins/swift-lang-pm/skills/first"))
        with self.assertRaisesRegex(ValueError, "Claude marketplace entries"):
            plugins.validate(self.root)

    def test_marketplaces_require_each_plugin_exactly_once(self):
        for marketplace in (CLAUDE_MARKETPLACE, CODEX_MARKETPLACE, CURSOR_MARKETPLACE):
            target = self.root / marketplace
            original = target.read_text()
            for update in (lambda entries: entries.pop(), lambda entries: entries.append(entries[0])):
                with self.subTest(marketplace=marketplace, update=update):
                    self.change(marketplace, lambda m: update(m["plugins"]))
                    with self.assertRaisesRegex(ValueError, "marketplace entries"):
                        plugins.validate(self.root)
                    target.write_text(original)

    def test_codex_sources_must_be_marketplace_relative(self):
        self.change(CODEX_MARKETPLACE,
                    lambda m: m["plugins"][0]["source"].update(path="./"))
        with self.assertRaisesRegex(ValueError, "Codex marketplace entries"):
            plugins.validate(self.root)

    def test_cursor_sources_must_point_to_matching_plugin_roots(self):
        for source in ("./plugins/missing", "./plugins/apple-app-ui", "../plugins/swift-lang-pm"):
            with self.subTest(source=source):
                self.change(CURSOR_MARKETPLACE, lambda m: next(
                    entry for entry in m["plugins"] if entry["name"] == LANGUAGE_PLUGIN.name
                ).update(source=source))
                with self.assertRaisesRegex(ValueError, "Cursor marketplace entries"):
                    plugins.validate(self.root)

    def test_cursor_sources_must_be_repository_relative(self):
        self.change(CURSOR_MARKETPLACE, lambda m: m["metadata"].update(pluginRoot="./plugins"))
        with self.assertRaisesRegex(ValueError, "Cursor marketplace sources must be repository-relative"):
            plugins.validate(self.root)

    def test_cursor_plugin_requires_a_top_level_display_name(self):
        path = LANGUAGE_PLUGIN / CURSOR_MANIFEST
        self.change(path, lambda m: m.update(interface={"displayName": m.pop("displayName")}))
        with self.assertRaisesRegex(ValueError, "non-empty top-level displayName"):
            plugins.validate(self.root)
        self.change(path, lambda m: m.update(displayName="  "))
        with self.assertRaisesRegex(ValueError, "non-empty top-level displayName"):
            plugins.validate(self.root)

    def test_portable_plugin_follows_the_agent_plugins_schema(self):
        cases = {
            "schema": (lambda m: m.update({"$schema": "https://example.com/plugin.json"}),
                       "1.0.0 schema"),
            "name": (lambda m: m.update(name="Swift--Skills"), "valid Agent Plugins name"),
            "skills field": (lambda m: m.update(skills="./skills/first/"),
                             "outside the Agent Plugins schema"),
            "top-level interface": (lambda m: m.update(interface={}),
                                    "outside the Agent Plugins schema"),
            "description type": (lambda m: m.update(description=1), "must be strings"),
            "author field": (lambda m: m["author"].update(handle="swift-library"), "author"),
            "keywords type": (lambda m: m.update(keywords="swift"), "keywords"),
            "namespace type": (lambda m: m["extensions"].update({"org.example": []}),
                               "each namespace"),
            "missing interface": (lambda m: m["extensions"]["com.openai"].pop("interface"),
                                  "Codex interface"),
        }
        manifest = json.loads((ROOT / LANGUAGE_PLUGIN / "plugin.json").read_text())
        for name, (change, message) in cases.items():
            with self.subTest(case=name):
                plugin = json.loads(json.dumps(manifest))
                change(plugin)
                with self.assertRaisesRegex(ValueError, message):
                    plugins.validate_manifest(plugin)

    def test_claude_plugin_mirrors_portable_identity(self):
        self.change(LANGUAGE_PLUGIN / ".claude-plugin/plugin.json",
                    lambda m: m.update(author={"name": "other"}))
        with self.assertRaisesRegex(ValueError, "mirror the portable plugin identity"):
            plugins.validate(self.root)

    def test_claude_discovers_skills_from_the_plugin_root(self):
        self.change(LANGUAGE_PLUGIN / ".claude-plugin/plugin.json", lambda m: m.update(skills="./skills/"))
        with self.assertRaisesRegex(ValueError, "mirror the portable plugin identity"):
            plugins.validate(self.root)

    def test_manifests_reject_top_level_versions(self):
        marketplaces = (CLAUDE_MARKETPLACE, CODEX_MARKETPLACE, CURSOR_MARKETPLACE)
        manifests = [path / manifest for path in self.plugin_roots for manifest in PLUGIN_MANIFESTS]
        for path in (*marketplaces, *manifests):
            with self.subTest(path=path):
                target = self.root / path
                original = target.read_text()
                self.change(path, lambda m: m.update(version="1.0.0"))
                with self.assertRaisesRegex(ValueError, "must omit version"):
                    plugins.validate(self.root)
                target.write_text(original)

    def test_marketplace_metadata_rejects_even_null_versions(self):
        for path in (CLAUDE_MARKETPLACE, CURSOR_MARKETPLACE):
            with self.subTest(path=path):
                target = self.root / path
                original = target.read_text()
                self.change(path, lambda m: m["metadata"].update(version=None))
                with self.assertRaisesRegex(ValueError, "marketplace metadata must omit version"):
                    plugins.validate(self.root)
                target.write_text(original)

    def test_root_version_file_is_rejected(self):
        (self.root / "VERSION").write_text("1.0.0\n")
        with self.assertRaisesRegex(ValueError, "must omit the root VERSION file"):
            plugins.validate(self.root)

    def test_license_keeps_swift_exception(self):
        self.change(LANGUAGE_PLUGIN / "plugin.json", lambda m: m.update(license="Apache-2.0"))
        with self.assertRaisesRegex(ValueError, "license"):
            plugins.validate(self.root)

    def test_incomplete_skill_directory_is_reported(self):
        (self.root / LANGUAGE_PLUGIN / "skills/unfinished").mkdir()
        with self.assertRaisesRegex(ValueError, "missing SKILL.md for unfinished"):
            plugins.validate(self.root)

    def test_duplicate_skill_across_plugins_is_reported(self):
        self.add_skill("duplicate", self.plugin_roots[0])
        self.add_skill("duplicate", self.plugin_roots[1])
        with self.assertRaisesRegex(ValueError, r"Duplicate skill duplicate: .* and .*"):
            plugins.validate(self.root)

    def test_repository_root_distribution_is_rejected(self):
        (self.root / "skills").mkdir()
        with self.assertRaisesRegex(ValueError, "Unexpected repository-root plugin artifact"):
            plugins.validate(self.root)


if __name__ == "__main__":
    unittest.main()

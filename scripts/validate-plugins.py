#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0 WITH Swift-exception
"""Validate whole-collection plugin distribution for Claude Code, Codex and Cursor."""

import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parent.parent
MARKETPLACE_NAME = "swift-skills"
AUTHOR = "swift-library"
CATEGORY = "Developer Tools"
LICENSE = "Apache-2.0 WITH Swift-exception"
SCHEMA = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
IDENTITY = ("name", "description", "author", "homepage", "repository",
            "license", "keywords")
PLUGIN_NAME = re.compile(r"(?!.*(?:--|\.\.))[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?")
PLUGIN_STRINGS = ("description", "homepage", "repository", "license")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate_manifest(plugin):
    """Check the collection's versionless Agent Plugins 1.0.0 manifests."""
    require(isinstance(plugin, dict), "Plugin manifest must be a JSON object")
    require("version" not in plugin, "Portable plugin must omit version")
    name = plugin.get("name")
    author = plugin.get("author", {})
    keywords = plugin.get("keywords", [])
    extensions = plugin.get("extensions", {})
    require(plugin.get("$schema") == SCHEMA, "Plugin must use the Agent Plugins 1.0.0 schema")
    require(isinstance(name, str) and len(name) <= 64 and PLUGIN_NAME.fullmatch(name),
            "Plugin name is not a valid Agent Plugins name")
    require(set(plugin) <= {"$schema", "name", "author", "keywords", "extensions", *PLUGIN_STRINGS},
            "Plugin has fields outside the Agent Plugins schema")
    require(all(isinstance(plugin[key], str) for key in PLUGIN_STRINGS if key in plugin),
            "Plugin description, homepage, repository and license must be strings")
    require(isinstance(author, dict) and set(author) <= {"name", "email", "url"}
            and all(isinstance(value, str) for value in author.values()),
            "Plugin author must hold only name, email and url strings")
    require(isinstance(keywords, list) and all(isinstance(value, str) for value in keywords),
            "Plugin keywords must be a list of strings")
    require(isinstance(extensions, dict)
            and all(isinstance(value, dict) for value in extensions.values()),
            "Plugin extensions must map each namespace to an object")
    interface = extensions.get("com.openai", {}).get("interface")
    require(isinstance(interface, dict), "Plugin must carry the Codex interface in extensions.com.openai")
    require(all(isinstance(interface.get(key), str) and interface[key].strip()
                for key in ("displayName", "shortDescription")),
            "Codex interface must have a displayName and shortDescription")
    require(interface.get("developerName") == AUTHOR and interface.get("category") == CATEGORY,
            "Codex interface developerName or category differs")


def validate(root):
    def read(path):
        return json.loads((root / path).read_text())

    version_file = root / "VERSION"
    require(not version_file.exists() and not version_file.is_symlink(),
            "Versionless distribution must omit the root VERSION file")
    marketplace = read(".claude-plugin/marketplace.json")
    agents = read(".agents/plugins/marketplace.json")
    cursor_marketplace = read(".cursor-plugin/marketplace.json")
    require(marketplace["name"] == MARKETPLACE_NAME, "Unexpected Claude marketplace identity")
    claude_metadata = marketplace.get("metadata")
    require(isinstance(claude_metadata, dict), "Claude marketplace must have metadata")
    require("version" not in claude_metadata, "Claude marketplace metadata must omit version")
    require(agents["name"] == MARKETPLACE_NAME, "Unexpected Codex marketplace identity")
    require(isinstance(cursor_marketplace, dict), "Cursor marketplace must be a JSON object")
    require(cursor_marketplace.get("name") == MARKETPLACE_NAME, "Unexpected Cursor marketplace identity")
    owner = cursor_marketplace.get("owner")
    require(isinstance(owner, dict) and owner.get("name") == AUTHOR, "Cursor marketplace owner differs")
    metadata = cursor_marketplace.get("metadata")
    require(isinstance(metadata, dict), "Cursor marketplace must have metadata")
    require("version" not in metadata, "Cursor marketplace metadata must omit version")
    require(isinstance(metadata.get("description"), str) and metadata["description"].strip(),
            "Cursor marketplace must have a description")
    require("pluginRoot" not in metadata, "Cursor marketplace sources must be repository-relative")
    for artifact in ("skills", "plugin.json", ".claude-plugin/plugin.json", ".cursor-plugin/plugin.json"):
        require(not (root / artifact).exists(), f"Unexpected repository-root plugin artifact: {artifact}")

    plugin_roots = sorted(path for path in (root / "plugins").iterdir() if path.is_dir())
    require(bool(plugin_roots), "The collection has no plugins")
    claude_entries, codex_entries, skills = [], [], {}
    for path in plugin_roots:
        name = path.name
        plugin = read(path / "plugin.json")
        claude = read(path / ".claude-plugin/plugin.json")
        cursor = read(path / ".cursor-plugin/plugin.json")
        validate_manifest(plugin)
        require(plugin["name"] == name, f"{name}: plugin identity must match its directory")
        require(plugin.get("description", "").strip(), f"{name}: missing plugin description")
        require(plugin.get("author", {}).get("name") == AUTHOR, f"{name}: plugin author differs")
        require(plugin.get("license") == LICENSE, f"{name}: plugin license differs from LICENSE.txt")
        require(isinstance(claude, dict), f"{name}: Claude plugin must be a JSON object")
        require("version" not in claude, f"{name}: Claude plugin must omit version")
        require({key: plugin[key] for key in IDENTITY if key in plugin} == claude,
                f"{name}: Claude plugin must mirror the portable plugin identity")
        require(isinstance(cursor, dict), f"{name}: Cursor plugin must be a JSON object")
        display_name = cursor.get("displayName")
        require(isinstance(display_name, str) and display_name.strip(),
                f"{name}: Cursor plugin must have a non-empty top-level displayName")
        require("version" not in cursor, f"{name}: Cursor plugin must omit version")
        require(all(cursor.get(key) == plugin[key] for key in ("name", "description", "author", "license")),
                f"{name}: Cursor plugin must mirror the portable plugin name, description, author and license")

        source = f"./plugins/{name}"
        claude_entries.append({"name": name, "description": plugin["description"], "source": source})
        codex_entries.append({
            "name": name,
            "source": {"source": "local", "path": source},
            "policy": {"installation": "AVAILABLE", "authentication": "ON_USE"},
            "category": CATEGORY,
        })
        directories = sorted(skill for skill in (path / "skills").iterdir() if skill.is_dir())
        require(bool(directories), f"{name}: plugin has no skills")
        for skill in directories:
            require((skill / "SKILL.md").is_file(), f"{name}: missing SKILL.md for {skill.name}")
            require(skill.name not in skills,
                    f"Duplicate skill {skill.name}: {skills.get(skill.name)} and {name}")
            skills[skill.name] = name

    for host, manifest, expected in (("Claude", marketplace, claude_entries),
                                     ("Codex", agents, codex_entries),
                                     ("Cursor", cursor_marketplace, claude_entries)):
        require("version" not in manifest, f"{host} marketplace must omit version")
        entries = manifest["plugins"]
        require(isinstance(entries, list) and len(entries) == len(expected)
                and all(entry in entries for entry in expected),
                f"{host} marketplace entries must match the plugin roots")
    return sorted(skills)


if __name__ == "__main__":
    try:
        skills = validate(ROOT)
    except (KeyError, OSError, ValueError) as error:
        raise SystemExit(f"Plugin validation failed: {error}")
    print(f"Whole-collection plugins validated: {len(skills)} skill directories")

# Release

The `swift-skills` marketplace distributes `swift-lang-pm`, `apple-app-ui`,
`apple-frameworks`, and `swift-library` from `master`. The plugin and
marketplace manifests are versionless. Claude Code, Codex, and Cursor discover
skills from each plugin's `skills/` directory and manage updates through
their own marketplace refresh mechanisms. See [Installation](../installation.md)
for host-specific steps.

## Distribution Manifests

| Host | Marketplace manifest | Plugin manifest under each directory in [`plugins/`](../../plugins/) |
| --- | --- | --- |
| Claude Code | [`.claude-plugin/marketplace.json`](../../.claude-plugin/marketplace.json) | `.claude-plugin/plugin.json` |
| Codex | [`.agents/plugins/marketplace.json`](../../.agents/plugins/marketplace.json) | Portable `plugin.json` |
| Cursor | [`.cursor-plugin/marketplace.json`](../../.cursor-plugin/marketplace.json) | `.cursor-plugin/plugin.json` |

Consumers depend on the marketplace name, plugin names, and installation
routes. Record skill renames in the changelog with steps to update prompts
and direct installations.

## Validation and Distribution

[`scripts/validate-plugins.py`](../../scripts/validate-plugins.py) checks
that manifests are versionless and marketplace entries match the plugin roots.
It also checks plugin identity and host mirrors, the Agent Plugins schema
identifier, host interface metadata, and skill-name uniqueness.

Run [`scripts/check`](../../scripts/check) for manifest and skill validation,
regression tests, and whitespace checks. Collection checks use Python 3 and Git.
Each skill's `SKILL.md` or `scripts/README.md` identifies the tools its workflow
needs. CI runs collection checks for pull requests and pushes to `master`.

For distribution changes, use the isolated host checks in
[Plugin distribution](../architecture/skill-authoring.md#plugin-distribution).
Record the checkout commit, host version, and installed plugin identities and
skill inventory in the review. Repeat affected checks when source, manifests, or
installation routes change. Merging to `master` makes the accepted commit
available through the marketplace's Git source.

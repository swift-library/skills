# Installation

The `swift-skills` marketplace publishes `swift-lang-pm`, `apple-app-ui`,
`apple-frameworks`, and `swift-library` for Claude Code, Codex, and Cursor.
Install any combination, or install all four for the full
[skill catalog](catalog.md). The marketplace distributes versionless plugins
from `master`.

## Claude Code

```bash
claude plugin marketplace add swift-library/skills
claude plugin install swift-lang-pm@swift-skills
claude plugin install apple-app-ui@swift-skills
claude plugin install apple-frameworks@swift-skills
claude plugin install swift-library@swift-skills
```

Inside Claude Code, use `/plugin marketplace add` and `/plugin install` with
the same arguments. Restart Claude Code after installing. To update:

```bash
claude plugin marketplace update swift-skills
claude plugin update swift-lang-pm@swift-skills
claude plugin update apple-app-ui@swift-skills
claude plugin update apple-frameworks@swift-skills
claude plugin update swift-library@swift-skills
```

## Codex

Requires Codex CLI 0.147.0 or later for the portable Agent Plugins manifest format.

```bash
codex plugin marketplace add swift-library/skills --ref master
codex plugin add swift-lang-pm@swift-skills
codex plugin add apple-app-ui@swift-skills
codex plugin add apple-frameworks@swift-skills
codex plugin add swift-library@swift-skills
```

Restart Codex after installing. To refresh the marketplace:

```bash
codex plugin marketplace upgrade swift-skills
```

After refreshing, check that the installed plugin exposes the expected skills.
Marketplace refresh and installed-plugin activation depend on the host version.

## Cursor

In Cursor's **Customize** page, go to **Plugins > Browse Marketplace** and
choose **Add Marketplace > Import from GitHub**. Import
`https://github.com/swift-library/skills` at **User** scope, then select the
plugins you want to install from `swift-skills`.

## Other hosts and local authoring

Agents without plugin support may copy or link individual
`plugins/<plugin>/skills/<name>/` directories into their skill search path.
From the cloned repository root, choose an unused destination in your host's
skills directory.

```bash
ln -s "$PWD/plugins/swift-lang-pm/skills/swiftpm-architecture" /path/to/host/skills/swiftpm-architecture
```

Use either the plugin or a direct copy/link for a skill; overlapping installs
can load the same instructions twice. Remove overlapping installations when
switching methods, then restart the host. Consult each skill's `SKILL.md` for
the tools its workflow needs.

## Claude apps

From the cloned repository root, create an upload archive:

```bash
upload_dir="$PWD/.build/uploads"
mkdir -p "$upload_dir"
(cd plugins/swift-lang-pm/skills && zip -r "$upload_dir/swiftpm-architecture.zip" swiftpm-architecture)
```

In Claude, open **Settings > Capabilities > Skills**, choose upload, and select
`.build/uploads/swiftpm-architecture.zip`. Use any skill name from the catalog.

# Release

Release status: partly manual. `scripts/check` validates the collection and
`.github/workflows/ci.yml` runs it for pull requests and pushes to `master`.
Release publication automation is not established in this repository.

Version rules for `swift-skills`, covering tags, release timing, choosing the
next version and the changelog, are in the organization's
[VERSIONING](https://github.com/swift-library/.github/blob/master/VERSIONING.md).
This document records the repository's release facts and mechanics and does not
restate those rules.

## Components and Version Sources

The `swift-skills` marketplace ships `swift-lang-pm`, `apple-app-ui`,
`apple-frameworks`, and `swift-library` as a single coordinated release. Claude Code, Codex, and Cursor
discover skills from each plugin's `skills/` directory.

| Shipped component | Version meaning | Version source | Mirrors and derived fields | Update and read-only check |
| --- | --- | --- | --- | --- |
| Four marketplace plugins | Collection release version in `X.Y.Z` form | Root [`VERSION`](../../VERSION) | `version` in each plugin's portable, Claude, and Cursor manifests under [`plugins/`](../../plugins/), plus `metadata.version` in the [Claude marketplace](../../.claude-plugin/marketplace.json) and [Cursor marketplace](../../.cursor-plugin/marketplace.json) | Update `VERSION` and its mirrors. Run `python3 -B scripts/validate-plugins.py` or `scripts/check`. |

## Compatibility Surface

Consumers depend on the marketplace name, plugin names and installation routes
in [Installation](../installation.md). VERSIONING decides how a change to this
surface affects the next version. Skill names may change in any release; the
changelog records each rename with the steps to update prompts and directly
linked installations. Compatibility
is established by review and tests, not inferred from comparing version
numbers.

The SwiftPM template sources live in
[`plugins/swift-lang-pm/skills/swiftpm-docs/templates/`](../../plugins/swift-lang-pm/skills/swiftpm-docs/templates/),
exported by
[`plugins/swift-lang-pm/skills/swiftpm-docs/scripts/export_profile.py`](../../plugins/swift-lang-pm/skills/swiftpm-docs/scripts/export_profile.py).
The downstream [package template publisher](https://github.com/swift-library/github-workflows#package-template-publication)
gets its exporter command from the
[`template-composition` declaration](https://github.com/swift-library/.github/blob/master/MAINTENANCE.md#package-template);
when adopting `0.1.3`, update its exporter argument in `swift-library/.github`'s
`MAINTENANCE.md` from `skills/swiftpm-docs/scripts/export_profile.py` to
`plugins/swift-lang-pm/skills/swiftpm-docs/scripts/export_profile.py`.

## Dependencies and Verified Combinations

Collection checks use Python 3 and Git. Each skill's `SKILL.md` or
`scripts/README.md` identifies the tools its workflow needs. The collection has
no Swift package dependency declarations or lockfile.

[Plugin distribution](../architecture/skill-authoring.md#plugin-distribution)
documents host installation checks. Verified host,
operating-system and tool-version combinations for this release are not
established.

## Derived Metadata and Drift Checks

[`scripts/validate-plugins.py`](../../scripts/validate-plugins.py) reads
`VERSION`, checks its `X.Y.Z` format and requires every mirror to match.
It also checks plugin identity, marketplace sources and uniqueness of skills
across plugins. Checks are read-only. Version updates are manual.

[`scripts/check`](../../scripts/check) runs plugin and skill validation,
regression tests, both documentation profile exports and a whitespace check.
Skill validation checks frontmatter, host metadata, links, reference cycles and
organization-neutral content, and reports host listing sizes.
The CI validation job uses read-only repository permissions.

## Candidate, Acceptance and Publication

The candidate is the committed source tree for the entire marketplace. Run
`scripts/check` against that candidate and review the version source, mirrors
and changelog. Use the isolated host checks in
[Plugin distribution](../architecture/skill-authoring.md#plugin-distribution)
for installation checks.

Publication follows the organization's
[release procedure](https://github.com/swift-library/.github/blob/master/VERSIONING.md#release-procedure)
with tag `X.Y.Z` and message `skills X.Y.Z`. Publication requires an authorized
maintainer with tag and release write access. The repository has collection CI;
a release workflow, automated acceptance receipts and release attachments are
not established. The maintainer must resolve those manual steps before
publication and publish the exact accepted source commit.

## Result Reuse and Invalidation

Review local check output and CI results against the candidate commit, check
definitions and actual tool environment. Automated result receipts and a
release record retention mechanism are not established. Keep required check
logs and host installation results with the candidate's review record.

Changed source, manifests, dependencies or installation routes require fresh
affected checks. Check-only changes require fresh affected validation against
the same identified source artifact. Host installation results must identify
the installed plugin version and skill inventory; source checks alone do not
establish host loading. Record failures and retry decisions in the review
record.

## Entry Points and Artifact Retention

| Operation | Existing command or explicit manual procedure | Required access |
| --- | --- | --- |
| Version update and check | Update `VERSION` and the mirrors listed above. Run `scripts/check`. | Repository write access for updates and local read and execution access for checks |
| Candidate validation and build | `scripts/check`; isolated host checks in [Plugin distribution](../architecture/skill-authoring.md#plugin-distribution); a collection release build is not established | Local execution access and the selected hosts |
| Status and interrupted-run recovery | Inspect `git status`, the candidate commit and CI results; publication recovery follows VERSIONING | Repository read access; publication access for recovery |
| Acceptance and publication | Manually review the candidate's check results and follow VERSIONING's release procedure with tag `X.Y.Z` and message `skills X.Y.Z`; release automation is not established | Authorized maintainer with tag and release write access |
| Cleanup | Manually inventory and remove the task's reproducible `.build/` outputs and isolated host homes after verification | Local filesystem access |

The task owns its `.build/` check outputs, isolated host homes and exports.
Preserve unique source changes, required results and active processes when
cleaning up. Keep private paths and individual run status in local records,
outside this reference. Automated artifact retention is not established.

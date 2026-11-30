# Contributing

Keep changes small, boundary-first, and tied to the existing collection model.

## Change Surfaces

Skills live in `plugins/<plugin>/skills/<skill>/`.

- Update `SKILL.md` when changing a skill's purpose, scope,
  supported operations, or role model.
- Update the skill's `rules/` when changing stable invariants.
- Update the skill's `templates/` for skill-local template source material
  and scaffold fragments.
- Update the skill's `examples/` for small reference examples and target
  trees.
- Update root `README.md` only when the top-level collection shape changes.

## Expectations

- Keep route language in `AGENTS.md`.
- Keep tree, placement, and ownership language in `README`-class files.
- Keep the skill's `templates/` authoritative and keep exported output
  below rule authority.
- If a template change alters intended structure, update rules or `SKILL.md`
  first.
- Prefer minimal edits over speculative expansion.

## Pull requests and signing

External contributions are welcome. Use Conventional Commits for commit subjects
and pull request titles. Pull requests are squash-merged after required checks
pass, with the title as the commit subject and an empty body. See the organization
[contribution guide](https://github.com/swift-library/.github/blob/master/CONTRIBUTING.md)
and [signing instructions](https://github.com/swift-library/.github/blob/master/MAINTENANCE.md#signing).

# Codex Exec Plans Basis

This note adapts Codex execution-plan guidance for larger multi-step work:

- [Codex repository documentation](https://github.com/openai/codex) (Exec Plans guidance for multi-hour problem solving)

For this skill, the active execution-state artifact is `.agent/PLANS.md`, built
from `templates/.agent.PLANS.md.tpl`. Use it when a normalize, migration, or
export task is too large for a one-shot pass, likely to span multiple sessions,
or needs explicit validation checkpoints.

Keep the plan self-contained, milestone-based, and current as discoveries land.
Do not let it become a substitute for architecture documentation, proposals,
decision records, GitHub governance, or `.codex` skill and capability
configuration.

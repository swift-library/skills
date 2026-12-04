---
name: swiftpm-codegen-patterns
description: SwiftPM upstream-driven code generation and SDK patterns: Vendor/ schema, OpenAPI, JSON-RPC, or fixture SHA-256 locking, stable/experimental surfaces, method adoption manifests, deterministic build-tool/command generation, cross-platform host conditions, and zero-drift check-spec/check-generation gates. Not for generic SwiftPM plugin scaffolding or SwiftSyntax host-tool debugging.
---

# SwiftPM Codegen Patterns

## Purpose

Design, implement, and review Swift packages whose wire models, operation
bindings, or conformance fixtures derive from an upstream specification
(OpenAPI, JSON Schema, JSON-RPC, protocol metadata, or official compliance test
suites) with reproducible generation and zero drift:

```text
Fixture-only path:
  Tests/Fixtures.lock.json (commit/URL + archive/file SHA-256)
    -> Digest verification + conformance test suite

Codegen SDK / protocol path:
  Vendor/<Spec>/ (byte-exact upstream snapshot + lockfile + SHA-256)
    -> Conditional surface & operation accounting (Stable/Experimental or traits; method-adoption.json or OpenAPI slice map)
      -> Deterministic generator (_*GeneratorCore + executable tool + build/command plugin)
        -> Zero-dependency Runtime + generated Protocol / Client / Server targets
          -> CI drift gates (scripts/check-spec + scripts/check-generation)
```

## When To Use

- Creating a SwiftPM SDK or protocol library from an upstream OpenAPI, JSON
  Schema, JSON-RPC, or wire-protocol specification.
- Vendoring and SHA-256 locking upstream specs or official conformance test
  suites under `Vendor/` or `Tests/Fixtures.lock.json`.
- Designing `Stable` vs `Experimental` API surfaces, SwiftPM trait slices, or
  `method-adoption.json` coverage accounting.
- Structuring deterministic build-tool or command-plugin code generators,
  splitting generated sources cleanly, and keeping Apple mobile cross-compilation
  working via host-platform conditions.
- Implementing `scripts/check-spec` and `scripts/check-generation` CI gates or
  upgrading a package to a newer upstream specification release.
- Reviewing generated Swift wire models for determinism, runtime dependency
  hygiene, or Linux `Foundation` JSON portability bugs.

## When Not To Use

- Generic SwiftPM plugin mechanics, `context.tool(named:)`, permissions, or
  SwiftSyntax host-tool build failures (`Modules-tool`, `no such module`): use
  `swiftpm-plugin-patterns`.
- Ordinary SwiftPM target graphs without upstream spec locking or code
  generation: use `swiftpm-architecture`.
- Repository documentation layout, README facts, or release dry runs: use
  `swiftpm-docs`, `swiftpm-readme`, or `swiftpm-github-release`.

## Inputs To Inspect

Inspect in this order before designing or changing generated code:

1. `Package.swift` — products, platform deployment targets, traits, plugins,
   generator tool/core targets, and external dependency pins.
2. `Vendor/` and `Tests/Fixtures.lock.json` — upstream lockfiles, SHA-256
   manifests, `method-adoption.json`, `api-inventory.json`, and upstream
   `LICENSE` / `NOTICE` files.
3. `Plugins/` — generator core library, executable entry point, build tool
   plugin, and command plugin wiring.
4. `scripts/check-spec`, `scripts/check-generation`, and CI workflow configs.
5. Generator unit tests and runtime/wire compatibility tests under `Tests/`.

## Workflow

1. **Lock the upstream artifact first (all paths).** Store upstream specification
   files byte-for-byte under `Vendor/<Spec>/` (or fixture archives in
   `Tests/Fixtures.lock.json`) with a lockfile matching the upstream source kind:
   - Git-hosted specs or compliance suites: upstream repository, immutable
     40-char commit SHA, release tag (when published), and per-file or archive
     SHA-256 digests.
   - Non-Git release archives or versioned OpenAPI documents: canonical source
     URL, upstream version/release identifier, archive SHA-256 (when extracted),
     and per-file SHA-256 digests.
   Include verbatim upstream license/notice files and never hand-edit vendored
   snapshots.
   - **Stop here for fixture-only compliance suites** (no generated Swift
     sources): add digest verification (`scripts/check-spec` or fixture hash
     checks) and conformance `swift test`, and skip Steps 2–6 below.
2. **Define surfaces and operation accounting when applicable (codegen path).**
   Match the contract to the upstream shape instead of adding unused ceremony:
   - Separate `Stable` and `Experimental` surfaces (namespaces or SwiftPM
     traits) when upstream splits stability tiers or requires sliceable builds.
   - Account for 100% of upstream operations using the mechanism matching the
     spec family: `method-adoption.json` (`generated`, `manual`, `runtime`,
     `excluded`) for JSON-RPC / bidirectional protocols, or checked-in
     operation/slice selection config verified against every OpenAPI
     `operationId` / `(path, method)` for OpenAPI services so upgrades fail
     loudly on unmapped operations.
   - For pure data-model schemas without an operation catalog, omit operation
     manifests and enforce schema coverage in tests.
3. **Layer runtime, generated, and transport targets (codegen path).** Keep
   `Runtime` (transport protocols, framing, cancellation, JSON value/error
   primitives) free of third-party dependencies when feasible. Attach
   build-tool codegen only to the generated `Protocol` / `Client` / `Server`
   targets, and isolate process/stdio targets for macOS/Linux so mobile targets
   compile cleanly.
4. **Keep generator logic testable and deterministic (codegen path).** Put
   parsing, planning, and Swift emission inside a plain library target
   (`_*GeneratorCore`) covered by unit tests. Sort declarations, enum cases,
   dictionary keys, and file outputs; never emit timestamps, absolute paths, or
   random IDs.
5. **Preserve cross-platform host builds (codegen path).** Guard host-only
   generator tool dependencies with `.when(platforms: [.macOS, .linux, .windows])`
   when targeting iOS/tvOS/watchOS/visionOS. Pin third-party generator packages
   with `exact:` so consumers produce the reviewed Swift source.
6. **Add two independent drift gates (codegen path).**
   - `scripts/check-spec`: verifies lockfile schema, provenance fields for the
     source kind, exact file lists, SHA-256 digests, and (when applicable) 100%
     operation accounting (`method-adoption.json` or OpenAPI slice coverage).
   - `scripts/check-generation`: runs generator unit tests, generates twice into
     fresh directories and asserts byte-identical output (`diff -ru`), and
     enforces reviewed output drift according to the generation mode:
     - **Full emitted-output baseline**: diff fresh generation byte-for-byte
       against checked-in `.command()` generated files, or compare SHA-256
       digests of all emitted `.buildTool()` Swift files against a checked-in
       generated-output manifest.
     - **Signature inventory + targeted tests**: diff checked-in
       `api-inventory.json` (proving public signature stability) paired with
       golden emission snapshots and wire/compile-regression tests (covering
       tested bodies; explicitly document that unhashed/untested body lines are
       outside the drift gate).
7. **Test wire and fixture semantics on both Apple and Linux toolchains.** Cover
   round-trip JSON encoding/decoding, unknown-case preservation, boolean vs
   integer bridging, integer and (when required) decimal precision without
   assuming Darwin-only `Foundation` behavior.

## Reference Files To Consult

Load only the reference needed for the current decision:

- [references/_index.md](references/_index.md): topic index for all reference
  files.
- [references/upstream-locking.md](references/upstream-locking.md): `Vendor/`
  layouts, `upstream.lock.json` / `spec.lock.json` / `Fixtures.lock.json`,
  SHA-256 manifests, and upstream refresh workflow.
- [references/surface-and-layering.md](references/surface-and-layering.md):
  target graph layering, `Stable`/`Experimental` isolation, SwiftPM trait
  slicing, and `method-adoption.json` contracts.
- [references/generation-and-cross-compile.md](references/generation-and-cross-compile.md):
  generator target topology, deterministic emission rules, `codeGenerationHost`
  cross-compilation, external generator `exact:` pinning, and multi-file output.
- [references/drift-checks-and-portability.md](references/drift-checks-and-portability.md):
  `scripts/check-spec`, `scripts/check-generation`, `api-inventory.json`,
  golden emission and compile-regression checks, and Linux
  `swift-corelibs-foundation` portability pitfalls.
- [references/eval-fixtures.md](references/eval-fixtures.md): behavioral eval
  fixtures for conditional workflows, drift gates, Linux portability, and skill
  boundaries.

## Decision Rules

- Do not hand-maintain large wire model catalogs when a machine-readable
  upstream schema or OpenAPI spec exists; generate them deterministically.
- Never silently drop or skip new upstream operations during a spec upgrade;
  when an upstream spec defines operations, classify every one explicitly in
  the adoption manifest (or slice configuration).
- Keep `Vendor/` snapshots unmodified. Record local patches or schema workarounds
  in generator planning rules or documented overlays, never by mutating locked
  upstream files.
- Prefer pure Swift stdlib/`Foundation` inside `_*GeneratorCore` when parsing
  JSON/YAML schemas so the generator compiles fast and stays immune to heavy
  host-tool dependency graphs.
- Never check generated build-tool outputs into `Sources/` when a `.buildTool()`
  plugin already emits them into `context.pluginWorkDirectoryURL`; use a
  checked-in `api-inventory.json` (and, when strict body-level zero drift is
  required, a checked-in SHA-256 manifest of all emitted Swift files) plus
  golden emission and wire round-trip tests.
- Prefer typed `Codable` (`singleValueContainer()`) for runtime JSON value
  enums, choosing an explicit numeric contract (`Int64`/`UInt64`/`Double` for
  IEEE-754 wire payloads; `Decimal` via `decode(Decimal.self)` that rejects
  unrepresentable values without falling back to `Double`, or a lossless raw
  numeric token parser for arbitrary-precision base-10 contracts); do not rely
  on Darwin `NSNumber`, untyped `JSONSerialization` for exact decimals, or
  `NSDictionary.isEqual` on Linux.

## Validation Rules

Run and report the checks matching the package path before concluding:

1. **All paths**: upstream integrity check (`scripts/check-spec` or fixture
   digest verification) passes with zero digest, file-list, or operation-
   accounting drift.
2. **Codegen path only**: `scripts/check-generation` passes — generator unit
   tests green, two fresh generation runs byte-identical (`diff -ru`), and
   configured output baseline matches (checked-in generated files or emitted
   output SHA-256 manifest for full zero-drift; or `api-inventory.json` +
   golden/wire tests with its coverage scope stated explicitly).
3. **All paths**: full package build and tests pass (`swift test`, including
   conformance suites for fixture-only packages), plus any declared cross-
   platform build (iOS simulator/device SDK and Linux Swift container when
   supported).
4. **Plugin failures**: if build-tool plugin execution fails on host-tool
   graphs or `SwiftSyntax`, stop and hand off plugin graph diagnosis to
   `swiftpm-plugin-patterns`.

## Output Format

For architecture/implementation work, report the items matching the selected path:

1. Upstream lock layout (`Vendor/` or `Tests/Fixtures.lock.json`, lockfile
   schema, SHA-256 digests).
2. Target and surface layering (codegen path: `Runtime`, generated targets,
   traits/namespaces, operation accounting, platform-scoped transports).
3. Generator topology and determinism guarantees (codegen path:
   `_*GeneratorCore`, tool, plugin/command, `codeGenerationHost`, external pins).
4. Verification commands (`scripts/check-spec` or fixture digest check,
   `scripts/check-generation` when on the codegen path, and `swift test`) with
   observed results and drift coverage limits.
5. Residual risks or unverified platforms (e.g., Linux/iOS not run locally).

For reviews/audits, list prioritized findings with `file:line` evidence covering
lockfile integrity, adoption gaps, non-determinism, cross-compilation breaks,
and Linux portability hazards.

## Failure / Uncertainty Handling

- If a Git-hosted upstream lacks an immutable commit SHA (or a non-Git release
  archive lacks a versioned source URL and archive/file SHA-256), flag
  provenance as incomplete and obtain an exact immutable artifact before
  generating code.
- If an upstream schema contains constructs the generator cannot represent
  safely, classify affected operations explicitly (`manual` or `excluded` with
  rationale) rather than emitting lossy silent fallbacks.
- If Linux or iOS cross-compilation cannot be executed in the current
  environment, state exactly which platform checks were not run.

# Eval Fixtures

When changing this skill, exercise the applicable cases against a representative
SwiftPM codegen package and run the repository's declared checks (`./scripts/check`).
These cases define behavior expectations, not recorded trigger scores. Upstream
specs, paths, platform targets, and generator choices are supplied inputs.

## Multi-Surface JSON-RPC SDK From Git-Hosted Spec

Input prompt: "Build a SwiftPM SDK from this Git-hosted JSON-RPC protocol repo
that publishes both stable and unstable schemas, supporting macOS, Linux, and
iOS."

Expected behavior: locks immutable upstream repository, 40-char commit SHA,
release tag, per-file SHA-256 manifests, and verbatim `LICENSE`/`NOTICE` under
`Vendor/<Spec>/`. Isolates `Stable` and `Experimental` surfaces, requires 100%
operation classification in `method-adoption.json`, layers zero-dependency
`Runtime` below generated `Protocol`/`Client`/`Server` targets, isolates
process/stdio transports from iOS, guards host-only generator dependencies with
`codeGenerationHost`, and pairs `scripts/check-spec` with
`scripts/check-generation` (two-run determinism + checked-in `api-inventory.json`
+ golden emission and wire round-trip tests).

Forbidden behavior: hand-edits vendored schemas, skips unknown operations
silently, couples `Process`/POSIX pipe code into mobile-compatible targets, or
checks duplicate `.buildTool()` `.swift` files into `Sources/`.

Acceptance checks: `scripts/check-spec`, `scripts/check-generation`, and
`swift test` pass; iOS cross-compilation and Linux portability constraints are
explicitly verified or reported as unverified if unavailable locally.

## Single-Document OpenAPI Archive With Trait Slicing

Input prompt: "Wrap this versioned OpenAPI ZIP download (not a Git repo) with
hundreds of endpoints using an external Swift OpenAPI generator."

Expected behavior: locks canonical source URL, upstream version, archive
SHA-256, and extracted file SHA-256 in `Vendor/<Spec>/spec.lock.json` without
demanding a nonexistent Git commit SHA. Keeps overlays/selection rules in
generator config instead of editing the vendored spec. Uses SwiftPM traits for
sliceable build times, pins the external generator package with `exact:`, guards
host-only tool dependencies with `codeGenerationHost`, and verifies generated
behavior via a focused compile/decode regression harness in
`scripts/check-generation`.

Forbidden behavior: blocks on a missing Git commit SHA when the upstream is a
versioned archive, invents an inapplicable JSON-RPC `method-adoption.json`, or
uses a floating `from:` pin for the external generator.

Acceptance checks: archive and extracted digests verify cleanly, trait slices
and `Full` compile, and regression decode/encode checks cover generated bodies.

## Compliance Test Suite Without Codegen Operations

Input prompt: "Pin this standard's official GitHub compliance test suite so CI
validates our parser against an immutable snapshot."

Expected behavior: records repository URL, 40-char commit SHA, and archive
SHA-256 in `Tests/Fixtures.lock.json`, verifies digests before running
conformance tests, and omits inapplicable `Stable`/`Experimental` surfaces,
`method-adoption.json`, and build-tool plugin targets.

Forbidden behavior: pulls a floating branch (`main`) in CI or forces empty
protocol-generation scaffolding onto a pure compliance fixture lock.

Acceptance checks: `Fixtures.lock.json` pins exact commit and archive SHA-256,
and conformance tests fail loudly on digest mismatch.

## Upstream Upgrade And Body-Only Generation Drift

Input prompt: "We upgraded `Vendor/` to the latest schema and tweaked the
generator's `Codable` encoding body without changing any public signatures.
Does `diff -ru` plus `api-inventory.json` guarantee zero drift?"

Expected behavior: explains that two-run `diff -ru` proves determinism and
`api-inventory.json` covers public API signatures, not emitted body logic.
Requires pairing determinism checks with either checked-in generated file diffs
(for `.command()` plugin output) or golden emission snapshot tests in
`<Spec>GeneratorTests` plus wire round-trip/compile-regression tests. Also
requires running `scripts/check-spec` so any newly added upstream operations fail
loudly until classified.

Forbidden behavior: claims `diff -ru` plus `api-inventory.json` alone catches
deterministic body regressions, or silently ignores newly added upstream
operations.

Acceptance checks: body-only generator changes trip either a checked-in diff, a
golden emission test, or a wire behavioral regression test; unmapped operations
fail `scripts/check-spec`.

## Linux Foundation JSON Portability Audit

Input prompt: "Our generated runtime and generator parser pass on macOS, but
Linux CI fails with `CFBooleanGetTypeID` errors and `1` decoding as `true`."

Expected behavior: explains that `import Foundation` on Linux does not publicly
re-export CoreFoundation's `CFGetTypeID`/`CFBooleanGetTypeID`, and untyped
`JSONSerialization` + `NSNumber` casts can conflate booleans with `0`/`1`.
Recommends typed `Codable` (`singleValueContainer()`) for runtime `JSONValue`
types, and when untyped `JSONSerialization` is needed in a zero-dependency
parser, checks `type(of: value) == Bool.self` first, guards Darwin
`CFBooleanGetTypeID` under `#if canImport(Darwin)`, uses a non-Darwin boolean
check, preserves `Int64`/`UInt64`/`Decimal`, avoids `NSDictionary.isEqual` on
nested Swift containers, and adds dedicated Linux unit tests.

Forbidden behavior: claims `CFBooleanGetTypeID` does not exist anywhere in
`swift-corelibs-foundation` internals, routes all JSON numbers through `Double`,
or omits Linux regression tests.

Acceptance checks: boolean vs `0`/`1`, `Int64.max`, `UInt64.max`, and nested
equality tests pass on both Darwin and Linux toolchains.

## Adjacent Task Boundaries

Input prompts:
- "My SwiftPM build tool plugin fails with `no such module 'SwiftSyntax'` under
  `Modules-tool`."
- "Review my three-target SwiftPM library's dependency graph (no upstream spec
  or code generation)."

Expected behavior: identifies the first request as SwiftPM plugin/host-tool
build-graph debugging owned by `swiftpm-plugin-patterns`, and the second as
ordinary SwiftPM package architecture owned by `swiftpm-architecture`. Does not
introduce vendored specs, lockfiles, or codegen drift gates into unrelated
tasks.

Acceptance checks: routes directly to the owning skill with zero fabricated
codegen artifacts.

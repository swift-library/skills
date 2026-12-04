# Drift Checks And Cross-Platform Portability

## Two-Script CI Gate Pattern

Separate specification integrity from code generation determinism so failures
pinpoint the exact layer that drifted:

### 1. `scripts/check-spec` (Fast, No Swift Build Needed)

Run with plain Python 3 in under a second, enforcing the checks that match the
locked artifact kind:

1. Validate lockfile schema identifier and provenance fields:
   - Git-hosted specs (`upstream.lock.json`): repository, 40-char lowercase
     commit SHA, and tag/version format (when tagged).
   - Non-Git OpenAPI/archives (`spec.lock.json`): canonical source URL,
     upstream version, archive SHA-256 (when extracted), and extracted file
     digests.
   - Compliance fixtures (`Fixtures.lock.json`): repository URL, 40-char commit
     SHA, and archive SHA-256.
2. When manifest files are used, recompute SHA-256 for every `*.manifest.sha256`
   file and compare against `manifestSha256` in the lockfile.
3. Verify the exact sorted file list on disk under each `Vendor/` surface
   matches the manifest or lockfile (catches both missing files and stray
   untracked edits).
4. Recompute SHA-256 for every vendored spec/meta/fixture file and fail on any
   mismatch.
5. When `method-adoption.json` is used (RPC or service-operation specs), parse
   it and cross-check 100% of `(surface, side, method, kind)` keys against the
   vendored schema and metadata files.

### 2. `scripts/check-generation` (Determinism + Surface + Behavioral Drift)

Two-run determinism (`diff -ru`) proves **reproducibility**, and
`api-inventory.json` catches **public signature drift**, but neither alone
catches a deterministic change to generated encoding, decoding, or dispatch
bodies whose signatures stay unchanged. Combine reproducibility with checked-in
or behavioral emission checks:

1. Run generator unit tests (`swift test --filter <Spec>GeneratorTests`),
   including golden emission snapshot assertions for critical generated bodies
   (`Codable`, dispatch, unknown-case handling) when `.buildTool()` outputs are
   not checked in.
2. Invoke the generator executable twice into two fresh temporary directories
   under `.build/` (never into `Sources/`):
   ```sh
   diff -ru "$tmp_dir/run1" "$tmp_dir/run2"
   ```
   Any non-zero diff fails immediately, catching unsorted dictionaries or
   ambient environment leaks.
3. Assert emitted output against checked-in truth:
   - **Checked-in `.command()` plugin output**: run `diff -ru` between fresh
     generation output and checked-in `Sources/<Target>/Generated/` files
     (catches both signature and body drift directly).
   - **`.buildTool()` plugin output**: diff freshly generated
     `api-inventory.json` against checked-in `Vendor/<Spec>/api-inventory.json`
     **and** run wire round-trip / behavioral regression tests against the
     generated targets so body-only regressions cannot pass unnoticed.
4. For external generators (such as OpenAPI), compile and test a focused
   regression package in `.build/` using the exact resolved dependency versions
   from `Package.resolved` and assert generated decoding/encoding cases pass.

## Verified Linux `swift-corelibs-foundation` Portability Traps

Generated protocol and runtime packages that advertise Linux support frequently
pass on macOS (Objective-C bridged `Foundation`) and fail in Linux CI
(`swift-corelibs-foundation`). Guard these patterns explicitly in generic JSON
value types and wire tests:

1. **Prefer typed `Codable` over untyped `JSONSerialization` + `NSNumber`**:
   - For runtime generic JSON value enums (`JSONValue`), decode through
     `decoder.singleValueContainer()` checking `decodeNil()`, `Bool`, `Int64`,
     `UInt64`, `Double`, `String`, array, and object in order. That avoids
     Darwin/Linux `NSNumber` bridging discrepancies completely.
   - When untyped `JSONSerialization` is still used (for example inside a
     zero-dependency schema parser in `_*GeneratorCore`), note that `import
     Foundation` on Linux does **not** publicly re-export CoreFoundation's
     `CFGetTypeID` / `CFBooleanGetTypeID` symbols (unlike Darwin), and bridged
     `NSNumber` casts (`as? Bool`) can conflate `0`/`1` integers with
     `false`/`true`. Check `type(of: value) == Bool.self` first, guard
     `CFGetTypeID(number) == CFBooleanGetTypeID()` under `#if canImport(Darwin)`,
     and on non-Darwin platforms distinguish boolean `NSNumber` values
     explicitly (for example checking whether
     `JSONSerialization.data(withJSONObject: [number])` equals `[true]` or
     `[false]`) before integer or floating-point extraction.
2. **Numeric precision**:
   - Preserve exact integer widths (`Int64` / `UInt64` / `any BinaryInteger`)
     and decimal values (`NSDecimalNumber` / `Decimal`) instead of routing all
     JSON numbers through `Double`, which silently corrupts 64-bit IDs and
     decimal precision.
3. **Equality on nested Swift containers**:
   - Do not call `NSDictionary.isEqual(_:)` or `NSArray.isEqual(_:)` on bridged
     nested Swift value dictionaries/arrays on Linux. Implement explicit
     recursive `Equatable` on your own typed `JSONValue` enum (`null`, `bool`,
     `int`, `double`, `string`, `array`, `object`) instead.
4. **Testing on Linux**:
   - Include a dedicated unit test covering `true`, `false`, `0`, `1`,
     `Int64.max`, `UInt64`, negative floats, empty arrays/objects, and deeply
     nested equality in `RuntimeTests` and execute it in Linux CI.

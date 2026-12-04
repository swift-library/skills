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
5. When the upstream defines an operation catalog, cross-check 100% operation
   accounting:
   - JSON-RPC / bidirectional protocols: parse `method-adoption.json` and
     verify 100% of `(surface, side, method, kind)` keys against the vendored
     schema and metadata files.
   - OpenAPI services: verify every upstream `operationId` (or `(path, method)`)
     is either assigned to a configured slice/trait or explicitly listed as
     excluded in the checked-in generation configuration.

### 2. `scripts/check-generation` (Determinism + Reviewed Output Baseline)

Skip this script for fixture-only compliance packages that do not generate
Swift sources. For codegen packages, be explicit about what each check proves:
two-run `diff -ru` proves **reproducibility**, and `api-inventory.json` proves
**public signature stability**, NOT unchanged implementation bodies across all
emitted files.

1. Run generator unit tests (`swift test --filter <Spec>GeneratorTests`).
2. Invoke the generator executable twice into two fresh temporary directories
   under `.build/` (never into `Sources/`):
   ```sh
   diff -ru "$tmp_dir/run1" "$tmp_dir/run2"
   ```
   Any non-zero diff fails immediately, catching unsorted dictionaries or
   ambient environment leaks.
3. Choose and enforce the output baseline matching your drift guarantee:
   - **Full emitted-output zero drift** (guarantees no unreviewed body or
     signature change anywhere):
     - Checked-in `.command()` output: run `diff -ru` between fresh output and
       checked-in `Sources/<Target>/Generated/`.
     - `.buildTool()` output (not checked into `Sources/`): compute sorted
       SHA-256 digests of every freshly emitted `.swift` file and diff against a
       checked-in `generated.manifest.sha256` alongside `api-inventory.json`.
   - **Signature inventory + targeted behavioral coverage** (lighter review
     footprint when full generated-file hash churn is undesirable):
     - Diff freshly generated `api-inventory.json` against checked-in
       `Vendor/<Spec>/api-inventory.json` AND run golden emission snapshot tests
       plus wire round-trip tests against the generated targets.
     - State the coverage boundary explicitly: this catches all public API
       signature drift and regressions in covered golden/wire paths, but does
       not prove zero body change outside those covered paths.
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
     `decoder.singleValueContainer()` so Darwin/Linux `NSNumber` bridging
     discrepancies are avoided altogether. Match the decoding order to the
     package's numeric precision contract (see #2 below).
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
2. **Explicit numeric precision contract (integers and decimals)**:
   - Choose and test one explicit numeric contract instead of routing all JSON
     numbers through `Double`:
     - **IEEE-754 wire payloads** (standard JSON-RPC where exact 64-bit integer
       IDs matter and binary floats suffice): decode `decodeNil()`, `Bool`,
       `Int64`, `UInt64`, `Double`, `String`, array, and object in that order so
       `Int64.max` and `UInt64.max` never lose precision via `Double`.
     - **Exact base-10 / arbitrary-precision contracts** (schema validators,
       monetary fields, or lossless decimal numbers): do **not** fall back from
       `Decimal` to `Double` (which silently rounds out-of-range or
       high-precision values when `JSONDecoder` throws), and do **not** rely on
       untyped `JSONSerialization` (whose `swift-corelibs-foundation`
       implementation converts fractional values to `Double` before returning
       them). Either decode with `singleValueContainer().decode(Decimal.self)`
       and **reject** numbers outside `Decimal`'s representable range/precision,
       or parse JSON directly into a lossless raw numeric token representation
       when arbitrary-precision JSON numbers must round-trip unchanged.
3. **Equality on nested Swift containers**:
   - Do not call `NSDictionary.isEqual(_:)` or `NSArray.isEqual(_:)` on bridged
     nested Swift value dictionaries/arrays on Linux. Implement explicit
     recursive `Equatable` on your own typed `JSONValue` enum instead.
4. **Testing on Linux**:
   - Include dedicated unit tests covering `true`, `false`, `0`, `1`,
     `Int64.max`, `UInt64.max`, negative floats, empty arrays/objects, deeply
     nested equality, and (when an exact decimal contract applies) both ordinary
     base-10 fractions (`0.1`, `0.3`), values exceeding `Double`'s 53-bit
     significand (`12345678901234567890.123456789`), and range/precision-limit
     inputs verifying rejection or lossless token preservation; execute them in
     Linux CI.

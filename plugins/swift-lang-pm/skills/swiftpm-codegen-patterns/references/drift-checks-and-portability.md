# Drift Checks And Cross-Platform Portability

## Two-Script CI Gate Pattern

Separate specification integrity from code generation determinism so failures
pinpoint the exact layer that drifted:

### 1. `scripts/check-spec` (Fast, No Swift Build Needed)

Run with plain Python 3 in under a second:

1. Validate `upstream.lock.json` / `spec.lock.json` schema identifier, upstream
   repository, 40-char lowercase commit SHA, and version/tag format.
2. Recompute SHA-256 for every `*.manifest.sha256` file and compare against
   `manifestSha256` in the lockfile.
3. Verify the exact sorted file list on disk under each `Vendor/` surface
   matches the manifest (catches both missing files and stray untracked edits).
4. Recompute SHA-256 for every vendored spec/meta file and fail on any mismatch.
5. Parse `method-adoption.json` and cross-check 100% of `(surface, side,
   method, kind)` keys against both the vendored schema and metadata files.

### 2. `scripts/check-generation` (Determinism + Inventory / Regression)

Run on the package toolchain in CI and before every release:

1. Run generator unit tests (`swift test --filter <Spec>GeneratorTests`).
2. Invoke the generator executable twice into two fresh temporary directories
   under `.build/` (never into `Sources/`):
   ```sh
   diff -ru "$tmp_dir/run1" "$tmp_dir/run2"
   ```
   Any non-zero diff fails immediately, catching unsorted dictionaries or
   ambient environment leaks.
3. Diff the freshly generated `api-inventory.json` against the checked-in
   `Vendor/<Spec>/api-inventory.json` (or generated files when using checked-in
   command-plugin outputs).
4. For external generators (such as OpenAPI), optionally compile a focused
   regression package in `.build/` using the exact resolved dependency versions
   from `Package.resolved` and assert generated decoding/encoding cases pass.

## Verified Linux `swift-corelibs-foundation` Portability Traps

Generated protocol and runtime packages that advertise Linux support frequently
pass on macOS (Objective-C bridged `Foundation`) and fail in Linux CI
(`swift-corelibs-foundation`). Guard these patterns explicitly in generic JSON
value types and wire tests:

1. **Boolean vs Integer `NSNumber` bridging**:
   - On Darwin, `CFGetTypeID(num) == CFBooleanGetTypeID()` distinguishes `Bool`
     from `0`/`1`, whereas `CFBooleanGetTypeID` is unavailable on Linux and
     `value as? Bool` / `NSNumber` casts can conflate `0`/`1` integers with
     `false`/`true`.
   - Always check `type(of: value) == Bool.self` first; when wrapping bridged
     `NSNumber` on Linux, distinguish booleans reliably (for example comparing
     encoded JSON `[value]` bytes against `[true]`/`[false]`) before integer or
     floating-point extraction.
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

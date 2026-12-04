# Generator Topology And Cross-Compilation

## Generator Target Topology

Split every in-repo generator into four small, testable units (matching
`swiftpm-plugin-patterns` thin-plugin rules):

```text
Plugins/
├── _<Spec>GeneratorCore/      # Plain library target: parser, planner, Swift emitter (unit-tested!)
├── <Spec>GeneratorTool/       # Thin executableTarget CLI wrapping Core
├── <Spec>Generator/           # Thin .buildTool() plugin calling context.tool(named:)
└── <Spec>GeneratorCommand/    # Optional .command() plugin writing api-inventory.json / diagnostics
```

- Put all schema parsing, type resolution, cycle detection, and source emission
  in `_<Spec>GeneratorCore` and cover it with a dedicated
  `<Spec>GeneratorTests` target.
- Keep `Plugin.swift` to path collection, argument construction, and returning
  `.buildCommand(...)` with explicit `inputFiles` and `outputFiles`.
- Avoid `SwiftSyntax` inside schema/OpenAPI generators when structured Swift
  text emission with deterministic formatting suffices; zero external generator
  dependencies eliminate host-tool build-graph issues and keep builds fast.

## Cross-Platform Host Conditions (`codeGenerationHost`)

When a package targets Apple mobile platforms (`iOS`, `tvOS`, `watchOS`,
`visionOS`) and declares generator tools or external generator dependencies in
`Package.swift`, guard host-only tool dependencies explicitly:

```swift
// Tool dependencies execute on a development host, including during cross-compilation.
let codeGenerationHost = TargetDependencyCondition.when(platforms: [.macOS, .linux, .windows])
```

Apply `condition: codeGenerationHost` to dependencies of generator executable
and core targets when they rely on host-only libraries (such as
`ArgumentParser` or an external codegen binary).

When wrapping a third-party generator package (such as `swift-openapi-generator`),
pin it with `exact:` rather than `from:` so every consumer resolves the exact
reviewed generator output:

```swift
.package(url: "https://github.com/apple/swift-openapi-generator", exact: "1.14.0")
```

## Deterministic Emission Rules

Generated Swift sources must be byte-for-byte identical across machines, OSes,
and runs:

1. **Sort every collection before iterating**: schema `$defs`, object
   properties, enum cases, union variants, imports, operation methods, and file
   names. Never iterate `Dictionary` or `Set` directly when emitting code.
2. **No ambient metadata**: never emit current timestamps, hostnames, absolute
   paths, or random UUIDs into generated comments or code.
3. **Stable file partitioning**: split large generated targets into fixed,
   deterministic shards (for example `Protocol+StableTypes1.swift` ...
   `Protocol+StableTypes4.swift` plus `Protocol+Generated.swift`) so
   `.buildTool()` can declare the exact static `outputFiles` list upfront and
   Swift compiles shards in parallel.
4. **Explicit `inputFiles`**: pass every vendored schema file, metadata file,
   and `method-adoption.json` in `inputFiles` so SwiftPM invalidates and
   regenerates reliably whenever any upstream or adoption file changes.
5. **Preserve unknown values**: generate `case unknown(String)` (or raw-value
   `RawRepresentable` structs) for extensible protocol enums and preserve
   unknown extension fields (`_meta` / additional properties) when required by
   the upstream protocol.

## Build-Tool Outputs vs Checked-In Artifacts

- **Do not check generated build-tool `.swift` files into `Sources/`** when a
  `.buildTool()` plugin emits them into `context.pluginWorkDirectoryURL`;
  duplicating them causes redeclaration errors or stale copies.
- **Do check in a compact deterministic `api-inventory.json`** (emitted by the
  generator tool or `.command()` plugin) listing every generated type, case,
  property, and method signature. Pull requests immediately show the exact API
  delta in Git without checking in thousands of generated Swift lines.
- If a consumer ecosystem cannot run build-tool plugins, use a `.command()`
  plugin to write generated files into a dedicated `Sources/<Target>/Generated/`
  directory and verify them byte-for-byte in `scripts/check-generation`.

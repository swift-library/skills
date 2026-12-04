# Surface Design And Target Layering

## Recommended Target Graph

Keep generated code, hand-written runtime mechanics, and OS-specific transports
in distinct targets with one-way dependencies:

```text
Runtime (0 third-party deps: transport protocol, framing, cancellation, JSON value, errors)
  ^
  ├── Protocol        (generated models + operation descriptors; plugins: [Generator])
  │     ^
  │     ├── Client    (typed client API + generated method bindings; plugins: [Generator])
  │     ├── Server    (handler protocol + generated dispatch; plugins: [Generator])
  │     └── TestingSupport (in-memory scripted peers + wire assertions)
  └── Stdio / Process (macOS/Linux subprocess & stdio transports; isolated from mobile targets)
```

### Why This Layering Matters

- **Zero-dependency Runtime**: Consumers can depend on wire models and JSON-RPC
  framing without pulling third-party networking or CLI packages.
- **Mobile compatibility**: Isolating `Process` / POSIX pipe code in a separate
  `Stdio` or `_Process` target lets `Runtime`, `Protocol`, `Client`, and
  `Server` compile cleanly for iOS, tvOS, watchOS, and visionOS.
- **Targeted rebuilds**: Attaching the build-tool plugin only to targets that
  compile generated files prevents unnecessary plugin runs on pure runtime or
  transport edits.

## Separating Stable And Experimental Surfaces (When Upstream Splits Them)

Skip multi-surface layering when the upstream spec publishes a single uniform
API. When the upstream splits stability tiers or exposes hundreds of endpoints,
choose one of two explicit isolation mechanisms:

1. **Nested namespaces (`Stable` / `Experimental`)** — best when both surfaces
   are moderately sized and consumers may negotiate experimental capabilities at
   runtime:
   - Emit `public enum Stable { ... }` and `public enum Experimental { ... }`.
   - Expose experimental methods through a dedicated view such as
     `client.experimental` and opt-in decoding configuration
     (`schemaSurface: .experimental`).
   - Keep `Stable` free of references to `Experimental` types.
2. **SwiftPM Package Traits (`traits: [...]`)** — best for massive OpenAPI
   surfaces (hundreds of endpoints) where compiling everything hurts build time:
   - Define a minimal default trait (for example `PublicAPIBase`) plus domain
     slice traits and an opt-in `Experimental` trait.
   - Map each trait to a `SwiftSetting.define(...)` flag and guard generated
     slice files or facades behind `#if`.
   - Provide an aggregate `Full` trait for consumers and CI compilation gates.

## Operation Accounting (For Operation Catalogs)

When the upstream specification defines operations, account for 100% of them
using the mechanism matching the spec family (omit operation manifests for pure
data-model schemas or compliance fixture suites that have no operation catalog):

### A. JSON-RPC / Bidirectional Protocols (`method-adoption.json`)

Declare every upstream request or notification in a checked-in adoption
manifest with an explicit classification:

| `binding` value | Meaning |
| --- | --- |
| `generated` | Request/response types and typed client/server method are emitted by the generator. |
| `manual` | Operation requires custom orchestration (handshake, streaming, auth); types are generated, method is hand-written and tested. |
| `runtime` | Handled directly in `Runtime` (for example protocol-level cancellation or heartbeat). |
| `excluded` | Intentionally unsupported in this package; requires a short `reason` field. |

Enforce in `scripts/check-spec` that:

- Every `(surface, receivingSide, method, kind)` key is unique.
- Every request declares both `requestType` and `responseType`.
- The set of keys in `method-adoption.json` equals 100% of operations extracted
  from the vendored schema and metadata files (`missing == []` and
  `extra == []`).

### B. OpenAPI Service Specs (Checked-In Slice / Filter Configuration)

For large OpenAPI specs with hundreds of endpoints, map every upstream
`operationId` (or `(path, method)` / tag group) in the checked-in generation
configuration (for example `openapi-generation.json` slice definitions plus an
explicit exclusions list with rationale) instead of fabricating a JSON-RPC
`method-adoption.json`. Enforce in `scripts/check-spec` that newly added or
removed OpenAPI operations fail loudly until assigned to a slice/trait or
explicitly excluded.

Both mechanisms turn silent API drift during upstream upgrades into an
immediate CI failure.

# Upstream Locking And Vendoring

## Core Principle

Treat every upstream specification or conformance suite as an immutable,
hash-verified input. Never copy snippets informally or hand-edit vendored files
to work around generator limitations.

## Canonical `Vendor/` Layouts

### 1. Multi-Surface Protocol Schema (JSON Schema / JSON-RPC)

Use when an upstream protocol publishes both stable and experimental schemas:

```text
Vendor/<ProtocolSchema>/
├── README.md                 # Provenance, upgrade command, surface summary
├── LICENSE                   # Verbatim upstream license
├── NOTICE                    # Upstream attribution / copyright notice (when required)
├── upstream.lock.json        # Repository, 40-char commit SHA, release tag, digests
├── method-adoption.json      # 100% operation classification across both surfaces
├── api-inventory.json        # Deterministic generated API inventory for Git diff review
├── stable/
│   ├── schema.json
│   └── meta.json
├── stable.manifest.sha256    # Sorted "<sha256>  <relative-path>" entries
├── experimental/
│   ├── schema.unstable.json
│   └── meta.unstable.json
└── experimental.manifest.sha256
```

Minimal `upstream.lock.json` contract:

```json
{
  "schema": "<package>.<spec>.lock.v1",
  "upstream": {
    "repository": "<owner>/<repo>",
    "tag": "v1.2.0",
    "commit": "0123456789abcdef0123456789abcdef01234567"
  },
  "artifacts": {
    "stable": {
      "path": "stable",
      "manifest": "stable.manifest.sha256",
      "manifestSha256": "<sha256-of-manifest-file>",
      "files": {
        "meta.json": "<sha256>",
        "schema.json": "<sha256>"
      }
    }
  }
}
```

### 2. Single-Document OpenAPI Specification

Use when an upstream service distributes one OpenAPI archive or JSON/YAML file:

```text
Vendor/<ServiceOpenAPI>/
├── README.md
├── LICENSE
├── spec.lock.json            # Source URL/version, archive SHA-256, extracted file SHA-256
└── schema/
    └── openapi.json
```

Store the original file bytes verbatim. Keep operation selection, trimming, and
naming overlays in generator configuration files (for example
`openapi-generation.json` and `openapi-generator-config.yaml`) rather than
mutating the vendored spec.

### 3. Official Compliance Test Fixtures

Use when a package implements a standard with external conformance suites:

```json
{
  "Tests/MySpecTests/ComplianceSuite": {
    "repository": "https://github.com/<org>/<suite>",
    "revision": "5b0ee1613e45fcc2bddac00e07c19cd49b00d8a8",
    "archive_sha256": "<64-char-lowercase-hex>"
  }
}
```

Pin a full 40-character commit SHA and archive SHA-256 in
`Tests/Fixtures.lock.json` rather than floating branch names.

## Upstream Upgrade Checklist

1. Fetch the new upstream artifact and record its immutable provenance:
   40-char commit SHA + release tag (for Git-hosted specs/fixtures) or
   canonical source URL + version + archive SHA-256 (for non-Git releases).
2. Replace files under `Vendor/<Spec>/` (or update `Tests/Fixtures.lock.json`)
   verbatim and regenerate sorted `*.manifest.sha256` and
   `upstream.lock.json` / `spec.lock.json`.
3. Retain or update upstream `LICENSE` / `NOTICE` files if upstream licensing
   changed.
4. Run `scripts/check-spec` immediately: let it fail loudly on digest drift or
   newly added, renamed, or removed upstream operations (when an adoption
   manifest applies).
5. Classify every delta in `method-adoption.json` (or slice configuration /
   conformance tests), update generator rules and golden/wire tests, refresh
   `api-inventory.json` (or checked-in generated files), and run
   `scripts/check-spec`, `scripts/check-generation`, and `swift test`.

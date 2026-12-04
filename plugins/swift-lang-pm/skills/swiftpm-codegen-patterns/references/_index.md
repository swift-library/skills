# References Index

Load only the reference matching the decision at hand:

- [upstream-locking.md](upstream-locking.md): `Vendor/` directory layouts,
  `upstream.lock.json` / `spec.lock.json` / `Fixtures.lock.json` formats,
  SHA-256 manifests, license retention, and safe upstream upgrade steps.
- [surface-and-layering.md](surface-and-layering.md): Target graph layering
  (`Runtime` -> generated `Protocol`/`Client`/`Server` -> platform transports),
  `Stable` vs `Experimental` isolation, SwiftPM trait slicing, and
  `method-adoption.json` coverage accounting.
- [generation-and-cross-compile.md](generation-and-cross-compile.md): Generator
  topology (`_*GeneratorCore` + executable tool + build/command plugins),
  deterministic emission rules, `codeGenerationHost` for Apple mobile
  cross-compilation, external generator `exact:` pinning, and multi-file output.
- [drift-checks-and-portability.md](drift-checks-and-portability.md):
  `scripts/check-spec`, `scripts/check-generation`, `api-inventory.json`,
  compile-regression harnesses, CI wiring, and verified Linux
  `swift-corelibs-foundation` JSON/number/boolean portability traps.

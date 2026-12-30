# `kotorxid` Reverse-Engineering Reports & Findings

This directory contains curated, sanitized reverse-engineering reports, cross-build matching analyses, corpus audits, and technical findings for **Star Wars: Knights of the Old Republic (K1)** and **The Sith Lords (K2)** exported from the `kotorxid` cross-build identity warehouse.

For the machine-readable cross-build identity tables (`binaries.tsv`, `logical_functions.tsv`, `identities.tsv`, `logical_call_edges.tsv`, `types.tsv`, `sourceport_crosswalk.tsv`) that power the [**kotorxid Explorer**](https://kolto-labs.github.io/sourceport/), see [`data/kotorxid/README.md`](../../data/kotorxid/README.md).

## Reports Index

| Document | Scope |
| --- | --- |
| [`MATCHING_CROSSWALK.md`](MATCHING_CROSSWALK.md) | C/C++ representation crosswalk between `docs/fnindex.tsv`, warehouse logical IDs, recovered-C ledgers, and Android ARM64 matching rules (`warehouse VA = ELF VA + 0x100000`). |
| [`BATCHES.md`](BATCHES.md) | Ordered contribution batches, contribution-packet checklist, eight-method pilot disposition, and K1 Windows movie-player batch notes. |
| [`K1_DIFFERENCES.md`](K1_DIFFERENCES.md) | Disposition of all 12 K1 `clientexoapp.cpp` differences (NDK r19c/Clang 8.0.2 profile selection, direct C corroboration, and `GetPlayerCharacterName` call-frame resolution). |
| [`ARM32_CLIENT_BATCHES.md`](ARM32_CLIENT_BATCHES.md) | 338-symbol K1 Android ARM32 `clientexoapp.cpp` inventory, relocation-aware matching batches (raw, veneer jumps, calls, GOT, multi-relocation, destructors), and layout discrepancies. |
| [`CONFLICT_CROSSWALK.md`](CONFLICT_CROSSWALK.md) | Read-only audit of 253,908 cross-database consolidation conflicts, SHA-256 verification receipts, and disk-vs-DB recovered-C vs asm-floor-shim classification. |
| [`CORPUS_CATALOG.md`](CORPUS_CATALOG.md) | Canonical 24-program binary representation catalog, readable-C ledger counts, and claim vocabulary. |
| [`findings/README.md`](findings/README.md) | Categorized index of all 34 sanitized K1/K2 reverse-engineering finding notes (ABI/struct bindings, Endar Spire gameplay/door routes, runtime/harness boundaries, and MSVC toolchain fingerprinting). |

## Provenance & Legal Boundary (CC0 1.0 Universal)

Consistent with this repository's [`LICENSE`](../../LICENSE) (CC0 1.0 Universal) and [`data/kotorxid/README.md`](../../data/kotorxid/README.md):

- **Included:** clean-room factual reverse-engineering notes, virtual addresses, symbol/type/offset findings, compiler/toolchain fingerprints, cross-build identity analyses, and verification receipts.
- **Excluded:** copyrighted game assets, retail binaries/libraries/OBBs/APKs, `.byte` machine-code reconstructions, Ghidra `.rep`/`.gpr` binary databases, raw decompiler dumps, secrets/tokens, and local host paths (replaced with portable placeholders such as `<warehouse>`, `<nvme-work>`, and `<local-workspace>`).

## Claim Boundaries

These documents strictly separate distinct tiers of evidence and never conflate one with another:

1. **Ghidra metadata:** Function addresses, symbols, prototypes, struct sizes, and call-graph edges recorded in the cross-build SQLite corpus. Metadata establishes analysis observations and cross-build links, not compiled equivalence.
2. **Byte-exact representation vs. Verified C (`real_c=1`):** A `byte-exact` catalog entry means an emitted machine-code/assembler representation matched the target binary; it does **not** imply readable C/C++. Readable-C counts come strictly from independently ledgered `real_c=1` records (excluding assembly-floor shims). Windows verified-C bodies do **not** prove Android ABI or bytecode equivalence.
3. **Android C++ matching:** Readable C++ in `src/` compiled under the pinned Android NDK toolchain (`tools/cc.sh`: K1 NDK r19c / Clang 8.0.2, K2 NDK r21d / Clang 9.0.8) and compared against the target Android `.so` via `tools/match.py` (normalized function-byte equality). Normalized `MATCH` results still require call/relocation, ABI, and runtime verification and do not by themselves establish whole-image parity.

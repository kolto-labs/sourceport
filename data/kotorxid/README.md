# `kotorxid` Cross-Build Identity & Warehouse Metadata

This directory stores clean-room, factual cross-build function identity and warehouse metadata for **Star Wars: Knights of the Old Republic (K1)** and **The Sith Lords (K2)** across 19 retail builds (Android ARM64/ARM32/x86/x86_64, iOS, Linux, macOS, Windows CD/GOG/Steam/Amazon, and Xbox), joined to this repository's C++ sourceport via `docs/fnindex.tsv`.

It powers the static GitHub Pages [**kotorxid Explorer**](https://kolto-labs.github.io/sourceport/).

## Files & Row Counts

| File | Rows | Columns | Description |
| --- | ---: | --- | --- |
| `binaries.tsv` | 19 | `id`, `slug`, `game`, `platform`, `variant`, `arch`, `bits`, `format`, `md5`, `func_count`, `named_count` | Catalog of the 19 analyzed K1/K2 retail builds (excludes DRM-encrypted and non-KotOR engines). |
| `logical_functions.tsv` | 58,095 | `logical_id`, `game`, `canon_class`, `canon_method`, `best_name`, `best_signature`, `source_file`, `n_members` | Cross-build logical function identities with at least one K1/K2 member. |
| `identities.tsv` | 261,012 | `logical_id`, `binary_id`, `addr`, `confidence`, `method` | Per-build virtual address mappings across K1/K2 builds. |
| `logical_call_edges.tsv` | 231,321 | `caller_logical_id`, `callee_logical_id` | Deduplicated logical caller -> callee graph across K1/K2 builds. |
| `types.tsv` | 5,959 | `binary_id`, `name`, `kind`, `size`, `n_fields` | Struct/class layout sizes and field counts (no raw C struct dumps). |
| `sourceport_crosswalk.tsv` | 15,133 | `game`, `mangled`, `src`, `line`, `elf_addr`, `warehouse_addr`, `logical_id`, `confidence`, `method` | Live mapping from `docs/fnindex.tsv` C++ marker sites to `kotorxid` logical IDs (15,023 matched; Android ARM64 `binary_id=2` for K1 and `binary_id=13` for K2; `warehouse VA = ELF VA + 0x100000`). |
| `recovered_c.tsv` | 1,300 | `logical_id`, `binary_id`, `program`, `addr`, `name`, `size`, `convention`, `source_sha256`, `verification_status` | Canonical KotOR `real_c=1` recovered-C inventory (K1/K2 builds only; excludes Jade Empire and non-KotOR binaries; no host filesystem paths). |
| `shared_k1_targets.tsv` | 13,249 | `logical_id`, `game`, `mangled`, `source`, `elf_address`, `target_address`, `warehouse_func_id`, `status`, `c_representation_ids`, `package_c_ids` | Shared-source K1 symbol candidates mapped to `docs/fnindex.tsv` C++ sites. |
| `unindexed_c_leads.tsv` | 924 | `logical_id`, `target_binary_id`, `target_address`, `target_name`, `c_representation_id`, `identity_confidence`, `identity_method`, `status` | Unindexed KotOR recovered-C leads linked to Android K1/K2 targets (excludes private host paths). |
| `supplemental_transfers.tsv` | 2,515 | `logical_id`, `target_package`, `target_address`, `source_gog_address`, `symbol`, `basis`, `verdict`, `source_integrity`, `source_sha256`, `receipt_sha256`, `target_image_sha256`, `claim` | Exact KotOR Windows unit-transfer verification receipts (SHA-256 hashes and verdicts only; no host paths or C source bodies). |
| `func_conventions.tsv` | 9,334 | `binary_id`, `addr`, `deco_class`, `stack_bytes`, `fastcall_n`, `class_source`, `n_source` | Derived x86 calling-convention metadata (`ecx` vs `stack`, callee-popped stack bytes, fastcall decoration byte counts) across KotOR builds. |
| `type_origins.tsv` | 2,118 | `binary_id`, `name`, `donor_slug`, `donor_game`, `size` | Cross-build type provenance tracking which donor build supplied each Ghidra type definition. |

## Legal & Licensing Boundary (CC0 1.0 Universal)

Consistent with this repository's `LICENSE` (CC0 1.0 Universal), `README.md`, and `BUILDING.md`:

- **Included:** factual cross-build identity indices, virtual addresses, symbol names, type sizes and provenance, derived calling conventions, logical call edges, and cryptographic receipt hashes (`source_sha256`, `receipt_sha256`, `target_image_sha256`).
- **Explicitly excluded:** copyrighted game assets, retail executables/libraries/OBBs/APKs/fonts, `.byte` machine-code reconstructions, Ghidra `.rep`/`.gpr` binary databases, raw decompiler C dumps or recovered C bodies, DRM-encrypted or non-KotOR binaries (such as Jade Empire), and local host filesystem paths.

## CLI usage

Query the committed TSV tables directly with the zero-dependency Python 3 CLI (`tools/kotorxid.py`); no SQLite database or external packages are required:

```bash
# Dataset summary across all 12 TSVs
python3 tools/kotorxid.py stats

# Lookup by logical_id, hex address, class/method substring, or mangled symbol
python3 tools/kotorxid.py lookup CClientExoApp::GetCharacterFileBuffer
python3 tools/kotorxid.py lookup 16600
python3 tools/kotorxid.py lookup 0x601a14

# Cycle-safe call-graph traversal (--depth 1..3)
python3 tools/kotorxid.py callers 16600 --depth 2 --limit 25
python3 tools/kotorxid.py callees 16600 --depth 1

# Search struct/class layouts and donor provenance
python3 tools/kotorxid.py types CSWSCreature --limit 5

# List unindexed recovered-C leads (optionally filtered by --status)
python3 tools/kotorxid.py leads --limit 5
python3 tools/kotorxid.py leads --status compile_pending --limit 10
```

Every subcommand accepts `--json` for machine-readable output, and `--data-dir <path>` overrides the default `data/kotorxid` directory.

## Regenerating

```bash
python3 tools/export_kotorxid.py \
  --db /path/to/kotorxid.sqlite \
  --reports-dir /path/to/reports/sourceport_matching \
  --repo . \
  --out data/kotorxid
```

Defaults can also be supplied via `KOTORXID_WAREHOUSE_DIR`, `KOTORXID_DB`, or `KOTORXID_REPORTS_DIR`.

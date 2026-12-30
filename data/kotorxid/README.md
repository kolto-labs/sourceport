# `kotorxid` Cross-Build Identity Metadata

This directory stores clean-room, factual cross-build function identity metadata for **Star Wars: Knights of the Old Republic (K1)** and **The Sith Lords (K2)** across 19 retail builds (Android ARM64/ARM32/x86/x86_64, iOS, Linux, macOS, Windows CD/GOG/Steam/Amazon, and Xbox), joined to this repository's C++ sourceport via `docs/fnindex.tsv`.

It powers the static GitHub Pages [**kotorxid Explorer**](https://kolto-labs.github.io/sourceport/).

## Files

| File | Description |
| --- | --- |
| `binaries.tsv` | Catalog of the 19 analyzed K1/K2 builds (`id`, `slug`, `game`, `platform`, `variant`, `arch`, `bits`, `format`, `md5`, function counts). |
| `logical_functions.tsv` | Cross-build logical function identities (`logical_id`, `game`, `canon_class`, `canon_method`, `best_name`, `best_signature`, `source_file`, `n_members`). |
| `identities.tsv` | Per-build virtual address mappings (`logical_id`, `binary_id`, `addr`, `confidence`, `method`). |
| `logical_call_edges.tsv` | Deduplicated logical caller -> callee graph across K1/K2 builds. |
| `types.tsv` | Struct/class layout sizes and field counts (`binary_id`, `name`, `kind`, `size`, `n_fields`). |
| `sourceport_crosswalk.tsv` | Live mapping from `docs/fnindex.tsv` C++ marker sites to `kotorxid` logical IDs (Android ARM64 `binary_id=2` for K1 and `binary_id=13` for K2; `warehouse VA = ELF VA + 0x100000`). |

## Legal & Licensing Boundary (CC0 1.0 Universal)

Consistent with this repository's `LICENSE` (CC0 1.0 Universal), `README.md`, and `BUILDING.md`:

- **Included:** factual cross-build identity indices, virtual addresses, symbol names, type sizes, and logical call edges.
- **Explicitly excluded:** copyrighted game assets, retail executables/libraries/OBBs/APKs/fonts, `.byte` machine-code reconstructions, Ghidra `.rep`/`.gpr` binary databases, raw decompiler C dumps, DRM-encrypted or non-KotOR binaries, and local host paths.

## Regenerating

```bash
python3 tools/export_kotorxid.py --db /path/to/kotorxid.sqlite --repo . --out data/kotorxid
```

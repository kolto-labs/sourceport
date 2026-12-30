# kotorxid Cross-Build Metadata & Matching Notes

This directory documents the cross-build KotOR I / KotOR II function-identity metadata in [`data/kotorxid/`](../../data/kotorxid/README.md), the [`tools/kotorxid.py`](../../tools/kotorxid.py) query CLI, and the [**kotorxid Explorer**](https://kolto-labs.github.io/sourceport/).

## Scope & Licensing (CC0 1.0)

- **Included:** Pure factual and interoperability metadata (symbol names, virtual addresses, cross-build identity links, logical call graphs, struct layout summaries, calling-convention metadata) and technical compiler-profile notes.
- **Excluded:** Retail binaries, game assets, OBBs/APKs, machine-code/assembly dumps, binary analysis databases, and private host paths.

## Address Rebasing (Android ARM64)

The `kotorxid` tables use Ghidra's default `0x100000` image base for the Android ARM64 shared libraries, whereas ELF section/symbol addresses in `docs/fnindex.tsv` and `tools/match.py` are zero-based:

| Game | `kotorxid` `binary_id` | Conversion |
| --- | ---: | --- |
| KOTOR 1 Android ARM64 | `2` | `kotorxid VA = ELF VA + 0x100000` |
| KOTOR 2 Android ARM64 | `13` | `kotorxid VA = ELF VA + 0x100000` |

## Technical Notes

- [`K1_DIFFERENCES.md`](K1_DIFFERENCES.md) — K1 vs. K2 Android ARM64 compiler-profile (`NDK r19c` Clang 8.0.2 vs. `NDK r21d` Clang 9.0.8) and call-frame investigation.
- [`ARM32_CLIENT_BATCHES.md`](ARM32_CLIENT_BATCHES.md) — K1 ARM32 client relocation and layout notes.

## Querying Locally

```bash
python3 tools/kotorxid.py stats
python3 tools/kotorxid.py lookup CClientExoApp::GetCharacterFileBuffer
python3 tools/kotorxid.py callers 16600
python3 tools/kotorxid.py types CSWSCreature --limit 10
```

See [`data/kotorxid/README.md`](../../data/kotorxid/README.md) for the full 12-table TSV schema.

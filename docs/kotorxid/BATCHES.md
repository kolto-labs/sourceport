# Contribution batches

Use the existing sourceport source files as contribution boundaries. Keep one reviewable change per behavior or small group of related methods. A batch can close with “already implemented and consistent”; never manufacture a rewrite just to contribute the C version. This plan prepares local work; it does not authorize publishing warehouse artifacts or third-party changes.

| Order | Batch | Concrete scope | Evidence and end condition |
|---|---|---|---|
| 0 | Identity bridge — prepared here | Existing `fnindex.tsv` ↔ ELF addresses ↔ canonical warehouse `func/identity` ↔ C ledger and physical package paths | `manifest.json`, graph and crosswalk account for every index site, with unresolved cases explicit. Newer transfer receipts remain separate. |
| 1 | Eight client accessors — complete | `clientexoapp.cpp`: `GetCharacterFileBuffer`, `GetCharacterFileSize`, `GetPauseTimer`, `GetAnimationTimer`, `GetCharacterFileSubDir`, `GetCaptureEventFile`, `GetCaptureEvents`, `GetCaptureEventPlayBack` | `pilot_matching_results.json` records fresh pinned-NDK builds: 8/8 raw-byte matches in K1 and 8/8 in K2. The C evidence agrees with existing field accesses; no C++ correction was needed. `pilot_cpp_crosswalk.jsonl` and graph receipts retain both targets. |
| 2 | Resource wrappers | `reswok.cpp`, then separate `resdwk.cpp` / `resset.cpp` batches; start with 3–7 methods per file | Existing C links for WOK: logical IDs 18387–18390 (`GetWOKDataPtr`, `GetWOKSize`, `IsLoaded`, `OnResourceFreed`); DWK IDs 18346–18348. Inspect existing implementations and resource ownership before editing. Accept only a demonstrated correction or newly recovered body, with no previously matching sibling regressions. |
| 3 | Core utility behavior | One class at a time in `src/libsource/exobase/exostring.cpp` or its resource-reference neighbor | `CExoString::GetLength` logical 4279; `CStr` 11711; `IsEmpty` 9743. Windows C and debug/type evidence help recover intent. Android class layout, integer/pointer width, allocation and exception behavior must come from Android evidence. Avoid a shared-header redesign in the same patch. |
| 4 | Game subsystem slice | A single journal, client-message, or server-object behavior supported by the warehouse findings and call graph | Use exact logical IDs and callers to bound the change. Check K1/K2 divergences rather than making them identical. These are higher-risk than accessors: require behavior/runtime evidence as well as the applicable function match. |
| 5 | Larger Windows transfer corpus | Six KotOR transfer manifests in `supplemental_corpora.json`; choose by a sourceport mismatch or missing body | Follow receipt `gog_address` to canonical GOG source identity. Do not import numeric IDs from the staged/NVMe DB or infer Android matching from Windows transfer verdicts. Exclude failed/missing/hash-mismatched evidence from promotion. |

## A contribution packet

For each batch retain: game/build and image hash; sourceport revision and source hash; mangled symbol and ELF address; warehouse binary/address and logical ID with confidence/method; physical C path/hash and original receipt; proposed C++ method/field interpretation; exact before/after comparison profile and compiler/options; applicable behavior evidence; and unresolved uncertainties.

Use `tools/cc.sh` and `tools/match.py` according to their current interfaces for a narrow K2 translation-unit match. Use the current pinned matching compiler, per-library flags and original image. The launcher now chooses the Linux/macOS NDK host compiler. Compile K1 objects with `CC_OUTDIR=build/k1obj EXTRA_CFLAGS='-DKOTOR1 -O3'` and compare with `tools/match.py --game k1`; K2 remains the default. Repeat `--symbol` to select exact names. The sourceport [`BUILDING.md`](../../BUILDING.md) owns the full command syntax. `tools/progress.py` compiles the whole tree; it is not a read-only status query. Do not use an ordinary host-port build as a byte-match receipt. After a real edit, update fnindex anchors with its existing tooling and inspect both affected game variants.

Preserve a baseline and show the actual gain: a new body, fewer differing bytes, corrected layout/behavior, or documented confirmation of existing code. A normalized `MATCH` still requires call/relocation and ABI review; a Windows unit transfer does not prove Android equivalence. Keep assembler fallbacks and advisory Ghidra C out of claimed readable-C++ recovery counts.

Keep public contribution packets limited to necessary provenance and permitted material. Follow the sourceport license and maintainer conventions; private warehouse paths, original game binaries and broad research archives belong in local evidence. No PR, push or external message was made for this investigation.

## Pilot disposition

All eight existing methods were confirmed in both games; no game C++ files changed. Tooling commit `df4fa11` adds native host selection and K1/focused-symbol comparison. The historical K2 full-file baseline was 338/338; K1 under r21d was 316/328. All twelve were subsequently investigated in [`K1_DIFFERENCES.md`](K1_DIFFERENCES.md): r19c resolves eleven, giving K1 327/328 while K2 remained 338/338. Later ARM32 and ARM64 evidence supported a scoped K1 Android ARM64 call-frame reconstruction: K1 now scores 328/328 and K2 338/338; original attribute spelling remains unknown. C decompiler signedness and `undefined4/8` spellings alone were not treated as evidence to change C++ signatures.

The [twelve-difference investigation](K1_DIFFERENCES.md) is complete within its evidence bounds: compiler selection corrected; a subsequent cross-architecture investigation supported the scoped wrapper reconstruction. K1 uses r19c and K2 uses r21d; `NDK_DIR` remains an explicit override.

## Movie-player contribution batch

The sourceport commit `64948e0c25e946deb21d319f8782936b40bc4be9` adds `CExoMoviePlayerInternal::PrepareMovieForCancellation(int)` and `UpdateWindowPosition(RECT*)` in `src/libsource/exomovieplayer/exomovieplayerinternal.{h,cpp}`. The K1 Windows GOG warehouse contains byte-verified C bodies at `0x00404c20` and `0x00404f40`, with existing logical IDs `31674` and `31677`. The C++ translation unit compiles with the pinned K1 NDK r19c toolchain. This batch records cross-build evidence and source contribution status. It does not claim Android byte matching because these two Windows C records were not compared against an Android target.

Receipt: `k1_win_movie_player_methods_20261221.json`.

# K1 client accessor differences: disposition of all twelve

Sourceport commit `991164c5bc2ebf1469d2574c4bf57dadd4ef93df`, local branch `cairo/matching-pilot-tooling`. The correction changes compiler selection and its documentation. **No game C++ or header changed.**

The pinned K1 compiler is now NDK r19c / Clang 8.0.2, while K2 retains NDK r21d / Clang 9.0.8. K1's target `.comment` section includes the exact installed Clang 8.0.2 build tag `5058415` / `r339409`; K2 includes Clang 9.0.8 build `6454773` / `r365631c2`. Both also contain tags from linked vendor code, so the comment section alone is not a function-level compiler assignment. The controlled builds and original bytes corroborate the selected engine profiles.

| K1 compiler/profile | Full clientexoapp score | Disposition |
|---|---:|---|
| r21d, O3 | 316/328 | Initial baseline |
| r21d, O2 | 314/328 | Worse; rejected |
| r19c, O3 | **327/328** | Selected; eleven of the twelve differences resolved |
| r19c, O2 | 324/328 | Worse; does not resolve the remaining wrapper |

K2 remains **338/338**. The original eight-method pilot still matches **8/8 in each game**. These counts cover one translation unit, not an entire engine or image. `compiler_profile_probes.json` retains the probe scores and objects; `k1_difference_results.json` retains the final compile commands, compiler/driver/target/object hashes, dependency hashes, per-function bytes and results.

## Evidence and action by method

| Method | Observed difference under r21d | Available C evidence | Disposition with r19c |
|---|---|---|---|
| `SetTexturePack` | Logical-immediate vs MOVZ encoding of `1` | No direct target-matched readable C found in scoped sources | Matches; source unchanged |
| `SetSendAreaLoadedMessageAfterMovie` | Equivalent encoding of `1`; K1 store offset was already correct | Direct K1 C loads internal pointer at `self+8` and stores `1` at `internal+0x2ec` | Matches; fresh C recompile also raw-matches K1 under r19c |
| `ResetCharacterFile` | `movi d0` vs `movi v0.2d`, followed by the same 8-byte store | No direct target-matched readable C found | Matches; source unchanged |
| `GetLiveContentName` | Equivalent encoding of the 24-byte entry stride | Historical cross-placed C explicitly says not a byte-verified rematch | Matches; advisory C was not used to rewrite Android layout |
| `GetLiveContentExists` | Equivalent encoding of the 24-byte entry stride | No direct target-matched readable C found | Matches; source unchanged |
| `GetLiveContentCorrupt` | Equivalent encoding of the 24-byte entry stride | No direct target-matched readable C found | Matches; source unchanged |
| `GetModuleResourceLoaded` | Reversed operands in commutative TST | Historical cross-placed, unverified C bit-test candidate | Matches; source unchanged |
| `GetPlayerCharacterName` | Original 24-byte frame/call/return vs emitted 8-byte tail call | Verified C for the **callee**, not this wrapper; callee behavior agrees with current C++ | **Remains different**; no supported behavior or signature correction found |
| `SetRunScript` | Equivalent immediate materialization | No direct target-matched readable C found | Matches; source unchanged |
| `AddCDKey` | Equivalent immediate materialization | No direct target-matched readable C found | Matches; source unchanged |
| `ClearAllCDKeys` | Compiler loop shape/size: original K1 100 bytes vs r21d 104 | No direct target-matched readable C found | Matches; source unchanged |
| `GetPlayerMovementInput` | Equivalent immediate materialization/code shape | No direct target-matched readable C found | Matches; source unchanged |

“No direct C found” is scoped to the canonical C representation index, package coverage and verified-C files, supplemental transfer index, and targeted historical name/address candidates. It is not a claim about every historical archive. Historical C at another address or for another class was not treated as a direct recovery of these functions.

## Direct C corroboration

The existing physical recovery `002e94c8_CClientExoApp_SetSendAreaLoadedMessageAfterMovie.c` was compiled without changing its body. Under r19c it emits exactly `080440f9e903003209ed02b9c0035fd6`, the K1 target's 16 bytes, with no relocations. Under r21d it emits the semantically equivalent MOVZ variant and differs in four bytes. This independently distinguishes compiler choice from a C++ field-layout error. The graph has a new C matching receipt; the historical ledger row and its prior claim remain intact.

## Remaining wrapper: supported facts and gap

The original wrapper at ELF `0x1e97c0` calls PLT `0x1d3c70`. That slot's GOT address `0x7ba6a0` and `.rela.plt` entry 6078 resolve `_ZN21CClientExoAppInternal22GetPlayerCharacterNameEv` at ELF `0x200064`. Its 16 bytes match the physical C recovery whose **warehouse** address is `0x300064`.

The callee clears the 32-bit field at `self+0x3c8` and returns `self+0x3d0`. The current internal C++ getter does that, and the wrapper forwards to it. The original wrapper's call frame has no additional observed behavior. The exact original source or flag responsible for retaining that frame remains unknown. No guessed return type, forced no-tail-call attribute, padding, or inline assembly was added.

The graph records the caller-to-callee relationship through the verified PLT slot, keeps the callee C distinct from wrapper identity, and retains a `different` comparison receipt for the wrapper. A normal call and a tail call are not counted as byte-matching merely because their observed forwarding behavior agrees.

## Retained evidence

- `k1_difference_results.json`: all twelve dispositions, both final game profiles, forty function comparisons (twelve plus the original eight per game), and the direct C experiment.
- `k1_difference_cpp_crosswalk.jsonl`: forty target-specific source/receipt links, including the retained difference.
- `k1_difference_run_20261103/`: baseline and final logs, original/matching object files, dependency manifests and disassembly.
- `compiler_profile_probes.json`: controlled compiler/optimization probes.
- `verification.json` and `manifest.json`: structural checks, review status and artifact hashes.

Independent review read both objects and target ELFs, checked all forty comparisons, hashes, graph addresses, C experiment and PLT/callee binding. No runtime or whole-image validation was performed. Nothing was pushed or published.

## Follow-up: call-frame probe

Compiling the unchanged translation unit with r19c and `-fno-optimize-sibling-calls` produces a normalized match for the 24-byte wrapper. The same flag reduces the full K1 file from 327/328 to 135/328, so it is not supported as a file-wide correction. This identifies a mechanism, but the original source or per-function compiler context that caused the frame remains unknown. No source annotation was added. Fresh default-profile comparisons remain K1 327/328 and K2 338/338. See `k1_frame_investigation.json` and `k1_frame_investigation_20261103/` for retained objects and logs.

## Further source-specific investigation

The warehouse identifies the original wrapper source file, but its stored `stabs_type` records contain no matching local-variable or function-flag entry. Original K1 code for the seven immediately preceding simple wrappers uses tail branches, making a blanket file-wide explanation unlikely. With the matching r19c compiler, a named local and a redundant conditional still produce the eight-byte tail call; a volatile local produces 40 bytes. All three preserve the 327/328 file score. These experiments do not establish the original source or flag, so no source change was made. See `k1_frame_source_probes.json` for retained inputs, objects and logs.

## Original source and debug evidence, 2026-11-04

Neither inspected Android ARM64 image contains debug or STABS sections. The warehouse STABS table has no entry named `GetPlayerCharacterName`. A historical Windows-derived C candidate returns the result through a decompiler-created local; its header says it is an unverified cross-placement at warehouse address `0x002d6e80`, not an independently verified binding to this wrapper at `0x002e97c0`. It cannot establish the original source spelling. The earlier r19c whole-tree report independently records `DIFF_LEN` for this symbol. No source or per-function flag explaining the original call frame was established, and no game code was changed. See `k1_frame_source_evidence_20261104.json`.

## Cross-architecture resolution, 2026-11-04

K1 Android ARM32 also uses a frame/call/return for this wrapper, while six immediately preceding and at least fifteen following simple wrappers tail-branch. K1 ARM64 exhibits the same per-function distinction. Mac and Windows builds tail-branch; the Windows identity is weaker. The installed Clang supports a per-function `disable_tail_calls` attribute. A scratch probe matched K1 328/328 and K2 338/338; the committed reconstruction applies the attribute only to K1 Android AArch64 Clang and retains those scores. It describes the observed calling shape; it is not evidence the original author used this attribute. Original ARM32 bytes were checked, but an ARM32 build was not verified. The object relocations in both games name the internal getter. See `k1_frame_resolution_20261104.json` for target/object hashes, IR excerpts, logs, and explicit evidence limits.

## K1 ARM32 call-frame investigation, 2026-11-04

The real ARM32 wrapper is Thumb at ELF `0x16f8c4` (warehouse `0x17f8c4`, image base `0x10000`) and calls through PLT/GOT to the internal getter. The current source builds it as a 6-byte tail branch in a diagnostic build. A scratch candidate extending the no-tail-call guard to ARM32 emits the original 12-byte frame: the eight non-call bytes match, and an `R_ARM_THM_CALL` relocation plus a separately linked BLX/PLT resolve to the same getter. All other 337 emitted function bodies and their text relocations are identical between the two diagnostic objects.

The normal ARM32 translation-unit build fails four layout assertions. Both diagnostic objects suppress all static assertions; consequently this result does not prove valid ARM32 layouts, a production build, or other functions matching the original. The guard was not widened in project code. The graph stores this as a compiler experiment, not a verified C++ representation. See `k1_arm32_callframe_diagnostic_20261104.json` and `k1_arm32_callframe_20261104/` for commands, objects, link output, hashes and limitations. Independent read-only review confirmed the diagnostic comparison.

## ARM32 normal translation-unit build

The four scoped assertions now check pointer-width layouts with assertions enabled. Original ARM32 code directly supports the six-byte resource-helper block and 20-byte cursor record; several window sizes use declaration and K1 Windows cross-build evidence, not recovered Android type records. At commit `e3ac987`, the normal `clientexoapp.cpp` ARM32 translation unit compiles using a scratch ARM32 adaptation of the launcher. Its wrapper matches the original non-call bytes and its Thumb call relocation names the original getter; linked PLT behavior was checked separately in the earlier diagnostic. The other 337 function bodies and relocations are unchanged against the normal pre-wrapper build. An original-image raw audit finds 8 exact, 105 different, 159 relocated/skipped and 66 absent from dynsym, so this is not whole-file parity. K1/K2 ARM64 remain 328/328 and 338/338. Full ARM32 port/shim and runtime remain unverified. See `k1_arm32_normal_slice_20261104.json`.

# Matching C++ and contribution batches

Snapshot: 2026-12-21. Current sourceport: commit `e3ac987107176a55bb645c3daaa46014240f6c2c`. The original discovery snapshot at commit `c78aecdc9287fa1aed75d8d0613c1bb658837424` remains recorded in `manifest.json` for provenance. This report is the warehouse's C/C++ representation crosswalk. C++ source remains in the sourceport's existing `src/` tree; the warehouse stores provenance, relations and evidence. The initial index snapshot changed no implementation. The eight-method pilot has since completed at sourceport tooling commit `df4fa11`; see `pilot_matching_results.json`. Game C++ remains unchanged. The subsequent [K1 difference investigation](K1_DIFFERENCES.md), at tooling commit `991164c`, corrected the K1 compiler profile and resolved eleven of the twelve differences.

## Current warehouse mapping

`c_cpp_mapping_20261221.json` is the current index for the C/C++ relationship. Each C++ source site transcribes a target binary function. Existing warehouse identity bindings connect that function to a logical function, and canonical recovered-C records connect to the same logical function where the ledger already records that relationship. Evidence-only links use separate graph relations and do not promote identity. Matching receipts record the compiler, object, target, comparator and result for each admitted function-level match.

## What matching C++ means here

**Matching C++** is readable C++ reconstructed for a particular original binary, compiled under a specified toolchain/ABI/options and compared against that binary's function code. Classes, member functions, inheritance, virtual dispatch, constructors/destructors and C++ name mangling are compatible with matching; their compiler output is what is compared. C recovery often expresses a member function as a free function taking an explicit `self`, with field offsets instead of class members. Both can represent the same logical function. Neither syntax nor a shared name proves identity or a match.

For this sourceport the present ARM64 comparison is **normalized function-byte equality**, implemented in `tools/match.py`: it masks PC-relative immediates and selected relocation operands, and recognizes certain linker veneers. This is narrower than raw byte equality and is not whole-image equality. Masked call/branch targets and relocation correctness need separate scrutiny. Runtime behavior and ABI correctness are separate evidence.

`tools/cc.sh` selects K1 NDK r19c/Clang 8.0.2 and K2 NDK r21d/Clang 9.0.8, with per-library flags in `tools/libflags.tsv`; K2 defaults to C++11, K1 selects C++14 with `EXTRA_CFLAGS=-DKOTOR1`. The launcher now selects the native Linux x86_64 or macOS NDK compiler. K1 uses the existing matcher with `--game k1` and objects compiled with `-DKOTOR1 -O3`; K2 remains its default. Repeat `--symbol` for a narrow batch. A host-port build still has a different purpose and does not substitute for matching. See the sourceport `BUILDING.md` for the working commands.

Your C work should stay intact. Translate the evidence into the sourceport's existing types and methods when a change is justified. For example, physical K1 C `002e8df8_CClientExoApp_GetCharacterFileBuffer.c` reads `self + 8`, then a pointer at `+0x288`. The existing `clientexoapp.cpp` expresses this as `return m_pInternal->m_pCharacterFileBuffer;`. It is already implemented: useful evidence can confirm a layout or diagnose a mismatch without requiring another code change. Some C artifacts use decompiler types such as `undefined8`; historical byte-exact headers do not prove they compile independently today.

## Identity and address rules

Reuse the existing warehouse model:

```mermaid
flowchart LR
  CPP["C++ source site + revision"] -->|transcribes| AF["Android function\nbinary hash + address"]
  AF -->|existing identity binding| LF["logical_function.id"]
  C["C recovery + provenance"] -->|existing ledger binding| LF
  C -->|package or ledger address| CF["original build function"]
  CPP -. shared source target candidate .-> K1["K1 symbol\ncompile pending"]
```

The local sourceport images have MD5 values identical to the existing warehouse `binary.md5` records:

| Game | Warehouse binary ID | MD5 | Address conversion |
|---|---:|---|---|
| K1 Android ARM64 | 2 | `f724a4ce4e3357784a3c1b7945bdefbf` | warehouse VA = ELF VA + `0x100000` |
| K2 Android ARM64 | 13 | `40a172e2eaf791570d5a38e7ff8ed17a` | warehouse VA = ELF VA + `0x100000` |

SHA-256 hashes of the sourceport images are also recorded in the manifest. Ghidra loaded both images at `0x100000`; their lowest ELF load address is zero. Example: K1 `GetCharacterFileBuffer` is ELF `0x1e8df8`, warehouse `0x2e8df8`, logical ID `16600`; K2 is ELF `0x501a14`, warehouse `0x601a14`. Joining these address spaces without rebasing produces false associations. Resolve the full mangled symbol, including overload and constructor/destructor variant; do not match on class/method alone.

`crosswalk.jsonl` preserves all 15,121 marker sites in `docs/fnindex.tsv`, including duplicate sites. It records 15,016 existing identity bindings, 96 functions without an identity, eight addresses absent from `func`, and one unresolved symbol. These are identity/transcription counts, not matching percentages. Existing identity confidence and method are retained rather than promoted by this report. `package_c_ids` additionally preserve direct physical same-binary/address links even where the C ledger logical ID is null; these links do not rewrite the ledger.

K1's sparse 405 explicit rows do not describe all shared K1 code. `tools/fnindex.py` resolves explicit per-game rows first and otherwise looks up the symbol in that game's ELF. `shared_k1_targets.jsonl` additionally records 13,249 K1 symbol candidates from shared K2 sites, excluding explicit same-file K1 sites. These are target-resolution candidates: conditional compilation, renamed symbols and absent K1 tooling still require checking. The snapshot does not invent a K1 match or treat these candidates as proven compiled implementations.

## Files and claims

| File | Meaning |
|---|---|
| `manifest.json` | Input identity, hashes, counts and scope limits |
| `model.json` | Representation types, graph vocabulary, comparison and promotion requirements |
| `crosswalk.jsonl` | One C++ marker site per row; both address spaces; existing logical ID; C recovery IDs and direct same-target `package_c_ids` |
| `shared_k1_targets.jsonl` | Shared-source K1 symbol candidates; separate from explicit marker rows |
| `c_representations.jsonl` | Canonical KotOR `real_c=1` ledger rows (1,300 KotOR K1/K2 rows exported to `data/kotorxid/recovered_c.tsv`; non-KotOR titles excluded) |
| `graph_nodes.jsonl`, `graph_edges.jsonl` | Directed property graph: unique `id` nodes, `source/relation/target` edges; load directly into a graph tool |
| `batch_candidates.json` | Evidence overlap grouped by existing source file; ranking is not a defect list |
| `unindexed_c_leads.jsonl` | C identities with an Android address outside explicit markers; shared-symbol candidates are labeled, and absence from the index does not prove missing implementation |
| [`BATCHES.md`](BATCHES.md), `batches.json` | Small ordered contribution units and concrete acceptance rules |
| `supplemental_corpora.json` | Newer unpromoted Windows transfer evidence, kept outside canonical logical-ID authority |
| `generation_receipt.json` | Exact extraction recipes retained as provenance, with scripts run outside the warehouse |
| `pilot_matching_results.json`, `pilot_cpp_crosswalk.jsonl` | Fresh per-target compiler/object/target hashes and 16 admitted raw-byte matches |
| `pilot_run_20261103/` | Retained compile traces, comparison logs and derived objects |
| [`K1_DIFFERENCES.md`](K1_DIFFERENCES.md), `k1_difference_results.json`, `k1_difference_cpp_crosswalk.jsonl` | Dispositions and current receipts for the twelve K1 differences |
| `compiler_profile_probes.json` | Controlled r19c/r21d and O2/O3 comparison evidence |
| `k1_frame_resolution_20261104.json` | Cross-architecture evidence and current K1/K2 call-frame receipts |
| `k1_arm32_callframe_diagnostic_20261104.json` | ARM32 call-frame diagnostic; assertions suppressed and production build blocked |
| [`ARM32_CLIENT_BATCHES.md`](ARM32_CLIENT_BATCHES.md) | 338-symbol ARM32 inventory, relocation-aware batch, and layout evidence |
| `verification.json` | Checks actually performed, results and limits |

710 explicit C++ sites share recorded logical identities with C recoveries. Of the 1,372 C ledger records, 1,161 physical paths were resolved in existing packages, while 211 remain unresolved. Missing paths are gaps, not deletion findings. The canonical package selection and the recovery ledger have different membership; the graph does not claim the ledger enumerates every C artifact.

The graph uses the database's existing logical IDs, binary IDs and address pairs. It is a derived sidecar, not another identity database. Canonical tables were opened read-only. Existing call edges remain in `calledge`; join using `(binary_id, caller_addr/callee_addr)` in warehouse address space. This export contains representation/identity edges, not a duplicate of the full call graph. Staged databases have independent IDs and must never be joined numerically to canonical IDs.

C claims are labeled `historical_ledger_claim_not_recompiled`. `real_c=1`, a physical path, a coverage row, original bytes, normalized object matching, full-image matching and runtime evidence are distinct fields of evidence. The initial indexed sites retain `cpp_match_status=not_run`; the first pilot added 16 raw-matched compiled variants. The compiler-profile investigation added 40 comparisons: 39 matched and one K1 wrapper remained `different` at that revision. The later call-frame resolution adds two current matching receipts, retaining the earlier result as history. Source-content links preserve the original index-site provenance, and both historical and current profile receipts are retained. Promote a C++ representation to matching only with a new receipt identifying source revision/hash, target hash, exact compiler/options, comparator version/profile and actual result. Preserve the C representation and its own target-specific receipt.

## Use and refresh

Start with [`BATCHES.md`](BATCHES.md) (see also [`data/kotorxid/README.md`](../../data/kotorxid/README.md)). Find a source file in `batch_candidates.json`, then follow its site IDs and C IDs through `crosswalk.jsonl` and `c_representations.jsonl`. Do not paste entire recovered-C trees or assembler fallbacks into the sourceport. Check the graph's unresolved records before selecting candidates with missing evidence.

This is a snapshot. The generation receipt retains the exact extraction recipes, external script locations and hashes; tooling is deliberately outside the data-only warehouse. Refresh from a read-only SQLite transaction and the current `fnindex.tsv`, images and source hashes when either project changes. Keep explicit site data separate from inferred shared targets. Retain source-site history referenced by matching receipts when refreshing; the initial discovery recipes do not replay or replace admitted pilot evidence. Recompute graph/count/hash validation after refresh; do not hand-edit generated counts. Do not run `fnindex.py --init` to add warehouse fields: its generator owns the sourceport table.

Investigation covered current sourceport index/scripts, canonical warehouse identity/recovery tables and physical verified-C packages, plus the named newer transfer manifests. It did not audit every historical/advisory recovery tree. The later pilot did execute matching builds: eight functions match raw bytes in each game. The initial broader K2 translation unit matched 338/338 sites; K1 under r21d matched 316/328. Investigating those twelve differences established r19c as K1's compiler profile: those scores became K1 327/328 and K2 338/338, with one call-shape difference. Subsequent cross-architecture evidence supported a K1 Android ARM64 per-function reconstruction: current scores are K1 328/328 and K2 338/338; the original source annotation remains unknown. The original eight-method pilot still passes in each game. Supplemental coverage includes six KotOR Windows transfer receipts: 2,515 reported exact units, eight reported mismatches and explicit unmapped attempts. All 2,515 available transferred source hashes matched their receipt values; none establishes Android matching. A further ongoing K1 GOG archive/replay is recorded at `<nvme-work>/agentdecompile_projects/corpus_work/recovery-continuation-20261016/REPORT.md`: reported 1,711 C units / 1,662 pure C, with an independent replay of 1,643 exact / 1,594 exact pure-C units, 62 unresolved and six failed. That report was inventoried, not ingested into the canonical graph or freshly replayed here. AIO is a navigation view of the physical packages, not another independent store.

This report includes a completed pilot and a locally committed tooling improvement. It does not claim upstream publication, whole-image parity or runtime acceptance.

# KotorPhasor authoritative Ghidra synchronization rule

**Date:** 2026-09-10  
**Shared authority:** `ghidra://localhost:13300/Odyssey`  
**Paired client project:** `<warehouse>/kotorxid/imported_projects/kotorphasor_curated.gpr`

The paired project is a Ghidra shared-project client for Odyssey. A normal
Ghidra check-in publishes the versioned program to the shared repository and
updates the paired project's view. Copying project files or importing a second
program is not synchronization and risks stale parallel authority.

## Minimum durable update transaction

1. Open the repository `DomainFile` and the paired local view read-only. Record
   latest version, file ID, executable hashes, language/compiler, function
   count, checkout state, and the existing symbol/type/comment at every target
   site.
2. Require no outstanding checkout. Compare candidate evidence with the latest
   checked-in annotation and preserve the stronger claim. An exact-build byte
   match plus a direct caller/callee or recovered-source/type-layout signal is
   the minimum promotion gate; advisory names and cross-build similarity alone
   do not qualify.
3. Capture the latest version as `baseline_version`, perform a non-exclusive
   checkout, and modify only adjudicated sites in one named Ghidra transaction.
   Before check-in, require that the repository latest version still equals
   `baseline_version`. If it changed, cancel or merge against the new version
   and repeat the evidence comparison; never check in a stale snapshot.
4. Save and check in with a provenance-bearing description. Do not rerun
   analysis on an already analyzed program.
5. Release and reopen the latest repository version and paired local view.
   Require identical file ID, version, hashes, function count, symbols,
   prototypes, types/comments at every changed site, and `isCheckedOut=false`.
   A receipt is incomplete unless this post-check reports `all_match=true`.
6. Refresh derivative SQLite/JSON evidence only from that checked-in snapshot,
   after making a database backup. Run `PRAGMA quick_check` and record its
   result. Derivative stores never outrank the Ghidra versioned program.

This is bidirectional reconciliation: superior checked-in shared metadata is
pulled into the paired view before editing, while newly verified local findings
are pushed through Ghidra check-in. The version precondition prevents a local
snapshot from overwriting concurrent shared work.

## Current K1 proof

The latest shared/local K1 program is version 68 on both surfaces, file ID
`a502ce6a213217446876900`, with 24,591 functions and SHA-256
`9c10e0450a6eeca417e036e3cde7474fed1f0a92aab018446d156944dea91435`.
Neither surface is checked out. The seven-function AutoLevelup chain and the
two server-ID annotations agree exactly.

The Ghidra type database independently records:

- `CSWSCreature` offset `0`: embedded `CSWSObject`
- `CSWSObject` offset `0`: embedded `CGameObject`
- `CGameObject` offset `0`: vtable pointer
- `CGameObject` offset `4`: `id`, type `ulong`, size 4
- `CGameObject` offset `8`: `object_type`

Therefore the resolved server creature's authoritative object ID is
`*(uint32_t *)(server_creature + 4)`. The retail level-up path remains
`GetSWParty(0x005ED8B0) -> GetPlayerCharacter(0x00635460) ->
GetServerCreature(0x0060FB20) -> creature_stats(+0xA74) ->
AutoLevelup(0x005B27E0, 0)`. `GetLevel` at `0x005A5FD0` requires its explicit
`include_negative_levels` argument and returns with `ret 4`; pass zero.

## Stale documentation found

`<warehouse>/README.md` and
`kotorxid/ghidra_server/README.md` describe the current writable,
version-controlled workflow. The older `kotorxid/.mission/decisions.md` and one
rule in `kotorxid/README.md` still describe `repos_work` as a disposable or
read-only copy. `repos_work` is currently a symlink to `../repos`, so those old
statements are superseded and must not govern KotorPhasor curation.

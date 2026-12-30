# K1 AutoLevelup creature-resolution correction

**Date:** 2026-09-10  
**Authority:** exact retail disassembly, readable Ghidra output, live fault evidence, and shared/local Ghidra parity receipt  
**Supersedes:** the external `CServerExoApp::GetGameObject` / guessed `AsSWSCreature` vtable-slot route in the earlier AutoLevelup receipt

## Correct retail route

`CSWGuiInGameCharacter::DoAutoLevelup` at `0x006AEC80` resolves the target as:

1. `AppManager->client`
2. `CClientExoApp::GetSWParty` at `0x005ED8B0`
3. `CSWParty::GetPlayerCharacter` at `0x00635460`
4. `CSWCCreature::GetServerCreature` at `0x0060FB20`
5. null-check the returned `CSWSCreature *`
6. load `CSWSCreature::creature_stats` at `+0xA74`
7. call `CSWSCreatureStats::AutoLevelup(stats, 0)` at `0x005B27E0`

The retail callback does not use `CServerExoApp::GetPlayerCreatureId`,
`CServerExoApp::GetGameObject`, or an externally selected vtable slot. The
earlier external virtual-call route caused a live privileged-instruction fault
and is withdrawn.

`CSWCCreature::GetServerCreature` is the safe reusable conversion boundary. It
calls `CSWCObject::GetServerObject` at `0x0063D4B0`, checks null, obtains the
server object again, and performs the server-object virtual conversion inside
the shipped helper. Harness code must call this helper with the real client
creature rather than duplicate its virtual dispatch.

## Exact K1 bindings

The following addresses and byte prefixes are identical in the curated K1 GOG
1.03 binary and independently verified Steam 1.03 unpacked mapping:

| Function | VA | Calling convention and type | Exact bytes/prefix |
|---|---:|---|---|
| `CClientExoApp::GetSWParty` | `0x005ED8B0` | `CSWParty * __thiscall(CClientExoApp *)` | `8b41048b8070020000c3` |
| `CSWParty::GetPlayerCharacter` | `0x00635460` | `CSWCCreature * __thiscall(CSWParty *)` | `8339007e138b41248b0dfc397a008b490450e83981fbffc3` |
| `CSWCCreature::GetServerCreature` | `0x0060FB20` | `CSWSCreature * __thiscall(CSWCCreature *)` | `568bf1e888d9020085c0740f8bcee87dd902008b108bc85e` |

`CSWSCreatureStats::GetLevel` at `0x005A5FD0` remains
`int __thiscall GetLevel(CSWSCreatureStats *, int include_negative_levels)` and
returns with `ret 4`. Both precondition and postcondition calls must pass the
required integer argument, normally `0`.

## Synchronization receipt

- Shared repository: `ghidra://localhost:13300/Odyssey`
- Paired local project: `<warehouse>/kotorxid/imported_projects/kotorphasor_curated.gpr`
- Program: `/K1/k1_win_gog_swkotor.exe`
- Shared/local version: **67 / 67**
- File ID: `a502ce6a213217446876900`
- MD5: `9a44891011437deb6536d992bccdfe4b`
- SHA-256: `9c10e0450a6eeca417e036e3cde7474fed1f0a92aab018446d156944dea91435`
- Function count: `24591`
- Remaining checkout: `false`
- Shared/local site parity: **all_match=true**

The machine-readable site-by-site receipt is
`2026-09-10-k1-autolevel-creature-resolution-correction.json`.

The SQLite corpus was backed up before correction as
`kotorxid.sqlite.pre-autolevel-resolution-20260910-200950`; `PRAGMA quick_check`
returns `ok`.

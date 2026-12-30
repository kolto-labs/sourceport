# K1 native AutoLevelup curation and sync receipt

> **CORRECTION (2026-09-10):** The external `GetGameObject` plus guessed
> `AsSWSCreature` vtable-slot route below was disproved by a live fault. Use the
> exact retail `GetSWParty -> GetPlayerCharacter -> GetServerCreature` chain in
> `2026-09-10-k1-autolevel-creature-resolution-correction.md`. That correction
> is authoritative for creature resolution; this receipt remains historical
> evidence for the AutoLevelup, CanLevelUp, and GetLevel bindings.

- Shared writable repository: `ghidra://localhost:13300/Odyssey`
- Paired local project: `<warehouse>/kotorxid/imported_projects/kotorphasor_curated.gpr`
- Program: `/K1/k1_win_gog_swkotor.exe`, file ID `a502ce6a213217446876900`, version 65
- Identity: MD5 `9a44891011437deb6536d992bccdfe4b`, SHA-256 `9c10e0450a6eeca417e036e3cde7474fed1f0a92aab018446d156944dea91435`
- Verification: shared and local identity, 24,591-function count, signatures and comments at all four curated sites match; no checkout remains; `all_match=true`.

## Minimal headless operation

The retail confirmation callback `CSWGuiInGameCharacter::DoAutoLevelup` at
`0x006AEC80` resolves the local player's server creature and calls
`CSWSCreatureStats::AutoLevelup(stats, 0)`. A headless adapter can use its
existing `CServerExoApp::GetPlayerCreatureId` and `GetGameObject` bindings,
invoke `CGameObject` vtable slot 12 (`AsSWSCreature`), read
`CSWSCreature+0xA74` (`creature_stats`), and call `AutoLevelup` in a deferred
main/server-loop step after the initiating synchronous Lua request has unwound.

`AutoLevelup` builds the class package's recommended skills, feats and powers,
calls `ValidateLevelUp` for every XP-eligible level, and stops when
`CanLevelUp` is false. `ValidateLevelUp` emits PC module event `0x25`, calls
`LevelUp(...,1)`, and updates combat information. Correct guards are
`CanLevelUp(stats)==1` before the call, then `GetLevel(stats,0)>before`,
`CanLevelUp(stats)==0`, unchanged XP, and unchanged PC object ID after the
deferred transaction completes.

| Site | K1 GOG and Steam-unpacked VA | exact 24-byte prefix |
|---|---:|---|
| `CSWSCreatureStats::GetLevel(int)` | `0x005A5FD0` | `83ec08550fb6a98900000033d233c085ed895424087e6c8b` |
| `CSWSCreatureStats::CanLevelUp()` | `0x005A6810` | `a1fc397a005356578b78086a008bf1e8acf7ffff8bcf0fb6` |
| `CSWSCreatureStats::AutoLevelup(int)` | `0x005B27E0` | `6aff68eb22720064a100000000506489250000000083ec44` |

The GOG bytes were read from the authoritative exact PE. `GetLevel` was also
read directly from the staged Steam-unpacked build. The remaining two Steam
bindings inherit the already verified byte-identical GOG/Steam-unpacked text
mapping used by both address tables; this is not a claim about the encrypted
Steam file on disk.

`AutoLevelup` does not remove a GUI panel or restore input/pause. The retail
callback leaves the Character screen open after the confirmation message box
closes. For Endar Spire, call it after room-seven combat settles and before
operating `end_door15`, so no level-up GUI exists. The door script requires
`END_ROOM7_DEAD>=2`, both PC and Trask out of combat, and PC hit dice greater
than one; the satisfied branch unlocks/opens the door and writes
`END_TRASK_DLG=31`, while hit dice at one starts `end_levelup`.

Machine-readable comparison: `2026-09-10-k1-autolevel-sync.json`.

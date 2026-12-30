# K1 safe party-leader switch

**Authority:** K1 GOG 1.03 disassembly, live Steam-unpacked fault evidence, cross-build corpus identities, and shared/local Ghidra parity.

Call `CSWParty::SetLeader` at `0x00635480` as `void __thiscall(CSWParty *, int selector)`: ECX is the real client party and the single 32-bit argument is callee-popped. Resolve the receiver through `*(0x007A39FC)+0x04` (`CClientExoApp *`) and `CClientExoApp::GetSWParty` at `0x005ED8B0`.

`CSWParty` has count at `+0x00`; member records begin at `+0x24`, stride `0x88`, with client object ID at record `+0x00`. Scan the current party for the desired client ID. If it is already slot 0, succeed without calling. Otherwise require a slot in `1..count-1` and pass that slot. Selector 0 is explicitly rejected. `-2` uses the saved ID at `+0xAC`; `-3` scans the first viable member among up to three entries.

The retail VM executor at `0x00545A70` converts an ordinary NWScript NPC-table index to a client ID and then a party slot before calling `SetLeader`. Its `-1` path performs dead/temp-dead cleanup and calls `SetLeader(-3)`. It does not separately call `CSWPartyTable::SetLeader`. `SetLeader` itself reorders the client party so the selected record is slot 0 and performs the retail player-object, last-target, room, visibility, combat-GUI, and leader-change script effects. `CSWPartyTable::SwitchPlayerCharacter` at `0x005667C0` is a different large server transition; the live `SwitchPlayerCharacter(0)` test returned 1 and then faulted at `0x005678B2`.

Invoke the direct call deferred on the game/main thread after Lua/VM dispatch unwinds. Save the intended client ID and creature pointer before the call. The safe postcondition requires `party+0x24` to equal the saved ID and `CSWParty::GetPlayerCharacter` at `0x00635460` to return the saved pointer. Its exact 25 bytes are `83 39 00 7e 13 8b 41 24 8b 0d fc 39 7a 00 8b 49 04 50 e8 39 81 fb ff c3`.

`CSWParty::SetLeader` is 1329 bytes and begins `6a ff 68 d8 98 72 00 64 a1 00 00 00 00 50 64 89 25 00 00 00 00 83 ec 2c`. `CClientExoApp::GetCreatureByGameObjectID` is `0x005ED5B0`, `CSWCCreature * __thiscall(CClientExoApp *, unsigned long)`, prefix `8b 49 04 e9 c8 3b 00 00`.

## Synchronization receipt

- Repository: `ghidra://localhost:13300/Odyssey`
- Paired project: `<warehouse>/kotorxid/imported_projects/kotorphasor_curated.gpr`
- Program: `/K1/k1_win_gog_swkotor.exe`
- Shared/local version: 69 / 69
- File ID: `a502ce6a213217446876900`
- MD5: `9a44891011437deb6536d992bccdfe4b`
- SHA-256: `9c10e0450a6eeca417e036e3cde7474fed1f0a92aab018446d156944dea91435`
- Function count: 24,591 / 24,591
- Remaining checkout: false
- Site parity: `all_match=true`

The site-by-site machine receipt is `2026-09-10-k1-party-leader-switch.json`.

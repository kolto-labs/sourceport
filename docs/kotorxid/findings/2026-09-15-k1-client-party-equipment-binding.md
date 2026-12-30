# K1 client-party field binding for native equipment

Target: `k1_steam_103_unpacked` and `k1_gog_103`.

The target's `client_party` layout is:

| binding | owner + offset | width/stride |
| --- | --- | --- |
| `CSWParty::party_count` | `CSWParty+0x00` | `u32` |
| `CSWPartyMemberData::sizeof` | `CSWParty+0x24` | `0x88` row stride |
| `CSWPartyMemberData::client_object_id` | `CSWPartyMemberData+0x00` | `u32` |
| `CGameObject::id` | `CGameObject+0x04` | `u32` |

Evidence: K1 corpus `include/types.h:8751-8868` declares `CSWParty` (size `0x2e0`) and `CSWPartyMemberData` (size `0x88`); `clientexoappinternal.cpp:2749-2779` consumes `GetCharacter(0)`. The read-only identity database records the consumer as `func binary_id=8 addr=0x6346c0 CSWParty::GetCharacter size=45 CSWCCreature* __thiscall(CSWParty*, int)`. The published K1 Steam-unpacked mapping declares its `.text` byte-identical to K1 GOG (`docs/steam-gog-equivalence.md`), so the offsets apply to both.

These are field-layout bindings, not executable hook sites: they intentionally have no `expected_bytes`. The raw PE/readable-tree files were unavailable in this environment during this receipt, so this record does not claim a fresh raw-byte disassembly. The Ghidra declaration, decompiled consumer, and corpus signature are the recorded signals.

`CGameObject::id` is independently anchored by the synchronised GOG identity
receipt `2026-09-10-k1-server-object-identity.json`: its shared and local
program records agree on `CGameObject::CGameObject` at `0x004D7D60`, which
stores the supplied object id at `this+4`. The corpus declaration
`include/types.h:3056-3062` gives the same `unsigned long id` member after the
vtable in a `0x0c` header, and `servercore/nwscreature.cpp:119-143` shows
`CSWSCreature::SetId` reading and writing that embedded `game_object.id`.
The published unpacked-Steam/GOG text equivalence carries this layout to
`k1_steam_103_unpacked`; no executable bytes are added for a field binding.

Applied in `KotorPhasor` adjudications `k1_steam_103_unpacked_harness_bindings.json` and `k1_gog_103_harness_bindings.json`; generated address tables resolve all three rows at confidence `0.95`.

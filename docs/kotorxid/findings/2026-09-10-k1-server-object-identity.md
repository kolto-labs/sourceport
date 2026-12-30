# K1 server-creature object identity

**Date:** 2026-09-10  
**Trigger:** native AutoLevelup completed successfully, but a postcondition compared a stale client id (`0xFFFFFFFF`) with the live server PC id (`0x7FFFFFFF`)

## Authoritative layout and comparison rule

Every `CSWSCreature` inherits `CGameObject` at offset zero. The recovered K1
`CGameObject` header is:

| Offset | Field | Type |
|---:|---|---|
| `+0x0` | vtable | pointer |
| `+0x4` | `id` | unsigned 32-bit object id |
| `+0x8` | `object_type` | integer/byte-backed enum |

`CGameObject::CGameObject` at `0x004D7D60` directly stores the caller-supplied
id at `this+4`. Consequently, after the retail AutoLevelup path has resolved a
non-null `CSWSCreature *`, its authoritative server object id is
`*(uint32_t *)(server_creature + 4)`.

Use that value for a same-PC postcondition and compare it only to another
server-domain id. `CClientExoApp::GetPlayerCreatureId` / the harness client
field is a separate client cache and was observed as `0xFFFFFFFF` while the
valid resolved server PC id was `0x7FFFFFFF`.

## Sentinel semantics

The K1 server object invalid sentinel is **`0x7F000000`**. It is distinct from
both `0xFFFFFFFF` and `0x7FFFFFFF`.

`CServerExoAppInternal::GetFirstPCObject` at `0x004B4C50` walks the server
player list and returns the first `CSWSPlayer::game_object_id` at player
offset `+0x38`; when the list or entry is absent, its exact fallback is
`0x7F000000`. The public wrapper is `CServerExoApp::GetFirstPCObject` at
`0x004AEA10`, with entry bytes `8b4904e938620000`.

Therefore `0x7FFFFFFF` must be treated as an unsigned, potentially valid live
server object id. Signedness tests and comparisons against `-1` are invalid
identity checks.

## Synchronization receipt

- Shared repository: `ghidra://localhost:13300/Odyssey`
- Paired local project: `<warehouse>/kotorxid/imported_projects/kotorphasor_curated.gpr`
- Program: `/K1/k1_win_gog_swkotor.exe`
- Shared/local version: **68 / 68**
- File ID: `a502ce6a213217446876900`
- MD5: `9a44891011437deb6536d992bccdfe4b`
- SHA-256: `9c10e0450a6eeca417e036e3cde7474fed1f0a92aab018446d156944dea91435`
- Function count: `24591`
- Remaining checkout: `false`
- Shared/local site parity: **all_match=true**
- SQLite backup: `kotorxid.sqlite.pre-server-object-identity-20260910-201537`
- SQLite update: completed; the follow-up `PRAGMA quick_check` returned `ok`.
  The pre-update backup is preserved.

Machine-readable verification is recorded in
`2026-09-10-k1-server-object-identity.json`.

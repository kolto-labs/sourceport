# K1 door Security action: retail client-to-server path

## Scope

This receipt covers the K1 GOG 1.03 executable and the unpacked Steam 1.03
image only. `docs/steam-gog-equivalence.md` proves that their `.text` pages
are byte-identical at the same virtual addresses. It does not claim a K2 or
other-build binding.

## Native operation

`CSWCDoor::MenuActionSecurity` at `0x00683e50` calls:

```c
CSWCMessage::SendPlayerToServerInput_UnlockObject(message, door_id, 0x7f000000);
```

The exact sender is `CSWCMessage::SendPlayerToServerInput_UnlockObject` at
`0x00677de0`. Its readable target body creates an eight-byte object-id
message and sends player input category `6`, subtype `12` (`0x0c`). The
server-side player-message handler's subtype-`0x0c` path resolves the target,
requires its locked flag, then calls `CSWSObject::AddUnlockObjectAction`.
That action drives the normal Security skill evaluation and lockpick timing
bar. It is not `SetLocked`, a raw field mutation, a key-item simulation, or a
screen-coordinate click.

The invalid item id is intentional: the retail Security menu sends it. The
server's native action chooses Security evaluation rather than consuming a
caller-selected key or inventory item. Therefore no security-spike inventory
precondition or consumption result exists for this action.

## Bound state

The GOG size-checked `CSWSDoor` layout establishes:

| field | offset | size |
| --- | ---: | ---: |
| `locked` | `0x2c4` | `u32` |
| `lockable` | `0x2c8` | `u32` |
| `open_state` | `0x2cc` | `u8` |

`CGameObject.object_type` remains `+0x8`; a server door has internal type
`10`, distinct from NWScript's door type mask `8`.

## Harness contract

`door_security { door: <client/server object id> }` validates the current
party leader and the live locked, lockable server door before it dispatches.
Its deferred reply reports the exact door id and the locked/open-state values
before and after the engine-owned operation. A response with `locked_after`
still true is a real failed security attempt, not an unlock claim.

## Sources

- `K1__k1_win_gog_swkotor.exe`, SHA-256
  `9c10e0450a6eeca417e036e3cde7474fed1f0a92aab018446d156944dea91435`.
- `output/binaries/K1__k1_win_gog_swkotor.exe/historical/readable/src/AspyrBuild/depot/KOTOR/PC_Source/Dev/game/clientcore/nwcdoor.cpp:200-220`.
- `.../clientcore/nwcsendmessage.cpp:417-442`.
- `.../servercore/nwshandleplayermessage.cpp`, player-input subtype `0x0c`.
- `.../readable/include/types.h:10548-10627`.

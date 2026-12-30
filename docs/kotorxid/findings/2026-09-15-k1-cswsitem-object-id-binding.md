# K1 `CSWSItem` object-ID field

## Result

`CSWSItem::object_id` is the `uint32` at `CSWSItem+0x14` in the GOG 1.03
image, and in the byte-identical deciphered Steam 1.03 `.text` image.

## Evidence chain

The recovered, size-checked GOG layouts establish:

```
CSWSItem +0x10  CSWSObject::server_object
CSWSObject +0x00 CGameObject::game_object
CGameObject +0x04 uint32 id
----------------
CSWSItem +0x14  uint32 object ID
```

- `historical/readable/include/types.h:10742-10781` gives
  `CSWSItem.server_object` at `+0x10`.
- `historical/readable/include/types.h:10898-11012` gives
  `CSWSObject.game_object` at `+0x0`.
- `historical/readable/include/types.h:3056-3062` gives `CGameObject.id` at
  `+0x4`.
- The recovered GOG constructor at `0x005530a0`
  (`.../src/_unattributed/K1__k1_win_gog_swkotor.exe_0055.cpp:376-396`) calls
  `CSWSObject::CSWSObject(&this->server_object, ITEM, objectId, 0)`. Its raw
  assembly performs `lea ecx,[esi+0x10]` immediately before that call. The
  `CSWSObject` constructor calls `CGameObject::CGameObject(&this->game_object,
  obj_type, param_2)`.

The existing `2026-09-10-k1-server-object-identity` receipt independently
establishes that `CGameObject::CGameObject` stores the supplied ID at `+0x4`.
`docs/steam-gog-equivalence.md` establishes that the unpacked Steam 1.03
`.text` is byte-identical to GOG, so this field layout applies to both target
overlays.

This receipt binds only the object ID. `CSWSItem+0x268` remains the separate
possessor field and is deliberately outside this finding.

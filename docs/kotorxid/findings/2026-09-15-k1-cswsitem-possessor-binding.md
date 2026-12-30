# K1 `CSWSItem` possessor field

## Result

`CSWSItem::possessor_id` is the `uint32` at `CSWSItem+0x268` in K1 GOG 1.03
and in the byte-identical deciphered Steam 1.03 image.  It is the owning
object ID, or `OBJECT_INVALID` (`0x7f000000`) when the item is unpossessed.

## Evidence chain

- The recovered, size-checked GOG `CSWSItem` layout in
  `historical/readable/include/types.h:10742-10781` places `some_obj_id` after
  `field_267`, at `+0x268`, in a `0x298`-byte object.
- `CSWSItem::SetPossessor` at `0x00553210`, recovered in
  `historical/readable/src/AspyrBuild/depot/KOTOR/PC_Source/Dev/game/servercore/nwsitem.cpp:16-104`,
  reads `this->some_obj_id_`, updates it from the ownership arguments, and
  resolves it through `CGameObjectArray::GetGameObject`; its nested-item
  consumer explicitly loads `*(ulong *)(item + 0x268)`.
- `CSWVirtualMachineCommands::ExecuteCommandGetItemPossessor` at `0x0053a5c0`
  independently obtains the `CSWSItem*` through `AsSWSItem` and reads
  `*(ulong *)(item + 0x268)` before returning that object ID
  (`nwvmachinecommands.cpp:11997-12028`).  This also establishes the required
  pointer boundary: this is a `CSWSItem` subobject offset, not a raw
  `CGameObject` offset.
- `docs/steam-gog-equivalence.md` records all 828 GOG and deciphered
  Steam-unpacked `.text` pages as byte-identical, so the GOG setter/consumer
  evidence applies to the unpacked Steam target.

No executable-site byte witness is needed: this is a pointer-reached layout
field.  The binding is deliberately limited to GOG 1.03 and byte-identical
Steam-unpacked 1.03.

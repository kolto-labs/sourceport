# K1 `CSWSCreature` inventory pointer

`CSWSCreature::inventory` is the 32-bit `CSWInventory*` at `CSWSCreature+0xA2C`
in K1 GOG 1.03 and byte-identical unpacked Steam 1.03.

The size-checked recovered GOG layout in
`historical/readable/include/types.h:9725-10172` places `void * inventory`
immediately after `field_a28`, at `+0xA2C`, in a `0xAC8`-byte `CSWSCreature`.
Independent exact-PE consumers establish both its owner and pointee type:

- `export_cpp/src/unattributed/functions.part003.cpp:19507-19515` obtains the
  server player creature, executes `mov eax,[eax+0xA2C]`, and passes that value
  as `this` to `CSWInventory::GetItemInSlot`.
- `export_cpp/src/game/clientcore/swguiupgrade.cpp:4902-4908` obtains the same
  server player creature, executes `mov ecx,[edi+0xA2C]`, and calls
  `CSWInventory::GetSlotFromItem`.

The field is a pointer reached from a server-domain `CSWSCreature*`; it is not
the creature's `item_repo` at `+0xA30`. `CSWSCreature::GetItemRepository(int)`
is independently typed at GOG `0x004EF770` and returns that separate
`item_repo` fallback. `docs/steam-gog-equivalence.md` records byte-identical
GOG and unpacked-Steam `.text`, so the exact GOG consumer evidence applies to
the unpacked Steam target.

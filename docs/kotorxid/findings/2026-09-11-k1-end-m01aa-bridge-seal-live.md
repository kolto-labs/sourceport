# K1 Endar Spire bridge seal: live authored-combat receipt

**Evidence class:** live KotorPhasor engine-state observation, interpreted
alongside the previously decoded `end_m01aa` authored resources. This records
one bridge-seal transition; it does not prove completion of Endar Spire,
generalize to other modules, or establish executable byte parity.

## Reproduction and observed state

1. Reload the `endar_room8_clear` checkpoint.
2. Use ordinary engine-native `ActionOpenDoor(end_door08)` and allow the
   authored dialogue progression, then clear the observed pause.
3. Use engine-native forced movement to put FirstPC and Trask in the
   `end_sealbridge` trigger. Read `END_PC_ON_BRIDGE=true`,
   `END_TRASK_ON_BRIDGE=true`, and numeric `END_ROOM7_DEAD=0`.
4. Resolve the two live hostile deaths through the game's combat path. After
   the first death, the completion condition did not fire. After the second,
   the exact observed state was numeric `END_ROOM7_DEAD=2`, boolean
   `END_BRIDGE_SEALED=true`, and `end_door08 locked=1`. FirstPC and Trask were
   alive at `6/6` HP and neither was in combat.

This was neither a global/door raw-memory write nor a fabricated event: the
door was opened through its normal engine action and both deaths were resolved
by the live game combat path.

## Source-grounded mechanism

The decoded `k_pend_room7_01` user-defined-event handler runs on the two
room-seven Sith deaths. It increments numeric `END_ROOM7_DEAD`, then evaluates
the conjunction only when that handler runs. The sealing transaction therefore
occurs at the second death because, at that moment,
`END_ROOM7_DEAD == 2 && END_PC_ON_BRIDGE && END_TRASK_ON_BRIDGE` is true.

The live timing agrees with that authored mechanism: the first death alone did
not seal the bridge; the second did. The result is evidence for this exact
checkpoint and live route only. It does not prove every branch of the handler,
the complete following cinematic/module route, or any native executable
symbol, type, address, signature, or decompiler claim.

## Ghidra handling

No shared or local Ghidra mutation is appropriate. The source-grounded part is
an authored NCS resource interpretation already recorded in the warehouse;
the new information is a runtime observation and recovers no executable RE
metadata.

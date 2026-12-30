# K1 Endar Spire `end_door08`: live authored open receipt

**Evidence class:** live KotorPhasor engine-state observation.  This receipt
records a single observed transition.  It does not upgrade the resource/NCS
reconstruction in `kotorphasor-findings.md` to executable-symbol evidence.

## Reproduction

1. Load the K1 Endar room-eight checkpoint.
2. Confirm `END_ROOM8_DEAD=2` and `END_BRIDGE_SEALED=0`.
3. Use the native engine `equip_item` control to put `g_w_shortswrd01` in
   FirstPC's right hand; its public inventory-slot index is `4`.
4. Issue ordinary `MoveToObject(end_door08)` followed by
   `ActionOpenDoor(end_door08)`.
5. Observe the resulting engine state, then issue `unpause_timers` once and
   read the exact door state again.

## Observed result

The ordinary movement/open request moved FirstPC to **0.95 metres** from the
door.  The door became unlocked (`locked=0`), while the game reported
`pause=2` and tutorial state `31`.  After `unpause_timers`, the game reported
`pause=0` and the same door readback was exactly `open=1`, `locked=0`.

The receipt proves that this precise live precondition, melee weapon state,
and ordinary action sequence can open the plot door without a raw door-memory
write, key injection, bashing, or teleportation.  It does **not** prove why
tutorial state `31` paused the game, prove the full delayed bridge sequence,
or prove that `unpause_timers` is safe for other conversations/cinematics.
Those remain separate hypotheses/evidence classes.

## Ghidra handling

No Ghidra repository or local-project mutation is appropriate: this is a
runtime observation of an authored resource path and recovers no executable
symbol, type, address, signature, or decompiler annotation.  The shared and
local Ghidra metadata are therefore intentionally unchanged.

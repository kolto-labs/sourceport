# K1 Endar Spire route from `end_door05`

**Authority:** retail Steam K1 module resources decoded by `kq`; NCS VM instruction flow; DLG/GIT/UTC/UTD fields.  
**Scope:** `end_door05` through the next stable gameplay checkpoint after the room-three combat and optional automatic Trask exchange.

## Reproducible source

The MyBook-wide `kq` index stalled, so only the required retail resources were copied to `/dev/shm/kq-end-m01aa` and queried there. Resource hashes:

- `end_m01aa.rim`: `d5cfd6d3f3d5b1057c3e07de7813ac6d8aa55664c076e36f5fe7d19a690810fb`
- `end_m01aa_s.rim`: `6063d0f4c44f622f66203bbef6e8974a8a9fa937745eaebe3b6b17447e3eb133`
- `dialog.tlk`: `b95c40c863a09ae77f37ec32c9b9ad6643f4ca4f54ee8a79bea923676d2a188b`

## Exact route facts

1. `end_door05` is at `(46.57490158081055, 50.81340026855469, -1.3157600164413452)`. Its UTD begins locked (`Locked=1`), is plot (`Plot=1`), has no OnClick/OnFailToOpen/OnUnlock script, and has no transition destination. Clicking it while locked cannot advance the authored state.
2. The observed deaths of `end_sith2` and `end_sith3` are the room-three completion encounter; they do not precede a separate mandatory `end_sith1`/`end_sith2` fight. Placed `end_sith2` (template `end_repsol004`, script `k_pend_room3_01`) is at `(46.77888870239258, 33.26784133911133, -1.2750005722045898)`. Placed `end_sith3` (template `end_repsol005`, script `k_pend_ud_cut1a`) is at `(45.179351806640625, 32.45207977294922, -1.2749996185302734)`. Both scripts implement the same `END_ROOM3_DEAD` counter and `end_door05` unlock block on user-defined event `1007`.
3. `end_sith1` (template `end_repsol003`, script `k_pend_room3_01`) is not placed as a matching GIT creature. It is an alternate or dynamically managed authored participant wired to the same completion handler, not evidence of another required fight after the observed `end_sith2`/`end_sith3` deaths.
4. On event `1007`, either completion script reads numeric global `END_ROOM3_DEAD`. If the pre-event value is below `1`, it skips the door/dialogue completion block and writes `END_ROOM3_DEAD = old + 1`. If the pre-event value is at least `1`, it writes `END_TRASK_DLG = old`, calls `SetLocked(GetObjectByTag("end_door05", 0), 0)`, and then writes `END_ROOM3_DEAD = old + 1`. Thus the two observed qualifying deaths produce `END_ROOM3_DEAD=2` and unlock `end_door05`.
5. The same completion block reads current and maximum HP for Trask and `GetFirstPC()`. If either current HP is below its maximum, it cancels combat for both and, after a one-second delayed command, signals Trask with user-defined event `50`. Trask's `k_pend_trask_d` event-50 branch clears actions and calls `ActionStartConversation(GetFirstPC(), "", ...)`; the empty resref selects Trask's UTC conversation `end_trask01`.
6. If neither actor is hurt, no dialogue is started. On the initial completion path the scripts assign `END_TRASK_DLG=1`; the observed saved/live value `END_TRASK_DLG=15` proves the subsequent dialogue state has already advanced beyond that branch. Entry `49`, automatic reply `64`, entry `50`, and choices `65`/`66` describe the earlier value-1 path and must not be replayed at this checkpoint.
7. The independent post-combat checkpoint is `END_ROOM3_DEAD=2`, `end_door05` unlocked, both observed combatants `end_sith2` and `end_sith3` dead, and saved/live `END_TRASK_DLG=15`.

## Next interaction

After the checkpoint, move north through unlocked `end_door05` and open `end_door10_cut2` at `(43.858001708984375, 66.9634017944336, -1.3157600164413452)`. It is placed unlocked, plot, and key-required; its `OnOpen` script is `k_pend_room5_02`, which addresses the authored room-five actors `end_cut2_sith1` through `end_cut2_sith5` and `end_soldier1` through `end_soldier4`. This door-open event is the next required authored trigger. `footlker003` at `(48.866180419921875, 60.889060974121094, -1.2750005722045898)` is an optional unlocked container en route and is not a progression predicate.

## Ghidra synchronization

No executable symbol, signature, type, or function comment was changed: these facts are authored module-resource data and NCS bytecode, not a newly recovered native executable site. Shared Odyssey and the paired local Ghidra program therefore remain at the previously verified version 69 with no checkout; the existing `2026-09-10-k1-party-leader-switch.json` receipt remains the current shared/local parity receipt. Adding an arbitrary executable comment for resource-only evidence would weaken corpus provenance.

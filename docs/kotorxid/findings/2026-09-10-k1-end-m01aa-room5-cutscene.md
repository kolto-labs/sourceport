# K1 Endar Spire room-five cutscene and combat checkpoint

**Authority:** retail Steam K1 `end_m01aa` GIT/ARE/UTC/UTD/DLG resources and NCS VM instruction flow decoded with `kq` from the bounded RAM copy at `/dev/shm/kq-end-m01aa`; current live harness observations supplied by the controller.

## Door-open trigger

`end_door10_cut2` is at `(43.858001708984375, 66.9634017944336, -1.3157600164413452)` and runs `k_pend_room5_02` on open. The script requires `GetLastOpenedBy()` to be a party member and uses the standard local-boolean one-shot guard. It resolves `end_cut2_sith1` through `end_cut2_sith5` and `end_cut2_soldier1` through `end_cut2_soldier4`, stages `CutsceneAttack` commands at `0.1` and `0.5` seconds, blocks clicks for `2.2` seconds, and after `2.0` seconds signals user-defined event `20` on the area.

The area's `OnUserDefined` script is `k_pend_area02`. Event `20` cancels combat for the PC and Trask, starts the empty-text cinematic dialogue `end_room5` through invisible scene object `end01_sceneobj02`, and executes `k_pman_npcstop` on Trask.

## Automatic cinematic

`end_room5.dlg` has one unconditional, textless path. Entries `0..5` and replies `0..5` run in order:

1. entry 0: `k_pend_jump`; moves the PC to `end_jump_pc` `(44.08088684082031, 68.46978759765625, -1.2750005722045898)`, moves Trask to `end_jump_trask` `(45.75800323486328, 68.15385437011719, -1.2750005722045898)`, closes and relocks `end_door10_cut2`, and pauses/resumes the conversation after `2.0` seconds.
2. entry 1: `k_end_plot`; marks an actor plot for the staged shot and pauses/resumes after `1.7` seconds.
3. entry 2: `k_pend_explosion`; stages the grenade/explosion at `end_grenade` `(35.8818359375, 82.08738708496094, -1.2749996185302734)`, changes dialogue cameras, applies explosion visual/damage/force effects and rumble, and pauses/resumes after `1.25` seconds.
4. entries 3 and 4: `k_pend_cut2_1` and `k_pend_cut2_2`; continue the scripted attacks and deaths. Their dying actors signal `k_pend_ud_cut2`, which changes cameras/movement and resumes the paused conversation.
5. entry 5: `k_pend_cut2_3`; finishes the staged deaths, restores the three surviving Sith to hostile faction, removes their minimum-one-HP protection at `6.0` seconds, and releases them into combat. Final reply 5 runs `k_pend_room5_03`, which calls `SetPartyLeader(-1)`, executes `k_pman_npcstart` on Trask, and ends the conversation.

There are no player replies, journal updates, or authored global-number writes in this cinematic. The required interaction is to wait; the concatenated authored pauses plus the initial area-event delay make approximately `17.35` seconds, so a `20` second wait is the reliable executable allowance.

## Stable combat checkpoint and next action

The stable checkpoint after `endconv` is the PC idle at `end_jump_pc`, with Trask re-enabled and three hostile survivors:

- `end_cut2_sith1`, template `end_repsol006`, initial placement `(18.2746524810791, 84.06415557861328, -1.2749996185302734)`
- `end_cut2_sith2`, template `end_repsol007`, initial placement `(20.326730728149414, 79.95013427734375, -1.2750005722045898)`
- `end_cut2_sith4`, template `end_repsol009`, initial placement `(19.180723190307617, 81.98233795166016, -1.2750024795532227)`

Live evidence confirms all three alive at 15 HP, while `end_cut2_sith3`, `end_cut2_sith5`, and all four `end_cut2_soldier*` actors are invalid/dead. The live PC is idle at `(44.0809, 68.4698)` with 6 HP.

The fastest accurate next player action is to attack `end_cut2_sith2`, the nearest survivor by authored placement, then kill `end_cut2_sith1` and `end_cut2_sith4` in any order. Each qualifying death signals event `1007` to `k_pend_sith2_d`, which increments `END_ROOM5_DEAD`; when the new value reaches `3`, it unlocks `end_door16` at `(29.184999465942383, 106.03099822998047, -0.04075640067458153)`. Independent completion predicates are `END_ROOM5_DEAD=3`, all three survivor tags dead/invalid, and `end_door16` unlocked.

No native executable site was recovered or changed, so no Ghidra mutation was appropriate.

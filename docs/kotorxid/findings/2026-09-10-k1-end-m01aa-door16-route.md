# K1 Endar Spire route from `end_door16`

**Authority:** retail Steam K1 `end_m01aa` authored resources and NCS VM instruction flow decoded by `kq` from `/dev/shm/kq-end-m01aa`.

## Door and trigger

`end_door16` is at `(29.184999465942383, 106.03099822998047, -0.04075640067458153)`. Its template begins locked and runs `k_pend_door16` on open. At the established checkpoint `END_ROOM5_DEAD=3`, `k_pend_sith2_d` has already unlocked it.

`k_pend_door16` has the standard one-shot local-boolean guard. On its first party-authorized open it sets `END_TRASK_DLG=-1`, runs `k_pman_npcstop` on Trask, restores commandability if the party is separated by more than 10 meters, selects the PC with `SetPartyLeader(-1)`, performs a short fade/click block, and after `0.2` seconds commands `end_jedicut` to begin its default conversation `end_cut04`. `end_jedicut` is the invisible scene placeable at `(27.91584014892578, 111.50572967529297, 0.0000002384185791015625)`.

## Unconditional cinematic path

`end_cut04.dlg` has one unconditional route and no player choices:

1. entry 0, spoken by Trask, strref `39449`, runs `k_pend_cut31`. It moves available party members to `wp_end_room5_1` `(28.058006286621094, 104.26703643798828, -0.0905231237411499)` and `wp_end_room5_2` `(30.267921447753906, 104.12196350097656, -0.10032498836517334)`, restores dead party members if necessary, and clears queued actions.
2. entry 1 runs `k_pend_cut18`, pausing the conversation for two successive 2-second staged blast actions at `wp_cutblast01` and `wp_cutblast02`.
3. entry 2 runs `k_pend_cut19`, pausing for a 3-second exchange and removing minimum-one-HP protection from `end_darkjedi01`.
4. entry 3 runs `k_pend_cut20`, stages the death of `end_jedi01`, a further blast at `wp_cutblast03`, and resumes after its staged waits.
5. entry 4, spoken by Trask, strref `39450`, runs `k_pend_reinfrc03`. It creates hostile `end_reinforce2` at `wp_end_reinforce2_1` `(17.524551391601562, 119.33035278320312, 0.0000021457672119140625)` and hostile `end_reinforce1` at `wp_end_reinforce1_1` `(18.332557678222656, 121.68704223632812, 0.0000021457672119140625)` and pauses the conversation.

The spawned actors run `k_pend_reinfrc07`, move to their tag-derived `_2` waypoints, and use user-defined event `10`. `end_reinforce1` (`k_pend_reinfrc09`) signals event `10` to `end_jedicut`; its `k_pend_cut30` handler changes both reinforcements to hostile standard faction and resumes the conversation. Final automatic reply 4 runs `k_pend_room5_03`, restores PC leadership and runs `k_pman_npcstart` on Trask, then the dialogue ends.

### Exact reinforcement handshake

`k_pend_reinfrc03` first calls `ActionPauseConversation`, then creates `end_reinforce2` and `end_reinforce1` at their `_1` spawn waypoints. Each creature's `OnSpawn` is `k_pend_reinfrc07`. After its standard spawn initialization, that script schedules user-defined event `10` on the new creature with `DelayCommand(0.5, SignalEvent(OBJECT_SELF, EventUserDefined(10)))`.

On event `10`, both reinforcement user scripts construct the destination tag as `"wp_" + GetTag(OBJECT_SELF) + "_2"` and queue `ActionMoveToObject(destination, TRUE, 1.0)`, followed by facing `end_jedicut` and animation `19`. Thus the authored arrival tolerance is the `1.0` range passed to `ActionMoveToObject`, at `wp_end_reinforce2_2` or `wp_end_reinforce1_2` respectively. Only `end_reinforce1` uses `k_pend_reinfrc09`; after its queued move/facing/animation it signals event `10` to `end_jedicut`. `end_reinforce2` uses `k_pend_reinfrc08` and does not signal the scene object.

`end_jedicut` handles that signal with `k_pend_cut30`. For event `10`, it changes both reinforcement objects to standard faction `1`, then calls `ActionResumeConversation`. The function also calls `ActionResumeConversation` after the event switch, so non-10 invocations reach the resume call without the faction changes; in this route the expected trigger is specifically event `10` from `end_reinforce1`.

An inactive dialogue API is not proof that this handshake completed. If a timer-unpause or other external action aborts the dialogue, the engine can report no active conversation while PC and Trask retain cutscene action `39`: the final automatic reply has not necessarily executed, so `k_pend_room5_03`, `k_pman_npcstart`, and normal `endconv` cleanup have not released their action state. Required live proof is ordered script observation of `k_pend_cut30` followed by reply `4`/`k_pend_room5_03`, `k_pman_npcstart`, and `endconv`; state-only corroboration is both reinforcements at or within `1.0` of their `_2` waypoints, faction `1`, party leader restored to the PC, Trask commandable/party AI resumed, and neither PC nor Trask remaining on action `39`.

The destination combat positions are `wp_end_reinforce2_2` `(26.737884521484375, 117.97794342041016, 0.00003266334533691406)` and `wp_end_reinforce1_2` `(30.124549865722656, 120.64555358886719, 0.0000021457672119140625)`. `end_jedi01` is dead after the cinematic; `end_darkjedi01` survives the staged scene but is not the required player target in this checkpoint.

There are no player replies, journal updates, or additional global writes in `end_cut04`; the only route global mutation before it is `END_TRASK_DLG=-1`. Because two spoken entries contribute voice-dependent duration, wait for the full script/end-conversation receipt rather than assuming a fixed time or treating inactive dialogue alone as completion. Do not invoke a timer-unpause shortcut during the conversation pauses: live evidence shows that it can terminate the dialogue without final cleanup. Recovery from that interrupted state requires restoring the pre-open checkpoint and replaying the one-shot door event normally.

## Next required player action

Attack `end_reinforce2` first because its destination waypoint is closer to the party's authored staging positions, then kill `end_reinforce1`. Their event-`1007` handlers increment `END_ROOM8_DEAD` once per death. The next stable post-combat proof is both tags dead/invalid and `END_ROOM8_DEAD=2`.

No native executable site was recovered or changed, so no Ghidra mutation was appropriate.

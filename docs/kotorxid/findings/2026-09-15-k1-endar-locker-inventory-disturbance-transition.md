# K1 Endar `end_locker01`: use is not the authored quest transition

## Scope and evidence identity

This note is a bounded static-corpus investigation prompted by one live
observation: after a ten-second `ActionInteractObject(end_locker01)` probe,
the game entered `end_trask01` and reported entry 53 while `END_TRASK_DLG=0`
and the locker remained closed.  It does **not** claim a fresh live replay of
the transition.

The staged Steam-unpacked executable examined for the harness is
`tmp/k1_harness/swkotor.exe`, SHA-256
`2719ed2cb678e2c1ff5b2a787f9804d8e5f8dd52a02c2279080f031636e03a05`.
The executable is code-equivalent to the available K1 GOG corpus for the
functions discussed below; the recovered GOG source/decompilation is
evidence-labelled advisory, not byte proof for the staged Steam executable.
The authored module resources were read directly from the staged
`end_m01aa` RIMs with `kq`.

## Authored object and script facts (direct resource evidence)

`end_locker01` is the **placed tag** for `footlker001.utp` in
`end_m01aa.git`; it is not its own UTP resref.  The staged UTP says:

* `Useable=1`, `HasInventory=1`, `PartyInteract=1`, `Locked=0`;
* `OnUsed=""` and `OnOpen=""`;
* `OnInvDisturbed="k_pend_chest02"`.

Therefore ordinary use has no authored `OnUsed`/`OnOpen` script that can
itself start Trask dialogue.  The authored quest transition is inventory
disturbance, after the player removes inventory from the placeable.

The staged `k_pend_chest02.ncs` current KQ disassembly performs this sequence
(byte offsets in the resource):

1. Resolve the object through `GetObjectByTag` (action at 4415; helper starts
   at 4401).
2. Read `END_TRASK_DLG` with `GetGlobalNumber` (key at 4448, action at 4465)
   and conditionally write it with `SetGlobalNumber` (setter helper starts at
   4498, key at 4506, action at 4523; main call path 4258--4296).
3. Emit `EventUserDefined(100)` and `SignalEvent` to the resolved object
   (actions at 4350 and 4363), on the script's conditional/delayed path.

`end_trask.utc` has `Tag="end_trask"`, `Conversation="end_trask01"`, and
`ScriptUserDefine="k_pend_trask_d"`.  In staged `k_pend_trask_d.ncs`, the
user-defined dispatch explicitly tests event 100 (4275--4283).  That branch
enters its helper scheduling chain (4538 onward); the helper schedules
`EventUserDefined(50)` and `SignalEvent` (6364--6383).  The event-50 branch
clears actions and calls `ActionStartConversation(GetFirstPC(), ...)`
(4253--4261 and 4471--4527).  This provides the exact authored explanation
for a Trask conversation after a disturbed locker: it is
`OnInvDisturbed -> k_pend_chest02 -> Trask event 100 -> Trask event 50 ->
ActionStartConversation`, rather than `ActionInteractObject` directly.

Entry 53 is not a dialog starting-list entry in the staged `end_trask01.dlg`;
it is a later entry with replies 70 and 69.  Consequently the reported entry
number alone cannot identify which starting-list predicate was chosen or prove
that the live use action directly started it.

## Engine/control-plane evidence and the missing transition

The recovered current K1-equivalent engine path is consistent with the
resources: `ActionInteractObject` queues `AddUseObjectAction` and
`AIActionUseObject` reaches normal `CSWSPlaceable` inventory handling once
range/usability checks pass.  It does not make an `OnInvDisturbed` event just
by queuing a use action.

Opening the inventory is a server-to-client GUI transition.  The client must
then perform the normal container close/take-all action.  KotorPhasor already
has the relevant native path:

* `GameAdapter::take_all_container()` sends `CSWGuiContainer` native input
  event `0x27`, only when the top modal is the normal inventory container and
  its take-all selector is one;
* the comment and validation in `src/harness/engine.hpp` and
  `src/harness/engine_k1.cpp` identify this as the retail handler that transfers
  items, sends the server GUI-container close with `take_all=1`, and retires
  the modal;
* `dismiss_container` instead sends `0x28` / close with `take_all=0` and is
  not the quest-action completion.

The existing logged retail sequence independently supports this boundary:
native `take_all_container` event `0x27` was followed by execution of
`k_pend_chest02`, `k_pend_traskdlg2`, and `k_pend_traskdl43`.

## Smallest next live probe

Do not invoke `k_pend_chest02`, write `END_TRASK_DLG`, or directly start
`end_trask01`.  From a clean pre-locker save, run this bounded sequence:

1. Move/force-move to the corpus-resolved `end_locker01` instance and issue
   `ActionInteractObject` only; wait for the top modal to be a normal
   `CSWGuiContainer` (or fail with the observed modal/state).
2. Call the existing `take_all_container` command once.  It is the missing
   client-to-server transition, not a synthetic inventory mutation.
3. Observe, in order: modal retired; locker inventory/item-possession change;
   `k_pend_chest02` in the current-run log; `END_TRASK_DLG` change if its
   conditional applies; and `end_trask01` start/reply state.  Capture the
   specific selected dialog start/entry as an observation, rather than treating
   entry 53 as a precondition.

If step 1 already starts dialogue while the container never becomes the top
modal, capture the current-run event/script log and dialog start state before
any reply.  That would contradict the normal authored path above and is the
smallest discriminating evidence for a prior delayed event or another actor's
script, not evidence to change the use-action implementation.

## Entry 73 choice in the current staged resource

The staged `modules/end_m01aa_s.rim/end_trask01.dlg` (offset `215096`, size
`71743`) was queried with `kq` against the staged Steam-unpacked executable
`2719ed2cb678e2c1ff5b2a787f9804d8e5f8dd52a02c2279080f031636e03a05`.
The RIM SHA-256 is
`6063d0f4c44f622f66203bbef6e8974a8a9fa937745eaebe3b6b17447e3eb133`; the
staged `dialog.tlk` SHA-256 is
`85092f38c3d70592c3d58e6494c1d08b8c3bde436df08a06f927e6bcea094212`.
`EntryList[73]` has two reply links, in displayed order:

| Dialog choice | Reply node | Text (TLK strref) | Authored result |
|---|---:|---|---|
| 0 | 92 | “Okay.” (39546) | No child-entry link. Reply `Script=k_pend_time01`; `Quest=end_attack`, `QuestEntry=1`. |
| 1 | 91 | “Where can I get my equipment?” (39545) | Reply has no action script or journal fields. Its child link targets Entry 51 (`IsChild=1`) only when `Active=k_pend_taskdlg0` passes. |

Entry 51 is spoken by `end_trask`, has no entry action script, and links to
Reply 67. Thus choice index 1 is the resource-grounded continuation into the
equipment conversation; index 0 is the terminal “Okay” choice with the
`end_attack` journal update. `k_pend_taskdlg0` is a condition script, not a
reply action. Its staged bytecode reads `END_TRASK_DLG` and compares it with
zero: the value loaded from BP slot `-116` is initialized by `CONSTI 0` in the
script's prelude. Thus its authored gate is `END_TRASK_DLG == 0`. The actual
side effects of `k_pend_time01` remain outside this DLG-link finding.
Confidence is high for the DLG links, node fields, TLK text and numeric gate
(direct staged resources); script-name linkage is direct, while script
execution and resulting live state remain unproven. This adds no Ghidra symbol
or native-code claim.

## Controller-reported live observation: run 20260916-014019

The controller reports that this live run observed the sequence `Entry 73 reply
1 -> Entry 51 -> native sound skip -> Entry 53`. This is a controller-supplied
run observation, not independently replayed or verified in this resource-only
audit. It confirms arrival at Entry 53 in that run only; no response at Entry 53
has been tested, and this observation does not prove subsequent route or locker
progression. At the time of that live report, the exact Entry 53 mapping had not been
resolved. The static resource mapping below was verified afterward; it does not
show that either response was tested live.


## Entry 53 authored replies (staged static resource)

The staged `end_m01aa_s.rim/end_trask01.dlg` was queried with `kq cat` using
`--install <local-workspace>/MyBook/Workspaces/KotorPhasor/tmp/k1_harness
--module end_m01aa --type dlg end_trask01 --format json --no-cache`; `kq` exited
0. The RIM, executable, and `dialog.tlk` hashes are recorded above. Entry 53
has TLK strref 48345 and the text “You can left-click on an object to select
it. Once the footlocker is selected, left-click on it again to perform the
default action and open it.” `EntryList[53].RepliesList` has two links in UI
order; the exact authored mapping is:

| UI reply index | `ReplyList` node | Reply text (TLK strref) | Reply action and quest fields | Child entry link |
|---|---:|---|---|---|
| 0 | 70 | “Okay.” (39544) | `Script=k_pend_time01`; `Quest` empty; `PlotIndex=-1` (no quest entry field on a reply node) | None (`EntriesList=[]`) |
| 1 | 69 | “Can you repeat that?” (34295) | `Script` empty; `Quest` empty; `PlotIndex=-1` | Entry 51, `IsChild=1`, conditional `Active=k_pend_taskdlg0` |

The `ReplyList` links themselves have empty `Active` and `IsChild=0`; for node
69, the condition is on its child Entry 51 link. The TLK strings were decoded
from the staged `dialog.tlk` (SHA-256
`85092f38c3d70592c3d58e6494c1d08b8c3bde436df08a06f927e6bcea094212`). This is
static authored-resource evidence only. The controller-reported arrival at
Entry 53 by itself did not establish reply selection. A later live report,
recorded below, says reply 0 was accepted once; that proves selection was
attempted in that run, not that its script completed or the dialogue exited.
Reply 1 has not been reported as selected live.


## Current Entry 51 graph and source refresh (2026-09-16)

The staged artifacts were re-hashed before this pass and match the hashes
already recorded above: `end_m01aa_s.rim`
`6063d0f4c44f622f66203bbef6e8974a8a9fa937745eaebe3b6b17447e3eb133`,
`dialog.tlk` `85092f38c3d70592c3d58e6494c1d08b8c3bde436df08a06f927e6bcea094212`,
and `swkotor.exe`
`2719ed2cb678e2c1ff5b2a787f9804d8e5f8dd52a02c2279080f031636e03a05`.
`kq which` identifies the DLG copy in `end_m01aa_s.rim` as its only staged
copy. `k_pend_taskdlg0.ncs` and `k_pend_time01.ncs` are the active copies for
`end_m01aa` (each also exists in `end_m01ab_s.rim`, which is a different,
inactive module copy). The locker was read specifically from
`end_m01aa_s.rim/footlker001.utp`; `footlker001` has many unrelated module
copies, so the `--module end_m01aa` selection is material to this result.

Direct staged-resource graph from `end_trask01.dlg`:

* `EntryList[51]` is spoken by `end_trask`, text strref 48344: “You can move
the mouse to the edges of the screen to rotate the camera. Alternately, moving
the mouse while holding down the right mouse button will rotate the camera as
well.” It has no entry script or quest fields and exactly one reply link:
  `ReplyList[67]`, `Active=""`, `IsChild=0`.
* `ReplyList[67]` has no player text (`Text.strref=-1`), action script, or
  quest fields. Its single child-entry link is `EntryList[52]`, with empty
  `Active` and `IsChild=0`.
* `EntryList[52]` is spoken by `end_trask`, text strref 48552: “To move towards
the footlocker, hold down the right mouse button and face the camera towards
it, then hold down the left mouse button as well to cause the character to run
forward.” It has no entry script or quest fields and one unconditional link to
`ReplyList[68]`.
* `ReplyList[68]` has no player text (`Text.strref=-1`), action script, or
  quest fields. Its single child link is `EntryList[53]`, again unconditional
  (`Active=""`, `IsChild=0`).
* The entry-53 choices are mapped in the preceding section. In particular,
  reply 0 is terminal in the authored DLG (`EntriesList=[]`), while reply 1
  returns to Entry 51 only through child link `Active=k_pend_taskdlg0`.
  The earlier Entry 73 equipment reply also reaches Entry 51 through that same
  condition.

The current exact NCS resources are:

| Script | Container offset / size | Raw NCS SHA-256 | Relevant decoded instructions |
|---|---:|---|---|
| `k_pend_taskdlg0.ncs` | 979556 / 4289 | `37a63e8255a8524dc14a8fbc05892f1e54c463f737048a11712be2ae616ece88` | Only engine action is `GetGlobalNumber("END_TRASK_DLG")` (key at byte 4239, action at 4256); result is compared with BP-relative slot `-116` via `EQUALII` at 4209. No global-write action appears. The actual comparison value is unresolved from this disassembly. |
| `k_pend_time01.ncs` | 983864 / 5383 | `f33c227c84bb05dddba8f648f0d304bf6d39c4f3314e3cc31c9869037cd23a8d` | Reply 0's action script has a guarded `GetObjectByTag` / `GetIsObjectValid` / `GetLocalBoolean` path; decoded actions also include `GetFirstPC`, `GetHitDice`, `GiveXPToCreature`, `SetLocalBoolean`, `EventUserDefined(100)`, `SignalEvent`, and `DelayCommand(20.0)`. It contains no direct locker-use action, `SetGlobalNumber`, or `ActionStartConversation`. The action list alone does not prove which delayed branch ran in the live experiment. |
| `k_pend_chest02.ncs` | 542600 / 5574 | `d4be97e82f2d551e1e41a0880373003cf1f69bd988b16183702aaeb5699ab3aa` | Current bytecode confirms the global and event operations above; it is reached from the locker UTP's `OnInvDisturbed`, not from `ActionInteractObject` by itself. |
| `footlker001.utp` | 302188 / 2330 | `887cf2443efb93a069b0afe1e7a7bc8c4b525797f061bad98b749c33f33906ac` | `Tag=end_locker01`, `Useable=1`, `HasInventory=1`, `Locked=0`, `OnUsed=""`, `OnOpen=""`, `OnInvDisturbed=k_pend_chest02`; item list is medkit, medkit, clothing, short sword. |

These rows describe static resource/code facts. They do not identify the
meaning of the unresolved `k_pend_taskdlg0` comparison slot or establish the
cause of a delayed conversation transition.

## Controller-reported live timeline and next observation

For run `20260916-014019`, the controller reports this sequence: Entry 73 UI
reply 1 reached Entry 51; after the native sound skip the state reached Entry
53. Reply 0 at Entry 53 was then accepted once. The immediate read showed Entry
51 with `waiting_on_sound=true`; a later deadline read showed Entry 53 again,
`waiting_for_player=true`, `waiting_on_sound=false`, text strref 48345, and the
same two replies (0 “Okay”, 1 “Can you repeat that”). The controller reports no
poison and unchanged staged hashes. These are controller-supplied live
observations, not independently replayed here. In particular, do not infer
that `k_pend_time01` caused the E51-to-E53 temporal return: its NCS has a
20-second delayed `EventUserDefined(100)` path, but the receiving Trask handler
and the cause of this specific return were not established in this bounded
pass.

Given that reply 0 was already accepted once and the state later returned to
Entry 53, the next justified live operation is a **read-only capture**, not
another dialog selection: record the current conversation/start identity, the
current-run dialogue/event/script receipt around the first reply-0 acceptance,
and the transition through E51 back to E53. This distinguishes a new dialogue
start from continuation/re-entry without masking it with another reply. The
static route after a verified terminal dialog exit remains: force-move to the
module's `end_locker01` tag, issue `ActionInteractObject` once, wait for the
normal inventory modal, then call `take_all_container` once and verify the
modal closes and `k_pend_chest02` runs. Do not call the locker script directly
or write `END_TRASK_DLG`. The live timeline above does not yet prove this
locker sequence.

## Controller-reported live locker completion and Entry 50 (current K1 session)

The controller reports that native `dialog_abort` returned the game to gameplay.
A world snapshot found one `end_locker01` object (id 198, type 64) at
`(10.79594, 21.87029, -1.105)`, closed with seven items; the PC was at
`(15.42480, 20.12150, -1.275)`, idle `0xfffe` and noncombat. Native
`ActionMoveToObject` brought the PC to 1.779 units from the locker. A separate
native `ActionInteractObject` opened that locker and its inventory modal.

The controller reports that native `take_all_container` emptied the locker and
transferred these seven items to the PC: `g_w_shortswrd01`,
`g_w_blstrpstl001`, `g_i_medeqpmnt01`, `g_i_secspike01`, `k_computer_spike`,
`g_a_clothes01`, and `g_i_belt010`. From event cursor 1306092, events
1306096..1306127 contained seven `OnPlaceableInventoryDisturbed` receipts and
seven `OnRunScript(k_pend_chest02)` receipts. A later path raised
`OnCreatureDialogue` on object 7 and `OnRunScript(k_def_dialogue01)`.

At the controller's latest read, gameplay remained in the same END_M01AA / New
Game lineage and the active dialogue was Entry 50, TLK strref 10306, with UI
reply 0 “Okay.” and UI reply 1 “How do I equip my items?” The controller reports
`END_TRASK_DLG=3`, unchanged module, journal count 0, and no poison. These are
controller-supplied live observations, not independently replayed in this
resource-only pass. They prove the locker inventory path and current Entry 50
state as reported; they do not establish which Entry 50 reply was selected or
what its script effects will be. Staged RIM/TLK/executable hashes were
rechecked and remain the values recorded above.

## Entry 50 equipment tutorial branch (staged static resources)

`end_trask01.dlg` in the re-hashed `end_m01aa_s.rim` (resource offset
215096, size 71743) has `EntryList[50]` text strref 10306, “Put your equipment
on so we can get out of here.” The entry itself has no action script or quest
fields. In displayed UI order:

| UI reply | Reply node | Text (TLK strref) | Action / quest fields | Child link |
|---|---:|---|---|---|
| 0 | 66 | “Okay.” (34294) | `Script=k_pend_time01`; empty `Quest`; `PlotIndex=-1` | None; `EntriesList=[]` |
| 1 | 65 | “How do I equip my items?” (34293) | Empty `Script` and `Quest`; `PlotIndex=-1` | Entry 46, `IsChild=1`, empty `Active` (unconditional) |

The equipment-tutorial path from reply 1 is authored as a chain with no extra
player choices until Entry 48:

* Entry 46, spoken by `end_trask`, text strref 48330, instructs using the EQUIP
  screen. It has no entry script and unconditionally links through ReplyList
  node 60 (no player text/action/quest fields) to Entry 47.
* Entry 47, text strref 48331, instructs browsing the inventory slots and
  available equipped items. It has no entry script and unconditionally links
  through ReplyList node 61 (no player text/action/quest fields) to Entry 48.
* Entry 48, text strref 48348, instructs selecting an inventory slot and then
  selecting an available item to equip. Its UI reply 0 is ReplyList node 63,
  text strref 34292 “Okay.”, action `k_pend_time01`, no child link. UI reply 1
  is ReplyList node 62, text strref 39478 “Can you repeat that?”, no reply
  action or quest fields; it links to Entry 46 (`IsChild=1`) only when
  `Active=k_pend_traskdlg3` passes.

The current `k_pend_traskdlg3.ncs` is from
`end_m01aa_s.rim` at offset 1151472, size 4678; raw NCS SHA-256 is
`f96f646a81551cf8b03e3b3866bfcacddb428aae3ff940fdad62a1fc8627fd05`.
KQ bytecode shows it reads `END_TRASK_DLG` (`GetGlobalNumber`, action offset
4358) and compares it with BP-relative slot `-104` (comparison offset 4231).
When that stage gate matches, it checks the first PC's item slots 4, 5, and 1
using `GetItemInSlot` / `GetIsObjectValid`. The prelude initializes BP slot
`-104` to 3 and slot `-100` to 4, so the exact gate is
`END_TRASK_DLG == 3`; if any of slots 4, 5, or 1 contains a valid item, the
script writes `END_TRASK_DLG=4` and returns false. If none does, it returns
true, keeping the repeat link visible. If the global stage gate does not
match, it returns false without entering that item check. The controller's
live `END_TRASK_DLG=3` is consistent with the current Entry 50 stage, but the
static script mapping, rather than that live value, establishes the constants.

At the controller's then-current Entry 50 read, the next authored tutorial
choice was UI reply 1 (“How do I equip my items?”): it is unconditional and
leads directly to Entry 46, then Entry 47 and Entry 48. The simple terminal
choice is available as reply 0 at Entry 50 or Entry 48. The first-PC slots
4/5/1 must be checked explicitly; do not infer equipment state from items
being present in inventory. A later controller update is recorded below.

`k_pend_time01`, attached to both terminal “Okay.” reply nodes, is the staged
script hash already recorded above. Its decoded NCS actions include
`GetFirstPC`/`GetHitDice`/`GiveXPToCreature`, `GetObjectByTag` and local-boolean
guards, plus a 20-second `DelayCommand` carrying `EventUserDefined(100)` and
`SignalEvent`. It has no direct locker-use action. This is static bytecode
inventory, not proof that the delayed branch ran in the current live session.

## Static template versus reported live loot

The controller-reported seven-item live take-all result does not match the four
`ItemList` records in the staged `footlker001.utp`: the live set had one medkit
(rather than two), and also had `g_w_blstrpstl001`, `g_i_secspike01`,
`k_computer_spike`, and `g_i_belt010`. The source of this runtime/template
difference was not investigated in this Entry 50 pass; preserve the live item
receipt as observed and do not attribute the additional items to the UTP alone.

## Resolved End Trask stage gates and immediate route (2026-09-16)

This static refresh used the currently staged K1 resources. The staged
executable, TLK, and module-container SHA-256 values are unchanged from the
scope section: `swkotor.exe`
`2719ed2cb678e2c1ff5b2a787f9804d8e5f8dd52a02c2279080f031636e03a05`,
`dialog.tlk` `85092f38c3d70592c3d58e6494c1d08b8c3bde436df08a06f927e6bcea094212`,
`end_m01aa.rim` `d5cfd6d3f3d5b1057c3e07de7813ac6d8aa55664c076e36f5fe7d19a690810fb`,
and `end_m01aa_s.rim`
`6063d0f4c44f622f66203bbef6e8974a8a9fa937745eaebe3b6b17447e3eb133`.
The relevant dialogue is direct staged `end_trask01.dlg` (offset 215096,
size 71743; raw SHA-256
`f65ef68c0fb56382f07433151a0f75939ae33e69fbe102d1c1bb13b6476cff41`).
KQ's decoded instruction offsets and initializer values resolve these stage
gates:

| Resource | Exact condition/effect from staged bytecode | Raw NCS SHA-256 |
|---|---|---|
| `k_pend_taskdlg0.ncs` | `GetGlobalNumber("END_TRASK_DLG") == 0` (`CPTOPBP -116` is initialized to 0); this is the camera/footlocker tutorial start/repeat gate. | `37a63e8255a8524dc14a8fbc05892f1e54c463f737048a11712be2ae616ece88` |
| `k_pend_chest02.ncs` | On the locker disturbance path, when the current global value is less than 2, writes `END_TRASK_DLG=2`; its event-100 signaling path is separate. | `d4be97e82f2d551e1e41a0880373003cf1f69bd988b16183702aaeb5699ab3aa` |
| `k_pend_traskdlg2.ncs` | Gate is `END_TRASK_DLG == 2`; if any of equipment slots 4, 5, or 1 has a valid item, writes 4 and returns false, otherwise returns true. | `c77f4fb7dc609dfe0ef3236290fcefbc4846c36465287d31e6e3c024a8807a1e` |
| `k_pend_traskdl43.ncs` | Entry 49's entry script writes `END_TRASK_DLG=3`. | `cbe69bb88d2e6cda33ae926c70825908c0310440e4bd2400760aff82ad236f82` |
| `k_pend_traskdlg3.ncs` | Gate is `END_TRASK_DLG == 3`; same item predicate as `dlg2`. If any of the three slots is valid, writes 4 and returns false; otherwise returns true. | `f96f646a81551cf8b03e3b3866bfcacddb428aae3ff940fdad62a1fc8627fd05` |
| `k_pend_traskdlg4.ncs` | Returns true exactly when `END_TRASK_DLG == 4`; this is the StartingList gate for Entry 44. | `a38c0081899d973c65377eb23b0e3875a5712a774cfe63b581ab062684baab9d` |
| `k_pend_traskdlg7.ncs` | Returns true exactly when `END_TRASK_DLG == 7`; this is the StartingList gate for Entry 43. | `8fed085ff41e649dc79d60a083d5af55c5a689e90fafa0bed865c435670d103b` |
| `k_pend_traskdl44.ncs` | Returns true exactly when `END_TRASK_DLG == 9`; this gates Entry 40 from Entry 43's UI reply 1. | `8a58a14ca0c6f709a6494d69867e2255cad0f025f0667b6bf396db87d366b269` |

The equipment predicate uses numeric script slot values 4, 5, and 1, i.e. the
right-hand weapon, left-hand weapon, and chest slots in the KOTOR NWScript
slot mapping. It requires **any one** valid equipped item in those three
slots, not every item in the locker and not mere inventory possession. This
explains why the live `END_TRASK_DLG=3` state can remain at Entry 50 while all
the loot is in inventory: the script tests equipped slots only.

Static next-step graph from Entry 50:

1. UI reply 1, ReplyList node 65 (“How do I equip my items?”), unconditionally
   enters Entry 46 → automatic ReplyList node 60 → Entry 47 → automatic
   ReplyList node 61 → Entry 48.
2. At Entry 48, UI reply 0, ReplyList node 63 (“Okay.”), invokes
   `k_pend_time01`; its authored action is terminal in the DLG. The current
   resource chain does not by itself prove when the delayed Trask event runs.
3. If `k_pend_traskdlg3` runs while stage 3 and any of slots 4/5/1 is valid,
   it changes the stage to 4 and returns false. StartingList's Entry 44 gate
   `k_pend_traskdlg4` then matches. Entry 44 runs `k_pend_unready`
   (`CancelCombat(GetFirstPC())`), then its silent ReplyList node 58 advances
   to Entry 45. Entry 45's only UI response (node 59) invokes
   `k_pend_traskdl29`, whose staged bytecode adds `end_trask` as an available
   NPC and opens Party Selection. Entry 44/45 are authored consequences of
   the gate; this resource audit did not execute that route live.

## Trask's authored door instruction and the current door (static plus live report)

The current controller report says that, after changing the party leader, the
PC was at `(12.5112, 21.3964)` and engine enumeration found the nearest closed,
locked door as object id 71, tag `end_door01`, at `(21.1225, 20.7130,
-1.31576)`. The controller reports the active exact dialogue text as the
lockdown/override-code line. This is controller-supplied live state, not a
replay by this resource audit.

The staged DLG graph explains the instruction precisely. In
`end_trask01.dlg`, Entry 43 (strref 10294) says the room is in lockdown and
Trask has the override codes. UI reply 0 is ReplyList node 57, “Okay.”, with
no action or child. UI reply 1 is node 56, “How do I use you to unlock the
door?”, whose child Entry 40 is conditional on `k_pend_traskdl44` (the exact
stage-9 gate above). Entry 40 (strref 48350) explains changing the party
leader; its silent ReplyList node 53 advances to Entry 41 (strref 48351):
“Left-click my portrait now to switch me to the party leader, then use me to
open the door.” Entry 41's silent ReplyList node 54 has action script
`k_pend_traskdl29` and advances to Entry 42 (strref 48441): “Left-click to
target the door, then left-click it again with the mouse to open it.” Thus,
once Trask is party leader, the concrete authored operation on the current
door is the normal target/use action, not a direct global write or script
call. Entry 43 itself names entry action `k_pend_traskdl45`; its behavior has
not been resolved here.

The staged `m01aa.git` is at `modules/end_m01aa.rim/m01aa.git`, offset 3864,
size 50049, raw SHA-256
`5559dd65cc19694ec6cb33aa4eeb72df47cd0a40e094473c12580c0e3c1f8c58`.
Its Door List index 5 places `end_door01` at the reported live coordinates and
uses template `sw_door_test001`. The staged UTD is
`modules/end_m01aa_s.rim/sw_door_test001.utd`, offset 1347916, size 1823,
raw SHA-256
`142e739ed0ea9816d0a11d99f512d8ef654775162241dc13c8ce9b1b09ef1517`. It
contains `Locked=0`, `KeyRequired=1`, empty `KeyName`, `Conversation=end_door01`,
`OnFailToOpen=k_pend_door01`, `OnOpen=k_pend_door1xp`, and no `OnUnlock`
script. This conflicts with the controller's live `locked=true` state; the
reason for the runtime/static lock difference is unresolved. The door's
Conversation points to `modules/end_m01aa_s.rim/end_door01.dlg` (offset 68676,
size 1854, raw SHA-256
`c71c3f6ed4687bc419e35f7b7789c7de65dd047791c781895e3cbf83baa07f84`), whose
only entry is strref 10235, “[Security Lockdown. Access code required.]”,
with one silent terminal reply.

The only decoded door action script is `k_pend_door1xp.ncs` at offset 807228,
size 4234, raw SHA-256
`e5fb8f2960633d6ef7ad64fa470561cd3adc61b30025574c8a4102b493b1b5a0`. Its
actions are `GetFirstPC`, `GetXP`, and `GivePlotXP`; it is the UTD's `OnOpen`
script, not its fail-to-open handler. `k_pend_door01` is referenced by
`OnFailToOpen`, but its bytecode/provenance remains unresolved. A direct
`kq cat --from .../end_m01aa_s.rim --type ncs k_pend_door01` returned
`kq: no resource named k_pend_door01` for that container. Install-level
location lookup was blocked by the `kq which --format` usage error reported
below; do not infer the script's behavior or where its active copy resides.

For the continuation toward the escape pod, `m01aa.git` Door List index 8 is
the linked `end_door10` instance: template `end_door011` at
`(47.4172, 120.1260, -0.0425)`, with `LinkedToModule=end_m01ab` and
`LinkedTo=from_01a`. Another placed door has the same tag but template
`end_door013` and no module link, so tag-only lookup is ambiguous. This
establishes the later `end_m01aa`→`end_m01ab` module edge only; it does not
establish the full route through subsequent modules to the escape pod.

## KQ query boundary

`kq cat --help`, `kq grep --help`, and `kq ls --help` were inspected before
resource queries. Direct `kq cat --from <staged RIM> --type <type> <resref>`
queries returned the DLG/NCS data used above; the raw hashes for known RIM
resources were cross-checked against exact RIM byte slices at KQ's reported
offset/size. One install-wide `--no-cache` query stalled with empty output, so
the bounded reads used the staged RIM container or the warmed install index.
The door-10 tag lookup also returned the expected data ambiguity:
`kq cat --install <stage> --module end_m01aa --tag end_door10 -t utd --format
json` reported `placed tag end_door10 has multiple utd templates:
end_door011, end_door013`; GIT instance records distinguish them.

The exact attempted install-level NCS lookup was
`kq which --install <stage> --type ncs k_pend_door01 --format json`. KQ
returned `error: unexpected argument '--format' found` and printed usage
`kq which --install <PATH> --type <EXT> <RESREF>`. No further KQ calls were
made after that CLI error in this pass. This is a `which` output-format gap,
not evidence that `k_pend_door01` is absent from the install; the parent
controller owns any compatible CLI support change.

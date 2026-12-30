# KotorPhasor harness RE curation and Odyssey sync receipt

Date: 2026-09-10 (America/Chicago)

## Authoritative surfaces

- Shared repository: `ghidra://localhost:13300/Odyssey`, stored at
  `<warehouse>/repos/_odyssey`.
- Paired local shared project:
  `<warehouse>/kotorxid/imported_projects/kotorphasor_curated.gpr`.
  Its repository file IDs and server versions were reopened and compared after
  check-in; it is not a detached import and no analysis was rerun.
- Identity database:
  `<warehouse>/kotorxid/db/kotorxid.sqlite`.
- K2 GOG enrichment:
  `<warehouse>/kotorxid/output/binaries/TSL__k2_win_gog_aspyr_swkotor2.exe/metadata/mizuchi_enrichment.json`.

The server configuration was corrected to point directly at
`<warehouse>/repos`, the `xid` SSH public key was
installed in `repos/~ssh/xid.pub`, and `xid` was granted write access to
Odyssey. The stale documentation that described `repos_work` as a disposable
copy was corrected; `repos_work` is a symlink to the canonical repository.

## Program identity and version receipt

| Program | File ID | Executable MD5 | Executable SHA-256 | Language/compiler | Before | After |
|---|---|---|---|---|---:|---:|
| `/K1/k1_win_gog_swkotor.exe` | `a502ce6a213217446876900` | `9a44891011437deb6536d992bccdfe4b` | `9c10e0450a6eeca417e036e3cde7474fed1f0a92aab018446d156944dea91435` | `x86:LE:32:default` / `windows` | 52 | 64 |
| `/TSL/k2_win_gog_aspyr_swkotor2.exe` | `a502e2011160668943040900` | `1ffa92993d8015c9bb93ceac96c508c0` | `777bee235a9e8bdd9863f6741bc3ac54bb6a113b62b1d2e4d12bbe6db963a914` | `x86:LE:32:default` / `windows` | 18 | 19 |

Fresh reads of the server paths and the paired project returned the same file
IDs, versions, hashes, function counts (K1 24,591; K2 27,318), symbols,
prototypes, and plate comments. Both files were checked in and left without a
local checkout. The machine-readable receipt compares 38 K1 sites and one K2
site and reports `all_match=true`. The K1 SQLite identity rows were refreshed
from the checked-in comments; `PRAGMA quick_check` returned `ok`. Its immediate
pre-update backup is `kotorxid.sqlite.pre-room5-pause-20260910-190359`.

## Curated K1 findings

All addresses below are for the K1 GOG executable identified above.

### Verified ABI and native action sequence

- `0x004EB620` is
  `CSWSCreature::AddPickUpItemActions(unsigned long, unsigned long, unsigned char)`.
  It is `__thiscall` and returns with `ret 0x0c`. Entry bytes:
  `a1 fc 39 7a 00 8b 54 24 04 56 8b f1 8b 48 08 52`.
- The first argument is the item object ID. The second is the destination
  container item ID; `OBJECT_INVALID` (`0x7F000000`) selects the acting
  creature's main inventory. It is not the source placeable or locker ID. The
  third is a repository-add byte flag; the NWScript path supplies `0xFF`.
- The function validates the first object ID, requires `this->GetArea()` and
  the pointer at `this+0xE8`, then calls `CSWSObject::AddAction` with action ID
  7. Its action parameter descriptors copy arg1 as type 3, arg2 as type 3, and
  arg3 as type 1. Return 1 means the action was queued. Return 0 means one of
  those preconditions failed and no action was queued; neither result means
  the pickup completed.
- The native caller `CSWSMessage::HandlePlayerToServerInventoryMessage` at
  `0x00523C20` reads two `ReadOBJECTIDServer` values and one `ReadBYTE`, calls
  `CSWSCreature::ActionManager(this, 2)` at `0x004F8770`, then calls
  `AddPickUpItemActions`. The VM caller at `0x005404F0` supplies the item ID,
  `0x7F000000`, and `0xFF`.
- `CSWSCreature::AIActionPickUpItem` at `0x00517410` immediately returns 3
  unless `item->possessor_id` at `+0x268` equals `OBJECT_INVALID`. Therefore
  action 7 is the floor/world pickup action. It cannot remove an already
  possessed item directly from a placeable locker. If execution reaches
  `CSWSCreature::AcquireItem` at `0x005158E0`, the action passes
  `OBJECT_INVALID` as the expected current possessor and uses argument 2 only
  to choose the destination repository.
- NWScript `GetCurrentAction` at `0x00549040` returns
  `ACTION_QUEUEEMPTY` (`0xFFFE`, decimal 65534) when the action-list head or
  action data is null. `0xFFFF` is `ACTION_INVALID`. Thus the live 65534
  observation means the queued pickup action had drained or been removed; it
  is not an action numbered 65534.
- `0x004F8770` is `CSWSCreature::ActionManager(unsigned long)`. It is not
  `0x004F8410`.

Claim tier: verified function identity from recovered symbol/source evidence;
verified ABI, parameter copying, action execution checks, repository selection,
and sentinel values from exact disassembly and shipped NWScript constants;
verified caller sequence from two direct call sites. The finer meaning of the
repository-add byte remains unresolved.

### Verified immediate equip path

- `0x004FEB90` is
  `CSWSCreature::EquipItem(unsigned long slot, CSWSItem *item,
  int apply_item_properties, int property_context_flag,
  int instant_equip_flag)`, `__thiscall ret 0x14`. It is the low-level mutation
  layer: it applies properties, places the item in the equipment slot,
  recomputes AC/combat information and carried weight, and schedules the
  equip event. It does not resolve an object ID, run `CanEquipItem`, or remove
  the item from its ordinary repository. Calling it on a repository item
  without reproducing its caller's preparation can leave inconsistent state.
  Entry bytes:
  `64 a1 00 00 00 00 6a ff 68 3b b0 71 00 50 64 89 25 00 00 00 00 53 8b 5c`.
- `0x00501DE0` is
  `CSWSCreature::RunEquip(unsigned long item_id, unsigned long requested_slot,
  int instant_equip)`, `__thiscall ret 0x0c`. This is the complete synchronous
  engine operation. It resolves the item and its source repository, calls
  `CanEquipItem`, handles stacks and occupied/conflicting weapon slots, removes
  the source repository entry, normalizes possession, and calls `EquipItem` as
  `(resolved_slot, item, 1, 0, instant_equip)`. It returns 1 on success and
  sends `EquipCancel` and returns 0 on failure. Entry bytes:
  `83 ec 14 53 55 56 8b f1 8b 46 04 8b 0d fc 39 7a 00 8b 49 08 57 50 c7 44`.
- For the observed PC item 202 and shipped `RIGHTWEAPON=4`, the immediate
  native call is `RunEquip(pc, 202, 4, 1)`. This bypasses the ordinary action
  queue while preserving the engine's validation and repository updates.
- The retail client sends inventory subtype 1 with item ID and slot. Server
  handler `0x00523C20` validates the server item and base-item slot mask,
  clears ordinary and combat actions, then calls `AddEquipItemActions` at
  `0x004F0420`. That queues action 8. `AIActionEquipItem` at `0x00510FD0`
  later calls `RunEquip`. An authored dialog or any other `ClearAllActions`
  path can therefore remove the queued equip before execution, which explains
  the live sword action draining to `ACTION_QUEUEEMPTY` without equipping.

Claim tier: function identities and prototypes come from recovered
symbol/source evidence; return cleanup, call ordering, validation, repository
mutation, and retail message/action sequence were checked against exact
instructions and direct call sites. The names of `EquipItem`'s two final
control flags are limited to observed dataflow; `RunEquip` is the complete
operation for the harness.

### Verified container Take All path

- `CSWGuiContainer::HandleInputEvent` at `0x006B92F0` uses event `0x27` in
  normal container mode to send GUI_CONTAINER subtype 2 Close with
  `take_all=(this+0x68==1)`, then hides the container GUI. Events `0x28` and
  `0x2E` always send `take_all=0`; they close/cancel without acquisition.
- The server handler `CSWSMessage::HandlePlayerToServerGuiContainerMessage` at
  `0x005232A0` resolves the player and target object, casts the target through
  its virtual interface to `CSWSPlaceable` or `CSWSItem`, and calls
  `CloseInventory(player_id,take_all)`.
- `CSWSPlaceable::CloseInventory` at `0x00587560` is the safe complete
  synchronous wrapper: `void __thiscall(this, unsigned long player_id,
  int take_all)`, `ret 0x08`. With a valid open placeable and resolvable player
  creature, it removes every repository item, adds it to the player's main
  repository, calls `CSWSItem::SetPossessor`, schedules the close event, clears
  open state, handles empty one-shot placeables, and restores engine state.
  Entry bytes:
  `64 a1 00 00 00 00 6a ff 68 bb 04 72 00 50 64 89 25 00 00 00 00 53 56 8b`.
- `CSWSItem::SetPossessor` at `0x00553210` confirms the possessor OBJECTID is
  at `CSWSItem+0x268`. A generic object-array lookup yields a `CGameObject*`
  subobject; the virtual `AsSWSItem` cast must adjust it before that offset is
  read. The live raw value `0x05272CE0` at generic pointer `0x0541C888+0x268`
  was therefore unrelated memory, consistent with VM `GetItemPossessor(202)`
  returning `OBJECT_INVALID`.
- On the proper placeable-removal path, `SetPossessor(...,emit_events=1,...)`
  schedules inventory-disturbed event `0x1B` on the old placeable with
  integer 0 equal to zero and object 0 equal to the item ID. This precise path
  is separate from the earlier routine-271 transfer experiment.

Claim tier: exact source/decompiler control flow, virtual casts, ABI cleanup,
and entry bytes are verified. The earlier event-`0x28` Take All interpretation
is rejected.

### Verified quick-character initialization

- `CSWGuiMainCharGen::SetVisiblePanel` is `0x006EA760` in both K1 GOG MD5
  `9a448910...` and staged Steam-unpacked SHA-256 `2719ed2c...`; both exact
  images have prefix
  `53 8b 5c 24 08 56 8b f1 3b 9e c8 22 00 00 0f 84 8b 00 00 00`.
  It is `void __thiscall(this,int panel_id)`, `ret 0x04`.
- Panel 2 is the child at main-char-gen `+0x70`. Adding it synchronously calls
  `CSWGuiQuickPanel::OnPanelAdded` at `0x006F0260`, then `DoQuickStats` at
  `0x006EFFD0`, which applies recommended abilities, granted/default-package
  feats, skill points and default-package skills before notifying the parent.
- The canonical minimal route after class `OnSelect` is
  `SetVisiblePanel(main,2)`, verify `main+0x22C8==2` and expected class feats,
  then `BeginPlayGame(main)` at `0x006EB320`. The live main-char-gen instance,
  its constructor-created QuickPanel and the child `+0x68` parent pointer must
  remain valid.
- The encrypted Steam disk identity has no verified callable binding for this
  site. It must bind after unpacking to the independently verified unpacked
  identity/signature. The claim that GOG BeginPlayGame is `0x006EA320` is
  disproven; that address begins `b8 ef ff 68 1c 91...`, while both verified
  GOG and Steam-unpacked images place it at `0x006EB320` with bytes
  `56 8b f1 e8 08 f5 ff ff 8b 4e 68 5e e9 bf 0a ff ff`.

### Verified forced party-selection accept path

- The read-only live top modal `0x05246EF0` had vtable `0x00756D28` with
  modal count 1. The exact vtable data begins with `0x006BFF90`,
  `0x0040A5A0`, `0x0040A630`, and its HandleInputEvent slot `+0x3C` is
  `0x006BEDE0`, independently identifying `CSWGuiPartySelection`.
- `CGuiInGame::ShowPartySelection` at `0x0062DD20` creates/reuses the
  `0x3A80`-byte object, stores `require_accept` at `+0x70`, calls
  `SetForcedNPC(forced_npc1,forced_npc2)`, adds the modal panel, and switches
  input class. `SetForcedNPC` at `0x006BE310` is `void __thiscall(this,int,int)`,
  `ret 0x08`; it sets mode `+0x6C=1` and forced bit `0x4` in each valid
  `party_data[index]` at `+0x4C4 + index*0x454`.
- `OnPanelAdded` at `0x006BEEB0` selects every available forced entry,
  increments selected count `+0x68`, and clears its selectable bit so the
  forced NPC cannot be toggled off. This initialization must finish before
  invoking the accept path.
- The exact retail Done callback is `CSWGuiPartySelection::OnDone` at
  `0x006BF3B0`: `void __thiscall(this,CSWGuiControl*)`, `ret 0x04`, bytes
  `8b 44 24 04 53 56 8b f1 8b 48 4c 85 c9 0f 84 e3 01 00 00 83 78 48 2d`.
  `BTN_DONE` is embedded at `this+0x28B0`; its events `0x27` and `0x2D` are
  bound to OnDone. The exact retail call is therefore
  `OnDone(top,top+0x28B0)` after checking the control's `is_active` at `+0x4C`.
  It commits immediately if `require_accept==0`, no selectable candidates
  remain, or exactly two NPCs are forced; otherwise it opens the engine's own
  confirmation box and commits through its callback.
- `AcceptParty` at `0x006BE560` is the complete synchronous commit wrapper:
  `void __thiscall(this)`, no stack arguments, plain `ret`, bytes
  `81 ec c4 00 00 00 a1 fc 39 7a 00 53 55 56 c7 44 24 0c 00 00 00 00 c7 44`.
  It removes deselected members; spawns, positions and adds selected new
  members; updates server/client party and visibility state; clears forced
  bits; sends client-object updates; sets `this+0x6C=0`; and marks and pops the
  old modal *before* synchronously running its exit script. After the script
  returns, it clears combat pause when `this+0x64==0`, then sets input to
  `this+0x64`. `ShowPartySelection` assigns this field as
  `(require_accept != 0)-1 & 2`: required/forced flow uses 0 and optional flow
  uses 2. It is a return policy, not a snapshot of prior input. Authored
  continuation may establish its own dialog input 3 and pause state immediately
  after the commit. For a harness that has already validated the initialized
  selection state, `AcceptParty(top)` is the immediate engine-owned primitive.
- A continuation-safe success check requires committed forced party members,
  the old panel absent from the modal stack, `this+0x6C==0`, and all forced
  `0x4` bits cleared. It must not require `PanelExists(old)==false`, an exact
  final modal count, any final input class, or pause clearing. This explains
  the valid live transition
  from one party modal to PC+Trask plus authored dialog entry 43/input class 3.

Claim tier: names and prototypes come from recovered symbols; offsets come
from the reconstructed type layout and are independently used by constructor
instructions; behavior and cleanup come from exact disassembly/decompilation;
live state was read-only corroboration and no mutation was performed by the
curator.

### Verified Endar room-five conversation chain and execution gate

- Door script `k_pend_room5_02` runs its sequence only when
  `GetLastOpenedBy()` is a party member and local boolean 9 on the script's
  `OBJECT_SELF` has not already latched. It schedules the soldier/Sith
  cutscene attacks, disables clicks for 2.2 seconds, and signals user-defined
  event 20 on the area after two seconds. The door `end_door10_cut2` and
  trigger `end_trig07` both reference this script; the latch is per object.
- The area event script `k_pend_area02`, case 20, cancels PC and Trask combat,
  queues `ActionStartConversation` on `GetCutsceneObject(2)`, and stops Trask.
  Shipped source defines that helper as tag `end01_sceneobj02`. Its template
  is static, non-useable `invisible003.utp` with conversation `end_room5`.
  The DLG then runs `k_pend_jump`, `k_end_plot`, `k_pend_explosion`, and
  `k_pend_cut2_1` through `_3` in order.
- `CSWVirtualMachineCommands::ExecuteCommandActionStartConversation` at
  `0x0052D5B0` queues internal action `0x18` only when the global dialog state
  at `CGuiInGame+0xB4` is clear and the VM caller/object context is valid. It
  sets global dialog state before adding the action. Entry bytes:
  `55 8b ec 83 e4 f8 6a ff 68 30 cd 71 00 64 a1 00 00 00 00 50 64 89 25 00`.
- `CSWSObject::AIActionDialogObject` at `0x0057A470` executes action `0x18`,
  which NWScript reports as `ACTION_DIALOGOBJECT` 7. It re-adds the same action
  at the queue front and returns 2 while any of these gates is nonzero:
  `AreaNotReadyToDisplay`, `PausedByCombat`, or `AutoPaused`. This exactly
  explains a persistent action 7 with dialog active/current entry -1. Once
  those gates clear, a non-creature caller such as the invisible scene object
  skips creature range movement and schedules the dialog event directly;
  moving the PC closer cannot resolve the blocked gate. Entry bytes:
  `6a ff 64 a1 00 00 00 00 68 e1 fe 71 00 50 64 89 25 00 00 00 00 81 ec 94`.
- `CGuiInGame::HandleDialogSelection` at `0x00633660` treats selection `-2` as
  an abort sentinel and calls `CloseDialog` at `0x006332B0` before indexing any
  reply array. `CloseDialog` correctly clears stale client/global dialog state,
  but it does not clear combat pause or auto-pause.

The exact K1 GOG and independently verified staged Steam-unpacked pause calls
are:

| Site | Prototype | Entry bytes |
|---|---|---|
| `0x005EDC10` | `int __thiscall CClientExoApp::GetPausedByCombat()` | `8b 49 04 e9 d8 51 00 00` |
| `0x005EDC20` | `void __thiscall CClientExoApp::SetPausedByCombat(int paused, byte reason, int controller_loss)`, `ret 0x0c` | `8b 49 04 e9 e8 51 00 00` |
| `0x005EDEE0` | `void __thiscall CClientExoApp::SetAutoPaused(int paused, byte reason)`, `ret 0x08` | `8b 49 04 e9 28 60 00 00` |
| `0x005EDEF0` | `unsigned long __thiscall CClientExoApp::GetAutoPaused()` | `8b 41 04 8b 80 84 03 00 00 83 e0 01 c3` |

`SetAutoPaused(client,0,0)` clears internal auto-pause bit 0 and restores the
associated sound/rumble pause state when applicable. The canonical combat-pause
clear is `SetPausedByCombat(client,0,0,0)`. A pending action 7 should be left in
place while these gates are cleared; enqueuing another conversation is
unnecessary. These four call sites are recorded in both `k1_gog_103.json` and
the exact `k1_steam_103_unpacked.json` alias. The former
`gui.party_selection_saved_input_class` entry was removed from both tables
after exact decompilation disproved its name and its use as a postcondition.
No callable claim is made for the encrypted Steam disk image.

### Live fault causal chain

The live experiment called `0x004F8410` as if it were ActionManager before
calling `0x004EB620`. The corpus and exact disassembly show that `0x004F8410`
is the 541-byte `CSWSCreature::~CSWSCreature` destructor. That call rewrote the
vtable and began destroying creature-owned state. `AddPickUpItemActions` then
returned 0, and the later passed-through access violation occurred in
`CSWSCombatRound::ResolveEngagedState` after the PC object had been corrupted.
This is the direct causal explanation for that failure; it is not evidence that
the three-argument AddPickUpItemActions ABI is wrong. The correct queue-management
entry is `0x004F8770`. No live retry should reuse the damaged process.

An address audit found no tracked KotorPhasor or AgentDecompile source/config
that labels `0x004F8410` as ActionManager. Warehouse BSim signatures, current
enrichment, readable exports, and the identity DB consistently identify
`0x004F8410` as the destructor and `0x004F8770` as ActionManager. Generic
byte-reconstruction headers retain address-only names such as `F_004f8410`;
those do not assert an incorrect semantic identity.

### Other verified GUI sites

- `0x0040C830`: `CSWGuiManager::RemovePanel`, `__thiscall ret 0x04`; entry
  bytes `56 57 8b 7c 24 0c 85 ff 8b f1 74 4c 57 e8 5e e3`.
- `0x006B92F0`: `CSWGuiContainer::HandleInputEvent`, `void __thiscall`,
  `ret 0x08`; entry bytes
  `55 8b 6c 24 0c 85 ed 56 8b f1 0f 84 10 01 00 00`.
  Its acquisition/close distinction is documented in the Take All section.
- `0x007567E0`: `CSWGuiContainer_vtable`. Constructor `0x006B6DC0`, object
  size `0x101C`, object ID `+0x64`, OnPanelAdded slot `+0x48` -> `0x006B51D0`,
  OnPanelRemoved slot `+0x4c` -> `0x006B5250`.

These names, prototypes, and provenance comments are present in Odyssey K1
version 64 and in the paired local project.

## Curated K2 GOG correction

At `0x00693AC0`, the former `CSWSCreature::AddPickUpItemActions` label was
disproven and removed. The function is now conservatively named
`CSWSCreature::UpdateEquippedArmorBaseItemField_8A` with a `__thiscall` ABI and
three unknown four-byte stack parameters. Exact entry bytes:
`55 8b ec 83 ec 1c 89 4d e4 8b 45 e4 8b 88 50 11`.

The body reads `this+0x1150`, obtains inventory slot 2, follows the item
GetBaseItem path, reads base-item byte `+0x8A`, and writes the byte to
`this+0x1198+0xFA`. Its two known callers are `CSWSCreature::EquipItem`
(`0x00686320`) and `CSWSCreature::UnequipItem` (`0x00686B80`). It returns with
`ret 0x0c`; the meanings of the three unused stack arguments remain unknown.

Claim tier: mechanics and caller set verified from exact disassembly; the new
name is intentionally limited to the observed behavior. No claim is made that
the actual K2 GOG AddPickUpItemActions address has been recovered.

Odyssey K2 GOG version 19, the identity DB, and the K2 GOG enrichment now agree.
The KotorPhasor consumer-side codecave label at `0x00693AC0` remains stale and
must be corrected in that repository; this curation task intentionally did not
modify KotorPhasor.

## Rejected inference

Routine 271 `GiveItem` proves ownership transfer in the observed live path, but
that experiment did not trigger the source placeable's authored disturbance
effect: six items changed possessor and the container emptied while XP and
`END_TRASK_DLG` remained zero. The exact retail Take All path is now recovered
separately: `CSWSPlaceable::CloseInventory(...,take_all=1)` removes repository
items and calls `SetPossessor` with event emission, whose body schedules the
old placeable's event `0x1B`. `AddPickUpItemActions` remains disproven for
locker-owned items because its executor accepts only world items whose current
possessor is `OBJECT_INVALID`.

## Conflicts and stale state

- Resolved: `xid` was absent from the Ghidra server user database despite the
  checked-in client configuration naming it. SSH authentication and write
  access now succeed.
- Resolved: `ghidra_server/server.conf` pointed to a removed Downloads-era
  repository path. It now points at the canonical warehouse `repos` directory.
- Resolved: K2 GOG `0x00693AC0` had a weak cross-build identity promoted as a
  user-defined symbol. Shared Ghidra, SQLite, and enrichment now agree on the
  corrected limited identity.
- Resolved: K1 `0x004EB620` had a one-explicit-parameter Ghidra prototype even
  though recovered source and `ret 0x0c` establish three arguments.
- Resolved: the earlier container annotation treated event `0x28` as Take All.
  Exact handler and server-message flow show `0x27` performs normal Take All;
  `0x28`/`0x2E` close with `take_all=0`.
- Resolved: a generic `CGameObject*+0x268` live read was mistakenly treated as
  `CSWSItem::possessor_id`; virtual `AsSWSItem` adjustment is required first.
- Resolved: the failed quick-character semantic assertion incorrectly required
  both feats 44 and 45. The shipped `feat.2da` makes feat 44 the Scoundrel
  granted melee proficiency, while feat 45 has no Scoundrel/Soldier/Scout
  granted-level value. HP 6/6 also matches a level-one Scoundrel with hit die 6
  and CON 10. Exact UI/decompiler flow still proves `SetVisiblePanel(main,2)`
  synchronously runs QuickPanel initialization before `BeginPlayGame`; the
  observed absence of feat 45 does not disprove that route.
- Resolved: conflicting address reports for K1 GOG BeginPlayGame were checked
  against the exact GOG and Steam-unpacked images; both use `0x006EB320`, while
  SetVisiblePanel is `0x006EA760`.
- Resolved: documentation described the canonical `repos_work` symlink as a
  disposable copy and the pipeline as permanently read-only.
- Remaining: the actual K2 GOG AddPickUpItemActions site is unknown.
- Remaining in the consumer repository: KotorPhasor's K2 GOG codecave label at
  `0x00693AC0` is stale.
- Existing normal checkout records from older clients are present on K1, but no
  exclusive checkout or metadata conflict blocked this curation. This task's
  K1 and K2 working copies were checked in and released.

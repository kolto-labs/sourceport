# K1 GOG retail door opening and linked-module transition

Status: static native-binary and existing Ghidra-export analysis; no live launch.
The only authored artifact is this finding. KotorPhasor source, game files,
Ghidra databases and corpus records were not changed.

Binary: `kotorxid/output/binaries/K1__k1_win_gog_swkotor.exe.keep/artifacts/raw_image`,
SHA-256 `9c10e0450a6eeca417e036e3cde7474fed1f0a92aab018446d156944dea91435`,
preferred image base `0x00400000`.

Source abbreviations below are relative to that binary's directory:

- `C` = `analysis/ghidra_cexport/K1__k1_win_gog_swkotor.exe.keep.c`.
- `E` = `historical/export_cpp/src/` (native-byte listings with symbol metadata).

Existing truth checked: `findings/kotorphasor-findings.md`,
`2026-09-15-k1-door15-active-mod-correction.md`, and
`2026-09-15-k1-starboard-hybrid-frontier-correction.md`.
This note adds the native interaction path and corrects an observer assumption;
it does not replace the recorded failed live door interaction.

## Open a closed door through the client request

```cpp
// GOG VA 0x00677D70, RVA 0x00277D70
void __thiscall CSWCMessage::SendPlayerToServerInput_ChangeDoorState(
    uint32_t clientDoorId, uint16_t requestedAnimation);
```

Use the existing client `message_handler` as ECX. Both arguments occupy
four-byte x86 stack slots; the callee returns with `ret 8`. The first argument
is a CLIENT object ID. The server receiver performs its own translation.
Request `0x2725` (10021) to open, `0x2726` (10022) to close. These are animation
request values, not the door's small open-state byte.

Unique signature, scanned across the actual supplied raw image, exactly one
match at file offset `0x277D70` / VA `0x677D70`. Relative-call displacements
are masked; the pattern contains no absolute address operands:

```text
83 EC 08 56 6A 01 6A FF 6A 06 8B F1 C7 44 24 10 06 00 00 00 E8 ?? ?? ?? ?? 8B 44 24 10 50 8B CE E8 ?? ?? ?? ?? 8B 4C 24 14 6A 10 51 8B CE E8 ?? ?? ?? ??
```

The body writes object ID and a 16-bit animation into a six-byte payload,
then calls `CSWCMessage::SendPlayerToServerMessage` (`0x00677410`) with
category 6 (INPUT), subtype 3. `C:453774-453790`;
`E/game/clientcore/nwcsendmessage.cpp:894-937`. The raw image was independently
disassembled at `0x677D70-0x677DDA` to confirm the request and stack cleanup.

The normal GUI wrapper is:

```cpp
// VA 0x00683D90, ret 8
void __thiscall CSWCDoor::ToggleDoorState(
    uint32_t actionId, CSWCCreature* controlledCreature);
```

It clears the supplied client creature's actions, gets `CSWCMessage`, and
sends open when the current animation is `0x2726`, or close for animations
`0x2742`/`0x2743`. It delays the next enemy auto-pause after an open request.
The actionId parameter is unused in the inspected body.
`C:462043-462065`; `E/game/clientcore/nwcdoor.cpp:269-305`.

The receiver is `int __thiscall CSWSMessage::HandlePlayerToServerInputMessage(
CSWSPlayer*, uint8_t)` at `0x005254C0`. Subtype 3 reads/translates the target
ID, validates the message and player creature, calls `ActionManager(creature,2)`,
then `CSWSObject::AddOpenDoorAction(creature,target,0)` for `0x2725` (otherwise
AddCloseDoorAction). `C:215851-215870`.

Therefore the sender is sufficient to request normal closed-door opening,
including the normal server action path. It does not guarantee success against
a locked door or unfulfilled authored conditions. Return type is void: poll
the real door state. It does not itself request a linked-module transition.

## Enter an already-open linked door

Reuse ordinary `ActionMoveToObject(door,1,0.75)` under the current PC's VM
context after verifying that the target is open and belongs to the current
area. A freshly queued action is sufficient to reach the engine's transition
branch when its normal actor/action/range conditions hold. No handcrafted
event or direct module setter is needed.

The chain is established by the actual GOG code:

1. `ExecuteCommandMoveToObject` at `0x0053FB00` is
   `uint32_t __thiscall(CSWVirtualMachineCommands*, ScriptFunctions, int)`.
   Routine 22/`0x16` is `ActionMoveToObject`. It resolves the VM caller and
   target in the server object array, requires a creature with actions
   enabled, calculates use range, and calls AddMoveToPointAction with the
   door's object ID as its target. `C:236695-236833`;
   `E/game/servercore/nwvmachinecommands.part000.cpp:30604`.
2. `CSWSCreature::AddMoveToPointAction` is `__thiscall` at `0x004F8B60`.
   Its full 17-argument signature is already exported at
   `E/game/servercore/nwscreature.cpp:15646`; use the existing VM wrapper
   instead of rebuilding this argument list.
3. `int __thiscall CSWSCreature::AIActionMoveToPoint(CSWSObjectActionNode*)`
   at `0x0051F4F0` resolves the target and switches on its object type.
   For DOOR it requires `GetIsLinked()!=0` and `GetIsInUseRange()!=0`.
   If closed, it sends script event `0x1F` to the creature; if open, it
   allocates `CScriptEvent` (0x34 bytes), sets event type `0x1E`, sets
   ObjectID[0] to the actor, and queues AI event 10 to the DOOR with zero
   delay. It resets relevant path search state and finishes that action.
   `C:212262-212314`; `E/game/servercore/nwscreatureai.cpp:26604`.

Ordinary manual movement also reaches the same event through subarea entry:
`CSWPlayerControlCamRelative::Control` (`0x00679940`) ->
`CSWCCreature::SetPrecalculatedPosition` (`0x00614B90`) ->
`CServerExoApp::UpdateSubareasOnMoveTo` (`0x004AEAD0`) -> internal
`0x004B6CC0` -> `CSWSCreature::UpdateSubareasOnMoveTo` (`0x0051B7B0`) ->
`HandleSubAreaStateChanges` (`0x00516020`). Entering a door subarea for the
controlled party member (party index zero) queues script event `0x1E`.
`C:393248`, `137741-137779`, `205780-205829`.

Do not substitute a teleport or repeated open request for this entry action.
An old queued movement request may already have completed while the door was
closed; queue a fresh one after observing open state.

## The door owns the destination and fade

`void __thiscall CSWSDoor::EventHandler(uint32_t eventId,
uint32_t callerId, void* eventData, uint32_t day, uint32_t time)` is at
`0x0058B850`. AI event 10 dispatches script-event subtype `0x1E`.
`C:289420`, `289841-289931`; `E/game/servercore/nwsdoor.cpp:3561`.

It resolves ObjectID[0], rejects missing actor/dialog interference, checks
the linked module and leader eligibility, and calls `CSWParty::IsPartyTogether`.
If separated it runs `k_trg_transfail`. If together, it allocates another
`0x1E` event for the door with a new area transition generation, schedules it
500ms later, starts a 0.5-second fade, marks the area transition pending,
and clears pause bit 2 via `SetPauseState(server,2,0)`.

The delayed event verifies the generation and that the creature is neither
dead nor temporarily dead. Only then does it call:

```text
SetMoveToModulePending(server, 1)                    0x004AECC0
SetMoveToModuleString(server, &door.linked_to_module) 0x004AECD0
SetMoveToModuleStartWaypoint(server, &door.linked_to) 0x004AED30
SetTransitionPending(oldArea, 0, 0)                 0x00506B30
```

For the specified door these strings are `end_m01ab` and `from_01a`.
The two string setters take `CExoString*`, all four methods are `__thiscall`.
The first three take the public server wrapper, not its internal pointer.

The server main loop consumes the pending request, captures world/paused
time, updates party members, calls internal `StartNewModule` (`0x004BA920`),
and clears pending. StartNewModule calls `ExecuteLoadModule` (`0x004BA820`),
which sends the client start-transition message, clears input, pauses/snapshots
timers, disables input and calls `LoadModule` (`0x004B95B0`). LoadModule
unloads the old module and starts the reentrant load lifecycle.
`C:140211-140240`, `139977-140017`, `139453-139471`, `139823-139861`.

Thus a retail door ultimately enters the SAME loader as the script shortcut.
The door adds authored eligibility, timing and destination handling; this
analysis does not prove that a separate common-loader defect exists or is fixed.

## Correct the module identity witness

The prior hybrid-frontier receipt preserves a real failed door interaction,
but its name disagreement is not independently sufficient proof of mixed
module ownership. These two script functions intentionally read different data:

| Script function | Routine | Source |
| --- | --- | --- |
| GetModuleFileName | 210 / 0xD2 | CSWSModule+0x5C, strips leading alias |
| GetModuleName | 561 / 0x231 | CSWSModule+0x64 localized display name |

Both route through `ExecuteCommandGetModuleName` at `0x0053BEC0`.
The raw instructions compare routine 0xD2 at `0x53BEEB` and 0x231 at
`0x53BEFA`; the filename branch adds 0x5C at `0x53BF60`, while the localized
branch adds 0x64 at `0x53BF12` and calls GetStringLoc.
`C:233450-233469`; `E/game/servercore/nwvmachinecommands.part000.cpp:25093`.

Compare `kotor.GetModuleFileName()` with the normalized server module source
name. A localized name can remain `end_m01aa` even when the loaded resource
is `end_m01ab`; the cause of such a label in the active IFO was not inspected.
The existing engine_k1.cpp module_name comment naming GetModuleName conflates
the two APIs, although its implementation reads the filename field.

## Completion contract

Treat request success and pending=0 as acknowledgement only. Require:

- Server normalized module filename and `GetModuleFileName()` agree on
  `end_m01ab`; resolve the current area's resource identity independently.
- Current server PC is found in the current server object array and its area
  is the current module's area; translate the current client PC ID and confirm
  it identifies that server creature. Reacquire all pointers and IDs after load.
- Client module/area, attached controlled character, and camera/control target
  refer to the new area. Native AttachPlayerGameObjectToArea (`0x005F5CF0`)
  explicitly attaches the creature to the new scene and resets player/camera
  control (`C:372420-372471`).
- Native lifecycle completes: no load error or active reentrant load;
  server mode 2; start-new-module/loading flags settle; ordinary gameplay input
  is enabled. RunModule (`0x004B6270`) moves players into the area, sends
  EndStartNewModule and clears doing_start_new_module (`C:137255-137287`).
  The client end handler (`0x00652860`) clears in_start_new_module and sends
  LoginIFOCharacter on success (`C:436736-436754`); client MainLoop later
  re-enables player control/input when its area is ready (`C:379560-379592`).
- Complete ordinary movement and a normal door-opening transaction in the
  destination before treating a saved checkpoint as a coherent route frontier.

Minimal implementation: bind only the proven client ChangeDoorState sender
against the existing message_handler, poll open state, then reuse the existing
PC-context ActionMoveToObject for an open linked door. Do not invoke the
17-argument movement ABI, forge event objects, or add a second module loader.
This is a static recommendation; no successful transition is claimed here.

## Subsequent live corroboration: ordinary Starboard door opening

The controller's `.mission/receipts/2026-09-15-k1-starboard-door-use-live.json`
records a successful client request against unlocked, closed Starboard
`end_door01`, object 37: ChangeDoorState(37,0x2725), followed by timer resume,
changed the exact door to open. Subsequent movement toward the escape pod
entered combat beyond it. This corroborates the client door-opening path;
it does not prove a natural linked-module transition, combat completion, pod
interaction, or complete Endar route. A later inventory probe poisoned Lua;
continued usability of that process is not claimed.

The controller also confirmed live `GetModuleFileName()=end_m01ab`, agreeing
with the control plane. `GetModuleName()=end_m01aa` is the localized display
name and supports no mixed-module ownership inference. The
[corrected Starboard finding](2026-09-15-k1-starboard-hybrid-frontier-correction.md)
and its JSON preserve the prior failed server-action attempts and the new
successful retail request with source receipt hashes. This addendum records
controller-supplied live evidence; no independent curator replay or Ghidra
synchronization occurred.

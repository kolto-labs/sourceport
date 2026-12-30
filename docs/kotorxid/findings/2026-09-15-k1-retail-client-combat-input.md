# K1 GOG retail client combat input without harness NWScript dispatch

Status: static analysis of the GOG raw image and existing Ghidra exports.
No live launch or KotorPhasor source edit. Existing `kotorphasor-findings.md`,
bridge-replay correction, and VM null-table finding were inspected. Earlier
combat observations do not constitute a live test of the sender bound below.

Binary: `kotorxid/output/binaries/K1__k1_win_gog_swkotor.exe.keep/artifacts/raw_image`.
Preferred image base `0x400000`. `C` is that binary directory's
`analysis/ghidra_cexport/K1__k1_win_gog_swkotor.exe.keep.c`; `E` is
`historical/export_cpp/src/`. All signatures below were scanned against this
raw image; no cross-build signature claim is made.

## Attack binding and actual UI callers

```cpp
// VA 0x00677A90, RVA 0x00277A90; callee ret 8.
void __thiscall CSWCMessage::SendPlayerToServerInput_Attack(
    uint32_t clientTargetId, uint16_t combatFeat);
```

ECX is the existing current client `message_handler`; both arguments use
four-byte x86 stack slots. `combatFeat=0` is normal attack. A nonzero value
is the combat-feat identifier supplied by PerformCombatFeat, not a boolean
or animation ID. Use zero for the minimal ordinary-attack command.

Unique relocatable signature: exactly one match at raw file offset `0x277A90`:

```text
83 EC 08 56 6A 01 6A FF 6A 06 8B F1 C7 44 24 14 00 00 00 00 C7 44 24 10 06 00 00 00 E8 ?? ?? ?? ?? 8B 44 24 10 50 8B CE E8 ?? ?? ?? ?? 8B 4C 24 14 6A 10 51 8B CE E8 ?? ?? ?? ??
```

Raw objdump at `0x677A90-0x677B03` confirms the ABI and body independently.
The sender serializes four-byte target ID plus 16-bit feat and sends INPUT
category 6/subtype 2 through SendPlayerToServerMessage (`0x00677410`). It is
void and drops the underlying transport result. `C:453653-453673`;
`E/game/clientcore/nwcsendmessage.cpp:537-597`.

UI corroboration:

- `CSWCCreature::ActionMenuAttack` at `0x00616800`,
  `void __thiscall(targetCreature*, uint32_t actionId, CSWCCreature* controlled)`.
  After tutorial checks it sets the CONTROLLED creature's combat mode to 1,
  starts the 3000ms attack-mash tutorial timer, and sends TARGET.id with feat0.
  `C:393949-393975`; `E/game/clientcore/nwccreature.cpp:14454`.
- `CSWCCreature::PerformAttack` at `0x0060EEE0` is a static-style
  `void __stdcall(uint32_t clientTargetId)`, ret4. It only obtains the message
  handler and calls the sender with feat0; it does not require a UI target
  selection or set client combat mode. `C:388552-388563`;
  `E/game/clientcore/nwccreature.cpp:4977`.
- `PerformCombatFeat` sends TARGET.id with its supplied ushort feat and sets
  the controlled actor's combat mode. `C:394024-394037`.

Thus sending the explicit target is sufficient to request an attack; separate
GUI selection is not a prerequisite. Reproduce SetCombatMode(controlled,1)
as well if the command should match the action menu's client control state.

## Server handling and what counts as acceptance

`int __thiscall CSWSMessage::HandlePlayerToServerInputMessage(CSWSPlayer*,byte)`
at `0x005254C0`, case2, resolves the current player's server creature and rejects
it when its `field381_0x9DC` is set. It parses target and feat and verifies
message overflow/underflow. `ReadOBJECTIDServer` reads the transmitted ID and
masks `0x80000000`, so pass the CLIENT target ID. `C:215816-215851`, `276154-276170`.

It then calls the native action scheduler (`AddAttackActions` at `0x004FDE40`):

```text
AddAttackActions(player, serverTarget, feat,
                 1,0,0,0,0,1,0x2719,0x5DC,1,0,0,4,0)
```

It records the target at player+0x510 when it differs from player+0x50C and
returns1. This is not a damage/kill acknowledgement. In this call, param7=0,
so AddAttackActions queues a CSWSCombatRound attack and ensures object action
0x3F exists. `C:189506-189570`. AddAttackAction (`0x004D38B0`) validates a
live object/non-dead target, rejects an open door target, and appends an action
with target, animation0x2719 and one attack; feat0 has action_type1, nonzero
feat has action_type0xB. It fills player+0x50C if currently invalid.
`C:157928-157976`.

The receiver can return1 even when the target was rejected deeper down.
Meaningful acceptance is the matching target in the current server combat
queue or active attack state. Completion is ordinary attack/damage events or
target HP/death changes, not sender return or a transient queue entry alone.
Do not enqueue the same attack every poll; messages append combat actions.

## Retail stop sequence

`CSWGuiMainInterface::ClearAllActions` at `0x006887D0` is the UI stop/clear
wrapper. It resolves the current controlled party creature, invokes these two
calls, plays a GUI sound and resets two interface timer fields:

```cpp
// ECX = current controlled CSWCCreature*, stack one int, ret4.
SetCombatMode(controlled, 0);  // VA 0x00610A10
// ECX = controlled CSWCObject*, no stack args, ret.
ClearAllActions(controlled);  // VA 0x0063D470
```

The same SetCombatMode method with1 is the start-side UI behavior. It changes
client creature+0x440 bit0 and updates the client combat mode for the controlled
PC. `C:390059-390073`. Unique signature at raw offset `0x210A10`:

```text
56 8B F1 8B 86 40 04 00 00 8B 4C 24 08 8B 96 40 04 00 00 33 C1 83 E0 01 33 D0 89 96 40 04 00 00
```

Client ClearAllActions translates controlled.id through ClientToServerObjectId
and calls public CServerExoApp::ClearAllActions at `0x004AEF40`. This directly
clears server object actions, combat-round actions, and resets target fields
(round+0x9CC; creature+0x50C,+0x504,+0x524,+0x528) to0x7F000000.
`C:420560-420570`, `131885-131900`, UI `465663-465679`.

Unique GOG-ASLR-safe ClearAllActions signature at raw offset `0x23D470`:

```text
A1 ?? ?? ?? ?? 8B 49 04 56 8B 70 08 51 8B CE E8 ?? ?? ?? ?? 50 8B CE E8 B4 1A E7 FF 5E C3
```

The final relative-call displacement is intentionally retained: masking it
produces TWO matches, ClearAllActions and ClearAllQueuedCombatActions. rel32
is unchanged by whole-image relocation; this remains GOG-build-specific.
Alternatively validate the decoded call target equals resolved public
ClearAllActions. Never accept the ambiguous fully-masked pattern.

This stops the controlled actor's current actions. It does not cancel enemy
AI, pacify hostiles, stop every party member, or guarantee no later re-engagement.
Sending attack with INVALID target is not the UI stop contract. INPUT subtype
0x14 cancels a selected action using two ushorts; it is not the full UI clear.

## 16x boundary and minimal implementation

Attack sender/receiver have no time-scale test, sleep or cadence requirement.
The standard transport queues to the server via SendMessageToPlayer; native
combat then progresses on engine time. The harness speed implementation accepts
up to16 and multiplies engine scale (`src/harness/engine_k1.cpp:1490-1514`).
Therefore no alternate packet or repeated spam is required at16x. Static
analysis supports compatibility; it does not prove successful live16x combat.

At16x, short-lived queue states and a target's death can happen between wall
time probes. Prefer bounded frame/event observations and reacquire current
actors/targets before each new request. Existing native pause still matters;
sending a request is not unpausing the world.

Minimal start: validate current message handler, controlled creature and live
target in the current area; optional SetCombatMode(controlled,1) for UI parity;
send Attack(handler,clientTargetId,0) ONCE on the game thread. Minimal stop:
SetCombatMode(controlled,0), then client ClearAllActions(controlled), following
the retail UI order. These avoid harness NWScript dispatch, though the engine
may naturally run authored scripts during combat.

Next postcondition: at16x, a single request produces a matching server attack
or damage event; stop clears the player's action/combat queues and targets at
the observed boundary. Record later AI re-engagement separately. No successful
live attack or stop is claimed by this finding.

# K1 Steam-unpacked placeable use: interaction queue and routine-ID correction

Status: bounded read-only RE review. No KotorPhasor source, game files, or
Ghidra project data were modified. This document records a live observation
supplied to the reviewer; it does not claim that a successful locker open was
reproduced.

## Target and observation

The staged executable is K1 Steam-unpacked SHA-256
`2719ed2cb678e2c1ff5b2a787f9804d8e5f8dd52a02c2279080f031636e03a05`.
The repository's byte-identity record establishes that its relevant code image
matches the K1 GOG 1.03 corpus used below.

After `ActionForceMoveToObject`, the fresh-Endar PC reached approximately
`1.1927` units from the validated type-64 `end_locker01`, but a subsequent
`ActionInteractObject` did not produce the expected exact-placeable open
state. This is an outcome observation, not proof that dispatch failed.

## Established server path

The K1 GOG reconstruction identifies routine 329,
`ExecuteCommandActionInteractObject` at VA `0x0052cc70`. It resolves the
target only through `CServerExoApp::GetPlaceableByGameObjectID`, resolves the
VM caller as a creature, and calls:

```text
CSWSObject::AddUseObjectAction(caller, target_id, ...)
```

`AddUseObjectAction` is VA `0x0057c810`; it refuses when the actor's
actions-enabled field `+0xe8` is zero, otherwise queues internal action
`0x28`. Action `0x28` dispatches to `CSWSObject::AIActionUseObject` at
`0x0057e8c0`.

`AIActionUseObject` first rejects dead/invalid actor or target and active
global dialog for party creatures. It then tests
`CSWSCreature::GetIsInUseRange(actor,target,0.0)`. When out of engine use
range, it queues its own move-to-use sequence; the caller's earlier raw
center-to-center distance is therefore not the authoritative use predicate.
When in range, the placeable branch requires `usable != 0`, trap/faction
admission, inventory presence (`field31_0x324 != 0`), `locked == 0`, an
associated client player, and `open == 0` before it proceeds to the normal
container-open path. It can also choose a UI/container path rather than a
simple immediate `open` byte mutation.

The Ghidra reconstruction is advisory rather than byte proof. The function
identities and code-image transfer are separately supported by the shared
corpus and current build identity.

## Superseded routine-map claim (2026-09-15 correction)

The generated K1 table currently labels routine IDs 546 and 547 as:

```text
GetIsPlaceableObjectActionPossible
DoPlaceableObjectAction
```

This claim was false. The recovered initializer assigns the *same shared
executor* to two distinct command IDs: `0x151`/337 and `0x222`/546 both use
`ExecuteCommandGetIsDoorActionPossible`; `0x152`/338 and `0x223`/547 both use
`ExecuteCommandDoDoorAction`. The executor distinguishes the IDs through its
`routine` parameter: its door branch is selected only when that parameter is
`GetIsDoorActionPossible` or `DoDoorAction`; the other IDs select the
placeable branch. The shipped K1 header and recovered K1 enum independently
name 546/547 `GetIsPlaceableObjectActionPossible` and
`DoPlaceableObjectAction`.

The KotorPhasor generated table was correct. The canonical correction and K2
comparison are in
`findings/2026-09-15-k1-k2-placeable-routine-map-correction.md`.

## Smallest next live probe

The prior instruction not to call generated routines 546/547 is superseded.
They remain a valid bounded probe after the caller, object type, and action
constant have been established. Reacquire the same exact object and submit one
normal use action, while reporting only stable preconditions and the engine's
semantic result:

```lua
local pc=kotor.GetFirstPC()
local p=kotor.GetObjectByTag("end_locker01",0)
if kotor.GetIsObjectValid(p)~=1 or kotor.GetObjectType(p)~=64 then error("locker identity") end
if kotor.GetIsInCombat(pc)~=0 then error("combat") end
if kotor.GetCurrentAction(pc)~=65534 then error("actor queue not empty") end
local before={distance=kotor.GetDistanceBetween2D(pc,p),open=kotor.GetIsOpen(p),locked=kotor.GetLocked(p)}
kp.as(pc,function() kotor.ActionInteractObject(p) end)
return {before=before,pc=pc,placeable=p}
```

Then poll for 10 seconds: exact placeable `GetIsOpen`, current action,
distance, dialog/global GUI state, and container/inventory UI evidence if the
control plane exposes it. Do not impose an arbitrary `distance <= 1.0` gate:
the engine uses `GetIsInUseRange`, whose object-specific range includes the
placeable's action-point/use geometry. A changing distance after the call is
the engine's queued move-to-use behavior, not failure by itself.

If it remains closed with an empty actor queue and no UI/container evidence,
the next RE target is the exact live eligibility inputs listed above
(`+0xe8`, placeable usable/locked/inventory/client-player association), not a
fabricated placeable action constant or a new controller entrypoint.

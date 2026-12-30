# K1 Steam-unpacked Endar movement: ordinary versus force-mode probe

Status: bounded read-only RE review.  No KotorPhasor source, game files, or
Ghidra project data were modified.  This note does not claim that the proposed
probe has run or that it succeeds.

## Exact target identity

The current harness executable is
`<local-workspace>/MyBook/Workspaces/KotorPhasor/tmp/k1_harness/swkotor.exe`,
SHA-256:

```text
2719ed2cb678e2c1ff5b2a787f9804d8e5f8dd52a02c2279080f031636e03a05
```

`data/addresses/k1_steam_103_unpacked.json` identifies this as
`k1_steam_103_unpacked`; the repository's checked byte-identity record
(`docs/harness-research/fill-client-loop.md`) says its code image is the K1
GOG 1.03 code image used by the authoritative corpus.  Consequently the
native behavior below transfers to this Steam-unpacked executable at the
code-image level.  It does not transfer automatically to encrypted Steam,
K2, or other K1 revisions.

## What the observed result establishes

The live fresh-Endar observation supplied to this review was:

```text
pc = 2147483647
end_locker01 = 198
distance = 1.779486060142517
ActionMoveToObject(locker, 1, 1.0) returned
GetCurrentAction(pc) = 65534
```

Existing recovered `ExecuteCommandGetCurrentAction` evidence labels `65534`
(`0xfffe`) as `ACTION_QUEUEEMPTY`: the action queue head/data was absent.  It
is not a movement action ID.  Thus this observation says that ordinary movement
was not executing at the sampling point.  It does **not** distinguish a
successful completion, an action removal, or an admission/path failure.

## Caller context and ordinary queue construction

The relevant native function is
`CSWVirtualMachineCommands::ExecuteCommandMoveToObject`, K1 GOG VA
`0x0053fb00`, reconstructed in the shared AgentDecompile corpus at
`output/binaries/K1__k1_win_gog_swkotor.exe/historical/readable/.../nwvmachinecommands.cpp:16815`.
The reconstruction is labeled advisory-Ghidra, not byte proof.

For both routine 22 (`ActionMoveToObject`) and routine 383
(`ActionForceMoveToObject`), it:

1. reads the VM's `has_caller_object` and `caller_object_id`;
2. resolves that object and requires `AsSWSCreature()` and the creature's
   action-enable field at `+0xe8` to be nonzero;
3. clamps the requested range to the creature's use range;
4. calls `CSWSCreature::AddMoveToPointAction` on that caller creature.

This matches KotorPhasor's `kp.as`: it sets `has_caller=1` and `caller_id` for
the synchronous call and restores them afterward.  There is no evidence here
that the controlled PC needs a separate client-only semantic entrypoint.

The two APIs differ at the queue constructor.  Ordinary
`ActionMoveToObject` initializes its force-timeout argument to `0.0`.
`ActionForceMoveToObject` accepts the fourth script parameter and passes it to
the same `AddMoveToPointAction` call (default 30 seconds; routine metadata in
`data/routines/k1.json`).

`CSWSCreature::AIActionMoveToPoint`, K1 GOG VA `0x0051f4f0`, accepts a
deadline stored in the action node.  When that deadline expires it builds a
`CSWSForcedAction` and calls `ForceMoveToPoint`; this is visible in the same
authoritative corpus reconstruction at `nwscreatureai.cpp:11591-11611`.
That is the only established behavioral distinction relevant to this bounded
probe.  It is not a teleport and still uses the game's movement action path.

## Smallest next live probe

Do not change the target, coordinates, VM owner, or interaction operation.
Against the already validated `pc` and `end_locker01`, issue exactly one
force-mode movement action and observe it before interacting:

```lua
local pc=kotor.GetFirstPC()
local locker=kotor.GetObjectByTag("end_locker01",0)
kp.as(pc,function()
  kotor.ActionForceMoveToObject(locker,1,1.0,5.0)
end)
return { pc=pc, locker=locker,
         distance=kotor.GetDistanceBetween2D(pc,locker),
         action=kotor.GetCurrentAction(pc) }
```

At approximately 1, 3, and 7 seconds, record PC position, target position,
2D distance, `GetCurrentAction(pc)`, combat state, and movement-admission
events filtered to `creature == pc`.  Accept only a measured distance decrease
or arrival at the declared 1.0 range; the timeout alone is not proof.

Interpretation:

* A decrease/arrival establishes that force-mode is the current semantic
  controller for this route segment; no new native entrypoint is justified.
* A matching PC event with `suppressed_1f8` or `missing_path_context` directs
  the next RE probe to that precise gate.
* No distance change plus an empty queue remains inconclusive about the
  action-enable prerequisite.  Then inspect the server creature's `+0xe8`
  gate on the exact live PC before proposing a controller change.

The existing event hook already records `creature`, action and the relevant
`+0x1f8`, `+0xa8c`, and path-context classification, so no diagnostic codecave
is needed for this probe.

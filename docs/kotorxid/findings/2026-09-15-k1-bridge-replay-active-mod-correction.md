# K1 bridge replay: contradiction and active MOD divergence

The 2026-09-15 replay did not reproduce the bridge seal. The older three-value
model is not applicable to the current MOD's room-seven handler. Preserve the
[2026-09-11 receipt](2026-09-11-k1-end-m01aa-bridge-seal-live.md) as an observation
of its original run, but do not use it to certify the current route or script.

## Live evidence boundary

The controller reported sequential ordinary-combat deaths: hostile 16 advanced
`END_ROOM7_DEAD` from 0 to 1; hostile 14 advanced it to 2. Both bridge-presence
flags remained 1. `END_BRIDGE_SEALED` stayed 0, and the final `end_door08` lock
read was 0. These are transcript-backed observations supplied to this curator,
not an independent live replay or a raw channel log captured here.

The replay used run6, run directory `runs/20260914-234937`, and recovered
`endar_room8_clear`. This curator independently rehashed its `SAVEGAME.sav` to
`14fd468d810697ba3ad9a6a791ac04c867112d83656953a8b9531da8d1d7d792`.
Save byte equality does not establish equality of the installation's active
resource set or compatibility with newly introduced module objects.

## Independently verified resource difference

Earlier source notes cite `/dev/shm/kq-end-m01aa`, which currently contains
only the two RIM archives. Run6 also contains `end_m01aa.mod`. Direct extraction
from each archive and fresh `kq` decoding of the MOD establish:

| Resource | Size | SHA-256 |
| --- | ---: | --- |
| MOD `k_pend_room7_01.ncs` | 4905 | `2bcd586cd0cb21ed2932bbd4bfbe53b71013e68f3334512f52ec78463d2fa641` |
| secondary RIM `k_pend_room7_01.ncs` | 5726 | `cd61a9217a6a947d3bd27fbb8a6a5e7375c921b678d14e8c71b1e65118bb221b` |

The MOD handler resolves `cp_end_trasksp` at NCS offsets 4183/4201. On event
1007 it increments ROOM7, compares the next value against a base-pointer
constant, conditionally signals event 100 to that object at 4502–4521, and
then writes ROOM7 at 4540–4558. It contains none of the three strings
`END_BRIDGE_SEALED`, `END_PC_ON_BRIDGE`, or `END_TRASK_ON_BRIDGE`. The previous
self-contained seal conjunction therefore describes different resource bytes.

The MOD GIT includes a `cp_end_trasksp` placeable at `(18.809, 15.61, 1.2)`.
Its UTP binds `OnUserDefined=cp_end_trasksp_d` and is static. That handler's
event-100 branch resolves actors, stages their positions, and references the
`cp_end_traskbrdg` dialogue. Full completion and cleanup of that branch have
not been established by this curation.

## Next discriminating query

Read live validity/identity of `GetObjectByTag("cp_end_trasksp", 0)` and its
saved user-defined script binding. If the object is absent, compare the saved
GIT placeables with the active MOD GIT before selecting a compatible checkpoint
or fresh-module replay. If present, trace delivery of event 100 to
`cp_end_trasksp_d` and the subsequent `cp_end_traskbrdg` dialogue. Do not infer
that missing-controller/save incompatibility is proven until that query runs.

The query above was subsequently executed; see the live confirmation below.

The accompanying evidence JSON (`2026-09-15-k1-bridge-replay-active-mod-correction.json`, warehouse archive)
retains container/resource hashes and relevant decoded instruction spans.
It proves no full Endar route, video acceptance, executable signature, or
native source equivalence.

## Ghidra and dashboard context

The referenced `Build AgentDecompile dashboard` task was read. Its completed
comparison/import work concerns existing project evidence and must not be
rerun to manufacture a new receipt. These findings concern authored resources,
so they justify no native symbol/type/comment promotion. The MCP session
reported no current program loaded. No shared/local Ghidra mutation was made,
and current version parity was not revalidated; no synchronization claim is
made. The warehouse's writable Odyssey and paired local project policy remains
in force.

## Subsequent live confirmation: missing controller in this fixture

The controller supplied the following additional run6 live tool observations
on 2026-09-15. This remains transcript-backed evidence communicated to the
curator; the curator did not perform a separate live replay.

1. At `END_ROOM7_DEAD=2`, `GetObjectByTag("cp_end_trasksp",0)` returned
   object `2130706432` with `valid=0`. The required event receiver was absent
   from the loaded checkpoint state.
2. As a disposable route-development intervention, the controller called
   engine-native `CreateObject(64, "cp_end_trasksp",
   Location(18.809,15.61,1.2), 0)`. The result was valid object `385`, tag
   `cp_end_trasksp`. It then called
   `SignalEvent(object, EventUserDefined(100))`.
3. Within seconds, observed state changed to `END_BRIDGE_SEALED=1`,
   `end_door08 locked=1`, and active conversation `1`. The PC moved to
   `(31.21,143.14)` and Trask to `(29.98,144.59)`, matching the active MOD's
   staging instructions.

This confirms that the absent MOD controller caused the failed bridge
transaction in this loaded fixture, and that restoring its receiver and
dispatching event 100 advances the active authored event chain. It supersedes
the earlier unresolved missing-controller hypothesis for this fixture. It
does not establish the historical reason the checkpoint lacks that object;
no saved-GIT comparison or original save-creation resource manifest is claimed.

The repair explicitly created a missing object and dispatched an event. It is
a **disposable route-development intervention**, not a naturally completed
fresh-start route. Final fresh-start proof must contain `cp_end_trasksp`
naturally and reach this transaction through the normal authored death/event
path. Active conversation is not completed dialogue cleanup or a module exit;
those remain separate postconditions. No Ghidra mutation is appropriate.

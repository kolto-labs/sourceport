# K1 room-five gate: active resource correction

The room-five death path unlocks `end_door16`, not the `end_door06` instance at
`(29.1849994659, 67.0221023559, -1.31576)`. This finding confirms the controller's
read-only investigation against fresh decoding of the active staged MOD.

`end_door06.utd` has `Locked=1`, `Lockable=0`, `KeyRequired=1`, `Static=1`,
an empty key name/conversation, and blank per-door event scripts. Treating that
door as a required future unlock was unsupported. This does not establish that
no arbitrary external script could ever mutate the object.

The active `k_pend_sith2_d.ncs` handles event `1007`, calculates
`next = END_ROOM5_DEAD + 1`, and if `next >= 3`, calls `SetLocked(0,
GetObjectByTag("end_door16", 0))`. It then writes the incremented count. The
decoded instructions are retained in the accompanying JSON: event guard at
offsets 21–34, increment at 42–71, threshold at 87–103, unlock at 109–140,
global write at 151–177. These are NCS file offsets, not native addresses.

The staged `end_m01aa.mod` SHA-256 is
`734e7230d91e08e46309010b405fee55af7f4d133dbb52ce2b8de266d50f5f3b`.
Door06, door16, and the room-five death script have identical resource bytes
in this MOD and the staged secondary RIM. The MOD death script SHA-256 is
`0c23d1c0a2375b098394b2b4978139ae07bc8038193cabb100f005cb6aac5cba`.

Evidence: resource and instruction receipt (`2026-09-15-k1-door06-active-resource-correction.json`, warehouse archive).
The decoded source was a bounded RAM view linked directly to the run6 MOD;
missing BIF warnings in that intentionally partial view do not invalidate its
module-local reads. The prior investigation independently resolved the MOD
winners in the full install. The staged Override had no matching door06 or
room-five handler entry.

No native executable metadata was recovered. No Ghidra mutation is appropriate,
and no shared/local synchronization is claimed. The canonical writable Odyssey
repository and paired client policy remain authoritative.

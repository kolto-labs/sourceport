# K1 door15: active MOD default differs from the loaded fixture

The active MOD's `end_door15.utd` begins **unlocked** and has blank
`OnFailToOpen`, `OnOpen`, and `Conversation` fields. The controller's loaded
fixture reports door object 77 locked at `(39.5591,135.621)`, despite
`END_ROOM7_DEAD=2`. Its 15-second ordinary open attempt did not unlock it.
The live report is controller transcript evidence; this curator performed
only static resource inspection.

Fresh decoding used the bounded RAM view of run6's `end_m01aa.mod`. Both
the template and `k_pend_door15.ncs` differ from the secondary RIM:

| Resource | MOD bytes / SHA-256 | RIM bytes / SHA-256 |
| --- | --- | --- |
| `end_door15.utd` | 1781 / `19efff325b0a1d86fcddbcb80f3ca6cfb78b2240759335d0ad34e62dea5de93e` | 1804 / `09df0594af7ff61cd252d66215ad68dc0f4f15da0d525552c80d5b230b81f6b7` |
| `k_pend_door15.ncs` | 486 / `2a4dc50ced01b325a3da560a68f1438c025ed46eb69b8c6843ce1c4d30f20645` | 4718 / `fe8f9b396c89b6cc03c5a7dd83040a80d1bfc57d30fcd91d51c8f106e059337a` |

The MOD script requires `END_ROOM7_DEAD >= 2` and both FirstPC and Trask out
of combat. If FirstPC's `GetHitDice` exceeds 1, it unlocks `OBJECT_SELF`,
queues `ActionOpenDoor(OBJECT_SELF)`, and sets `END_TRASK_DLG=31`. Otherwise
it fades out, clears Trask's actions and starts `end_levelup`. There is no
intermediate event receiver in this handler. Its presence in the archive
does not mean the active template binds it.

The next changed **disposable** action is, after reading those combat/level
preconditions, `kotor.ExecuteScript("k_pend_door15",77)` followed by ordinary
PC `ActionOpenDoor(77)`. K1's generated routine metadata supports those two
arguments with optional third argument default `-1`. Require door 77 unlocked
and `END_TRASK_DLG=31`, then movement beyond the door and the normal linked
door10 transition. Unlocking alone does not prove a module transition.

This invokes an authored script explicitly to reconcile a disposable fixture.
Final fresh-start proof must use natural active MOD defaults and progression.
The exact saved door script binding was not inspected, and the historical
reason its lock differs from the MOD default is not established here.

The earlier RIM-based expectation that failing to open this door necessarily
runs its unlock handler is superseded for the active MOD template. Full
decoded template/script and consistency checks are retained in the
evidence JSON (`2026-09-15-k1-door15-active-mod-correction.json`, warehouse archive).
No native executable evidence was recovered; no Ghidra mutation is appropriate.

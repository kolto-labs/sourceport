# K1 Starboard: corrected identity witness and retail door-use success

**Correction:** live `GetModuleFileName()` and the control plane both report
`end_m01ab`. `GetModuleName()` returns the localized IFO display name
`end_m01aa`; it is not a filename-identity witness. The earlier inference of
hybrid module ownership is withdrawn. The historical filename is retained to
preserve existing links, not to endorse that inference.

The initial server door-action attempts failed. A subsequent retail client
`door_use` request successfully opened the same door37 after timer resume.
That is a confirmed working interaction in this disposable Starboard state.

This correction reads and archives the controller's
`.mission/receipts/2026-09-15-k1-end-m01ab-frontier-contradiction.json` and
the earlier `2026-09-15-k1-end-m01ab-disposable.json`, and the subsequent
`2026-09-15-k1-starboard-door-use-live.json`. The accompanying
evidence JSON (`2026-09-15-k1-starboard-hybrid-frontier-correction.json`, warehouse archive)
preserves all three receipts with SHA-256 provenance. Their historical
GetModuleName-based interpretation is superseded here. No independent live replay
was performed by the curator.

## Preserved initial observations

- The C++ control plane and NWScript `GetModuleFileName()` agree on
  `end_m01ab`; `GetModuleName()` returns the localized name `end_m01aa`.
- Starboard `end_pod` object 89, type 64, exists at
  `(85.2927856445,41.1340675354,-0.2028700113)`.
- Ordinary movement takes the PC from the entry waypoint
  `(49.8766403198,120.2613220215,0)` to
  `(76.3460235596,82.0047149658,0)`.
- The exact blocking `end_door01` object 37, type 8, is at
  `(76.8853988647,81.2642974854,-0.0407541990)`. It is unlocked but closed,
  with the PC approximately `0.916` units away.
- `ActionOpenDoor`, movement followed by opening, and `ActionInteractObject`
  all return through the Lua bridge while leaving that door closed and the
  PC idle at the same location.

The receipt also records an earlier trigger-related pause. Status-summary
dismissal correctly refused an empty modal stack, and `unpause_timers`
restored gameplay. That recovery did not establish successful door use.

## Subsequent retail door-use confirmation

In run `20260915-005432`, the PC was `0.8499984741` units from the same
closed, unlocked door 37. `door_use` dispatched
`CSWCMessage::SendPlayerToServerInput_ChangeDoorState(37,0x2725)`. The game
first reported pause with PC action 36 and door still closed. After
`unpause_timers`, phase became gameplay, PC action became 65534, and the exact
door became open while remaining unlocked. A fresh movement toward `end_pod`
then entered combat beyond it.

This confirms the retail client request and exact door transition, superseding
the broad conclusion that the disposable area cannot be driven. It does not
explain precisely why the earlier server-side action variants failed.
The localized-name discrepancy supports no ownership defect. The
[linked-door finding](2026-09-15-k1-retail-linked-door-transition.md) documents
the distinct filename and localized-name readers and the working client path.

Next, complete the combat and authored escape-pod interaction using the proven
client request path where needed. Use `GetModuleFileName()` for normalized
module identity and reacquire current objects after load. A later broad world
inventory probe faulted at `0x0052c0df` and poisoned Lua in this process; the
door proof remains valid, but subsequent session usability is not claimed.

This proves no natural linked-door transition from m01aa to m01ab (the move
used disposable `StartNewModule`), completed combat, escape-pod interaction,
complete Endar route, fresh-start route, or qualifying video. No newly adjudicated native symbol,
type, ABI, or function body was recovered, so no Ghidra mutation is appropriate.
Shared/local Ghidra synchronization was not performed or claimed.

## Fresh-route equipment-screen gate and binding record

The later checkpoint receipt
`2026-09-15-k1-starboard-to-taris-checkpoint.json` has SHA-256
`602a355c24c701fef934db5de1a81139c77a32de66a197831ce5c4752d7d897c`.
Its `proof_scope` is `checkpoint`: it proves the repaired Starboard checkpoint
can be driven through native combat, the authored terminal overload, both
unlocked doors, the escape pod, `STUNT_00`, and returned control in
`tar_m02af`. It does not prove a continuous New Game-to-escape route, a full
Endar replay, K2, or qualifying gameplay video.

The fresh-route receipt `2026-09-15-k1-fresh-equipment-screen-gate.json` has
SHA-256
`c36f4db9385cd1970c7a7deaaca13ab236ab204fa7bb5e8117f97deadb999c9a`.
It is also checkpoint-scoped. It records a verified New Game start in
`END_M01AA`, followed by `result=no_advance` at the missing native equipment
screen transition; it does not claim completion of the Endar route.

For exact K1 GOG build SHA-256
`9c10e0450a6eeca417e036e3cde7474fed1f0a92aab018446d156944dea91435`,
the binding-ready functions are:

| logical site | VA | ABI | unique 48-byte signature |
|---|---:|---|---|
| `gui.ingame.show` / `CGuiInGame::ShowSWInGameGui` | `0x0062C9B0` | `int __thiscall(CGuiInGame *gui, int screen)`; `ECX=gui`, push one 32-bit `screen`, callee `ret 4` | `64a1000000006aff6810937200506489250000000083ec10568bf18b860801000085c0570f84a3010000a1fc397a008b` |
| `gui.ingame.hide` / `CGuiInGame::HideSWInGameGui` | `0x0062CBA0` | `int __thiscall(CGuiInGame *gui, int restore)`; `ECX=gui`, push one 32-bit `restore`, callee `ret 4` | `568bf18b860801000085c0570f8415010000a1fc397a008b4804e8810efcff8bf885ff0f84fe0000008b879800000085` |

Each 48-byte window occurs exactly once in that exact image. The complete
function bodies are 483 and 302 bytes, with SHA-256
`50d9f77c3aea790e4d473a2feab5740d8e77f932519b2bc70d31c52e5d8bb4f9`
and `5234fa5931076def6f69c1e3471e35e5497477329090206fbfaf4d01b906d431`,
respectively. Resolve by the logical site and exact-build identity, validate
the signature at the VA, and scan for that unique signature only if the
address hint fails.

Both functions return a success indicator. `ShowSWInGameGui` returns the
in-game GUI active flag from `CGuiInGame+0x30` at `0x0062CB7D`; its successful
path sets that flag to 1 at `0x0062CAFB`. `HideSWInGameGui` returns 1 at
`0x0062CCBE` after completing its removal/resume path and returns 0 at
`0x0062CCC8` when its prerequisites fail. The Hide argument is a `restore`
flag, not a panel pointer: it is tested at `0x0062CC27` and `0x0062CC7B` to
select restoration behavior after the current in-game panels are removed.
Hide also reads the GUI manager's modal-stack count at `+0x98`
(`0x0062CBC9`) and branches to the zero return when that count is nonzero
(`0x0062CBD1`).

These calls are side-effectful transitions, not idempotent visibility setters.
Show changes GUI status, installs panels, updates the active control, can send
a pause request, pauses the bark bubble, and runs `k_pend_screenchg`
(`0x0062CA15` through `0x0062CB4F`). Hide changes GUI status, removes panels,
updates created-GUI state, can send the matching pause request, resumes the
bark bubble, and restores sound mode (`0x0062CBD7` through `0x0062CCB8`). A
harness must therefore issue one ordered Show/Hide pair for one authored
transition and must not retry either call as though it were an idempotent set.

The authored continuation is exact: when `END_TRASK_DLG == 3` and
`GetSubScreenID() == 1`, `k_pend_screenchg` signals user event 200 to Trask.
Trask's handler accepts an equipped item in slot 4, slot 5, or slot 1. The
fresh receipt records slot 1 item 201, so the equipment predicate is already
satisfied. Execute the retail transition as
`ShowSWInGameGui(gui, 0)` followed by `HideSWInGameGui(gui, 0)` on the game
thread, using a real `CGuiInGame` instance. Require the script-driven
continuation after Hide; a successful function return alone is not route
progress.

The active runtime configuration differs from stock. Active
`Override/feat.2da` has SHA-256
`2abb355759fc929f986002919b8ff75a300f6e54db85b6e9764367d50c81e472`
and 140 rows. Stock `feat.2da`, extracted from the active installation's
`data\\2da.bif`, has SHA-256
`7e0253ddf8352d230aad34ebfce40d0c8ebf9488f86f46df8817808e8a2205dc`
and 125 rows. This is configuration evidence for the observed run; it is not
evidence that the GUI transition or authored script predicate differs from
retail.

## Static authored continuation after equipment-screen E44

Read-only resource review resolves the next opening-module chain without
claiming that a live run completed it. The main dialogue is
`modules/end_m01aa_s.rim/end_trask01.dlg` at offset `215096`, size `71743`.
Its authored route is entry 44 -> reply 58 -> entry 45 -> reply 59. Entry 44
uses condition `k_pend_traskdlg4.ncs` (same container, offset `1156168`, size
`4289`) and action `k_pend_unready.ncs` (offset `1252860`, size `33`). Reply
59 runs `k_pend_traskdl29.ncs` (offset `1056260`, size `4369`), which owns the
party-selection transition; the selection's authored accept/exit callback is
`k_pend_reset.ncs` (offset `886332`, size `4369`). These bindings explain the
dialogue continuation available after the live equipment-screen receipt
reached E44, but the resource graph alone does not prove that R58, E45, R59,
party selection, or its callback executed in that process.

The physical opening sequence is independently pinned by
`modules/end_m01aa.rim/m01aa.git` at offset `3864`, size `50049`. It places
the first `end_door01` instance (`sw_door_test001`) at approximately
`(21.1225,20.7130,-1.3158)`, followed by `end_trig02` beginning at
approximately `(24.5195,23.6921,-0.9835)`, and later the `end_reinfrc`
trigger beginning at approximately `(38.5159,85.6304,-0.2749)`.

The exact static resource bindings are:

| authored object | resource | offset | size | bound script |
|---|---|---:|---:|---|
| first door | `modules/end_m01aa_s.rim/sw_door_test001.utd` | `1347916` | `1823` | `OnOpen=k_pend_door1xp` |
| first-door open action | `modules/end_m01aa_s.rim/k_pend_door1xp.ncs` | `807228` | `4234` | door open continuation |
| immediate far-side trigger | `modules/end_m01aa_s.rim/end_trig02.utt` | `290924` | `997` | `k_pend_trig02` |
| first-trigger action | `modules/end_m01aa_s.rim/k_pend_trig02.ncs` | `1200288` | `5601` | authored trigger continuation |
| reinforcement trigger | `modules/end_m01aa_s.rim/end_reinfrc.utt` | `161472` | `1002` | `k_pend_reinfrc06` |
| reinforcement action | `modules/end_m01aa_s.rim/k_pend_reinfrc06.ncs` | `859648` | `5463` | authored forced reinforcement spawn |

This establishes the authored ordering to test: complete the E44/R58/E45/R59
party-selection sequence and callback, operate the first door normally, cross
`end_trig02` through movement, then cross `end_reinfrc` and observe the forced
spawn from ordinary trigger dispatch. The UTD/UTT/NCS bindings and GIT
placements are static resource evidence. They are not proof that the door
opened, either trigger fired, reinforcements spawned, combat began or ended,
or any later Endar frontier passed in a live run. Each live promotion requires
the exact current object/trigger plus its resulting engine-state transition;
script names, coordinates, and successful movement alone are insufficient.

# K1 GOG messagebox: native OK event

Use `CSWGuiMessageBox::HandleInputEvent(panel, 0x1f6, 1)` after confirming that
the current top modal's vtable slot `+0x3c` resolves to that handler. A journal
messagebox is not established to be `CSWGuiStatusSummary`; its native OK event
differs from the status-summary event `0x27`.

Evidence is direct GOG PE disassembly corroborating the archived Ghidra export.
Exact binary SHA-256:
`9c10e0450a6eeca417e036e3cde7474fed1f0a92aab018446d156944dea91435`.

| Logical site | GOG binding | Instruction evidence |
| --- | --- | --- |
| `gui.messagebox_handle_input` | `0x006250f0`, `void __thiscall(panel*,int,int)`, `ret 8` | handler entry and returns; OK branch at `0x625163` |
| `gui.modal_data` | manager `+0x94`, 4 bytes | `mov ecx,[esi+0x94]` at `0x40be0f` |
| `gui.modal_size` | manager `+0x98`, 4 bytes | `mov eax,[esi+0x98]` at `0x40be03` |
| `gui.messagebox_callback` | panel `+0x68`, 4 bytes | target load at `0x6251d8` |
| `gui.messagebox_callback_context` | panel `+0x6c`, 4 bytes | ECX load at `0x6251d1` |
| `gui.messagebox_callback_arg` | panel `+0x70`, 4 bytes | argument load/push at `0x6251df` |

The handler's expected first 16 bytes are
`53 8b 5c 24 0c 85 db 56 57 8b 7c 24 10 8b f1 0f`.
Its exact unique signature is retained in the accompanying JSON. Uniqueness
was checked in this exact executable only. Field offsets agree with existing
Steam bindings and were independently verified in GOG instructions.

The existing object path is app manager global `0x7a39fc`, client `+4`, client
internal `+4`, GUI manager `+0x274`. From that manager read modal array `+0x94`
and count `+0x98`, validate bounds/readability, then select `array[count-1]`.
Guard its handler slot before dispatch. Two vtable slots reference the same
messagebox handler, so it is not a unique concrete-subclass identifier.

The native handler sets completion flags, invokes the panel lifecycle hook,
pops the modal via `CSWGuiManager::PopModalPanel` at `0x40be00`, plays the GUI
sound, and invokes its armed callback with ECX=context and one stack argument.
Calling only RemovePanel or directly invoking the callback does not reproduce
this full path. Do not add another pop/removal/callback after native dispatch.

Require the modal count to decrement and old top to cease being top. Verify
input class restoration after native lifecycle cleanup and an actual subsequent
engine action. A successor modal must be inspected separately. No live
dismissal was performed by this curator.

Full byte windows, signatures and evidence boundaries (`2026-09-15-k1-gog-messagebox-native-ok.json`, warehouse archive)
are retained with exact-byte consistency checks. No source edit was made.

Ghidra synchronization could not be completed: MCP open failed at transport,
and the CLI's paired local view exposed no target domain file. No fresh
shared/local annotation baseline was available. No mutation or parity claim
was made, and no stale archived metadata was checked in. The byte-backed
warehouse finding is ready for reconciliation through a supported shared
session; no new binary import or duplicate analysis was performed.

## Correction: visible wording does not identify the modal class

The controller subsequently reported `modal_count=1`, `input_class=2`, and
a guard mismatch: top modal slot `+0x3c` did not equal `0x6250f0`. The generic
messagebox command correctly refused. The earlier visible-label inference
was insufficient: `CSWGuiStatusSummary` also renders journal notifications.
At this correction's creation, the exact live top/vtable/handler values have
not been supplied to the curator; its live class remains conditional.

Direct GOG bytes confirm the slot is correct. Messagebox `OnOkButtonPressed`
at `0x625a80` loads `[ecx]` and calls `[vtable+0x3c]`. `PopModalPanel` takes
`array[count-1]` as a panel object and directly dispatches its virtual methods.
Both messagebox and status-summary embed `CSWGuiPanel` at offset zero. No
wrapper adjustment or different slot is supported by this evidence.

GOG `CSWGuiStatusSummary::HandleInputEvent` is `0x625ac0`, also the existing
Steam binding's address, with ABI `void __thiscall(panel*,int,int)`, `ret 8`.
The constructor writes vtable `0x74ff68` directly to `[esi]` at `0x6272de`;
its `+0x3c` slot at `0x74ffa4` contains `0x625ac0`. Its exact 25-byte signature
is unique in the checked GOG executable:

```text
53 8b 5c 24 08 56 57 8b 7c 24 14 85 ff 8b f1 74 55 8d 43 d9 83 f8 07 77 4d
```

If the actual live handler equals this resolved status-summary function,
bind existing `gui.status_summary_handle_input` for GOG and use existing
`dismiss_status_summary`, event `0x27`, active `1`. It schedules panel
destruction, sets input class to zero, plays GUI sound, and conditionally
clears combat pause. Unlike the generic messagebox path, removal may require
a subsequent client-loop drain; verify the old panel leaves the modal stack
and a game action takes effect. Do not require synchronous removal before
the handler returns.

If live handler is `0x6250f0`, the earlier generic-messagebox path applies.
Any other handler must remain refused until identified. Keep the discriminator;
do not substitute a class merely because the visible notification resembles
one. This correction adds no live dismissal or Ghidra synchronization claim.

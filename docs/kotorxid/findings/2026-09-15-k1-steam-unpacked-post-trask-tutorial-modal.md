# K1 Steam-unpacked post-Trask tutorial modal

## Finding

For the reported fresh-game post-Trask pause (`modal_count=2`) whose top modal
does not match the status-summary or generic-messagebox input handlers, the
identified top panel is **`CSWGuiTutorialBox`**.

| Item | Exact Steam-unpacked value |
| --- | --- |
| concrete class | `CSWGuiTutorialBox` |
| vtable | `0x00755cd0` |
| input virtual slot | `vtable + 0x3c = 0x00755d0c` |
| slot target | `CSWGuiTutorialBox::HandleInputEvent` at `0x006aa8a0` |
| native action | `HandleInputEvent(top, 0x1f6, 1)` (`__thiscall`, `ret 8`) |
| native final-page completion | the handler delegates to `CSWGuiMessageBox::HandleInputEvent`; its installed `MessageBoxUnpause` callback is `CSWGuiTutorialBox::MessageBoxUnpause` at `0x006aa230` |

Dispatch only after reading the actual top pointer and requiring both
`*(uint32_t*)top == 0x00755cd0` and
`*(uint32_t*)(0x00755cd0 + 0x3c) == 0x006aa8a0`. Send `0x1f6, 1` once. It
advances an intermediate tutorial page; on the final page the panel's native
messagebox path owns modal removal and invokes the armed completion callback.
Do not separately call `MessageBoxUnpause` while the panel remains modal.

## Evidence

The current staged binary is `k1_steam_103_unpacked`, SHA-256
`2719ed2cb678e2c1ff5b2a787f9804d8e5f8dd52a02c2279080f031636e03a05`.
Raw `.rdata` inspection found the sole `0x006aa8a0` pointer at file offset
`0x355d0c`; the PE section mapping gives virtual address `0x00755d0c`, hence
the vtable start is `0x00755cd0`. The preceding slot layout is present in the
same staged executable.

Raw code at `0x006aa8a0` compares the event with `0x1f6`, calls
`SetNextMessage`, and, when it has no next page, delegates to
`CSWGuiMessageBox::HandleInputEvent`. The checked corpus's
`swguiingametutorialbox.cpp` independently identifies the constructor's
vtable assignment, the handler, and `MessageBoxUnpause`; its extracted binding
records the same handler contract and the final-page `PopModalPanel` path.

This identifies the specified tutorial state. It is not a claim that every
unrecognized modal is a tutorial panel; the two pointer checks are required at
each dispatch.

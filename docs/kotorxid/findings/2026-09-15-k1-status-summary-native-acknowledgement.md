# K1 status-summary native acknowledgement

The `EXPERIENCE POINTS (XP) RECEIVED` panel is `CSWGuiStatusSummary`, not a
generic message box.  Its owner pointer is `CGuiInGame::status_summary` at
`+0xa8`: the exact K1 GOG `GetStatusSummary` body at `0x0062f0a0` begins
`8b 81 a8 00 00 00` (`mov eax,[ecx+0xa8]`), and the GOG type declaration names
the same field.  The Steam-unpacked text is byte-identical to this GOG build.

`CGuiInGame::UpdateStatus(..., 2, xp)` calls `CSWGuiStatusSummary::AddXp`; the
summary's native OK handler is the already-bound
`CSWGuiStatusSummary::HandleInputEvent(panel, 0x27, 1)` at `0x00625ac0`.
It schedules its own panel teardown and restores input/pause through engine
code.  A status-summary object remains allocated at `+0xa8` while hidden, so
the safe predicate is `CSWGuiManager::PanelExists(manager, panel)` plus the
panel vtable `+0x3c` identity check.  Modal-stack top alone is insufficient
for classifying an on-screen summary during its lifecycle.

This supports the K1 GOG and byte-identical Steam-unpacked layouts only.  It
does not prove a live acknowledgement; that requires a fresh screenshot after
the native handler and a subsequent client-loop drain.

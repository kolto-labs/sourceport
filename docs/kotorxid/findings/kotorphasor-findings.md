# Findings contributed by KotorPhasor

Prose only. Nothing in this section was written to the sqlite corpus; the rows
belong to a later `tools/contribute_findings.py --apply` pass, which also
rewrites this file from its own template -- fold the sections below into that
template before running it.

## 2026-09-09: headless-harness bindings, K1 GOG 1.03 (binary 8) and K2 GOG Aspyr (binary 22)

Source files in the KotorPhasor tree: `data/adjudication/k1_gog_103_harness_bindings.json`,
`k1_steam_103_unpacked_harness_bindings.json` (the same table; the deciphered Steam
`.text` is byte-identical to GOG), `k2_gog_aspyr_harness_bindings.json` (fields only),
and section 7 of `data/adjudication/METHOD.md`. Every binding cites the corpus file and
line it was read from plus the `func` row or the disassembled immediate that confirms it.

### Functions (K1, VAs at image base 0x400000)

Every one has a `func` row on binary 8; these are the rows the harness adapter calls or
detours, grouped by what they do.

- Main loop and per-frame: `CClientExoAppInternal::MainLoop` 0x602eb0 (now a detour site;
  prologue 55 8b ec 83 e4 f8, six displaced bytes, no relative operand),
  `CClientExoAppInternal::SetGameSpeed` 0x5f2f60 (opens with `mov eax,[0x7a39fc]`),
  `CClientExoAppInternal::PlayMoviesInExoArrayList` 0x602af0 (`ret 0x14`; reads
  `disable_movies` at internal+0x1f8 before any side effect).
- Load-save replay, in call order: `CSWGuiSaveLoad::UnpackGame` 0x6caaf0,
  `CAppManager::CreateServer` 0x401380, `CNetLayer::StartConnectToSession` 0x5d5040,
  `CSWCMessage::SendPlayerToServerStatus_RequestStatus` 0x6775e0,
  `CClientExoApp::SetPlayerCharacterName` 0x5edaa0, `CClientExoApp::SetInputClass`
  0x5eda60, `CClientExoApp::DisableInput` 0x5edbe0, `CServerExoApp::SetLoadFromSaveGame`
  0x4af060, `CClientExoApp::SetLoadingSaveGame` 0x5edfc0,
  `CClientExoApp::SendLoadGameRequest` 0x5ed680; save side
  `CClientExoApp::SendSaveGameRequest` 0x5ed670.
- Module moves: `CServerExoApp::SetMoveToModulePending` 0x4aecc0 (writes
  internal+0x10080), `SetMoveToModuleString` 0x4aecd0 (this = internal+0x10084,
  tail-jumps to `CExoString::operator=`), `SetMoveToModuleStartWaypoint` 0x4aed30
  (internal+0x1008c), `CServerExoAppInternal::StartNewModule` 0x4ba920, `LoadModule`
  0x4b95b0.
- Dialog: `CGuiInGame::SetDialogSelection` 0x62ada0 (stores +0xc8/+0xcc/+0xd4, +0xd0=1),
  `UpdateDialog` 0x6339c0, `CloseDialog` 0x6332b0, `HandleDialogSelection` 0x633660,
  `CSWGuiDialog::SelectReply` 0x6a7110 (vtable slot +0x6c; cinematic override 0x6a7e20),
  `CSWSDialog::CheckScript` 0x59ec90 (`__stdcall` static, SEH prologue, no `ecx` use
  before the arguments), `CServerExoApp::SkipPastDialog` 0x4ae970 -> 0x4b1f90,
  `CSWSObject::StopDialog` 0x4cb4f0. `CSWSObject::ReplyDialog` 0x4cb480 and
  `CSWSDialog::HandleReply` 0x5a03c0 are recorded as references: the harness never calls
  them directly.
- Timers: `CWorldTimer::SetSnapshotScale` 0x4ae190 (`fmul 100.0; ftol; mov [esi+8]`),
  `SetFixedSnapshotRate` 0x4ae170 (zeroes +0xc..+0x18 before storing flag and rate),
  `PauseWorldTimer` 0x4adff0, `UnpauseWorldTimer` 0x4ae030; accessors
  `CClientExoApp::GetWorldTimer` 0x5ed4f0 (+0x24), `GetPauseTimer` 0x5ed500 (+0x2c),
  `GetAnimationTimer` 0x5ed510 (+0x30), `CServerExoApp::GetWorldTimer` 0x4aede0
  (+0x10048), `GetPauseTimer` 0x4aee00 (+0x10050).
- Other accessors: `CClientExoApp::GetInGameGui` 0x5ed690, `GetClientName` 0x5ed490,
  `GetNetLayer` 0x5ed6e0, `GetSWCMessage` 0x5ed6f0, `IsMoviePlaying` 0x5edb40,
  `GetGameOver` 0x5edc60; `CSWGuiManager::PanelExists` 0x40bd70;
  `CServerExoApp::GetGlobalVariableTable` 0x4aee60, `GetPartyTable` 0x4aee70 (the one
  row that is plate-named, `source = ANALYSIS`; body `mov eax,[ecx+4]; add eax,0x1b770`),
  `GetModule` 0x4ae6b0, `GetPlayerCreatureId` 0x4aea40 (recorded `__stdcall`, reads the
  app-manager global itself), `ClientToServerObjectId` 0x4aea30, `GetGameObject`
  0x4ae750, `GetClientObjectByObjectId` 0x4ae910.

### Fields (K1), each confirmed by an accessor or consumer immediate in the raw image

- `g_pAppManager` 0x7a39fc; `CAppManager` client +4, server +8, reentrant_server_stats
  +0x14; `CClientExoApp` / `CServerExoApp` internal +4.
- `CServerExoAppInternal`: server_mode +0x10008 (u16), pause_state +0x10078 (u8),
  world_timer +0x10048, pause_timer +0x10050, move_to_module_pending +0x10080,
  move_to_module_string +0x10084, loading_module +0x100b4, auto_save_pending +0x100b8,
  load_from_savegame +0x100c4, global_vars +0x100fc (0xb674 bytes), party_table
  +0x1b770 (0x198 bytes). Correction to earlier notes: loading_module is +0x100b4 and
  load_from_savegame +0x100c4, per `GetLoadingModule` 0x4aecf0 and `GetLoadFromSaveGame`
  0x4af050.
- `CClientExoAppInternal`: net_layer +0x10, timer_1 +0x24, gui_in_game +0x40, input_class
  +0x9c, movie_player +0x12c, client name string +0x13c, message_handler +0x14c,
  disable_movies +0x1f8, gui_manager +0x274, main_menu +0x280,
  area_not_ready_to_display +0x288, input_disabled +0x2bc, game_over_state +0x2c0,
  loading_savegame +0x33c.
- `CSWReentrantServerStats`: continue_message_processing +0, phase +4, finished +0x14,
  load_game_error +0x38.
- `CGuiInGame`: sw_gui_status +0x34, dialog panel +0x3c, dialog_active +0xb4, selection
  +0xc8/+0xcc, pending +0xd0, controller_pause +0xdc, reply count +0x114, texts +0x118
  (CExoString[]), links +0x11c.
- `CSWGuiDialog`: current entry +0x64, visible count +0x6c, link map +0x1970 (20 ulongs),
  owner id +0x19c0. `CSWSDialog`: entries +0x8, Skippable +0x3c, current entry +0x70,
  chosen link +0x74. `CSWSDialogEntry` 0xb0 bytes, link count +0xa8, links +0xac;
  `CSWSDialogLinkEntry` 0x18 bytes, index +0x10, display_inactive +0x14; node strref
  +0xc. `CSWSObject`: dialog +0x34, send-pending +0x48, wait_flags +0x5c, skip
  requested +0x1f4.
- `CSWGlobalVariableTable`: identifiers 0x6ef x 0x18 (name[0x16], type_and_index u16),
  booleans +0xa668, numbers +0xa6d9, locations +0xa8d0, strings +0xb230, counts
  +0xb258..+0xb264 (from `func.consts` of the `GetValue*` bodies and `WriteTable`).
- Journal: `CSWPartyTable::party_journal` +0x11c; `CSWSJournal` {data, size, capacity};
  `SJournalEntry` 0x3c bytes, tag +0x18, state +0x20 (`GetState` 0x5c58a0).
- `CSWSModule` name +0x5c; `CExoMoviePlayer` internal +0; `CExoMoviePlayerInternal`
  movie_playing +0x30; `CWorldTimer` fixed rate +0, scale +8, paused +0x24.

### K2 GOG Aspyr fields (binary 22), same method against the raw PE

- `CServerExoAppInternal`: server_mode +0x10008 (u16), world_timer +0x10048, pause_timer
  +0x10050, move_to_module_pending +0x10080, loading_module +0x100b4, auto_save_pending
  +0x100b8, load_from_savegame +0x100c4, global_vars +0x100fc, party_table +0x1f0b4.
- `CClientExoAppInternal`: timer_1 +0x24, gui_in_game +0x40, input_class +0x9c,
  message_handler +0x150 (K1 +0x14c), disable_movies +0x1f8, gui_manager +0x274,
  main_menu +0x280, area_not_ready_to_display +0x288, input_disabled +0x2bc,
  game_over_state +0x2c0, loading_savegame +0x33c.
- `CGuiInGame`: sw_gui_status +0x34, dialog panel +0x3c, dialog_active +0xcc, selection
  +0xe0/+0xe4, pending +0xe8, controller_pause +0xf4, reply count +0x134, texts +0x138,
  links +0x13c. `CSWGuiDialog`: entry +0x68, visible count +0x70, link map +0x26e4, owner
  +0x275c. `CSWSDialog`: current entry +0x74, chosen +0x78. `CSWPartyTable::party_journal`
  +0x1b0; `SJournalEntry` 0x38 bytes, tag +0x18, state +0x20.
- Not bound: the app-manager global (`SetGameSpeed` 0x4489f0 loads ds:0xa11c04,
  `CAppManager::CreateServer` 0x401b80 loads ds:0xa10260; untraced), pause_state, the
  reentrant stats layout, the K2 global-variable arrays (0x93d slots), and on binary 22
  `CWorldTimer::SetSnapshotScale` has no `USER_DEFINED` namespace row (the bare-name
  identity is ambiguous), so that site is unresolved there.

### Not done

- K2 Linux ELF (binary 18): no accessor disassembled, no harness bindings written.
- No sqlite writes.

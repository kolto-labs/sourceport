# K1 `GetPlayerCreatureId` ABI correction

> **FOLLOW-UP (2026-09-10):** The ABI correction here remains valid, but retail
> AutoLevelup does not use this resolver. The exact safe path is documented in
> `2026-09-10-k1-autolevel-creature-resolution-correction.md`.

This correction supersedes every earlier `__stdcall`, static, or no-`this`
description of `CServerExoApp::GetPlayerCreatureId` at `0x004AEA40`.

The correct prototype is:

```cpp
unsigned long __thiscall CServerExoApp::GetPlayerCreatureId(CServerExoApp *this);
```

Its entry bytes are `8b 49 04 e9 68 62 00 00`: it reads `[ECX+4]` before its
tail jump. A live static invocation entered `0x004AEA40` with zero `ECX` and
faulted at address `0x6`, independently proving that the server app is required.

`CServerExoApp::GetGameObject` at `0x004AE750` remains correctly typed as:

```cpp
CGameObject *__thiscall CServerExoApp::GetGameObject(
    CServerExoApp *this, unsigned long object_id);
```

Its bytes `8b 49 04 e9 a8 2f 00 00` independently prove the same live-server
`ECX` requirement. The AutoLevel resolver must pass `server_app()` to both
calls.

The shared writable Odyssey program and paired local project were checked in
and reopened at K1 version 66. File ID `a502ce6a213217446876900`, executable
hashes, 24,591-function count, both corrected signatures, all curated comments,
and checkout state match; no checkout remains and the machine receipt reports
`all_match=true`.

Machine receipt: `2026-09-10-k1-player-id-abi-correction.json`.

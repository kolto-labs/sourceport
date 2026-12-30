# `kotorxid` Reverse-Engineering Findings (34 Notes)

Sanitized reverse-engineering findings and verification receipts covering K1/K2 ABI & struct bindings, Endar Spire module/door/placeable/combat mechanics, harness/Ghidra synchronization policy, and Windows toolchain fingerprinting.

Return to [`docs/kotorxid/README.md`](../README.md).

## ABI, Object Identity & Struct Field Bindings (9)

- [`2026-09-10-k1-autolevel-creature-resolution-correction.md`](2026-09-10-k1-autolevel-creature-resolution-correction.md) — K1 `AutoLevelup` creature-resolution correction.
- [`2026-09-10-k1-autolevel-sync.md`](2026-09-10-k1-autolevel-sync.md) — K1 native `AutoLevelup` curation and sync receipt.
- [`2026-09-10-k1-party-leader-switch.md`](2026-09-10-k1-party-leader-switch.md) — K1 safe party-leader switch.
- [`2026-09-10-k1-player-id-abi-correction.md`](2026-09-10-k1-player-id-abi-correction.md) — K1 `GetPlayerCreatureId` ABI correction.
- [`2026-09-10-k1-server-object-identity.md`](2026-09-10-k1-server-object-identity.md) — K1 server-creature object identity.
- [`2026-09-15-k1-client-party-equipment-binding.md`](2026-09-15-k1-client-party-equipment-binding.md) — K1 client-party field binding for native equipment.
- [`2026-09-15-k1-cswscreature-inventory-binding.md`](2026-09-15-k1-cswscreature-inventory-binding.md) — K1 `CSWSCreature` inventory pointer binding.
- [`2026-09-15-k1-cswsitem-object-id-binding.md`](2026-09-15-k1-cswsitem-object-id-binding.md) — K1 `CSWSItem` object-ID field binding.
- [`2026-09-15-k1-cswsitem-possessor-binding.md`](2026-09-15-k1-cswsitem-possessor-binding.md) — K1 `CSWSItem` possessor field binding.

## Endar Spire Routes, Doors & Active Module Divergences (11)

- [`2026-09-10-k1-end-m01aa-door05-route.md`](2026-09-10-k1-end-m01aa-door05-route.md) — K1 Endar Spire route from `end_door05`.
- [`2026-09-10-k1-end-m01aa-door16-route.md`](2026-09-10-k1-end-m01aa-door16-route.md) — K1 Endar Spire route from `end_door16`.
- [`2026-09-10-k1-end-m01aa-room5-cutscene.md`](2026-09-10-k1-end-m01aa-room5-cutscene.md) — K1 Endar Spire room-five cutscene and combat checkpoint.
- [`2026-09-11-k1-end-m01aa-bridge-seal-live.md`](2026-09-11-k1-end-m01aa-bridge-seal-live.md) — K1 Endar Spire bridge seal: live authored-combat receipt.
- [`2026-09-11-k1-end-m01aa-door08-live-open.md`](2026-09-11-k1-end-m01aa-door08-live-open.md) — K1 Endar Spire `end_door08`: live authored open receipt.
- [`2026-09-15-k1-bridge-replay-active-mod-correction.md`](2026-09-15-k1-bridge-replay-active-mod-correction.md) — K1 bridge replay: contradiction and active MOD divergence.
- [`2026-09-15-k1-door-security-native-action.md`](2026-09-15-k1-door-security-native-action.md) — K1 door Security action: retail client-to-server path.
- [`2026-09-15-k1-door06-active-resource-correction.md`](2026-09-15-k1-door06-active-resource-correction.md) — K1 room-five gate: active resource correction.
- [`2026-09-15-k1-door15-active-mod-correction.md`](2026-09-15-k1-door15-active-mod-correction.md) — K1 `door15`: active MOD default differs from the loaded fixture.
- [`2026-09-15-k1-retail-linked-door-transition.md`](2026-09-15-k1-retail-linked-door-transition.md) — K1 GOG retail door opening and linked-module transition.
- [`2026-09-15-k1-starboard-hybrid-frontier-correction.md`](2026-09-15-k1-starboard-hybrid-frontier-correction.md) — K1 Starboard: corrected identity witness and retail door-use success.

## Placeables, Combat Input, UI Modals & Movement (8)

- [`2026-09-15-k1-endar-locker-inventory-disturbance-transition.md`](2026-09-15-k1-endar-locker-inventory-disturbance-transition.md) — K1 Endar `end_locker01`: use is not the authored quest transition.
- [`2026-09-15-k1-gog-messagebox-native-ok.md`](2026-09-15-k1-gog-messagebox-native-ok.md) — K1 GOG messagebox: native OK event.
- [`2026-09-15-k1-k2-placeable-routine-map-correction.md`](2026-09-15-k1-k2-placeable-routine-map-correction.md) — K1/K2 placeable routine-map correction.
- [`2026-09-15-k1-placeable-use-and-mislabeled-routines.md`](2026-09-15-k1-placeable-use-and-mislabeled-routines.md) — K1 Steam-unpacked placeable use: interaction queue and routine-ID correction.
- [`2026-09-15-k1-retail-client-combat-input.md`](2026-09-15-k1-retail-client-combat-input.md) — K1 GOG retail client combat input without harness NWScript dispatch.
- [`2026-09-15-k1-status-summary-native-acknowledgement.md`](2026-09-15-k1-status-summary-native-acknowledgement.md) — K1 status-summary native acknowledgement.
- [`2026-09-15-k1-steam-unpacked-force-move-probe.md`](2026-09-15-k1-steam-unpacked-force-move-probe.md) — K1 Steam-unpacked Endar movement: ordinary versus force-mode probe.
- [`2026-09-15-k1-steam-unpacked-post-trask-tutorial-modal.md`](2026-09-15-k1-steam-unpacked-post-trask-tutorial-modal.md) — K1 Steam-unpacked post-Trask tutorial modal.

## Runtime Faults, Toolchain Fingerprinting & Corpus Sync (6)

- [`2026-09-10-kotorphasor-ghidra-sync-policy.md`](2026-09-10-kotorphasor-ghidra-sync-policy.md) — KotorPhasor authoritative Ghidra synchronization rule.
- [`2026-09-10-kotorphasor-harness-re-sync.md`](2026-09-10-kotorphasor-harness-re-sync.md) — KotorPhasor harness RE curation and Odyssey sync receipt.
- [`2026-09-14-k1-gog-staged-data-startup-fault.md`](2026-09-14-k1-gog-staged-data-startup-fault.md) — K1 GOG staged startup: incomplete data tree fault and repair receipt.
- [`2026-09-15-k1-vm-dispatch-null-table.md`](2026-09-15-k1-vm-dispatch-null-table.md) — K1 GOG harness VM dispatch faults: confirmed boundary and remaining cause.
- [`2026-11-06-msvc-toolchain-fingerprint.md`](2026-11-06-msvc-toolchain-fingerprint.md) — MSVC toolchain fingerprint: KOTOR Windows images vs the warehouse compiler.
- [`kotorphasor-findings.md`](kotorphasor-findings.md) — Findings contributed by KotorPhasor (headless-harness K1/K2 function and field bindings).

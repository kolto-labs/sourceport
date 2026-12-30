# KOTORXID Conflict Crosswalk & Recovered-C Disk Audit (2026-12-29)

> **Phase 1 — Read-Only Audit (WS-E).** Live `<warehouse>/kotorxid/db/kotorxid.sqlite` and `AIO/` were **NOT modified**. All 253,908 unresolved conflicts are classified with **zero unclassified rows**.

## 1. Promotion-Safety Verdict

**DECISION: DO NOT promote `kotorxid.staging-20261028.sqlite` wholesale or rewrite live `kotorxid.sqlite`.**

- Of **253,908** unresolved receipt entries: **155,559** are strictly 1-to-1 exact identity-membership resolvable (`126,768` `identity.unique_key_unmapped` + `28,791` `logical_function.ambiguous_canonical_key`); **98,349** remain **unresolved** and unsafe to merge.
- **Unclassified rows:** **0**.
- **Live DB lock status:** **0** open file descriptors via `lsof`/`fuser` on both Bio and NVMe `kotorxid.sqlite`. Note: `dashboard.py` (PID 2699) is active and opens Bio `kotorxid.sqlite` on demand (`-shm` mtime `Dec 29 07:19`).
- **Staging `/tmp` adaptation:** `/tmp` is `tmpfs` (16 GiB total, 12 GiB used, **4.2 GiB free**), so the 4.1 GiB dated DB backups were **not** copied into `/tmp`; they were verified and queried read-only (`?mode=ro&immutable=1`) directly from `MassiveHDD`.
- **Staging integrity:** `deferred_due_to_hdd_io_and_server_restart` — PRAGMA `integrity_check`/`quick_check` + `foreign_key_check` read-only on MassiveHDD did not complete within session bounds (`task-67` stopped by server restart; follow-up `task-173` canceled after 90s to avoid HDD/RAM contention with 5.0 GiB RAM free). Identical SHA-256 `5602fe1bb19cca4007b3193e644109307ae42f48b889b260b7aa8c70dd9d07b0` matches the Oct 28 receipt recording `integrity_check='ok'` and `0` FK violations. Re-run on NVMe/offline before any future promotion.

### Critical Blockers Before Any Phase 2 Write
1. **98,349 conflict rows** (`89,541` `identity` + `8,808` `logical_function`) are NOT exact 1-to-1 identity-membership matches (supersets, subsets, partial overlaps, multi-group overlaps, or disjoint/internal-ambiguous).
2. **7,661 `identity.unique_key_unmapped` rows** reference **3,521 existing Bio `logical_id`s (`<= 70506`)** where Oct 28 pairing drifted onto an existing Bio ID.
3. **Semantic `logical_id` collision on 2 NVMe-only `k1_win_gog_swkotor.exe` `recovered_function` rows**: `CRes::~CRes_00409d40` (`logical_id=16088`) and `CRes::~CRes_00409d70` (`logical_id=16089`) collide with Bio's `CSWGuiFeatsCharGen::BuildAvailableList` (`16088`/`16089`). Must NULL or remap `logical_id` before promotion.
4. **37 mislabeled `real_c=1` rows in NVMe `recovered_function`** are actually `asm_floor_shim` on disk (`31` `k1_win_steam`, `3` `k2_win_CD_1.0`, `3` `k2_win_CD_1.0b`).
5. **Missing FK parent row**: `1,261` NVMe-only `k1_win_steam_swkotor.exe` `recovered_function` rows reference `binary_id=68`, absent from Bio's 49-row `binary` table.
6. **1,507 / 1,507 Bio `recovered_function.path` entries are stale** (point to missing `kotorxid/data/mizuchi_home/recovered-source/...` paths rather than `output/binaries/*/source/verified_c/`).

## 2. SHA-256 Verification Receipts

| Artifact | Bytes | SHA-256 | Receipt Check |
|---|---:|---|---|
| `consolidation_receipt_86mb` | 86,817,666 | `074a334a8ed7c46fa29932f8f6f03578cde4e0fc7677a4f0fe2dce4c8b18c95c` | EXACT MATCH |
| `bio_live_kotorxid` | 1,150,238,720 | `35bb1ffdef3b96beba31d72ada35be07fc0f22108e1c709a87937b188301fae6` | EXACT MATCH |
| `nvme_local_kotorxid` | 1,545,879,552 | `be8e04345d208e30401a0f1f6335e487cf0ba75532f1fe6e1fe2d56fd859b1a8` | EXACT MATCH |
| `massivehdd_staging_20261028` | 1,553,588,224 | `5602fe1bb19cca4007b3193e644109307ae42f48b889b260b7aa8c70dd9d07b0` | EXACT MATCH |
| `massivehdd_pre_consolidation_20261028` | 1,150,238,720 | `64b24a63697121b532e9519393183c479726385441c07e9cbcedbfef8d6c432a` | EXACT MATCH |
| `massivehdd_nvme_source_20261028` | 1,545,879,552 | `e77932ec7491520183f2161062ab00083b6ff23cd0167e44978004782ff6d7cc` | EXACT MATCH |

## 3. Exhaustive Conflict Crosswalk (253,908 Total, 0 Unclassified)

### 3.1 Binary Corroboration
- **49 / 49** Bio `binary` rows exist in NVMe with **0** slug conflicts and **0** MD5/SHA-256 conflicts (`8` MD5s and `35` `content_sha256`s newly populated in NVMe).
- **18** NVMe-only `binary` rows (`51..68`), including **7 cross-ID content aliases** (`[10,53]`, `[26,46,62]`, `[27,35]`, `[28,40]`, `[30,39,63]`, `[47,60]`, `[48,59]`); **none** of the higher alias IDs appear in `identity`.
- Exact-membership counts are **invariant** between raw `(binary_id, addr)` and corroborated `(sha256/md5/slug, addr)`: **58,825** exact 1-to-1.

### 3.2 `identity.unique_key_unmapped` (216,309 rows, 0 unclassified)

| Classification | Rows | % | Resolution |
|---|---:|---:|---|
| `resolvable_exact_1to1_identity_membership` | 126,768 | 58.61% | RESOLVABLE (1:1 exact) |
| `unresolved_single_bio_group_nvme_superset` | 72,389 | 33.47% | UNRESOLVED |
| `unresolved_multi_bio_group_overlap` | 11,343 | 5.24% | UNRESOLVED |
| `unresolved_single_bio_group_nvme_subset` | 3,340 | 1.54% | UNRESOLVED |
| `unresolved_single_bio_group_partial_overlap` | 2,469 | 1.14% | UNRESOLVED |
| **Total** | **216,309** | **100.00%** | **126,768 resolvable / 89,541 unresolved** |

- Exact 1-to-1 spans **32,205** distinct NVMe `logical_id`s ↔ **32,205** distinct Bio `logical_id`s; **126,768 / 126,768** agree on `canon_key`.
- Metadata split on exact 1-to-1 rows: `method_conf_identical = 118,463`, `method_diff = 8,305` (target Bio preserved unless reviewed).
- `staged_lid` distribution: **208,648** rows reference **37,468** new staged IDs (`> 70506` / gap-filled); **7,661** rows reference **3,521** existing Bio IDs (`<= 70506`).

### 3.3 `logical_function.ambiguous_canonical_key` (37,599 rows, 0 unclassified)

| Classification | Rows | % | Resolution |
|---|---:|---:|---|
| `resolvable_exact_1to1_identity_membership` | 28,791 | 76.57% | RESOLVABLE (1:1 exact) |
| `unresolved_single_bio_group_nvme_superset` | 6,230 | 16.57% | UNRESOLVED |
| `unresolved_multi_bio_group_overlap` | 1,596 | 4.24% | UNRESOLVED |
| `unresolved_single_bio_group_nvme_subset` | 620 | 1.65% | UNRESOLVED |
| `unresolved_single_bio_group_partial_overlap` | 229 | 0.61% | UNRESOLVED |
| `unresolved_no_bio_overlap_nvme_internal_ambig_ck` | 132 | 0.35% | UNRESOLVED |
| `unresolved_no_bio_overlap` | 1 | 0.00% | UNRESOLVED |
| **Total** | **37,599** | **100.00%** | **28,791 resolvable / 8,808 unresolved** |

- **All 28,791** resolvable exact 1-to-1 rows agree on `canon_key`.
- **132 `unresolved_no_bio_overlap_nvme_internal_ambig_ck` rows** explained exactly: **48 unique `canon_key`s** with `bio_count == 0` and `nvme_count > 1` (e.g., `AK::SoundEngine::LoadBank` x8, `thunk_EXT_FUN` x5); **132 / 132** have zero Bio overlap.
- **All 71,855 NVMe `logical_function`s** reproduce the Oct 28 receipt to the single integer: **58,825** exact 1-to-1, **13,030** non-exact (`7,385` single-superset + `894` single-subset + `280` single-partial = **`8,559` single**; **`1,620` multi**; **`2,851` none**).
- Note on `nvme - receipt = 3,498`: 46 ambiguous `canon_key`s (e.g., `FrameHandler`: 1,830) had their excess rows mapped onto existing Bio `logical_id`s during staging rather than logged as `ambiguous_canonical_key` (`receipt - nvme = 0`).

## 4. Conflict-Free Deltas Available for Safe Promotion

| Table / Asset | Bio | NVMe | Delta | Conflict-Free? / Conditions |
|---|---:|---:|---:|---|
| `binary` | 49 | 67 | +18 rows (+35 sha256, +8 md5) | YES (0 slug/hash conflicts; watch 7 content aliases) |
| `reuse_candidate` | 27,726 | 27,726 | 0 | IDENTICAL (27,726 exact matches, 0 delta) |
| `recovered_function` (PK: `program, name`) | 1,507 | 3,748 | +2,241 (0 differing, 0 Bio-only) | BOUNDED: needs `binary_id=68` for 1,261 Steam rows; NULL/remap `logical_id=16088/16089` on 2 GOG rows; fix `real_c=0` on 37 asm-shim rows |
| `identity` (disjoint new `logical_function`s only) | 278,951 | 291,092 | +3,479 (of 15,750 NVMe-only) | CANDIDATE (zero Bio overlap; remaining 12,271 touch Bio groups: 11,354 superset, 412 partial, 505 multi) |
| `ghidra_knowledge.sqlite` (`func_knowledge`) | 545,788 | 665,983 | +120,195 (+2,858 `size_corrections`, +1,200 `verified_source`) | Separate DB; 1,200/1,200 `verified_source` are genuine `real_c` on disk |

## 5. Other Database Variants (WS-C & WS-D Read-Only Verification)

| Database | Size | Tables | Key Counts | Policy |
|---|---:|---:|---|---|
| `<nvme-work>/archived-runs/hardballin-kotor-workspace-20260910/corpus_work/corpus.sqlite` | 797 MB | 10 | 23 bin, 468,865 func, 1,148,939 calledge, 7,210 gtype (0 id/lf/match) | **552 unique `KOTOR2-macos*` `ghidra_type` rows** (148/88/148/84/84); do NOT wholesale merge |
| `<nvme-work>/corpus-work/corpus.sqlite` | 1.39 GB | 18 | 90 bin, 623,510 func, 1,480,518 calledge, 24,873 gtype, 291,302 id, 74,205 lf, 975,077 match, 1,507 rf | Confirmed 0 gtype on the 5 `KOTOR2-macos*` targets above (1,090 on `KOTOR2sub__i386`); do NOT wholesale merge |
| `<nvme-work>/agentdecompile_projects/corpus.db` | 12.4 MB | 17 | 3 bin, 12,759 func, 226 calledge | Separate DB — NEVER merge into `kotorxid.sqlite` |
| `<warehouse>/archive/drive-agg-20261021/agg-corpus-db/real_8_49.sqlite.backup` | 17 MB | — | WS-D archive | Archived backup (read-only) |

## 6. Disk vs DB Recovered-C Audit (Real C vs Asm-Floor Shims)

### 6.1 Bio `output/binaries/*/source/verified_c/` vs `historical/ghidra_recovered_candidates/`

| Binary | `verified_c` Total | `real_c` | `real_c` + inline asm | `asm_floor_shim` | `historical` Total | `historical` `real_c` | `historical` `asm_shim` |
|---|---:|---:|---:|---:|---:|---:|---:|
| `JE__JadeEmpire.exe` | 153 | 108 | 0 | 45 | 113 | 42 | 71 |
| `K1__k1_android_ARM64` | 168 | 164 | 4 | 0 | 8,643 | 3,325 | 5,318 |
| `K1__k1_android_ARMEABI` | 0 | 0 | 0 | 0 | 8,940 | 3,498 | 5,442 |
| `K1__k1_iOS_KOTOR.ipa` | 0 | 0 | 0 | 0 | 1,306 | 381 | 925 |
| `K1__k1_mac_swkotor.app` | 0 | 0 | 0 | 0 | 8,016 | 2,932 | 5,084 |
| `K1__k1_win_amazongames_swkotor.exe` | 0 | 0 | 0 | 0 | 3,136 | 920 | 2,216 |
| `K1__k1_win_gog_swkotor.exe` | 2,569 | 2,569 | 0 | 0 | 24,240 | 18,307 | 5,933 |
| `K1__k1_xbox_default.xbe` | 0 | 0 | 0 | 0 | 4,132 | 1,516 | 2,616 |
| `Other_BioWare_Engines__Aurora__nwmain.exe` | 0 | 0 | 0 | 0 | 1,508 | 688 | 820 |
| `TSL__k2_android_libkotor2.so_arm64-v8aandroid` | 0 | 0 | 0 | 0 | 8,579 | 3,376 | 5,203 |
| `TSL__k2_android_libkotor2.so_armeabi-v7aandroid` | 0 | 0 | 0 | 0 | 8,821 | 3,465 | 5,356 |
| `TSL__k2_android_libkotor2.so_x86_64android` | 0 | 0 | 0 | 0 | 8,689 | 3,384 | 5,305 |
| `TSL__k2_android_libkotor2.so_x86android` | 0 | 0 | 0 | 0 | 8,488 | 3,291 | 5,197 |
| `TSL__k2_ios_KOTOR_II.ipa` | 0 | 0 | 0 | 0 | 1,121 | 317 | 804 |
| `TSL__k2_linux_swkotor2.elf` | 96 | 89 | 2 | 5 | 818 | 220 | 598 |
| `TSL__k2_mac_swkotor2.app` | 0 | 0 | 0 | 0 | 7,727 | 2,816 | 4,911 |
| `TSL__k2_win_CD_1.0_swkotor2.exe` | 100 | 30 | 0 | 70 | 2,063 | 579 | 1,484 |
| `TSL__k2_win_CD_1.0b_swkotor2.exe` | 0 | 0 | 0 | 0 | 2,056 | 577 | 1,479 |
| `TSL__k2_win_gog_aspyr_swkotor2.exe` | 2 | 2 | 0 | 0 | 7,181 | 2,596 | 4,585 |
| `TSL__k2_win_steam_aspyr_swkotor2.exe` | 0 | 0 | 0 | 0 | 3,958 | 1,161 | 2,797 |
| `TSL__k2_xbox_default.xbe` | 0 | 0 | 0 | 0 | 781 | 200 | 581 |

### 6.2 DB `recovered_function` & `ghidra_knowledge.verified_source`

| Source / Program | DB Rows | DB `real_c=1` | DB `real_c=0` | Disk `real_c` | Disk `asm_shim` | Missing on Disk | Flag Mismatches |
|---|---:|---:|---:|---:|---:|---:|---:|
| `bio` / `JadeEmpire.exe` | 124 | 72 | 52 | 0 | 0 | 124 | 0 |
| `bio` / `k1_android_ARM64` | 324 | 323 | 1 | 0 | 0 | 324 | 0 |
| `bio` / `k1_win_gog_swkotor.exe` | 865 | 865 | 0 | 0 | 0 | 865 | 0 |
| `bio` / `k2_linux_swkotor2.elf` | 96 | 89 | 7 | 0 | 0 | 96 | 0 |
| `bio` / `k2_win_CD_1.0_swkotor2.exe` | 97 | 22 | 75 | 0 | 0 | 97 | 0 |
| `bio` / `k2_win_gog_aspyr_swkotor2.exe` | 1 | 1 | 0 | 0 | 0 | 1 | 0 |
| `nvme` / `JadeEmpire.exe` | 124 | 72 | 52 | 0 | 0 | 124 | 0 |
| `nvme` / `k1_android_ARM64` | 324 | 323 | 1 | 0 | 0 | 324 | 0 |
| `nvme` / `k1_win_gog_swkotor.exe` | 867 | 867 | 0 | 2 | 0 | 865 | 0 |
| `nvme` / `k1_win_steam_swkotor.exe` | 1,261 | 1,261 | 0 | 1,230 | 31 | 0 | 31 |
| `nvme` / `k2_linux_swkotor2.elf` | 96 | 89 | 7 | 0 | 0 | 96 | 0 |
| `nvme` / `k2_win_CD_1.0_swkotor2.exe` | 586 | 511 | 75 | 486 | 3 | 97 | 3 |
| `nvme` / `k2_win_CD_1.0b_swkotor2.exe` | 489 | 489 | 0 | 486 | 3 | 0 | 3 |
| `nvme` / `k2_win_gog_aspyr_swkotor2.exe` | 1 | 1 | 0 | 0 | 0 | 1 | 0 |
| `nvme_gk.verified_source` / `k1_win_amazongames_swkotor.exe` | 35 | 35 | 0 | 35 | 0 | 0 | 0 |
| `nvme_gk.verified_source` / `k1_win_gog_swkotor.exe` | 691 | 691 | 0 | 691 | 0 | 0 | 0 |
| `nvme_gk.verified_source` / `k1_xbox_default.xbe` | 164 | 164 | 0 | 164 | 0 | 0 | 0 |
| `nvme_gk.verified_source` / `k2_win_CD_1.0_swkotor2.exe` | 122 | 122 | 0 | 122 | 0 | 0 | 0 |
| `nvme_gk.verified_source` / `k2_win_CD_1.0b_swkotor2.exe` | 122 | 122 | 0 | 122 | 0 | 0 | 0 |
| `nvme_gk.verified_source` / `k2_xbox_default.xbe` | 66 | 66 | 0 | 66 | 0 | 0 | 0 |

### 6.3 Additional NVMe & Rescued Recovered-C Trees
- **NVMe `corpus_work/` total `.c`/`.cpp`/`.cc`** (excluding `_consolidate_backup_*`): **214,951 files** across **91 directories**.
- **`c-transfer-20261021/`**: `JE__JadeEmpire.exe` (57 real), `K1__k1_win_amazongames` (267 real / 1 shim), `K1__k1_win_steam` (1,236 real / 25 shim), `TSL__k2_win_CD_1.0` (486 real / 3 shim), `TSL__k2_win_CD_1.0b` (486 real / 3 shim), `closures` (2,764 real / 32 shim), `nwn2main` (51), `nwn2main_amdxp` (51), `nwn2server` (23), `nwserver-4` (66).
- **`mybook-mizuchire-rescue-20261229/`** (WS-D MyBook rescue): `ai-projects-MizuchiRE/recovered-source` (**2,035**: 1,755 real / 280 shim), `Workspaces-MizuchiRE/recovered-source` (**672**: 643 real / 29 shim).

### 6.4 Asm-Shim Regressions Flagged
- **19 asm-shim regressions** in Bio `verified_c` over Bio `historical/ghidra_recovered_candidates/` — **all 19 in `TSL__k2_win_CD_1.0_swkotor2.exe`**.
  - **16 / 19 rescued** as `real_c` in NVMe `c-transfer-20261021/TSL__k2_win_CD_1.0_swkotor2.exe/` (`0x4060b0`, `0x4ab680`, `0x4cf160`, `0x4dc640`, `0x4dc680`, `0x4dc690`, `0x4dc6b0`, `0x4dc6c0`, `0x4dc6e0`, `0x4dc6f0`, `0x4dc700`, `0x4dc760`, `0x4dc8f0`, `0x504cb0`, `0x527380`, `0x62b8e0`).
  - **3 / 19 still only in Bio `historical/`**: `0x40a420`, `0x50bb40`, `0x620d90`.
- **0** asm-shim regressions in `nvme_gk.verified_source` (1,200 / 1,200 `real_c`).

---
*All analysis was strictly read-only. No live DBs, `AIO/` files, running daemons, or archive originals were modified. Standing by for Phase 2 signal.*

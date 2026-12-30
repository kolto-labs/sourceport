# Canonical binary representation catalog

This is the single index for every binary in `scripts/programs.txt`. It links the existing
authoritative representations without copying generated source trees. A `byte-exact` entry
means an emitted machine-code representation was verified; it does **not** mean readable C/C++
was recovered. Readable-C counts come only from the `real_c` recovery ledger.

- Canonical programs: **24**
- Programs with recorded byte-exact representation: **22**
- DRM-deferred ciphertext programs: **2**
- Ledgered readable-C recovery records: **1372**

| Program | Architecture | Status | Byte exact | Readable C | Raw image |
|---|---|---|---:|---:|---:|
| `/JE/JadeEmpire.exe` | x86/32 | `byte_exact_representation_available` | yes | 72 | yes |
| `/K1/k1_android_ARM64` | AARCH64/64 | `byte_exact_representation_available` | yes | 323 | yes |
| `/K1/k1_android_ARMEABI` | ARM/32 | `byte_exact_representation_available` | yes | 0 | yes |
| `/K1/k1_iOS_KOTOR.ipa` | AARCH64/64 | `byte_exact_representation_available` | yes | 0 | yes |
| `/K1/k1_mac_swkotor.app` | x86/32 | `byte_exact_representation_available` | yes | 0 | yes |
| `/K1/k1_win_amazongames_swkotor.exe` | x86/32 | `byte_exact_representation_available` | yes | 0 | yes |
| `/K1/k1_win_gog_swkotor.exe` | x86/32 | `byte_exact_representation_available` | yes | 865 | yes |
| `/K1/k1_win_gog_swkotor.exe.keep` | unknown | `byte_exact_representation_metadata_missing` | yes | 0 | no |
| `/K1/k1_xbox_default.xbe` | x86/32 | `byte_exact_representation_available` | yes | 0 | no |
| `/Other BioWare Engines/Aurora/nwmain.exe` | x86/64 | `byte_exact_representation_available` | yes | 0 | yes |
| `/Other BioWare Engines/Eclipse/DragonAge2.exe` | x86/32 | `deferred_drm_ciphertext` | no | 0 | yes |
| `/Other BioWare Engines/Eclipse/daorigins.exe` | x86/32 | `deferred_drm_ciphertext` | no | 0 | yes |
| `/TSL/k2_android_libkotor2.so_arm64-v8aandroid` | AARCH64/64 | `byte_exact_representation_available` | yes | 0 | yes |
| `/TSL/k2_android_libkotor2.so_armeabi-v7aandroid` | ARM/32 | `byte_exact_representation_available` | yes | 0 | yes |
| `/TSL/k2_android_libkotor2.so_x86_64android` | x86/64 | `byte_exact_representation_available` | yes | 0 | yes |
| `/TSL/k2_android_libkotor2.so_x86android` | x86/32 | `byte_exact_representation_available` | yes | 0 | yes |
| `/TSL/k2_ios_KOTOR_II.ipa` | AARCH64/64 | `byte_exact_representation_available` | yes | 0 | yes |
| `/TSL/k2_linux_swkotor2.elf` | x86/32 | `byte_exact_representation_available` | yes | 89 | yes |
| `/TSL/k2_mac_swkotor2.app` | x86/32 | `byte_exact_representation_available` | yes | 0 | yes |
| `/TSL/k2_win_CD_1.0_swkotor2.exe` | x86/32 | `byte_exact_representation_available` | yes | 22 | yes |
| `/TSL/k2_win_CD_1.0b_swkotor2.exe` | x86/32 | `byte_exact_representation_available` | yes | 0 | yes |
| `/TSL/k2_win_gog_aspyr_swkotor2.exe` | x86/32 | `byte_exact_representation_available` | yes | 1 | yes |
| `/TSL/k2_win_steam_aspyr_swkotor2.exe` | x86/32 | `byte_exact_representation_available` | yes | 0 | yes |
| `/TSL/k2_xbox_default.xbe` | x86/32 | `byte_exact_representation_available` | yes | 0 | no |

## Claim vocabulary

- **Ghidra metadata**: functions, symbols, signatures, and analysis facts are present in the SQLite corpus.
- **Raw image / function bytes**: an input image or extracted byte stream is locally available.
- **Byte-exact representation**: the emitter’s recorded comparison covered every emitted function for that binary.
- **Buildable byte project**: `output/kotor_reconstructed/` has generated assembler translation units; it is not readable decompilation.
- **Readable recovery**: only `recovered_function.real_c=1`, independently ledgered; no assembly shim is counted here.

The JSON companion, `output/corpus_catalog.json`, carries the exact paths, per-binary coverage record, provenance fields, and non-canonical side imports.

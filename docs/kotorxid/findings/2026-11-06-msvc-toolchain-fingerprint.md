# MSVC toolchain fingerprint: KOTOR Windows images vs the warehouse compiler

Date: 2026-11-06. Method: PE optional-header linker field, Rich header (DanS/Rich block, XOR-decoded), import table and CRT marker strings, read straight from `kotorxid/output/binaries/<SLUG>/artifacts/raw_image`. Raw product-id/build numbers are the evidence; the product names beside them come from the public comp_id tables and are reference only.

## Result

| Image | PE timestamp | Linker field | Dominant Rich entries (prodid build count) | Toolchain |
| --- | --- | --- | --- | --- |
| K1 GoG swkotor.exe (sha256 9c10e045…) | 2004-02-12 | 7.00 | 0x1d/9466 x328 (C++), 0x1c/9466 x166 (C), 0x40/9466 x41 (masm), 0x3d/9466 (link), 0x45/9466 (cvtres) | **VC 7.0, build 9466 = Visual Studio .NET 2002** |
| K1 Steam swkotor.exe (0290889e…) | 2004-02-12 | 7.00 | Rich header stripped | same build as GoG by timestamp and linker field (inferred) |
| K2 CD 1.0 swkotor2.exe (92d78006…) | 2005-01-16 | 7.00 | 0x1d/9466 x326, 0x1c/9466 x167, 0x40/9466 x43, 0x3d/9466, 0x45/9466 | **VC 7.0, build 9466 = VS .NET 2002** |
| K2 CD 1.0b swkotor2.exe (0912d194…) | 2005-01-16 | 7.00 | identical Rich block to 1.0 (same key 0x4c7e7067) | VC 7.0 build 9466; 1.0b is a patched image of the same link |
| K2 Steam Aspyr (6a522e71…) | 2015-09-23 | 9.00 | 0x84/30729 x382, 0x83/30729 x189, 0x95/30729 x60, 0x91/30729 (link), 0x7b/50727 x21 (VS2005 implibs) | **VC 9.0 build 30729 = VS2008 SP1** |
| K2 GoG Aspyr (777bee23…) | 2021-09-09 | 9.00 | same family as Steam, no steam_api import | VS2008 SP1 |
| K1 Amazon Aspyr (0b6a2a7f…) | 2023-10-18 | 14.29 | 0x105/30795 x198, 0x105/30152 x310, 0x105/30034 x48 (Utc1900 C++), 0xff/30152 (link) | **VC 14.29 = VS2019 v142 toolset**, objects from three 14.2x builds |

Secondary Rich entries in the 2004/2005 images: Implib710 build 3077 (x2 to x4) and Implib700 build 9210 (x19 to x21) are import libraries (Miles, Bink, DirectInput, Platform SDK) built with VS2003 and an earlier VS.NET 2002 drop; Linker600 build 8447 (x3, K1 only) is three VC6 SP5-era objects, most likely a vendor static lib. None of these are BioWare/Obsidian code.

CRT: no MSVCR70/71 import and the R60xx runtime strings are embedded, so the 2004/2005 images link the CRT statically (`/MT`). The Aspyr images do the same with their respective CRTs.

## The mismatch

`kotorxid/wine_vc71/drive_c/Program Files/Microsoft Visual C++ Toolkit 2003/bin/cl.exe` is **13.10.3077** (version resource FileVersion 13.10.307x, Rich Linker710/Utc1310 build 3077). The shipped K1/K2 PC binaries were compiled with **13.00.9466**. VC 7.1 is a different optimizer and code generator from VC 7.0 (different inlining heuristics, register allocation and prologue idioms), so byte-exact rebuilds of 2004/2005 functions through this prefix will fail on codegen even when the source is right. No VS .NET 2002 compiler was found anywhere under the wine prefix.

## What this means for the plan

1. For byte-matching the original PC images, the matching toolchain is `cl.exe 13.00.9466` + `link.exe 7.00.9466` (VS .NET 2002), `/MT`, release optimization. The Toolkit 2003 prefix is only valid for "compiles and links" tiers, not for local or linked match claims.
2. For the Aspyr K2 images the matching toolchain is VS2008 SP1 (`cl 15.00.30729`); for Aspyr K1 (Amazon) it is VS2019 16.11 (`cl 19.29.30xxx`), with at least three distinct 14.29 builds contributing objects.
3. kotor-sourceport does not target MSVC at all: its byte-matching target is the Android `libKOTOR.so`, built with NDK r21d (clang 9.0.8, API 23, arm64-v8a, `tools/cc.sh`). Its VS2022 and clang-cl presets are only for building the modern Windows port. Nothing in that repo needs an MSVC fingerprint.

## Not verified here

- Optimization level and exact `/O` flags of the 2004/2005 builds (requires compiling known functions with 13.00.9466 and diffing).
- Whether the K1 Steam image is byte-identical in `.text` to GoG apart from the stripped Rich block (section virtual sizes differ: 0x33b1d0 vs 0x33c000).
- The identity of Rich prodid 0x103/0x101/0xfd in the Amazon image (not in the reference table used).

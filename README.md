# KotOR Sourceport - A *massive* and **ambitious** decomp project.

Byte-matching decompilation of the Android ports of the first and second Knights of the Unc Representative Democracy games.

Explore cross-build K1/K2 function identities, call graphs, and sourceport C++ mappings in the [**kotorxid Explorer**](https://kolto-labs.github.io/sourceport/) (metadata & legal provenance in [`data/kotorxid/README.md`](data/kotorxid/README.md); curated RE reports & findings in [`docs/kotorxid/README.md`](docs/kotorxid/README.md)).

## Platform Status

All platforms work with original assets, as well as the Android OBBs. The desktop builds find an installed Steam/GOG/disc copy on their own and share its saves (they can also take environment variables `K2_ASSET_DIR=<game folder>` / `K2_USER_DIR=<saves folder>`).

To play using the OBBs instead, set `K2_OBB_DIR=<folder with the OBBs>` (both games pick its own `main.*` / `patch.*` files by package name, so one folder can hold K1's and K2's), and run from a writable folder (or `K2_DATA_DIR=<dir>`) where the ini and saves will go. Android reads the OBBs from the usual `Android/obb/<package>/` folder, iOS from the app's Documents folder.

| Configuration | Graphics | Testing Status |
| --- | --- | --- |
| ARM64 Android | OpenGL ES 2.0 + gl4es | K2 has been tested with TSLRCM from start to credits. K1 has been completed through Dantooine. |
| 64-bit Windows (MinGW Cross) | OpenGL 2.1 (compatibility context) | Only basic manual tests performed. |
| 64-bit Windows (VS2022) | OpenGL 2.1 (compatibility context) | Automated map rotation burn-in tests with ASan; K1 has been completed through Dantooine, K2 has not been tested beyond early portions of Peragus, minigames, and some save load smell tests. |
| MacOS x86_64/AArch64 | OpenGL 2.1 (legacy context) | Primarily used for regression tests and 4K PC UI tests. |
| 64-bit Linux | OpenGL 2.1 (compatibility context) | Only basic tests performed. |
| ARM64 iOS | OpenGL ES 2.0 + gl4es | Only basic tests performed. |

### Original Assets

You can purchase the games from one of these links. You **must** own a valid license for the game you are compiling for, no assets are provided.

**K1**:
 - [Steam](https://store.steampowered.com/app/32370/STAR_WARS_Knights_of_the_Old_Republic/)
 - [GOG](https://www.gog.com/en/game/star_wars_knights_of_the_old_republic)
 - [Google Play](https://play.google.com/store/apps/details?id=com.aspyr.swkotor)

**K2**:
 - [Steam](https://store.steampowered.com/app/208580/STAR_WARS_Knights_of_the_Old_Republic_II__The_Sith_Lords/)
 - [GOG](https://www.gog.com/en/game/star_wars_knights_of_the_old_republic_ii_the_sith_lords)
 - [Google Play](https://play.google.com/store/apps/details?id=com.aspyr.swkotorii)

The final binary requires one of the following:
 * an installed PC/Mac copy (Steam, GOG, disc). The desktop builds find it on their own, or take `K2_ASSET_DIR=<folder with chitin.key>`.
 * the Android OBB files: K2's `main.213.com.aspyr.swkotorii.obb` + `patch.14.com.aspyr.swkotorii.obb`, or K1's `main.53.com.aspyr.swkotor.obb` + `patch.53.com.aspyr.swkotor.obb`. These are required for the touch UI, and on Android and iOS. The desktop builds take the folder they are in as `K2_OBB_DIR=<folder>`.
 * K1's touch UI also needs the original K1 APK's `assets/iosdialog.otf`.

## K1/K2 interoperation

Both games build from the one `src/` tree, which is K2's engine. Wherever K1 differs (structs, signatures, whole function bodies, K1-only functions) the code branches on `#if KOTOR1`. 

For matching, `tools/cc.sh` with `EXTRA_CFLAGS=-DKOTOR1` builds the K1 objects with K1 CFLAGS and `tools/k1/k1match.py --all --build` scores them against `libKOTOR.so`.

## Restored Engine Features

Things the Android builds cut or never had, brought back from the PC, Xbox or Switch versions:

- **PC UI** (`K2P_UI=pc`): the PC layouts and art from the game archives instead of the touch re-layouts, the PC HUD with its menu bar and per-box arrows, the PC main menu with Quit, the PC conversation and computer screens, mouse hover, hardware `.cur` cursors and right-drag mouse look.
- **Xbox UI** (`K2P_UI=xbox`): the console HUD and action bar, the console Pazaak and swoop-upgrade screens and the console name keyboard. Some creative liberties were taken, such as saves still having named slots.
- **Controller rumble**: `rumble.2da` is loaded and drives SDL rumble or haptics (or the phone's vibrator on Android).
- **Framebuffer effects for K1**: the PC's Force Push / stealth distortion and Force Speed motion blur, all cut on the Android port.
- **Soft shadows** (both games): the PC's image-space soft-shadow pass, also cut on both Android ports.
- **Anti-aliasing**: uses SSAA, MSAA/other AA is not implemented currently.
- **Mobile optimizations**: Optimizations specific to the mobile ports (size-over-distance culls past 15m, dangly mesh physics removal, forced 720p, reduced particle birthrates, reduced draw distances and added fog) are behind ifdefs.
- **Display options**: Screen Resolution and a Fullscreen setting (native resolution, notch-aware on macOS) on the desktop.
- **K1 Achievements on Desktop**: Shows the Google Play/Game Center achievements on desktop K1 as a corner bark bubble.

New additions:

- **Controller options page**: button prompts (Automatic / Xbox / PlayStation / Switch / GameCube), Swap A/B and X/Y, Disable Right Stick Pitch (K2), Faster Movement (K1 Android's 1.3x run speed), and Achievements on/off (K1).
- **Text Size** (K2): 100%-250% for conversations, menus and the HUD text.
- **Steam integration**: finds Steam/GOG installs and shares their saves, uses K2's Steam Cloud saves folder, mounts K2 Steam Workshop mods, and reports K2 achievements to Steam (local achievements otherwise).
- **HUD scaling**: target reticles and area-map markers scale with the screen.

## Replaced Dependencies

- **FMOD** -> [miniaudio](https://github.com/mackron/miniaudio) 0.11.25 (Unlicense or MIT-0), behind the engine's FMOD API (`platforms/audio/`). Steam Audio is planned for occlusion/HRTF, not integrated yet.
- **RAD Bink** -> k2bink, a C99 port of [unbikit](https://github.com/blennies/unbikit) (MIT or Apache-2.0)
- **gles2-bc** -> [gl4es](https://github.com/ptitSeb/gl4es) (MIT) on Android and iOS; the desktops use OpenGL 2.1.
- **JNI stuff, Google Play, Firebase and Crashlytics** -> rewritten
- **Steamworks SDK** -> none: a `steam_api` library is used if one sits beside the game, otherwise the running Steam client's `steamclient` is loaded directly.

## Building

See [BUILDING.md](BUILDING.md)

## Contributing

The only contributions accepted are playtesting, issue submissions, and matching improvements; monetary contributions cannot be accepted.

## Progress

`python3 tools/progress.py`

```
engine          : 14,337 funcs / 5,009,668 bytes  (of 20,881/6,121,816 raw dynsym)
transcribed     : 13985 funcs / 4,960,084 bytes  (99.0102% of engine)
exact-matched   : 13983 funcs / 4,951,880 bytes  (98.8465% of engine)  <- COVERAGE
match rate      : 13983/13985 funcs (100.0%), 4,951,880/4,960,084 bytes (99.8%)  <- of what we transcribed
```

## Architecture & Cross-Build Graph

Cross-build KotOR I / KotOR II identity map (19 retail builds) connected to the `kolto-labs/sourceport` C++ engine architecture and `kotorxid` tooling. Click any engine or tooling node to open it on GitHub.

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {'background': '#fbfaf7', 'fontFamily': 'DejaVu Sans, sans-serif', 'fontSize': '11px', 'lineColor': '#475467', 'primaryColor': '#ffffff', 'primaryBorderColor': '#344054', 'primaryTextColor': '#101828', 'clusterBkg': '#f8fafc', 'clusterBorder': '#98a2b3'}}}%%
flowchart LR
  subgraph K1["K1 (7 retail builds)"]
    k1_win_gog["k1_win_gog_swkotor.exe<br/>24,242 functions · ref"]
    k1_win_amz["k1_win_amazongames_swkotor.exe<br/>30,101 functions"]
    k1_mac["k1_mac_swkotor.app<br/>27,602 functions"]
    k1_xbox["k1_xbox_default.xbe<br/>11,395 functions"]
    k1_ios["k1_iOS_KOTOR.ipa<br/>18,530 functions"]
    k1_arm32["k1_android_ARMEABI<br/>23,359 functions"]
    k1_arm64["k1_android_ARM64<br/>20,986 functions · libKOTOR.so"]
  end

  subgraph K2["K2 / TSL (12 retail builds)"]
    k2_win_cd10["k2_win_CD_1.0_swkotor2.exe<br/>22,502 functions"]
    k2_win_cd10b["k2_win_CD_1.0b_swkotor2.exe<br/>22,502 functions"]
    k2_win_gog["k2_win_gog_aspyr_swkotor2.exe<br/>26,975 functions"]
    k2_win_steam["k2_win_steam_aspyr_swkotor2.exe<br/>26,965 functions"]
    k2_linux["k2_linux_swkotor2.elf<br/>14,743 functions"]
    k2_mac["k2_mac_swkotor2.app<br/>15,639 functions"]
    k2_xbox["k2_xbox_default.xbe<br/>10,477 functions"]
    k2_ios["k2_ios_KOTOR_II.ipa<br/>23,014 functions"]
    k2_x86["k2_android_x86<br/>33,286 functions"]
    k2_x86_64["k2_android_x86_64<br/>38,676 functions"]
    k2_arm32["k2_android_armeabi-v7a<br/>40,736 functions"]
    k2_arm64["k2_android_arm64-v8a<br/>33,411 functions · libkotor2.so"]
  end

  subgraph SP["kolto-labs/sourceport C++ Engine & Tooling"]
    subgraph Startup["Startup and platform"]
      node_main["Main entry<br/>[main.cpp]"]
      node_app["App manager<br/>[appmanager.cpp]"]
    end

    subgraph Client["Client game core"]
      node_capp["Client game app<br/>[clientexoappinternal.cpp]"]
      node_ccreat["Creature objects<br/>[nwccreature.cpp]"]
      node_cmsg["Message handling<br/>[nwchandlemessage.cpp]"]
    end

    subgraph Server["Server game core"]
      node_score["Server game core<br/>[src/game/servercore]"]
      node_sai["Creature AI<br/>[nwscreatureai.cpp]"]
      node_sstats["Creature stats<br/>[nwscreaturestats.cpp]"]
      node_smsg["Player messages<br/>[nwssendplayermessage.cpp]"]
    end

    subgraph Libs["Engine libraries"]
      node_resman["Resource manager<br/>[exoresman.cpp]"]
      node_sound["Sound engine<br/>[exosoundinternal.cpp]"]
      node_ui["SWGui<br/>[swgui.cpp]"]
    end

    subgraph Aurora["Aurora renderer"]
      node_scene["Scene graph<br/>[aurscene.cpp]"]
      node_model["Model core<br/>[aurmodel.cpp]"]
      node_parse["Model parser<br/>[aurmodelparse.cpp]"]
      node_render["Model renderer<br/>[aurmodelrender.cpp]"]
      node_emit["Emitter system<br/>[auremitter.cpp]"]
      node_light["Light manager<br/>[aurlightmanager.cpp]"]
      node_gl["GL core<br/>[aurglcore.cpp]"]
    end

    subgraph Tooling["kotorxid Tooling & Explorer"]
      node_store["TSV store & joins<br/>[kotorxid_store.py]"]
      node_cli["CLI & exporter<br/>[kotorxid.py / export_kotorxid.py]"]
      node_site["Static Explorer<br/>[build_kotorxid_site.py / site/]"]
      node_match["Matcher & build<br/>[elfmatch.py / tubuild.py / match.py]"]
      node_fnidx["Function index<br/>[fnindex.py / docs/fnindex.tsv]"]
    end
  end

  archives[("Game data archives<br/>(user-supplied)")]
  legend["Legend: Blue bold = reference anchor (k1_win_gog) · Green dashed = retained BSim sample · Gray dashed = kotorxid matcher evidence · Solid = sourceport architecture"]

  %% Cross-build matcher & BSim edges (from decompilation-bsim-graph.dot, KotOR builds only)
  k1_win_gog -.->|"matcher auto/verify 2,570/637"| k1_win_amz
  k1_win_gog -.->|"BSim top1 135/176 (0.767)"| k1_mac
  k1_win_gog -.->|"BSim top1 236/267 (0.8839)"| k1_xbox
  k1_win_gog -.->|"matcher auto/verify 38/529"| k1_ios
  k1_win_gog -.->|"matcher auto/verify 1,583/1,563"| k1_arm32
  k1_win_gog -.->|"matcher auto/verify 663/1,100"| k1_arm64
  k1_win_gog -.->|"BSim top1 100/166 (0.6024)"| k2_win_gog

  %% K2 cross-build family links to Android ARM64 target
  k2_win_cd10 -.->|"kotorxid identity"| k2_arm64
  k2_win_cd10b -.->|"kotorxid identity"| k2_arm64
  k2_win_gog -.->|"matcher auto/verify 684/734"| k2_arm64
  k2_win_steam -.->|"kotorxid identity"| k2_arm64
  k2_linux -.->|"kotorxid identity"| k2_arm64
  k2_mac -.->|"kotorxid identity"| k2_arm64
  k2_xbox -.->|"kotorxid identity"| k2_arm64
  k2_ios -.->|"kotorxid identity"| k2_arm64
  k2_x86 -.->|"kotorxid identity"| k2_arm64
  k2_x86_64 -.->|"kotorxid identity"| k2_arm64
  k2_arm32 -.->|"kotorxid identity"| k2_arm64

  %% Android ARM64 targets -> sourceport matching & C++ engine
  k1_arm64 ==>|"ELF VA + 0x100000 · #if KOTOR1"| node_match
  k2_arm64 ==>|"ELF VA + 0x100000 · 99.999% matched"| node_match
  node_match --> node_fnidx
  node_fnidx --> node_store
  node_store --> node_cli
  node_store --> node_site
  node_fnidx --> node_main
  node_site -.->|"catalog + Pagefind"| node_capp

  %% Sourceport architecture (aligned with gitdiagram.com/kolto-labs/sourceport)
  node_main -->|"boot engine"| node_app
  node_app -->|"start client"| node_capp
  node_capp -->|"create creatures"| node_ccreat
  node_capp -->|"draw HUD"| node_ui
  node_capp -->|"play audio"| node_sound
  node_cmsg -->|"send player messages"| node_smsg
  node_sai -->|"read stats"| node_sstats
  node_sai -->|"spawn objects"| node_score
  node_scene -->|"load models"| node_model
  node_scene -->|"draw geometry"| node_render
  node_model -->|"parse model data"| node_parse
  node_render -->|"issue GL calls"| node_gl
  node_emit -->|"place emitters"| node_scene
  node_emit -.->|"light scene"| node_light
  node_resman -.->|"supply resources"| node_model
  archives -->|"provide archives"| node_resman

  %% Clickable GitHub links
  click node_main "https://github.com/kolto-labs/sourceport/blob/main/src/game/swmain/main.cpp"
  click node_app "https://github.com/kolto-labs/sourceport/blob/main/src/game/swmain/appmanager.cpp"
  click node_capp "https://github.com/kolto-labs/sourceport/blob/main/src/game/clientcore/clientexoappinternal.cpp"
  click node_ccreat "https://github.com/kolto-labs/sourceport/blob/main/src/game/clientcore/nwccreature.cpp"
  click node_cmsg "https://github.com/kolto-labs/sourceport/blob/main/src/game/clientcore/nwchandlemessage.cpp"
  click node_score "https://github.com/kolto-labs/sourceport/tree/main/src/game/servercore"
  click node_sai "https://github.com/kolto-labs/sourceport/blob/main/src/game/servercore/nwscreatureai.cpp"
  click node_sstats "https://github.com/kolto-labs/sourceport/blob/main/src/game/servercore/nwscreaturestats.cpp"
  click node_smsg "https://github.com/kolto-labs/sourceport/blob/main/src/game/servercore/nwssendplayermessage.cpp"
  click node_resman "https://github.com/kolto-labs/sourceport/blob/main/src/libsource/exoresman/exoresman.cpp"
  click node_sound "https://github.com/kolto-labs/sourceport/blob/main/src/libsource/exosound/exosoundinternal.cpp"
  click node_ui "https://github.com/kolto-labs/sourceport/blob/main/src/libsource/SWGui/swgui.cpp"
  click node_scene "https://github.com/kolto-labs/sourceport/blob/main/src/libsource/AURORA/aurscene.cpp"
  click node_model "https://github.com/kolto-labs/sourceport/blob/main/src/libsource/AURORA/aurmodel.cpp"
  click node_parse "https://github.com/kolto-labs/sourceport/blob/main/src/libsource/AURORA/aurmodelparse.cpp"
  click node_render "https://github.com/kolto-labs/sourceport/blob/main/src/libsource/AURORA/aurmodelrender.cpp"
  click node_emit "https://github.com/kolto-labs/sourceport/blob/main/src/libsource/AURORA/auremitter.cpp"
  click node_light "https://github.com/kolto-labs/sourceport/blob/main/src/libsource/AURORA/aurlightmanager.cpp"
  click node_gl "https://github.com/kolto-labs/sourceport/blob/main/src/libsource/AURORA/aurglcore.cpp"
  click node_store "https://github.com/kolto-labs/sourceport/blob/main/tools/kotorxid_store.py"
  click node_cli "https://github.com/kolto-labs/sourceport/blob/main/tools/kotorxid.py"
  click node_site "https://github.com/kolto-labs/sourceport/blob/main/tools/build_kotorxid_site.py"
  click node_match "https://github.com/kolto-labs/sourceport/blob/main/tools/elfmatch.py"
  click node_fnidx "https://github.com/kolto-labs/sourceport/blob/main/tools/fnindex.py"

  %% Styling matching decompilation-bsim-graph.dot palette
  classDef ref fill:#dbeafe,stroke:#1d4ed8,stroke-width:2px,color:#101828
  classDef build fill:#ffffff,stroke:#344054,stroke-width:1px,color:#101828
  classDef target fill:#eef2ff,stroke:#4338ca,stroke-width:2px,color:#101828
  classDef tool fill:#f8fafc,stroke:#334155,stroke-width:1.5px,color:#0f172a
  classDef note fill:#f8fafc,stroke:#475467,stroke-width:1px,color:#334155

  class k1_win_gog ref
  class k1_win_amz,k1_mac,k1_xbox,k1_ios,k1_arm32,k2_win_cd10,k2_win_cd10b,k2_win_gog,k2_win_steam,k2_linux,k2_mac,k2_xbox,k2_ios,k2_x86,k2_x86_64,k2_arm32 build
  class k1_arm64,k2_arm64 target
  class node_store,node_cli,node_site,node_match,node_fnidx tool
  class legend note

  %% Edge coloring: green dashed = BSim top1 sample, gray dashed = matcher/identity
  linkStyle 0,3,4,5 stroke:#667085,color:#667085
  linkStyle 1,2,6 stroke:#067647,stroke-width:1.5px,color:#067647
  linkStyle 7,8,9,10,11,12,13,14,15,16,17 stroke:#667085,color:#667085
  linkStyle 18,19 stroke:#4338ca,stroke-width:2px,color:#4338ca
```

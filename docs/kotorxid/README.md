# kotorxid Metadata & Explorer

Cross-build KotOR I / KotOR II function-identity metadata lives in [`data/kotorxid/`](../../data/kotorxid/README.md) (CC0 1.0) and is searchable in the [**kotorxid Explorer**](https://kolto-labs.github.io/sourceport/) or locally via [`tools/kotorxid.py`](../../tools/kotorxid.py).

## Address Rebasing (Android ARM64)

`kotorxid` uses a `0x100000` image base for Android ARM64 shared libraries, while `docs/fnindex.tsv` and `tools/match.py` use zero-based ELF offsets:

| Game | `binary_id` | Conversion |
| --- | ---: | --- |
| KOTOR 1 Android ARM64 | `2` | `kotorxid VA = ELF VA + 0x100000` |
| KOTOR 2 Android ARM64 | `13` | `kotorxid VA = ELF VA + 0x100000` |

## CLI

```bash
python3 tools/kotorxid.py stats
python3 tools/kotorxid.py lookup CClientExoApp::GetCharacterFileBuffer
python3 tools/kotorxid.py callers 16600
python3 tools/kotorxid.py types CSWSCreature --limit 10
```

# K1/K2 placeable routine-map correction

## Result

KotorPhasor's existing routine data is correct for both K1 and K2:

| Routine IDs | Names | Shared executor |
| --- | --- | --- |
| 337 / 338 (`0x151` / `0x152`) | `GetIsDoorActionPossible` / `DoDoorAction` | door/placeable predicate and action executors |
| 546 / 547 (`0x222` / `0x223`) | `GetIsPlaceableObjectActionPossible` / `DoPlaceableObjectAction` | the same executors, selected by the `ScriptFunctions routine` argument |

No KotorPhasor data or generated-code change is needed. The earlier warehouse
claim that IDs 546/547 are door routines confused an executor address with the
routine ID dispatched to it.

## K1 evidence

The shipped K1 `nwscript.nss` declares 337/338 as door functions and 546/547
as placeable functions. The recovered K1 GOG enum repeats all four mappings
in `k1_win_gog_swkotor.exe/ghidra_types.h`.

The recovered K1 `InitializeCommands` body assigns:

```cpp
this->commands[0x152] = ExecuteCommandDoDoorAction;
this->commands[0x223] = ExecuteCommandDoDoorAction;
this->commands[0x151] = ExecuteCommandGetIsDoorActionPossible;
this->commands[0x222] = ExecuteCommandGetIsDoorActionPossible;
```

`ExecuteCommandGetIsDoorActionPossible` selects its door path only when
`routine == GetIsDoorActionPossible`; otherwise it obtains the target as a
placeable. `ExecuteCommandDoDoorAction` likewise selects its door action only
when `routine == DoDoorAction`, otherwise it queues the placeable action.
The recovered C is advisory; the initializer assignments and exact machine
code are preserved in the corpus. The routine identity itself is independently
anchored by the shipped header and recovered enum.

## K2 evidence

The shipped K2 header also declares the same four mappings. The authoritative
K2 GOG Aspyr recovered initializer uses byte offsets into a 4-byte command
table: `0x544`/337, `0x548`/338, `0x888`/546, and `0x88c`/547. It assigns
337 and 546 to `ExecuteCommandGetIsDoorActionPossible`, and 338 and 547 to
`ExecuteCommandDoDoorAction`. Its action executor contains the same
`routine == DoDoorAction` branch.

K2-native Linux has no independently recovered initializer in the warehouse
at this point. Its supported table therefore remains sourced from the K2
header plus the complete recovered K2 `ScriptFunctions` map; this establishes
the callable IDs but is not a native-Linux execution proof.

## KotorPhasor generation chain

`data/routines/k1.json` and `data/routines/k2.json` are the canonical checked
in inputs to `tools/gen_routine_glue.py`, which emits
`src/generated/routines_k1.inc` and `src/generated/routines_k2.inc`.
`tools/gen_routine_table.py` creates the JSON from the shipped headers and,
for K2 IDs, the recovered `ScriptFunctions` enum. Regeneration on 2026-09-15
reported K1 772/772 and K2 877/877 IDs with no gaps; generated routine glue
reported 769 and 803 callable entries respectively, with no diff to the
checked-in routine artifacts.

## Scope

This corrects routine identity only. It does not establish a valid
`PLACEABLE_ACTION_*` value, action admission conditions, or a successful live
container interaction. Those require their own object-specific engine-state
proof.

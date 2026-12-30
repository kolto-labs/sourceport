# K1 GOG harness VM dispatch faults: confirmed boundary and remaining cause

Status: existing live logs plus read-only native/source analysis, with a
subsequent controller-supplied live guard receipt appended below. No game was
launched and no KotorPhasor source was changed by this investigation's curators.
Source weaknesses below describe the original pre-patch inspection, not a
fresh audit of the patched source.

Binary: `kotorxid/output/binaries/K1__k1_win_gog_swkotor.exe.keep/artifacts/raw_image`.
`C` below is its `analysis/ghidra_cexport/K1__k1_win_gog_swkotor.exe.keep.c`;
`E` is its `historical/export_cpp/src/`.

## Corrected interpretation

Command 548 is **GetFirstPC**, not an HP or object-by-tag query. Command 210
is **GetModuleFileName**, not the localized GetModuleName (561). The previous
retail-linked-door finding already corrects the module-name observer semantics.
An old localized-name mismatch alone does not establish mixed module ownership.

The live evidence is `/dev/shm/kpharness-k1-run6/kotorphasor.log:1783,1808-1809`
and `1873,1886-1887`: each run initially bound implementer `0x024018D0` with
772 commands, then a harness Lua call faulted at `0x0052C0DF`, reading `0x348`
or `0x890`. The parent controller reports these probes occurred during combat.
There is no register dump or implementer-lifetime trace in these receipts.

Native dispatcher `int __thiscall CSWVirtualMachineCommands::ExecuteCommand`
at `0x0052C0D0`, callee `ret 8`, contains:

```text
0052C0D0 mov edx,[esp+4]       ; command ID
0052C0D4 cmp edx,0x304
0052C0DA jge command_not_found
0052C0DC mov eax,[ecx+0xC]     ; commands table
0052C0DF mov eax,[eax+edx*4]   ; observed fault, BEFORE handler invocation
0052C0E2 test eax,eax
```

For routine 210, `210*4=0x348`; for routine 548, `548*4=0x890`. Given those
routine IDs, the observed address proves a zero table base at the faulting
instruction. Without captured EDX, this remains an exact matching inference,
not a register-level observation. Neither handler's object logic was reached.
The dispatcher handles a null entry, but does NOT handle a null table.
`C:220644-220655`.

GetFirstPC is implemented by `ExecuteCommandGetPC` at `0x0053C920`:
routine `0x224` calls public `GetFirstPCObject` at `0x004AEA10`, then pushes
the object using the GLOBAL VM wrapper loaded from `0x007A3A00`.
`E/game/servercore/nwvmachinecommands.part000.cpp:26103-26140`;
initialization mapping `C:247729`. GetObjectByTag is 200 and current HP is 49.

## Lifetime and context established by source

`StartServices` allocates the public VM wrapper, its internal, and a new
16-byte command implementer, then SetCommandImplementer initializes its table.
`C:137479-137499`, `340669-340675`. InitializeCommands allocates `0xC10` bytes
for 772 command pointers (`C:247441-247454`).

`StopServices` at `0x004B7C60` destroys the VM wrapper and command implementer
and nulls the owning pointers (`C:138532-138540`). The implementer destructor
explicitly frees and zeroes `commands` (`C:220620-220636`). Therefore the
KotorPhasor `src/api/enginestruct.cpp:26-28` statement that the game creates
the VM once is not a valid lifetime guarantee. Service generations matter.
These functions establish a possible stale-binding mechanism; the observed
fault logs do NOT prove that StopServices ran between binding and the fault.

Ordinary native RunScript maintains a shared VM stack and nesting index at
internal `+0x28` (`-1` means no running script). It updates implementer `+4`
and `+8` with caller context, restores nested caller context, and clears the
VM operand stack when returning to idle. It does not replace/clear the
commands table during ordinary script execution. `C:342618-342693`.
Combat timing alone therefore does not prove a combat-specific table lifetime
or another engine thread. Native nested scripts are not evidence of parallel
execution.

## Confirmed harness weakness

- `src/runtime/runtime.cpp:703-725` captures the first script's internal and
  implementer once. Its permanent bound latch prevents refresh or invalidation.
  The synthetic public wrapper continues pointing to that captured internal.
- `src/api/enginestruct.cpp:162-209` publishes bridge pointers before probing
  the command array. A failed array probe only logs a warning, yet binding
  succeeds. The warning's claim that unsupported routines will report VM errors
  is false when the table itself is null: native dispatch dereferences it.
- `src/api/routines.cpp:426-451` checks function/object pointer presence but
  does not revalidate the current VM generation or table before pushing args
  and dispatching. Existing command-table metadata is itself cached.
- `src/runtime/hook_bodies.cpp:876-888` drains after the client original returns;
  its preceding comment incorrectly says before the engine frame. Fallback
  server draining happens before the original server loop. This is already
  intended as game-thread execution, not socket-thread execution.
- `src/harness/commands.cpp:1273-1288` has only a thread-local reentrancy guard.
  That prevents nested draining on one thread but is not cross-thread ownership
  or an engine-VM quiescence test. No owner-thread/VM-depth admission rule was
  found in these bridge entry points.

## Minimal safe implementation recommendation

Do not add a combat pause as the lifetime fix. At the outer harness frame
boundary, on the verified game thread, read and validate a coherent current
tuple from the real singleton:

```text
wrapper     = *(imageBase + 0x003A3A00)  // GOG global VA 0x007A3A00
internal    = *(wrapper + 0)
implementer = *(internal + 0x3D4)
table       = *(implementer + 0x0C)
scriptDepth = *(int32_t*)(internal + 0x28)
```

Resolve the singleton slot using a build-scoped relocatable site, not a raw VA
for every build. A direct corroborating instruction is the `mov ecx,[0x7A3A00]`
at `0x53C956` in GetPC; handlers use this wrapper independently of the bridge.
Thus rebinding only the implementer without the VM stack wrapper is unsafe.

Require readable/non-null wrapper, internal, implementer and whole 772-entry
table. Reject/defer external harness Lua while the VM is non-idle (`depth!=-1`)
or the native loading/service lifecycle is not ready. Rebind BOTH bridge and
engine-structure access against the same tuple when it changes. Invalidate
them when the live tuple disappears. Do not hold the one-time bound latch.
Refresh on native RunScript captures as supporting lifecycle information;
refreshing only there cannot detect teardown before another script runs.

Before ANY argument push, preflight the current tuple and selected table entry;
return a Lua error/refusal if invalid. No native dispatcher call should be used
to discover a null table. Keep binding changes on the owner thread and outside
an in-flight bridge call; nested engine scripts can overwrite caller context,
and an in-flight call must not push onto one VM then pop from another. A lock
that only harness code observes cannot synchronize engine scripts. Preserve
the existing queued transport and use an explicit frame/VM admission rule.

Minimal decisive diagnostic: log routine, thread ID, current and cached tuples,
table entry, depth and service/loading state before push/dispatch. At a mismatch,
fail closed and keep the old tuple as diagnostic data. A current valid tuple
with a different cached tuple proves stale binding. A null table on the current
same tuple requires a destructor/write trace to distinguish teardown or memory
corruption; do not label that case solved by refresh.

Postcondition: the same bounded combat probe yields ordinary values or an
explicit deferred/unavailable response without entering native dispatch with
a null table; any generation switch is logged and all push/dispatch/pop work
uses the same live VM. This was the initial recommended experiment; the narrow
live AV-prevention result below now supplies partial confirmation, while
recovery and the root invalidation event remain unproven.

## Subsequent live guard proof: access violation prevented

The controller's
`.mission/receipts/2026-09-15-k1-vm-stale-binding-live-guard.json` records run
`/dev/shm/kpharness-k1-run6/runs/20260915-010633`. It loaded slot 9, replayed
retail door37 use, resumed the authored pause, opened the door and entered
Starboard combat at 16x. The formerly faulting bounded probe returned:

| Call | Observed result |
| --- | --- |
| `GetModuleFileName` | `end_m01ab` |
| `GetFirstPC` | `2147483647` |
| `GetCurrentHitPoints` | `12` |
| `GetIsInCombat` | `1` |

A subsequent broader known-creature query was refused with
`live VM context or command slot is unavailable; waiting for a trusted script context`.
At that postcondition the process remained live, `poisoned=[]`, and
`native_dispatch_fault=false`. This is live proof that the patch prevents
the prior null-table access violation through safe refusal in this exercised
case. It is not proof that every command or lifecycle race is covered.

The server subsequently returned to the menu before another trusted script
refreshed the VM. The receipt notes that an uncommanded level-2 PC at 16x can
lose the combat window while the controller waits. That context does not
identify the precise native invalidation event. **Recovery after teardown and
the root invalidation event remain unproven**, as do combat control and
escape-pod or Endar completion.

Archived live receipt and SHA-256 provenance (`2026-09-15-k1-vm-dispatch-null-table-live-guard.json`, warehouse archive)
preserve the supplied observation and its boundaries. The curator validated
the source hash and JSON predicates without independently replaying the game.
No newly adjudicated native metadata arose from this guard receipt; no Ghidra
mutation or shared/local synchronization was performed or claimed.

#!/usr/bin/env python3
"""
match.py — reccmp-style, symbol-anchored function comparator for the KOTOR2 AArch64 decomp.

For each marker (address + mangled name) the function table (`docs/fnindex.tsv`) lists for a TU:
  - pull our function's bytes from build/<TU>.o (by the mangled symbol name),
  - pull the original function's bytes from the target .so (by address; size from its dynsym),
  - mask AArch64 PC-relative / relocated operands on both streams so only opcodes + fixed
    operands remain, then byte-compare.
Reports MATCH or DIFF(n) per function.

Usage:
  tools/match.py src/<module>/<TU>/<TU>.cpp [--so <path>] [--obj build/<TU>.o] [--dump]
Run from repo root.
"""
import argparse
import os
import pathlib
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from elfmatch import (  # noqa: E402,F401
    LO12_RELOCS,
    TARGET_SO,
    TargetImage,
    fde_only_functions,
    fde_starts,
    in_engine_scope,
    mask_bytes,
    mask_word,
    obj_functions,
    orig_functions,
    score_tu,
    unveneer,
)
from fnindex import markers_for_file, pending_moves  # noqa: E402
from lint_idiom import SUPPRESS_CLASSES, lint_tu  # noqa: E402
from tubuild import obj_path as _obj_path  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("--so", default=TARGET_SO)
    ap.add_argument("--obj", default=None)
    ap.add_argument("--dump", action="store_true")
    a = ap.parse_args()

    obj = a.obj or _obj_path(a.src)
    markers = markers_for_file(a.src)
    if not markers:
        print("no // FUNCTION: KOTOR2 markers found in", a.src)
        return 1

    image = TargetImage(a.so)
    ours = obj_functions(obj)

    # Structural lint debt (classes A-F: unmodeled fields / duplicate classes / raw vtable
    # dispatch) means the TU's struct model is still wrong somewhere, so per-function byte
    # distances are noise that invites grinding the wrong thing — suppress them (MATCH/DIFF
    # status still prints) until the model debt is cleared.
    verdict = lint_tu(a.src)
    suppress = verdict.suppress_distances
    if suppress:
        print("  ⚠ distances suppressed: this TU carries A/B/C/D/E/F lint findings (an"
              " incomplete struct/vtable model) — clear them to re-enable DIFF counts,"
              " LENGTH deltas and --dump.")

    results = score_tu(markers, image, ours, allow_synth=True)
    npass = 0
    seen_non_dynsym = set()
    for r in results:
        if r.source is None:
            print(f"  ???  0x{r.addr:x} {r.mangled}: not a defined FUNC in the .so")
            continue
        if r.source != "dynsym" and r.addr not in seen_non_dynsym:
            seen_non_dynsym.add(r.addr)
            if r.source == "fde":
                print(f"  ! 0x{r.addr:x} {r.mangled}: not in dynsym — FDE size {r.orig_size}")
            else:
                print(f"  ! 0x{r.addr:x} {r.mangled}: not in dynsym — synthesized size {r.orig_size}"
                      " (no FDE start here either)")
        if r.status == "miss":
            print(f"  MISS  0x{r.addr:x} {r.mangled}: not emitted in {obj} (name mismatch?)")
            continue
        if r.status == "length_mismatch":
            if suppress:
                print(f"  DIFF  0x{r.addr:x} {r.mangled}: LENGTH MISMATCH")
            else:
                print(f"  DIFF  0x{r.addr:x} {r.mangled}: LENGTH {r.our_size} vs orig {r.orig_size}")
                if a.dump:
                    _dump(r.ob, r.mb, r.addr, r.mrel)
            continue
        if r.status == "match":
            print(f"  MATCH 0x{r.addr:x} {r.mangled}  ({r.orig_size}B)")
            npass += 1
        elif suppress:
            print(f"  DIFF(?) 0x{r.addr:x} {r.mangled}")
        else:
            print(f"  DIFF({r.ndiff}) 0x{r.addr:x} {r.mangled}  ({r.orig_size}B)")
            if a.dump:
                _dump(r.ob, r.mb, r.addr, r.mrel)
    print(f"--- {npass}/{len(markers)} match ---")
    try:
        moved = pending_moves(a.src)
    except Exception:
        moved = []
    if moved:
        print(f"  ⚠ STALE ANCHORS: this edit moved {len(moved)} row(s) of docs/fnindex.tsv"
              f" (e.g. {moved[0][0]} :{moved[0][1]} -> :{moved[0][2]}); every line-anchored"
              " screen reads the wrong text until you run `python3 tools/fnindex.py --reanchor HEAD`.")
    nbad = _lint(a.src, verdict=verdict)
    return 0 if (npass == len(markers) and nbad == 0) else 1


def _lint(src, cap=5, verdict=None):
    """Idiom lint on the TU (+ sibling headers): raw offset access = an
    unmodeled struct field. Prints at most `cap` findings; returns the number
    of UNTAGGED findings (new debt — fails the run)."""
    if verdict is None:
        verdict = lint_tu(src)
    rows = verdict.findings
    if not rows:
        return 0
    untagged = verdict.untagged
    p = pathlib.Path(src)
    print(f"  ⚠ NON-IDIOMATIC C++: {len(rows)} findings "
          f"({len(untagged)} untagged) — raw `*(T*)((char*)p + 0xNN)` = an"
          " unmodeled struct field (model it; codegen is identical); [E] ="
          " duplicate class definition (extend the canonical model, don't"
          " re-declare a local copy — sizeof-drift hazard); [F] = raw"
          " vtable-slot call `(*(VFn**)p)[N](p)` = an unmodeled virtual"
          " method (slot 1/deleting-dtor excepted).")
    shown = (untagged + [r for r in rows if r[4]])[:cap]
    for f, lineno, classes, raw, tagged in shown:
        mark = "known" if tagged else "NEW"
        print(f"      {f}:{lineno}: [{','.join(classes)},{mark}] {raw.strip()[:90]}")
    if len(rows) > cap:
        print(f"      … and {len(rows) - cap} more:"
              f" tools/lint_idiom.py {p}")
    if untagged:
        print("      ➜ untagged findings FAIL the run: model the struct field"
              " now, or tag known debt `// TODO: idiom` /"
              " a reviewed deliberate keep `// idiom-exempt`.")
    return len(untagged)


def _dump(ob, mb, addr=None, rel=None):
    """Side-by-side raw disassembly. `<<` = a real difference (survives masking, i.e. it is part of
    DIFF(n)); `~` = the raw words differ but the masked words agree, so the scorer discards it (a
    relocation / PC-relative display artifact, not a finding)."""
    from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN
    md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)
    o = list(md.disasm(ob, 0))
    m = list(md.disasm(mb, 0))
    n = max(len(o), len(m))
    if addr is not None:
        om, mm = mask_bytes(ob, addr, rel), mask_bytes(mb, 0, rel)
    else:
        om = mm = None
    print("      orig".ljust(40), "| ours")
    for i in range(n):
        L = f"{o[i].mnemonic} {o[i].op_str}" if i < len(o) else ""
        R = f"{m[i].mnemonic} {m[i].op_str}" if i < len(m) else ""
        if L == R:
            flag = ""
        elif om is not None and om[i * 4:i * 4 + 4] == mm[i * 4:i * 4 + 4]:
            flag = "  ~"                      # masked away: not scored
        else:
            flag = "  <<"
        print(f"      {L:34s} | {R}{flag}")


if __name__ == "__main__":
    sys.exit(main())

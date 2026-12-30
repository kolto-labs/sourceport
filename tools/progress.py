#!/usr/bin/env python3
"""
progress.py — completion dashboard for the KOTOR2 byte-match decomp.

Compiles every src/**/*.cpp (via tools/tubuild.py -> tools/cc.sh), runs the matcher, and reports:
  - exact-matched functions and their total byte size,
  - the % against the engine's matchable function bytes (defined .text FUNCs in the .so that
    are in engine scope — third-party libs + port shims excluded via in_engine_scope).
One number to track. Run from repo root.
"""
import concurrent.futures
import glob
import os
import pathlib
import re as _re
import subprocess
import sys
import threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from elfmatch import (  # noqa: E402
    TARGET_SO,
    TargetImage,
    in_engine_scope,
    obj_functions,
    score_tu as _score_tu_rows,
)
from fnindex import markers_for_file  # noqa: E402
from lint_idiom import lint_repo  # noqa: E402
from tubuild import compile_tu, obj_path as _obj_path  # noqa: E402

SO = TARGET_SO


def n_workers():
    """How many cc.sh runs to keep in flight. `-j N` (or PROGRESS_JOBS=N) overrides the
    default of one per core."""
    for i, a in enumerate(sys.argv):
        if a == "-j" and i + 1 < len(sys.argv):
            return max(1, int(sys.argv[i + 1]))
        if a.startswith("-j") and a[2:].isdigit():
            return max(1, int(a[2:]))
    return max(1, int(os.environ.get("PROGRESS_JOBS") or (os.cpu_count() or 1)))


def build_one(src):
    res = compile_tu(src)
    return res.returncode, res.stderr


ADDR_TU = {}   # addr -> the TU whose marker scored it (PROGRESS_DUMP)


def score_tu(src, image, matched_addrs, transcribed_addrs, out_of_scope, fde_rows,
             fde_matched):
    """Score one TU: parse its object, then byte-compare every marker against the .so."""
    ours = obj_functions(_obj_path(src))
    markers = markers_for_file(src)
    for r in _score_tu_rows(markers, image, ours, allow_synth=False):
        if r.source is None:
            continue
        if r.source == "fde":
            sz = fde_rows.get(r.addr)
            if sz is None:
                continue
            if r.status == "match":
                fde_matched[r.addr] = sz
            continue
        # source == "dynsym"
        if not r.in_scope:
            out_of_scope[r.addr] = r.orig_size
            continue
        transcribed_addrs[r.addr] = r.orig_size
        ADDR_TU.setdefault(r.addr, src)
        if r.status == "match":
            matched_addrs[r.addr] = r.orig_size


def build_and_score(srcs, image_getter, matched_addrs, transcribed_addrs, out_of_scope,
                    fde_rows, fde_matched, jobs):
    """Pipeline compiles with ELF loading and scoring."""
    fails = []
    ex = concurrent.futures.ThreadPoolExecutor(max_workers=jobs)
    try:
        futs = {ex.submit(build_one, s): s for s in srcs}
        image = image_getter()
        fde_rows.update(image.fde_only_functions())
        for fut in concurrent.futures.as_completed(futs):
            src = futs[fut]
            rc, stderr = fut.result()
            if rc != 0:
                fails.append((src, stderr))
                continue
            score_tu(src, image, matched_addrs, transcribed_addrs, out_of_scope, fde_rows,
                     fde_matched)
    finally:
        ex.shutdown()
    return sorted(fails), image.dynsyms


def lint_in_background(out):
    """idiom debt + m_Unk tallies, computed in a thread while the compiles run."""
    def run():
        try:
            out["verdict"] = lint_repo()
        except Exception as e:      # lint failure must not take the sweep down with it
            out["err"] = e
    t = threading.Thread(target=run, daemon=True)
    t.start()
    return t


def rawoff_in_background(out):
    """tools/rawoffast.py's counted raw-offset sites (the AST census; tags allow file formats),
    run as a subprocess beside the compiles. The count must stay 0."""
    def run():
        try:
            tool = pathlib.Path(__file__).parent / "rawoffast.py"
            if not tool.exists():   # tools/stage_k12.py does not ship the AST census
                out["absent"] = True
                return
            r = subprocess.run([sys.executable, str(tool)],
                               capture_output=True, text=True)
            m = _re.search(r"counted (\d+)", r.stdout)
            out["n"] = int(m.group(1)) if m else None
            out["lines"] = [l for l in r.stdout.splitlines() if not l.startswith("counted")][:5]
        except Exception as e:
            out["err"] = e
    t = threading.Thread(target=run, daemon=True)
    t.start()
    return t


def total_engine_bytes(om):
    """Engine denominator: defined .text FUNCs, minus the won't-decompile buckets
    (third-party libs + Aspyr port shims — see elfmatch.py's in_engine_scope)."""
    scoped = [(a, ns) for a, ns in om.items() if in_engine_scope(ns[0])]
    excl_b = sum(sz for a, (n, sz) in om.items() if not in_engine_scope(n))
    return (sum(sz for _, (_, sz) in scoped), len(scoped),
            sum(sz for _, (_, sz) in om.items()), len(om), excl_b)


def main():
    srcs = sorted(glob.glob("src/**/*.cpp", recursive=True))
    matched_addrs = {}       # addr -> size, for markers that byte-matched
    transcribed_addrs = {}   # addr -> size, for markers that resolved to a sized engine FUNC
    out_of_scope = {}        # addr -> size, for in-src markers the engine scope EXCLUDES
    fde_rows = {}            # addr -> size, for internal-linkage rows (FDE-only, see elfmatch.py)
    fde_matched = {}         # addr -> size, the byte-exact subset of the above
    lint_out = {}
    lint_thread = lint_in_background(lint_out)          # overlaps the whole compile stage
    rawoff_out = {}
    rawoff_thread = rawoff_in_background(rawoff_out)    # ~70 s of clang parses, same overlap
    fails, om = build_and_score(srcs, lambda: TargetImage(SO),
                                matched_addrs, transcribed_addrs, out_of_scope, fde_rows,
                                fde_matched, n_workers())
    for src, stderr in fails:
        print(f"  [build FAIL] {src}\n{stderr[-400:]}")
    if os.environ.get("PROGRESS_DUMP"):   # one `addr exact|transcribed` row per address, for A/B diffs
        with open(os.environ["PROGRESS_DUMP"], "w") as f:
            for a in sorted(transcribed_addrs):
                f.write(f"{a:#x} {'exact' if a in matched_addrs else 'transcribed'} {ADDR_TU.get(a, '?')}\n")
    matched = len(matched_addrs)
    matched_bytes = sum(matched_addrs.values())
    transcribed = len(transcribed_addrs)
    transcribed_bytes = sum(transcribed_addrs.values())
    tot_bytes, tot_funcs, raw_bytes, raw_funcs, excl_bytes = total_engine_bytes(om)
    pct = lambda a, b: (100.0 * a / b) if b else 0.0
    print(f"engine          : {tot_funcs:,} funcs / {tot_bytes:,} bytes"
          f"  (of {raw_funcs:,}/{raw_bytes:,} raw dynsym — excludes {excl_bytes:,} B of"
          " third-party/shim, see elfmatch.py in_engine_scope)")
    print(f"transcribed     : {transcribed} funcs / {transcribed_bytes:,} bytes"
          f"  ({pct(transcribed_bytes, tot_bytes):.4f}% of engine)")
    print(f"exact-matched   : {matched} funcs / {matched_bytes:,} bytes"
          f"  ({pct(matched_bytes, tot_bytes):.4f}% of engine)  <- COVERAGE")
    print(f"match rate      : {matched}/{transcribed} funcs"
          f" ({pct(matched, transcribed):.1f}%),"
          f" {matched_bytes:,}/{transcribed_bytes:,} bytes ({pct(matched_bytes, transcribed_bytes):.1f}%)"
          "  <- of what we transcribed")
    if out_of_scope:
        print(f"out-of-scope    : {len(out_of_scope)} markers / {sum(out_of_scope.values()):,} bytes"
              " inscribed in src/ but OUTSIDE the engine scope (port shim) — scored, NOT counted"
              " in the numerator; see elfmatch.py in_engine_scope")
    fde_count = len(fde_matched)
    if fde_count:
        print(f"fde-only        : {fde_count} rows / {sum(fde_matched.values()):,} bytes byte-exact"
              " — INTERNAL-LINKAGE FUNCs the dynsym cannot name (static / anonymous namespace),"
              " sized from .eh_frame_hdr; NOT counted above"
              "  <- tools/elfmatch.py fde_only_functions")
    lint_thread.join()
    rawoff_thread.join()
    if rawoff_out.get("absent"):
        print("raw offsets     : not run (tools/rawoffast.py is not in this tree)")
    elif rawoff_out.get("n") is not None:
        print(f"raw offsets     : {rawoff_out['n']} counted  <- tools/rawoffast.py; must be 0"
              f" (// raw-offset: <why> allows a file-format buffer)")
        for l in rawoff_out.get("lines", []):
            print("                  " + l)
    else:
        print(f"raw offsets     : census failed ({rawoff_out.get('err')})")
    if "verdict" in lint_out:
        v = lint_out["verdict"]
        print(f"idiom debt      : {len(v.findings)} non-idiomatic findings"
              f" ({len(v.untagged)} untagged)  <- tools/lint_idiom.py; drive to 0")
        print(f"m_Unk fields    : {v.h_count} placeholder-named fields"
              f"  <- lowest priority; rename as module interlinks surface")
    else:
        print(f"idiom debt      : lint failed ({lint_out.get('err')})")


if __name__ == "__main__":
    main()

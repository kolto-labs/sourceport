#!/usr/bin/env python3
"""Export CC0-safe KotOR (K1/K2) cross-build identity metadata from kotorxid.sqlite.

Exports strictly factual metadata (binary catalog, logical function IDs, per-build
virtual addresses, deduplicated logical call edges, type sizes, and docs/fnindex.tsv
crosswalk). Explicitly excludes retail binaries, machine-code bytes, raw decompiler
outputs, Ghidra binary projects, non-KotOR/DRM binaries, and local host paths.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import sqlite3
import sys

K1_ANDROID_BINARY_ID = 2
K2_ANDROID_BINARY_ID = 13
GHIDRA_ARM64_REBASE = 0x100000


def clean_str(val: object) -> str:
    if val is None:
        return ""
    s = str(val).replace("\t", " ").replace("\r", " ").replace("\n", " ").strip()
    # Strip any accidental local host path prefix
    for prefix in ("/home/", "/run/media/", "C:\\", "D:\\"):
        if prefix in s:
            return ""
    return s


def fmt_hex(addr: int | None) -> str:
    return f"0x{int(addr):x}" if addr is not None else ""


def export_kotorxid(
    db_path: Path,
    repo_root: Path,
    out_dir: Path,
    crosswalk_jsonl: Path | None = None,
) -> dict[str, int]:
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. KotOR binaries only (K1 + K2; excludes DRM-encrypted & non-KotOR engines)
    bins = con.execute(
        """
        SELECT id, slug, game, platform, variant, arch, bits, format, md5, func_count, named_count
        FROM binary
        WHERE game IN ('K1', 'K2')
        ORDER BY id
        """
    ).fetchall()
    bin_ids = [r[0] for r in bins]
    ph = ",".join("?" * len(bin_ids))

    with (out_dir / "binaries.tsv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(
            [
                "id",
                "slug",
                "game",
                "platform",
                "variant",
                "arch",
                "bits",
                "format",
                "md5",
                "func_count",
                "named_count",
            ]
        )
        for r in bins:
            w.writerow([clean_str(x) for x in r])

    # 2. Logical functions that have at least one KotOR (K1/K2) member
    lfs = con.execute(
        f"""
        SELECT lf.id, lf.game, lf.canon_class, lf.canon_method, lf.best_name,
               lf.best_signature, lf.source_file, COUNT(DISTINCT i.binary_id) AS kotor_members
        FROM logical_function lf
        JOIN identity i ON i.logical_id = lf.id
        WHERE i.binary_id IN ({ph})
        GROUP BY lf.id
        ORDER BY lf.id
        """,
        bin_ids,
    ).fetchall()
    lf_ids = {r[0] for r in lfs}

    with (out_dir / "logical_functions.tsv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(
            [
                "logical_id",
                "game",
                "canon_class",
                "canon_method",
                "best_name",
                "best_signature",
                "source_file",
                "n_members",
            ]
        )
        for r in lfs:
            w.writerow([clean_str(x) for x in r])

    # 3. Cross-build identities (K1/K2 binaries only)
    identities = con.execute(
        f"""
        SELECT logical_id, binary_id, addr, confidence, method
        FROM identity
        WHERE binary_id IN ({ph})
        ORDER BY logical_id, binary_id, addr
        """,
        bin_ids,
    ).fetchall()

    # Lookup maps for sourceport crosswalk
    addr_to_identity: dict[tuple[int, int], tuple[int, float, str]] = {}
    with (out_dir / "identities.tsv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["logical_id", "binary_id", "addr", "confidence", "method"])
        for lid, bid, addr, conf, method in identities:
            if lid not in lf_ids:
                continue
            addr_to_identity[(bid, int(addr))] = (lid, conf or 0.0, method or "")
            conf_s = f"{float(conf):.2f}" if conf is not None else ""
            w.writerow([lid, bid, fmt_hex(addr), conf_s, clean_str(method)])

    # 4. Deduplicated logical call edges across K1/K2
    edges = con.execute(
        f"""
        SELECT DISTINCT i1.logical_id, i2.logical_id
        FROM calledge c
        JOIN identity i1 ON i1.binary_id = c.binary_id AND i1.addr = c.caller_addr
        JOIN identity i2 ON i2.binary_id = c.binary_id AND i2.addr = c.callee_addr
        WHERE c.binary_id IN ({ph}) AND i1.logical_id != i2.logical_id
        ORDER BY i1.logical_id, i2.logical_id
        """,
        bin_ids,
    ).fetchall()

    with (out_dir / "logical_call_edges.tsv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["caller_logical_id", "callee_logical_id"])
        for c_id, t_id in edges:
            if c_id in lf_ids and t_id in lf_ids:
                w.writerow([c_id, t_id])

    # 5. Type layout metadata (struct/class names, kinds, sizes, field counts — no raw C dumps)
    types = con.execute(
        f"""
        SELECT binary_id, name, kind, size, n_fields
        FROM ghidra_type
        WHERE binary_id IN ({ph})
        ORDER BY binary_id, name
        """,
        bin_ids,
    ).fetchall()

    with (out_dir / "types.tsv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["binary_id", "name", "kind", "size", "n_fields"])
        for r in types:
            w.writerow([clean_str(x) for x in r])

    # 6. Sourceport crosswalk joining docs/fnindex.tsv against K1 (bin 2) & K2 (bin 13)
    cw_lookup: dict[tuple[str, str], tuple[str, str, int | None, float, str]] = {}
    if crosswalk_jsonl and crosswalk_jsonl.is_file():
        with crosswalk_jsonl.open("r", encoding="utf-8") as cfh:
            for line in cfh:
                if not line.strip():
                    continue
                rec = json.loads(line)
                g_key = "KOTOR1" if rec.get("game") == 1 else "KOTOR2"
                mangled_k = rec.get("mangled") or ""
                if not mangled_k:
                    continue
                lid_v = rec.get("logical_id")
                cw_lookup.setdefault(
                    (g_key, mangled_k),
                    (
                        rec.get("elf_address") or "",
                        rec.get("target_address") or "",
                        int(lid_v) if lid_v is not None else None,
                        float(rec.get("identity_confidence") or 0.0),
                        rec.get("identity_method") or "",
                    ),
                )

    sym_to_addr: dict[tuple[int, str], int] = {}
    for bid, name, addr in con.execute(
        "SELECT binary_id, name, addr FROM func WHERE binary_id IN (?, ?) AND name IS NOT NULL",
        (K1_ANDROID_BINARY_ID, K2_ANDROID_BINARY_ID),
    ):
        sym_to_addr.setdefault((bid, name), int(addr))

    fnindex = repo_root / "docs" / "fnindex.tsv"
    crosswalk_count = 0
    matched_count = 0
    with (out_dir / "sourceport_crosswalk.tsv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(
            [
                "game",
                "mangled",
                "src",
                "line",
                "elf_addr",
                "warehouse_addr",
                "logical_id",
                "confidence",
                "method",
            ]
        )
        if fnindex.is_file():
            for raw_line in fnindex.read_text(encoding="utf-8").splitlines():
                if not raw_line or raw_line.startswith("#"):
                    continue
                parts = raw_line.split("\t")
                if len(parts) < 5 or parts[0] == "game":
                    continue
                game_col, mangled, src_path, line_no, addr_str = parts[:5]
                bid = K1_ANDROID_BINARY_ID if game_col == "KOTOR1" else K2_ANDROID_BINARY_ID
                elf_s = ""
                wh_s = ""
                lid = ""
                conf_s = ""
                method = ""

                if (game_col, mangled) in cw_lookup:
                    elf_s, wh_s, lid_i, conf_f, method = cw_lookup[(game_col, mangled)]
                    if lid_i is not None and lid_i in lf_ids:
                        lid = str(lid_i)
                        conf_s = f"{conf_f:.2f}" if conf_f else ""
                        matched_count += 1
                else:
                    elf_addr: int | None = None
                    wh_addr: int | None = None
                    if addr_str != "-":
                        try:
                            elf_addr = int(addr_str, 16)
                            wh_addr = elf_addr + GHIDRA_ARM64_REBASE
                        except ValueError:
                            elf_addr = None
                    if wh_addr is None:
                        wh_addr = sym_to_addr.get((bid, mangled))
                        if wh_addr is not None and wh_addr >= GHIDRA_ARM64_REBASE:
                            elf_addr = wh_addr - GHIDRA_ARM64_REBASE
                    ident = addr_to_identity.get((bid, wh_addr)) if wh_addr is not None else None
                    elf_s = fmt_hex(elf_addr)
                    wh_s = fmt_hex(wh_addr)
                    if ident:
                        lid = str(ident[0])
                        conf_s = f"{ident[1]:.2f}"
                        method = clean_str(ident[2])
                        matched_count += 1
                crosswalk_count += 1
                w.writerow(
                    [
                        game_col,
                        clean_str(mangled),
                        clean_str(src_path),
                        clean_str(line_no),
                        clean_str(elf_s),
                        clean_str(wh_s),
                        lid,
                        conf_s,
                        clean_str(method),
                    ]
                )

    con.close()
    return {
        "binaries": len(bins),
        "logical_functions": len(lfs),
        "identities": len(identities),
        "logical_call_edges": len(edges),
        "types": len(types),
        "crosswalk_rows": crosswalk_count,
        "crosswalk_matched": matched_count,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, required=True, help="Path to kotorxid.sqlite")
    parser.add_argument("--repo", type=Path, default=Path("."))
    parser.add_argument("--out", type=Path, default=Path("data/kotorxid"))
    parser.add_argument("--crosswalk", type=Path, default=None, help="Optional sourceport_matching crosswalk.jsonl")
    args = parser.parse_args(argv)
    stats = export_kotorxid(args.db, args.repo, args.out, crosswalk_jsonl=args.crosswalk)
    for k, v in stats.items():
        print(f"{k}: {v:,d}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

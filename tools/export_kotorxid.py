#!/usr/bin/env python3
"""Export CC0-safe KotOR (K1/K2) cross-build identity metadata from kotorxid.sqlite.

Exports strictly factual metadata (binary catalog, logical function IDs, per-build
virtual addresses, deduplicated logical call edges, type sizes/origins, derived
calling conventions, docs/fnindex.tsv crosswalk, canonical recovered-C inventory,
shared K1 target candidates, unindexed C leads, and Windows transfer receipts).
Explicitly excludes retail binaries, machine-code bytes, raw decompiler outputs,
Ghidra binary projects, non-KotOR/DRM binaries, and local host paths.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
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


def _read_jsonl(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    out: list[dict] = []
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                out.append(json.loads(line))
    return out


def _extract_transfer_symbol(transfer_id: str) -> str:
    parts = (transfer_id or "").split(":", 2)
    tail = parts[2] if len(parts) == 3 else transfer_id
    if "_" in tail:
        head, rest = tail.split("_", 1)
        try:
            int(head, 16)
            return rest
        except ValueError:
            pass
    return tail


def export_kotorxid(
    db_path: Path,
    repo_root: Path,
    out_dir: Path,
    crosswalk_jsonl: Path | None = None,
    reports_dir: Path | None = None,
) -> dict[str, int]:
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    if reports_dir is None:
        candidate = db_path.parent.parent / "reports" / "sourceport_matching"
        if candidate.is_dir():
            reports_dir = candidate
    if crosswalk_jsonl is None and reports_dir is not None:
        cw_cand = reports_dir / "crosswalk.jsonl"
        if cw_cand.is_file():
            crosswalk_jsonl = cw_cand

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
    bin_id_set = set(bin_ids)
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

    # 7. Canonical KotOR recovered-C inventory (real_c=1, KotOR builds only, no host paths)
    recovered_rows: list[list[str]] = []
    c_rep_path = (reports_dir / "c_representations.jsonl") if reports_dir else None
    if c_rep_path and c_rep_path.is_file():
        for rec in _read_jsonl(c_rep_path):
            bid = rec.get("binary_id")
            if bid not in bin_id_set or int(rec.get("real_c") or 0) != 1:
                continue
            lid_val = rec.get("logical_id")
            lid_s = str(int(lid_val)) if lid_val is not None and int(lid_val) in lf_ids else ""
            addr_s = (
                fmt_hex(rec["addr"])
                if rec.get("addr") is not None
                else clean_str(rec.get("physical_address"))
            )
            recovered_rows.append(
                [
                    lid_s,
                    str(bid),
                    clean_str(rec.get("program")),
                    addr_s,
                    clean_str(rec.get("name")),
                    clean_str(rec.get("size")),
                    clean_str(rec.get("convention")),
                    clean_str(rec.get("source_sha256")),
                    clean_str(rec.get("verification_status")),
                ]
            )
    else:
        for lid_val, bid, prog, addr, name, size, conv in con.execute(
            f"""
            SELECT logical_id, binary_id, program, addr, name, size, convention
            FROM recovered_function
            WHERE real_c = 1 AND binary_id IN ({ph})
            ORDER BY binary_id, addr, name
            """,
            bin_ids,
        ):
            lid_s = str(int(lid_val)) if lid_val is not None and int(lid_val) in lf_ids else ""
            recovered_rows.append(
                [
                    lid_s,
                    str(bid),
                    clean_str(prog),
                    fmt_hex(addr),
                    clean_str(name),
                    clean_str(size),
                    clean_str(conv),
                    "",
                    "",
                ]
            )
    recovered_rows.sort(key=lambda r: (int(r[1]), r[3], r[4]))
    with (out_dir / "recovered_c.tsv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(
            [
                "logical_id",
                "binary_id",
                "program",
                "addr",
                "name",
                "size",
                "convention",
                "source_sha256",
                "verification_status",
            ]
        )
        w.writerows(recovered_rows)

    # 8. Shared K1 targets mapped to docs/fnindex.tsv sites
    shared_k1_rows: list[list[str]] = []
    shared_k1_path = (reports_dir / "shared_k1_targets.jsonl") if reports_dir else None
    if shared_k1_path and shared_k1_path.is_file():
        for rec in _read_jsonl(shared_k1_path):
            lid_val = rec.get("logical_id")
            lid_s = str(int(lid_val)) if lid_val is not None and int(lid_val) in lf_ids else ""
            c_ids = ";".join(clean_str(x) for x in (rec.get("c_representation_ids") or []) if clean_str(x))
            pkg_ids = ";".join(clean_str(x) for x in (rec.get("package_c_ids") or []) if clean_str(x))
            shared_k1_rows.append(
                [
                    lid_s,
                    clean_str(rec.get("game")),
                    clean_str(rec.get("mangled")),
                    clean_str(rec.get("source")),
                    clean_str(rec.get("elf_address")),
                    clean_str(rec.get("target_address")),
                    clean_str(rec.get("warehouse_func_id")),
                    clean_str(rec.get("status")),
                    c_ids,
                    pkg_ids,
                ]
            )
    shared_k1_rows.sort(key=lambda r: (int(r[0]) if r[0] else -1, r[2], r[3]))
    with (out_dir / "shared_k1_targets.tsv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(
            [
                "logical_id",
                "game",
                "mangled",
                "source",
                "elf_address",
                "target_address",
                "warehouse_func_id",
                "status",
                "c_representation_ids",
                "package_c_ids",
            ]
        )
        w.writerows(shared_k1_rows)

    # 9. Unindexed C leads (excluding physical_c_path)
    unindexed_rows: list[list[str]] = []
    unindexed_path = (reports_dir / "unindexed_c_leads.jsonl") if reports_dir else None
    if unindexed_path and unindexed_path.is_file():
        for rec in _read_jsonl(unindexed_path):
            tbid = rec.get("target_binary_id")
            if tbid is not None and int(tbid) not in bin_id_set:
                continue
            lid_val = rec.get("logical_id")
            lid_s = str(int(lid_val)) if lid_val is not None and int(lid_val) in lf_ids else ""
            conf_v = rec.get("identity_confidence")
            conf_s = f"{float(conf_v):.2f}" if conf_v is not None else ""
            unindexed_rows.append(
                [
                    lid_s,
                    clean_str(tbid),
                    clean_str(rec.get("target_address")),
                    clean_str(rec.get("target_name")),
                    clean_str(rec.get("c_representation_id")),
                    conf_s,
                    clean_str(rec.get("identity_method")),
                    clean_str(rec.get("status")),
                ]
            )
    unindexed_rows.sort(key=lambda r: (int(r[0]) if r[0] else -1, int(r[1]) if r[1] else -1, r[2], r[3]))
    with (out_dir / "unindexed_c_leads.tsv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(
            [
                "logical_id",
                "target_binary_id",
                "target_address",
                "target_name",
                "c_representation_id",
                "identity_confidence",
                "identity_method",
                "status",
            ]
        )
        w.writerows(unindexed_rows)

    # 10. Supplemental KotOR Windows transfer receipts (no private filesystem paths)
    transfer_rows: list[list[str]] = []
    transfers_path = (reports_dir / "supplemental_transfer_rows.jsonl") if reports_dir else None
    if transfers_path and transfers_path.is_file():
        for rec in _read_jsonl(transfers_path):
            pkg = clean_str(rec.get("target_package"))
            if not (pkg.startswith("K1__") or pkg.startswith("TSL__")):
                continue
            lid_val = rec.get("canonical_source_logical_id")
            lid_s = str(int(lid_val)) if lid_val is not None and int(lid_val) in lf_ids else ""
            symbol = clean_str(_extract_transfer_symbol(str(rec.get("id") or "")))
            transfer_rows.append(
                [
                    lid_s,
                    pkg,
                    clean_str(rec.get("target_address")),
                    clean_str(rec.get("source_gog_address")),
                    symbol,
                    clean_str(rec.get("basis")),
                    clean_str(rec.get("verdict")),
                    clean_str(rec.get("source_integrity")),
                    clean_str(rec.get("source_sha256")),
                    clean_str(rec.get("receipt_sha256")),
                    clean_str(rec.get("target_image_sha256")),
                    clean_str(rec.get("claim")),
                ]
            )
    transfer_rows.sort(key=lambda r: (r[1], r[2], r[4]))
    with (out_dir / "supplemental_transfers.tsv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(
            [
                "logical_id",
                "target_package",
                "target_address",
                "source_gog_address",
                "symbol",
                "basis",
                "verdict",
                "source_integrity",
                "source_sha256",
                "receipt_sha256",
                "target_image_sha256",
                "claim",
            ]
        )
        w.writerows(transfer_rows)

    # 11. Derived calling conventions (KotOR 19 builds only)
    convs = con.execute(
        f"""
        SELECT binary_id, addr, deco_class, stack_bytes, fastcall_n, class_source, n_source
        FROM func_convention_derived
        WHERE binary_id IN ({ph})
        ORDER BY binary_id, addr
        """,
        bin_ids,
    ).fetchall()
    with (out_dir / "func_conventions.tsv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(
            [
                "binary_id",
                "addr",
                "deco_class",
                "stack_bytes",
                "fastcall_n",
                "class_source",
                "n_source",
            ]
        )
        for bid, addr, deco_class, stack_bytes, fastcall_n, class_source, n_source in convs:
            w.writerow(
                [
                    bid,
                    fmt_hex(addr),
                    clean_str(deco_class),
                    clean_str(stack_bytes),
                    clean_str(fastcall_n),
                    clean_str(class_source),
                    clean_str(n_source),
                ]
            )

    # 12. Type provenance origins (KotOR 19 builds only)
    type_origins = con.execute(
        f"""
        SELECT binary_id, name, donor_slug, donor_game, size
        FROM ghidra_type_origin
        WHERE binary_id IN ({ph})
        ORDER BY binary_id, name
        """,
        bin_ids,
    ).fetchall()
    with (out_dir / "type_origins.tsv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["binary_id", "name", "donor_slug", "donor_game", "size"])
        for r in type_origins:
            w.writerow([clean_str(x) for x in r])

    con.close()
    return {
        "binaries": len(bins),
        "logical_functions": len(lfs),
        "identities": len(identities),
        "logical_call_edges": len(edges),
        "types": len(types),
        "crosswalk_rows": crosswalk_count,
        "crosswalk_matched": matched_count,
        "recovered_c": len(recovered_rows),
        "shared_k1_targets": len(shared_k1_rows),
        "unindexed_c_leads": len(unindexed_rows),
        "supplemental_transfers": len(transfer_rows),
        "func_conventions": len(convs),
        "type_origins": len(type_origins),
    }


def _default_warehouse_root() -> Path:
    env_root = os.environ.get("KOTORXID_WAREHOUSE_DIR", "").strip()
    if env_root:
        return Path(env_root)
    return Path.home() / "biodecompwarehouse" / "kotorxid"


def main(argv: list[str] | None = None) -> int:
    default_wh = _default_warehouse_root()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--db",
        type=Path,
        default=Path(os.environ.get("KOTORXID_DB", "")) if os.environ.get("KOTORXID_DB") else default_wh / "db" / "kotorxid.sqlite",
        help="Path to kotorxid.sqlite",
    )
    parser.add_argument("--repo", type=Path, default=Path("."))
    parser.add_argument("--out", type=Path, default=Path("data/kotorxid"))
    parser.add_argument(
        "--reports-dir",
        type=Path,
        default=Path(os.environ.get("KOTORXID_REPORTS_DIR", "")) if os.environ.get("KOTORXID_REPORTS_DIR") else None,
        help="Optional sourceport_matching reports directory",
    )
    parser.add_argument(
        "--crosswalk",
        type=Path,
        default=None,
        help="Optional sourceport_matching crosswalk.jsonl",
    )
    args = parser.parse_args(argv)
    stats = export_kotorxid(
        args.db,
        args.repo,
        args.out,
        crosswalk_jsonl=args.crosswalk,
        reports_dir=args.reports_dir,
    )
    for k, v in stats.items():
        print(f"{k}: {v:,d}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

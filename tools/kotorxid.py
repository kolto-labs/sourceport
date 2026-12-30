#!/usr/bin/env python3
"""Query the committed CC0 data/kotorxid/*.tsv cross-build metadata tables."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict, deque
import csv
import json
from pathlib import Path
import re
import sys
from typing import Any, Iterable

DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "kotorxid"

TSV_TABLES: tuple[tuple[str, str, str], ...] = (
    ("binaries", "binaries.tsv", "Retail K1/K2 builds"),
    ("logical_functions", "logical_functions.tsv", "Logical functions"),
    ("identities", "identities.tsv", "Cross-build identities"),
    ("logical_call_edges", "logical_call_edges.tsv", "Logical call edges"),
    ("types", "types.tsv", "Struct/class types"),
    ("sourceport_crosswalk", "sourceport_crosswalk.tsv", "Sourceport crosswalk rows"),
    ("recovered_c", "recovered_c.tsv", "Recovered C inventory"),
    ("shared_k1_targets", "shared_k1_targets.tsv", "Shared K1 targets"),
    ("unindexed_c_leads", "unindexed_c_leads.tsv", "Unindexed C leads"),
    ("supplemental_transfers", "supplemental_transfers.tsv", "Supplemental transfer receipts"),
    ("func_conventions", "func_conventions.tsv", "Calling conventions"),
    ("type_origins", "type_origins.tsv", "Type provenance origins"),
)

HEX_RE = re.compile(r"^0[xX][0-9a-fA-F]+$")


def normalize_addr(addr: str) -> str:
    """Normalize a hex virtual address to lowercase 0x... without leading zeroes."""
    raw = (addr or "").strip()
    if not raw:
        return ""
    try:
        return hex(int(raw, 16))
    except ValueError:
        return raw.lower()


def parse_int(val: str, default: int = 0) -> int:
    raw = (val or "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def iter_tsv(path: Path) -> Iterable[dict[str, str]]:
    if not path.is_file():
        return
    with path.open("r", encoding="utf-8", newline="") as fh:
        yield from csv.DictReader(fh, delimiter="\t")


def count_tsv_rows(path: Path) -> int:
    if not path.is_file():
        return 0
    with path.open("r", encoding="utf-8", newline="") as fh:
        total = -1
        for _ in fh:
            total += 1
        return max(total, 0)


def load_binaries(data_dir: Path) -> dict[int, dict[str, Any]]:
    binaries: dict[int, dict[str, Any]] = {}
    for row in iter_tsv(data_dir / "binaries.tsv"):
        bid = parse_int(row.get("id", ""), -1)
        if bid < 0:
            continue
        binaries[bid] = {
            "id": bid,
            "slug": row.get("slug", ""),
            "game": row.get("game", ""),
            "platform": row.get("platform", ""),
            "variant": row.get("variant", ""),
            "arch": row.get("arch", ""),
            "bits": parse_int(row.get("bits", ""), 0),
            "format": row.get("format", ""),
            "md5": row.get("md5", ""),
            "func_count": parse_int(row.get("func_count", ""), 0),
            "named_count": parse_int(row.get("named_count", ""), 0),
        }
    return binaries


def query_stats(data_dir: Path) -> dict[str, Any]:
    counts: dict[str, int] = {}
    tables: list[dict[str, Any]] = []
    for key, filename, label in TSV_TABLES:
        n = count_tsv_rows(data_dir / filename)
        counts[key] = n
        tables.append({"key": key, "file": filename, "label": label, "rows": n})

    binaries = load_binaries(data_dir)
    by_game = Counter(b["game"] for b in binaries.values() if b["game"])
    by_platform = Counter(b["platform"] for b in binaries.values() if b["platform"])

    crosswalk_matched = 0
    for row in iter_tsv(data_dir / "sourceport_crosswalk.tsv"):
        if (row.get("logical_id") or "").strip():
            crosswalk_matched += 1

    return {
        "counts": counts,
        "tables": tables,
        "crosswalk_matched": crosswalk_matched,
        "binaries_by_game": dict(sorted(by_game.items())),
        "binaries_by_platform": dict(sorted(by_platform.items())),
    }


def _match_rank(query_lower: str, row: dict[str, str], mangled_matches: set[int]) -> int | None:
    lid = parse_int(row.get("logical_id", ""), -1)
    best_name = (row.get("best_name") or "").lower()
    canon_class = (row.get("canon_class") or "").lower()
    canon_method = (row.get("canon_method") or "").lower()
    qualified = f"{canon_class}::{canon_method}" if canon_class and canon_method else canon_method
    best_sig = (row.get("best_signature") or "").lower()
    source_file = (row.get("source_file") or "").lower()

    if query_lower in (best_name, qualified, canon_method) or lid in mangled_matches:
        return 0
    if (
        best_name.startswith(query_lower)
        or qualified.startswith(query_lower)
        or canon_class.startswith(query_lower)
        or canon_method.startswith(query_lower)
    ):
        return 1
    if (
        query_lower in best_name
        or query_lower in qualified
        or query_lower in canon_class
        or query_lower in canon_method
        or query_lower in best_sig
        or query_lower in source_file
    ):
        return 2
    return None


def query_lookup(data_dir: Path, query: str, limit: int = 10) -> dict[str, Any]:
    q = query.strip()
    if not q:
        return {"query": query, "mode": "empty", "total_matches": 0, "results": []}

    binaries = load_binaries(data_dir)
    matched_lids: set[int] = set()
    mangled_lids: set[int] = set()
    mode = "text"

    if q.isdigit():
        mode = "logical_id"
        matched_lids.add(int(q))
    elif HEX_RE.match(q):
        mode = "address"
        target_addr = normalize_addr(q)
        for row in iter_tsv(data_dir / "identities.tsv"):
            if normalize_addr(row.get("addr", "")) == target_addr:
                lid = parse_int(row.get("logical_id", ""), -1)
                if lid >= 0:
                    matched_lids.add(lid)
        for row in iter_tsv(data_dir / "sourceport_crosswalk.tsv"):
            if target_addr in (
                normalize_addr(row.get("elf_addr", "")),
                normalize_addr(row.get("warehouse_addr", "")),
            ):
                lid = parse_int(row.get("logical_id", ""), -1)
                if lid >= 0:
                    matched_lids.add(lid)
        for row in iter_tsv(data_dir / "shared_k1_targets.tsv"):
            if target_addr in (
                normalize_addr(row.get("elf_address", "")),
                normalize_addr(row.get("target_address", "")),
            ):
                lid = parse_int(row.get("logical_id", ""), -1)
                if lid >= 0:
                    matched_lids.add(lid)
        for row in iter_tsv(data_dir / "recovered_c.tsv"):
            if normalize_addr(row.get("addr", "")) == target_addr:
                lid = parse_int(row.get("logical_id", ""), -1)
                if lid >= 0:
                    matched_lids.add(lid)
        for row in iter_tsv(data_dir / "supplemental_transfers.tsv"):
            if target_addr in (
                normalize_addr(row.get("target_address", "")),
                normalize_addr(row.get("source_gog_address", "")),
            ):
                lid = parse_int(row.get("logical_id", ""), -1)
                if lid >= 0:
                    matched_lids.add(lid)
        for row in iter_tsv(data_dir / "unindexed_c_leads.tsv"):
            if normalize_addr(row.get("target_address", "")) == target_addr:
                lid = parse_int(row.get("logical_id", ""), -1)
                if lid >= 0:
                    matched_lids.add(lid)
    else:
        q_lower = q.lower()
        for row in iter_tsv(data_dir / "sourceport_crosswalk.tsv"):
            mangled = (row.get("mangled") or "").lower()
            if q_lower == mangled:
                lid = parse_int(row.get("logical_id", ""), -1)
                if lid >= 0:
                    mangled_lids.add(lid)
                    matched_lids.add(lid)
            elif q_lower in mangled:
                lid = parse_int(row.get("logical_id", ""), -1)
                if lid >= 0:
                    matched_lids.add(lid)
        for row in iter_tsv(data_dir / "shared_k1_targets.tsv"):
            mangled = (row.get("mangled") or "").lower()
            if q_lower == mangled:
                lid = parse_int(row.get("logical_id", ""), -1)
                if lid >= 0:
                    mangled_lids.add(lid)
                    matched_lids.add(lid)
            elif q_lower in mangled:
                lid = parse_int(row.get("logical_id", ""), -1)
                if lid >= 0:
                    matched_lids.add(lid)

    candidates: list[tuple[int, int, int, dict[str, Any]]] = []
    q_lower = q.lower()
    for row in iter_tsv(data_dir / "logical_functions.tsv"):
        lid = parse_int(row.get("logical_id", ""), -1)
        if lid < 0:
            continue
        rank: int | None
        if mode in ("logical_id", "address"):
            rank = 0 if lid in matched_lids else None
        else:
            rank = _match_rank(q_lower, row, mangled_lids)
            if rank is None and lid in matched_lids:
                rank = 1
        if rank is None:
            continue
        n_members = parse_int(row.get("n_members", ""), 0)
        candidates.append(
            (
                rank,
                -n_members,
                lid,
                {
                    "logical_id": lid,
                    "game": row.get("game", ""),
                    "canon_class": row.get("canon_class", ""),
                    "canon_method": row.get("canon_method", ""),
                    "best_name": row.get("best_name", ""),
                    "best_signature": row.get("best_signature", ""),
                    "source_file": row.get("source_file", ""),
                    "n_members": n_members,
                },
            )
        )

    candidates.sort(key=lambda item: (item[0], item[1], item[2]))
    total_matches = len(candidates)
    selected = [item[3] for item in candidates[: max(limit, 0)]]
    selected_ids = {item["logical_id"] for item in selected}

    if not selected_ids:
        return {"query": query, "mode": mode, "total_matches": 0, "results": []}

    identities_by_lid: dict[int, list[dict[str, Any]]] = defaultdict(list)
    id_keys_needed: set[tuple[int, str]] = set()
    for row in iter_tsv(data_dir / "identities.tsv"):
        lid = parse_int(row.get("logical_id", ""), -1)
        if lid not in selected_ids:
            continue
        bid = parse_int(row.get("binary_id", ""), -1)
        addr = row.get("addr", "")
        binfo = binaries.get(bid, {})
        identities_by_lid[lid].append(
            {
                "binary_id": bid,
                "slug": binfo.get("slug", f"binary#{bid}"),
                "game": binfo.get("game", ""),
                "platform": binfo.get("platform", ""),
                "arch": binfo.get("arch", ""),
                "bits": binfo.get("bits", 0),
                "addr": addr,
                "confidence": row.get("confidence", ""),
                "method": row.get("method", ""),
            }
        )
        id_keys_needed.add((bid, normalize_addr(addr)))

    conventions_by_key: dict[tuple[int, str], dict[str, str]] = {}
    if id_keys_needed:
        for row in iter_tsv(data_dir / "func_conventions.tsv"):
            key = (parse_int(row.get("binary_id", ""), -1), normalize_addr(row.get("addr", "")))
            if key in id_keys_needed:
                conventions_by_key[key] = {
                    "binary_id": str(key[0]),
                    "addr": row.get("addr", ""),
                    "deco_class": row.get("deco_class", ""),
                    "stack_bytes": row.get("stack_bytes", ""),
                    "fastcall_n": row.get("fastcall_n", ""),
                    "class_source": row.get("class_source", ""),
                    "n_source": row.get("n_source", ""),
                }

    crosswalk_by_lid: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for row in iter_tsv(data_dir / "sourceport_crosswalk.tsv"):
        lid = parse_int(row.get("logical_id", ""), -1)
        if lid not in selected_ids:
            continue
        crosswalk_by_lid[lid].append(
            {
                "game": row.get("game", ""),
                "mangled": row.get("mangled", ""),
                "src": row.get("src", ""),
                "line": parse_int(row.get("line", ""), 0),
                "elf_addr": row.get("elf_addr", ""),
                "warehouse_addr": row.get("warehouse_addr", ""),
                "confidence": row.get("confidence", ""),
                "method": row.get("method", ""),
            }
        )

    recovered_by_lid: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for row in iter_tsv(data_dir / "recovered_c.tsv"):
        lid = parse_int(row.get("logical_id", ""), -1)
        if lid not in selected_ids:
            continue
        recovered_by_lid[lid].append(
            {
                "binary_id": parse_int(row.get("binary_id", ""), -1),
                "program": row.get("program", ""),
                "addr": row.get("addr", ""),
                "name": row.get("name", ""),
                "size": parse_int(row.get("size", ""), 0),
                "convention": row.get("convention", ""),
                "source_sha256": row.get("source_sha256", ""),
                "verification_status": row.get("verification_status", ""),
            }
        )

    transfers_by_lid: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for row in iter_tsv(data_dir / "supplemental_transfers.tsv"):
        lid = parse_int(row.get("logical_id", ""), -1)
        if lid not in selected_ids:
            continue
        transfers_by_lid[lid].append(
            {
                "target_package": row.get("target_package", ""),
                "target_address": row.get("target_address", ""),
                "source_gog_address": row.get("source_gog_address", ""),
                "symbol": row.get("symbol", ""),
                "basis": row.get("basis", ""),
                "verdict": row.get("verdict", ""),
                "source_integrity": row.get("source_integrity", ""),
                "source_sha256": row.get("source_sha256", ""),
                "receipt_sha256": row.get("receipt_sha256", ""),
                "target_image_sha256": row.get("target_image_sha256", ""),
                "claim": row.get("claim", ""),
            }
        )

    shared_k1_by_lid: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for row in iter_tsv(data_dir / "shared_k1_targets.tsv"):
        lid = parse_int(row.get("logical_id", ""), -1)
        if lid not in selected_ids:
            continue
        shared_k1_by_lid[lid].append(
            {
                "game": row.get("game", ""),
                "mangled": row.get("mangled", ""),
                "source": row.get("source", ""),
                "elf_address": row.get("elf_address", ""),
                "target_address": row.get("target_address", ""),
                "warehouse_func_id": row.get("warehouse_func_id", ""),
                "status": row.get("status", ""),
                "c_representation_ids": row.get("c_representation_ids", ""),
                "package_c_ids": row.get("package_c_ids", ""),
            }
        )

    leads_by_lid: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for row in iter_tsv(data_dir / "unindexed_c_leads.tsv"):
        lid = parse_int(row.get("logical_id", ""), -1)
        if lid not in selected_ids:
            continue
        bid = parse_int(row.get("target_binary_id", ""), -1)
        leads_by_lid[lid].append(
            {
                "target_binary_id": bid,
                "target_slug": binaries.get(bid, {}).get("slug", f"binary#{bid}"),
                "target_address": row.get("target_address", ""),
                "target_name": row.get("target_name", ""),
                "c_representation_id": row.get("c_representation_id", ""),
                "identity_confidence": row.get("identity_confidence", ""),
                "identity_method": row.get("identity_method", ""),
                "status": row.get("status", ""),
            }
        )

    results: list[dict[str, Any]] = []
    for entry in selected:
        lid = entry["logical_id"]
        id_list = sorted(identities_by_lid.get(lid, []), key=lambda r: (r["binary_id"], r["addr"]))
        conventions: list[dict[str, Any]] = []
        for ident in id_list:
            conv = conventions_by_key.get((ident["binary_id"], normalize_addr(ident["addr"])))
            if conv:
                conv_entry = {
                    "binary_id": ident["binary_id"],
                    "slug": ident["slug"],
                    "addr": ident["addr"],
                    "deco_class": conv["deco_class"],
                    "stack_bytes": conv["stack_bytes"],
                    "fastcall_n": conv["fastcall_n"],
                    "class_source": conv["class_source"],
                    "n_source": conv["n_source"],
                }
                ident["convention"] = conv_entry
                conventions.append(conv_entry)

        results.append(
            {
                **entry,
                "identities": id_list,
                "sourceport_crosswalk": crosswalk_by_lid.get(lid, []),
                "recovered_c": recovered_by_lid.get(lid, []),
                "supplemental_transfers": transfers_by_lid.get(lid, []),
                "shared_k1_targets": shared_k1_by_lid.get(lid, []),
                "unindexed_c_leads": leads_by_lid.get(lid, []),
                "conventions": conventions,
            }
        )

    return {
        "query": query,
        "mode": mode,
        "total_matches": total_matches,
        "results": results,
    }


def query_call_graph(
    data_dir: Path,
    logical_id: int,
    direction: str,
    depth: int = 1,
    limit: int = 50,
) -> dict[str, Any]:
    if direction not in ("callers", "callees"):
        raise ValueError(f"unsupported direction: {direction}")
    if depth < 1 or depth > 3:
        raise ValueError("depth must be between 1 and 3")

    adj: dict[int, list[int]] = defaultdict(list)
    for row in iter_tsv(data_dir / "logical_call_edges.tsv"):
        caller = parse_int(row.get("caller_logical_id", ""), -1)
        callee = parse_int(row.get("callee_logical_id", ""), -1)
        if caller < 0 or callee < 0:
            continue
        if direction == "callees":
            adj[caller].append(callee)
        else:
            adj[callee].append(caller)

    visited: set[int] = {logical_id}
    queue: deque[tuple[int, int]] = deque([(logical_id, 0)])
    traversed: list[tuple[int, int, int]] = []  # (node_id, depth, via_id)

    while queue:
        cur, cur_depth = queue.popleft()
        if cur_depth >= depth:
            continue
        for nxt in sorted(set(adj.get(cur, ()))):
            if nxt in visited:
                continue
            visited.add(nxt)
            traversed.append((nxt, cur_depth + 1, cur))
            queue.append((nxt, cur_depth + 1))

    total_found = len(traversed)
    sliced = traversed[: max(limit, 0)]
    needed_ids = {logical_id} | {n for n, _, _ in sliced}

    fn_meta: dict[int, dict[str, Any]] = {}
    for row in iter_tsv(data_dir / "logical_functions.tsv"):
        lid = parse_int(row.get("logical_id", ""), -1)
        if lid in needed_ids:
            fn_meta[lid] = {
                "logical_id": lid,
                "game": row.get("game", ""),
                "canon_class": row.get("canon_class", ""),
                "canon_method": row.get("canon_method", ""),
                "best_name": row.get("best_name", ""),
                "n_members": parse_int(row.get("n_members", ""), 0),
            }

    cw_by_lid: dict[int, list[str]] = defaultdict(list)
    for row in iter_tsv(data_dir / "sourceport_crosswalk.tsv"):
        lid = parse_int(row.get("logical_id", ""), -1)
        if lid in needed_ids:
            src = row.get("src", "")
            line = row.get("line", "")
            loc = f"{src}:{line}" if src and line else src
            if loc and loc not in cw_by_lid[lid]:
                cw_by_lid[lid].append(loc)

    root = fn_meta.get(logical_id)
    if root is not None:
        root = {**root, "sourceport_locations": cw_by_lid.get(logical_id, [])}

    nodes: list[dict[str, Any]] = []
    for nid, d, via in sliced:
        meta = fn_meta.get(
            nid,
            {
                "logical_id": nid,
                "game": "",
                "canon_class": "",
                "canon_method": "",
                "best_name": f"logical#{nid}",
                "n_members": 0,
            },
        )
        nodes.append(
            {
                **meta,
                "depth": d,
                "via_logical_id": via,
                "sourceport_locations": cw_by_lid.get(nid, []),
            }
        )

    return {
        "root_logical_id": logical_id,
        "root": root,
        "direction": direction,
        "depth": depth,
        "total_found": total_found,
        "nodes": nodes,
    }


def query_types(data_dir: Path, query: str, limit: int = 25) -> dict[str, Any]:
    q = query.strip()
    q_lower = q.lower()
    if not q_lower:
        return {"query": query, "total_matches": 0, "results": []}

    binaries = load_binaries(data_dir)
    origins_by_key: dict[tuple[int, str], list[dict[str, Any]]] = defaultdict(list)
    for row in iter_tsv(data_dir / "type_origins.tsv"):
        name = row.get("name", "")
        if q_lower not in name.lower():
            continue
        bid = parse_int(row.get("binary_id", ""), -1)
        origins_by_key[(bid, name)].append(
            {
                "donor_slug": row.get("donor_slug", ""),
                "donor_game": row.get("donor_game", ""),
                "size": parse_int(row.get("size", ""), 0),
            }
        )

    matched_keys: set[tuple[int, str]] = set()
    candidates: list[tuple[int, str, int, dict[str, Any]]] = []

    def _name_rank(name: str) -> int:
        nl = name.lower()
        if nl == q_lower:
            return 0
        if nl.startswith(q_lower):
            return 1
        return 2

    for row in iter_tsv(data_dir / "types.tsv"):
        name = row.get("name", "")
        if q_lower not in name.lower():
            continue
        bid = parse_int(row.get("binary_id", ""), -1)
        binfo = binaries.get(bid, {})
        key = (bid, name)
        matched_keys.add(key)
        candidates.append(
            (
                _name_rank(name),
                name.lower(),
                bid,
                {
                    "binary_id": bid,
                    "slug": binfo.get("slug", f"binary#{bid}"),
                    "game": binfo.get("game", ""),
                    "platform": binfo.get("platform", ""),
                    "name": name,
                    "kind": row.get("kind", ""),
                    "size": parse_int(row.get("size", ""), 0),
                    "n_fields": parse_int(row.get("n_fields", ""), 0),
                    "origins": origins_by_key.get(key, []),
                },
            )
        )

    for key, origins in origins_by_key.items():
        if key in matched_keys:
            continue
        bid, name = key
        binfo = binaries.get(bid, {})
        candidates.append(
            (
                _name_rank(name),
                name.lower(),
                bid,
                {
                    "binary_id": bid,
                    "slug": binfo.get("slug", f"binary#{bid}"),
                    "game": binfo.get("game", ""),
                    "platform": binfo.get("platform", ""),
                    "name": name,
                    "kind": "",
                    "size": origins[0]["size"] if origins else 0,
                    "n_fields": 0,
                    "origins": origins,
                },
            )
        )

    candidates.sort(key=lambda item: (item[0], item[1], item[2]))
    total_matches = len(candidates)
    results = [item[3] for item in candidates[: max(limit, 0)]]
    return {"query": query, "total_matches": total_matches, "results": results}


def query_leads(
    data_dir: Path,
    limit: int = 25,
    status: str | None = None,
) -> dict[str, Any]:
    binaries = load_binaries(data_dir)
    status_filter = status.strip().lower() if status else ""
    status_counts: Counter[str] = Counter()
    rows: list[dict[str, Any]] = []

    for row in iter_tsv(data_dir / "unindexed_c_leads.tsv"):
        row_status = row.get("status", "")
        if status_filter and status_filter not in row_status.lower():
            continue
        status_counts[row_status] += 1
        rows.append(row)

    total_matches = len(rows)
    sliced = rows[: max(limit, 0)]
    needed_lids = {parse_int(r.get("logical_id", ""), -1) for r in sliced}

    fn_names: dict[int, str] = {}
    if needed_lids:
        for row in iter_tsv(data_dir / "logical_functions.tsv"):
            lid = parse_int(row.get("logical_id", ""), -1)
            if lid in needed_lids:
                fn_names[lid] = row.get("best_name", "")

    results: list[dict[str, Any]] = []
    for row in sliced:
        lid = parse_int(row.get("logical_id", ""), -1)
        bid = parse_int(row.get("target_binary_id", ""), -1)
        binfo = binaries.get(bid, {})
        results.append(
            {
                "logical_id": lid,
                "best_name": fn_names.get(lid, ""),
                "target_binary_id": bid,
                "target_slug": binfo.get("slug", f"binary#{bid}"),
                "target_address": row.get("target_address", ""),
                "target_name": row.get("target_name", ""),
                "c_representation_id": row.get("c_representation_id", ""),
                "identity_confidence": row.get("identity_confidence", ""),
                "identity_method": row.get("identity_method", ""),
                "status": row.get("status", ""),
            }
        )

    return {
        "status_filter": status or "",
        "total_matches": total_matches,
        "status_counts": dict(sorted(status_counts.items())),
        "results": results,
    }


def format_stats(data: dict[str, Any]) -> str:
    lines = ["kotorxid dataset summary", ""]
    width = max(len(t["label"]) for t in data["tables"])
    for tbl in data["tables"]:
        lines.append(f"  {tbl['label']:<{width}}  {tbl['rows']:>8,}  ({tbl['file']})")
    lines.append("")
    games = ", ".join(f"{k}={v}" for k, v in data["binaries_by_game"].items())
    plats = ", ".join(f"{k}={v}" for k, v in data["binaries_by_platform"].items())
    lines.append(f"  Builds by game:     {games or 'none'}")
    lines.append(f"  Builds by platform: {plats or 'none'}")
    lines.append(f"  Crosswalk matched:  {data['crosswalk_matched']:,}")
    return "\n".join(lines)


def format_lookup(data: dict[str, Any]) -> str:
    results = data["results"]
    if not results:
        return f"No logical functions matched {data['query']!r}."

    lines = [
        f"Showing {len(results)} of {data['total_matches']} match(es) for {data['query']!r} "
        f"(mode: {data['mode']})"
    ]
    for item in results:
        lines.append("")
        header = f"[{item['logical_id']}] {item['best_name']} ({item['game']}, {item['n_members']} members)"
        lines.append(header)
        lines.append("-" * len(header))
        if item["best_signature"]:
            lines.append(f"  Signature:   {item['best_signature']}")
        if item["source_file"]:
            lines.append(f"  Source hint: {item['source_file']}")

        cw = item["sourceport_crosswalk"]
        if cw:
            lines.append("  Sourceport C++:")
            for r in cw:
                loc = f"{r['src']}:{r['line']}" if r["line"] else r["src"]
                lines.append(
                    f"    {r['game']:<6} {loc}  {r['mangled']}  "
                    f"(elf={r['elf_addr']}, wh={r['warehouse_addr']}, {r['method']} {r['confidence']})"
                )

        idents = item["identities"]
        if idents:
            lines.append(f"  Cross-build identities ({len(idents)}):")
            for r in idents:
                conv_str = ""
                conv = r.get("convention")
                if conv:
                    parts = [conv["deco_class"]]
                    if conv["stack_bytes"]:
                        parts.append(f"stack={conv['stack_bytes']}")
                    if conv["fastcall_n"]:
                        parts.append(f"fastcall={conv['fastcall_n']}")
                    conv_str = f"  [conv: {', '.join(parts)}]"
                lines.append(
                    f"    #{r['binary_id']:<2} {r['slug']:<46} {r['addr']:<12} "
                    f"{r['method']} ({r['confidence']}){conv_str}"
                )

        convs = item["conventions"]
        if convs:
            lines.append(f"  Calling conventions ({len(convs)}):")
            for c in convs:
                lines.append(
                    f"    #{c['binary_id']:<2} {c['slug']} @ {c['addr']}: "
                    f"deco={c['deco_class']} stack_bytes={c['stack_bytes'] or '-'} "
                    f"fastcall_n={c['fastcall_n'] or '-'} "
                    f"(class_src={c['class_source']}, n_src={c['n_source']})"
                )

        recs = item["recovered_c"]
        if recs:
            lines.append(f"  Recovered C receipts ({len(recs)}):")
            for r in recs:
                sha = r["source_sha256"][:12] if r["source_sha256"] else "-"
                lines.append(
                    f"    {r['program']} @ {r['addr'] or '-'}  {r['name']}  "
                    f"size={r['size']} conv={r['convention']} sha256={sha}  [{r['verification_status']}]"
                )

        transfers = item["supplemental_transfers"]
        if transfers:
            lines.append(f"  Supplemental transfer receipts ({len(transfers)}):")
            for t in transfers:
                sha = t["source_sha256"][:12] if t["source_sha256"] else "-"
                lines.append(
                    f"    {t['target_package']} @ {t['target_address']} (gog={t['source_gog_address']})  "
                    f"{t['symbol']}  verdict={t['verdict']} ({t['source_integrity']}) sha256={sha}"
                )

        sk1 = item["shared_k1_targets"]
        if sk1:
            lines.append(f"  Shared K1 targets ({len(sk1)}):")
            for s in sk1:
                c_rep = s["c_representation_ids"] or "-"
                lines.append(
                    f"    {s['source']}  elf={s['elf_address']} target={s['target_address']}  "
                    f"[{s['status']}]  c_rep={c_rep}"
                )

        leads = item["unindexed_c_leads"]
        if leads:
            lines.append(f"  Unindexed C leads ({len(leads)}):")
            for ld in leads:
                lines.append(
                    f"    {ld['target_slug']} @ {ld['target_address']}  {ld['c_representation_id']}  "
                    f"[{ld['status']}] ({ld['identity_method']} {ld['identity_confidence']})"
                )

    return "\n".join(lines)


def format_call_graph(data: dict[str, Any]) -> str:
    root = data["root"]
    root_id = data["root_logical_id"]
    direction = data["direction"]
    if root is None:
        return f"Logical function {root_id} not found."

    loc_str = f" [{', '.join(root['sourceport_locations'])}]" if root["sourceport_locations"] else ""
    lines = [
        f"[{root_id}] {root['best_name']} ({root['game']}, {root['n_members']} members){loc_str}",
        f"{direction.capitalize()} (depth<={data['depth']}): showing {len(data['nodes'])} of {data['total_found']}",
    ]
    if not data["nodes"]:
        lines.append("  (none)")
        return "\n".join(lines)

    for node in data["nodes"]:
        indent = "  " * node["depth"]
        locs = f"  [{', '.join(node['sourceport_locations'])}]" if node["sourceport_locations"] else ""
        lines.append(
            f"{indent}d{node['depth']} [{node['logical_id']}] {node['best_name']} "
            f"({node['game']}, {node['n_members']} members, via={node['via_logical_id']}){locs}"
        )
    return "\n".join(lines)


def format_types(data: dict[str, Any]) -> str:
    results = data["results"]
    if not results:
        return f"No types matched {data['query']!r}."

    lines = [f"Showing {len(results)} of {data['total_matches']} type match(es) for {data['query']!r}:"]
    for item in results:
        origin_parts = [
            f"{o['donor_slug']} ({o['donor_game']}, size={o['size']})"
            for o in item["origins"]
        ]
        origin_str = f"  origin={'; '.join(origin_parts)}" if origin_parts else ""
        lines.append(
            f"  {item['name']}  [{item['kind'] or 'type'} size={item['size']} fields={item['n_fields']}]  "
            f"#{item['binary_id']} {item['slug']}{origin_str}"
        )
    return "\n".join(lines)


def format_leads(data: dict[str, Any]) -> str:
    results = data["results"]
    filt = f" matching status={data['status_filter']!r}" if data["status_filter"] else ""
    if not results:
        return f"No unindexed C leads found{filt}."

    lines = [f"Showing {len(results)} of {data['total_matches']} unindexed C lead(s){filt}:"]
    if data["status_counts"]:
        summary = ", ".join(f"{k}={v}" for k, v in data["status_counts"].items())
        lines.append(f"  Status breakdown: {summary}")
    for item in results:
        lines.append(
            f"  [{item['logical_id']}] {item['target_name']}  "
            f"{item['target_slug']} @ {item['target_address']}  "
            f"rep={item['c_representation_id']}  "
            f"[{item['status']}] ({item['identity_method']} {item['identity_confidence']})"
        )
    return "\n".join(lines)


def _positive_depth(raw: str) -> int:
    try:
        val = int(raw)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"invalid integer: {raw}") from exc
    if val < 1 or val > 3:
        raise argparse.ArgumentTypeError("depth must be between 1 and 3")
    return val


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="kotorxid.py",
        description="Query committed CC0 data/kotorxid/*.tsv tables without SQLite.",
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=DEFAULT_DATA_DIR,
        help="Path to kotorxid TSV directory (default: data/kotorxid).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_stats = sub.add_parser("stats", help="Show summary counts across all 12 TSV tables.")
    p_stats.add_argument("--json", action="store_true", help="Emit JSON output.")

    p_lookup = sub.add_parser(
        "lookup",
        help="Search logical functions by logical_id, hex address, class/method, or mangled symbol.",
    )
    p_lookup.add_argument("query", help="Logical ID, 0x... address, class/method substring, or mangled symbol.")
    p_lookup.add_argument("--limit", type=int, default=10, help="Maximum results to return (default: 10).")
    p_lookup.add_argument("--json", action="store_true", help="Emit JSON output.")

    for name, help_text in (
        ("callers", "Traverse callers of a logical_id over logical_call_edges.tsv."),
        ("callees", "Traverse callees of a logical_id over logical_call_edges.tsv."),
    ):
        p_cg = sub.add_parser(name, help=help_text)
        p_cg.add_argument("logical_id", type=int, help="Root logical_id to traverse from.")
        p_cg.add_argument(
            "--depth",
            type=_positive_depth,
            default=1,
            help="Traversal depth from 1 to 3 (default: 1).",
        )
        p_cg.add_argument("--limit", type=int, default=50, help="Maximum nodes to return (default: 50).")
        p_cg.add_argument("--json", action="store_true", help="Emit JSON output.")

    p_types = sub.add_parser("types", help="Search types.tsv and type_origins.tsv by struct/class name.")
    p_types.add_argument("query", help="Struct or class name substring.")
    p_types.add_argument("--limit", type=int, default=25, help="Maximum results to return (default: 25).")
    p_types.add_argument("--json", action="store_true", help="Emit JSON output.")

    p_leads = sub.add_parser("leads", help="List unindexed C leads from unindexed_c_leads.tsv.")
    p_leads.add_argument("--limit", type=int, default=25, help="Maximum leads to return (default: 25).")
    p_leads.add_argument("--status", default="", help="Filter by status substring.")
    p_leads.add_argument("--json", action="store_true", help="Emit JSON output.")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    data_dir: Path = args.data_dir

    if not data_dir.is_dir():
        print(f"error: data directory not found: {data_dir}", file=sys.stderr)
        return 2

    if args.command == "stats":
        payload = query_stats(data_dir)
        text = json.dumps(payload, indent=2) if args.json else format_stats(payload)
        print(text)
        return 0

    if args.command == "lookup":
        payload = query_lookup(data_dir, args.query, limit=args.limit)
        text = json.dumps(payload, indent=2) if args.json else format_lookup(payload)
        print(text)
        return 0

    if args.command in ("callers", "callees"):
        payload = query_call_graph(
            data_dir,
            args.logical_id,
            direction=args.command,
            depth=args.depth,
            limit=args.limit,
        )
        text = json.dumps(payload, indent=2) if args.json else format_call_graph(payload)
        print(text)
        return 0 if payload["root"] is not None else 1

    if args.command == "types":
        payload = query_types(data_dir, args.query, limit=args.limit)
        text = json.dumps(payload, indent=2) if args.json else format_types(payload)
        print(text)
        return 0

    if args.command == "leads":
        payload = query_leads(data_dir, limit=args.limit, status=args.status or None)
        text = json.dumps(payload, indent=2) if args.json else format_leads(payload)
        print(text)
        return 0

    parser.error(f"unknown command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

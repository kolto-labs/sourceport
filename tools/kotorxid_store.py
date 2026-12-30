"""Shared stdlib-only store, schema, and join helpers for data/kotorxid/*.tsv."""

from __future__ import annotations

from collections import defaultdict
import csv
from pathlib import Path
import re
from typing import Any, Iterable, Iterator, NamedTuple, Sequence

HEX_RE = re.compile(r"^0[xX][0-9a-fA-F]+$")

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

TABLE_SCHEMAS: dict[str, tuple[str, ...]] = {
    "binaries": (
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
    ),
    "logical_functions": (
        "logical_id",
        "game",
        "canon_class",
        "canon_method",
        "best_name",
        "best_signature",
        "source_file",
        "n_members",
    ),
    "identities": (
        "logical_id",
        "binary_id",
        "addr",
        "confidence",
        "method",
    ),
    "logical_call_edges": (
        "caller_logical_id",
        "callee_logical_id",
    ),
    "types": (
        "binary_id",
        "name",
        "kind",
        "size",
        "n_fields",
    ),
    "sourceport_crosswalk": (
        "game",
        "mangled",
        "src",
        "line",
        "elf_addr",
        "warehouse_addr",
        "logical_id",
        "confidence",
        "method",
    ),
    "recovered_c": (
        "logical_id",
        "binary_id",
        "program",
        "addr",
        "name",
        "size",
        "convention",
        "source_sha256",
        "verification_status",
    ),
    "shared_k1_targets": (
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
    ),
    "unindexed_c_leads": (
        "logical_id",
        "target_binary_id",
        "target_address",
        "target_name",
        "c_representation_id",
        "identity_confidence",
        "identity_method",
        "status",
    ),
    "supplemental_transfers": (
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
    ),
    "func_conventions": (
        "binary_id",
        "addr",
        "deco_class",
        "stack_bytes",
        "fastcall_n",
        "class_source",
        "n_source",
    ),
    "type_origins": (
        "binary_id",
        "name",
        "donor_slug",
        "donor_game",
        "size",
    ),
}


class BinaryCatalog(NamedTuple):
    """Loaded binaries.tsv rows plus id lookup maps."""

    rows: list[dict[str, Any]]
    by_id: dict[int, dict[str, Any]]
    id_to_idx: dict[int, int]


def normalize_addr(raw: str) -> str:
    """Normalize a hex virtual address to lowercase 0x... without leading zeroes."""
    s = (raw or "").strip()
    if not s:
        return ""
    try:
        return hex(int(s, 16))
    except ValueError:
        return s.lower()


def parse_int(raw: object, default: int = 0) -> int:
    """Parse an integer value, returning *default* on None, empty, or invalid input."""
    if raw is None:
        return default
    if isinstance(raw, bool):
        return int(raw)
    if isinstance(raw, int):
        return raw
    s = str(raw).strip()
    if not s:
        return default
    try:
        return int(s)
    except ValueError:
        return default


def addr_key(binary_id: int, addr: str) -> tuple[int, str]:
    """Build a canonical (binary_id, normalized_addr) join key."""
    return (binary_id, normalize_addr(addr))


def iter_tsv(path: Path) -> Iterator[dict[str, str]]:
    """Yield rows from a UTF-8 TSV file as dicts; yields nothing if missing."""
    if not path.is_file():
        return
    with path.open("r", encoding="utf-8", newline="") as fh:
        yield from csv.DictReader(fh, delimiter="\t")


def read_tsv(path: Path) -> list[dict[str, str]]:
    """Read all rows from a UTF-8 TSV file as a list of dicts."""
    return list(iter_tsv(path))


def write_tsv(
    path: Path,
    columns: Sequence[str],
    rows: Iterable[Sequence[object]],
) -> int:
    """Write *columns* header and *rows* to a UTF-8 TSV file, returning row count."""
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, delimiter="\t", lineterminator="\n")
        writer.writerow(columns)
        for row in rows:
            writer.writerow(row)
            count += 1
    return count


def count_tsv_rows(path: Path) -> int:
    """Count data rows (excluding header) in a TSV file; returns 0 if missing."""
    if not path.is_file():
        return 0
    with path.open("r", encoding="utf-8", newline="") as fh:
        total = -1
        for _ in fh:
            total += 1
        return max(total, 0)


def load_binaries(data_dir: Path) -> BinaryCatalog:
    """Load binaries.tsv into ordered rows, id->row, and id->idx mappings."""
    rows: list[dict[str, Any]] = []
    by_id: dict[int, dict[str, Any]] = {}
    id_to_idx: dict[int, int] = {}
    for raw in iter_tsv(data_dir / "binaries.tsv"):
        bid = parse_int(raw.get("id", ""), -1)
        if bid < 0:
            continue
        entry: dict[str, Any] = {
            "id": bid,
            "slug": raw.get("slug", ""),
            "game": raw.get("game", ""),
            "platform": raw.get("platform", ""),
            "variant": raw.get("variant", ""),
            "arch": raw.get("arch", ""),
            "bits": parse_int(raw.get("bits", ""), 0),
            "format": raw.get("format", ""),
            "md5": raw.get("md5", ""),
            "func_count": parse_int(raw.get("func_count", ""), 0),
            "named_count": parse_int(raw.get("named_count", ""), 0),
        }
        id_to_idx[bid] = len(rows)
        rows.append(entry)
        by_id[bid] = entry
    return BinaryCatalog(rows=rows, by_id=by_id, id_to_idx=id_to_idx)


def group_rows_by_logical_id(
    rows: Iterable[dict[str, str]],
    filter_lids: set[int] | None = None,
    field: str = "logical_id",
) -> dict[int, list[dict[str, str]]]:
    """Group TSV row dicts by integer logical_id, optionally restricted to *filter_lids*."""
    grouped: dict[int, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        lid = parse_int(row.get(field, ""), -1)
        if lid < 0:
            continue
        if filter_lids is not None and lid not in filter_lids:
            continue
        grouped[lid].append(row)
    return grouped


def index_by_binary_addr(
    rows: Iterable[dict[str, str]],
    keys_needed: set[tuple[int, str]] | None = None,
    binary_field: str = "binary_id",
    addr_field: str = "addr",
) -> dict[tuple[int, str], dict[str, str]]:
    """Index TSV row dicts by canonical (binary_id, normalize_addr(addr))."""
    indexed: dict[tuple[int, str], dict[str, str]] = {}
    for row in rows:
        bid = parse_int(row.get(binary_field, ""), -1)
        if bid < 0:
            continue
        key = addr_key(bid, row.get(addr_field, ""))
        if keys_needed is not None and key not in keys_needed:
            continue
        indexed[key] = row
    return indexed

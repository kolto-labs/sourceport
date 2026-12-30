#!/usr/bin/env python3
"""Build static GitHub Pages kotorxid Explorer from committed data/kotorxid/ and src/."""

from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import datetime, timezone
import html
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

from kotorxid_store import (
    addr_key,
    group_rows_by_logical_id,
    iter_tsv,
    load_binaries,
    parse_int,
    read_tsv,
)

GITHUB_REMOTE_RE = re.compile(r"github\.com[:/]([^/\s]+/[^/\s]+?)(?:\.git)?/?$")
VALID_CLASS_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(?:::[A-Za-z_][A-Za-z0-9_]*)*$")
OBJC_CATEGORY_RE = re.compile(r"^objc::Categories::([A-Za-z_][A-Za-z0-9_]*)\([^()]*\)$")
SRC_EXTS = frozenset({".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp", ".hxx"})
MAX_EDGES_PER_NODE = 24
MAX_SIMILAR = 6

CATALOG_FIELDS: tuple[str, ...] = (
    "id",
    "logicalId",
    "game",
    "clsIdx",
    "name",
    "signature",
    "srcIdx",
    "srcLine",
    "mangled",
    "nMembers",
    "identities",
    "callees",
    "callers",
    "similar",
    "recoveredC",
    "k1Shared",
    "transfers",
    "conventions",
)


def encode_row(record: dict, fields: tuple[str, ...] | list[str] = CATALOG_FIELDS) -> list:
    """Pack a field-keyed row dict into a positional list ordered by `fields`."""
    return [record[name] for name in fields]


def normalize_class_name(raw: str) -> str:
    """Normalize a raw Ghidra canon_class value into a clean C++ class/namespace or ''."""
    s = (raw or "").strip()
    if not s:
        return ""

    # Strip macOS/iOS dylib or framework path prefixes; drop bare library paths.
    if s.startswith("/"):
        if "::" not in s:
            return ""
        s = s.split("::", 1)[1].strip()

    # Strip anonymous namespace fragments; drop bare anonymous namespace entries.
    for prefix in ("(anonymous namespace)::", "namespace)::"):
        if s.startswith(prefix):
            s = s[len(prefix) :].strip()
            break
    if s in ("namespace)", "(anonymous namespace)"):
        return ""

    # Strip leading pointer marker or glued return-type pointer prefix (e.g. *CExoResMan, CAurObject*Scene).
    if "*" in s:
        s = s.rsplit("*", 1)[-1].strip()

    # Unwrap Objective-C category notation (e.g. objc::Categories::NSString(Base64) -> NSString).
    m_objc = OBJC_CATEGORY_RE.match(s)
    if m_objc:
        s = m_objc.group(1)

    if not VALID_CLASS_RE.match(s):
        return ""
    return s


def detect_repo_slug(repo_root: Path) -> str:
    env_slug = os.environ.get("GITHUB_REPOSITORY", "").strip()
    if env_slug and "/" in env_slug:
        return env_slug
    for cmd in (
        ["git", "-C", str(repo_root), "remote", "get-url", "origin"],
        ["git", "-C", str(repo_root), "remote", "-v"],
    ):
        try:
            out = subprocess.check_output(cmd, stderr=subprocess.DEVNULL, text=True)
        except (OSError, subprocess.CalledProcessError):
            continue
        m = GITHUB_REMOTE_RE.search(out)
        if m:
            return m.group(1)
    return ""


def detect_branch() -> str:
    return os.environ.get("GITHUB_REF_NAME", "").strip() or "main"


def index_kotorxid(
    data_dir: Path,
    repo_slug: str = "",
    branch: str = "main",
) -> dict:
    bin_catalog = load_binaries(data_dir)
    bin_id_to_idx = bin_catalog.id_to_idx
    binaries = [
        {
            "id": b["id"],
            "slug": b["slug"],
            "game": b["game"],
            "platform": b["platform"],
            "arch": b["arch"],
            "bits": b["bits"],
        }
        for b in bin_catalog.rows
    ]

    lf_rows = read_tsv(data_dir / "logical_functions.tsv")

    # Map logical_id -> dense index 0..N-1
    lid_to_idx: dict[int, int] = {}
    classes: list[str] = [""]
    cls_to_idx: dict[str, int] = {"": 0}
    src_files: list[str] = [""]
    src_to_idx: dict[str, int] = {"": 0}

    def get_cls(name: str) -> int:
        if name not in cls_to_idx:
            cls_to_idx[name] = len(classes)
            classes.append(name)
        return cls_to_idx[name]

    def get_src(path: str) -> int:
        if path not in src_to_idx:
            src_to_idx[path] = len(src_files)
            src_files.append(path)
        return src_to_idx[path]

    # Group per-build identities by logical_id (and keep canonical (binary_id, addr) -> logical_id)
    by_lid_ident: dict[int, list[list]] = defaultdict(list)
    bin_addr_to_lid: dict[tuple[int, str], int] = {}
    for lid, id_group in group_rows_by_logical_id(iter_tsv(data_dir / "identities.tsv")).items():
        for r in id_group:
            bid = parse_int(r.get("binary_id", ""), -1)
            bidx = bin_id_to_idx.get(bid)
            if bidx is None:
                continue
            conf_pct = int(round(float(r["confidence"]) * 100)) if r.get("confidence") else 0
            addr = r["addr"]
            by_lid_ident[lid].append([bidx, addr, conf_pct, r.get("method", "")])
            bin_addr_to_lid[addr_key(bid, addr)] = lid

    # Group sourceport crosswalk sites by logical_id
    by_lid_cw: dict[int, list[tuple[str, int, str, str]]] = defaultdict(list)
    for lid, cw_group in group_rows_by_logical_id(
        iter_tsv(data_dir / "sourceport_crosswalk.tsv")
    ).items():
        for r in cw_group:
            by_lid_cw[lid].append((r["src"], parse_int(r.get("line", ""), 0), r["mangled"], r["game"]))

    # Group canonical recovered-C entries by logical_id
    by_lid_rec: dict[int, list[list]] = defaultdict(list)
    for lid, rec_group in group_rows_by_logical_id(iter_tsv(data_dir / "recovered_c.tsv")).items():
        for r in rec_group:
            bid = parse_int(r.get("binary_id", ""), -1)
            bidx = bin_id_to_idx.get(bid, -1)
            size_v = parse_int(r.get("size", ""), 0)
            by_lid_rec[lid].append(
                [
                    bidx,
                    r.get("addr", ""),
                    r.get("name", ""),
                    size_v,
                    r.get("convention", ""),
                    (r.get("source_sha256", "") or "")[:12],
                    r.get("verification_status", ""),
                ]
            )

    # Group K1 shared target sites by logical_id (compact single summary tuple per logical_id)
    by_lid_k1s: dict[int, list] = {}
    for lid, k1_group in group_rows_by_logical_id(
        iter_tsv(data_dir / "shared_k1_targets.tsv")
    ).items():
        r = k1_group[0]
        c_rep_cnt = len([x for x in (r.get("c_representation_ids") or "").split(";") if x])
        pkg_c_cnt = len([x for x in (r.get("package_c_ids") or "").split(";") if x])
        by_lid_k1s[lid] = [
            r.get("elf_address", ""),
            r.get("target_address", ""),
            get_src(r.get("source", "")),
            c_rep_cnt,
            pkg_c_cnt,
        ]

    # Group Windows supplemental transfer receipts by logical_id
    by_lid_tr: dict[int, list[list]] = defaultdict(list)
    for lid, tr_group in group_rows_by_logical_id(
        iter_tsv(data_dir / "supplemental_transfers.tsv")
    ).items():
        for r in tr_group:
            by_lid_tr[lid].append(
                [
                    r.get("target_package", ""),
                    r.get("target_address", ""),
                    r.get("verdict", ""),
                    r.get("basis", ""),
                    (r.get("source_sha256", "") or "")[:12],
                ]
            )

    # Group derived calling conventions by logical_id via canonical (binary_id, normalized_addr)
    by_lid_conv: dict[int, list[list]] = defaultdict(list)
    for r in iter_tsv(data_dir / "func_conventions.tsv"):
        bid = parse_int(r.get("binary_id", ""), -1)
        bidx = bin_id_to_idx.get(bid)
        if bidx is None:
            continue
        addr = r.get("addr", "")
        lid = bin_addr_to_lid.get(addr_key(bid, addr))
        if lid is None:
            continue
        sb_raw = (r.get("stack_bytes") or "").strip()
        fn_raw = (r.get("fastcall_n") or "").strip()
        sb = parse_int(sb_raw, 0) if sb_raw and sb_raw.lstrip("-").isdigit() else None
        fn = parse_int(fn_raw, 0) if fn_raw and fn_raw.lstrip("-").isdigit() else None
        by_lid_conv[lid].append(
            [
                bidx,
                addr,
                r.get("deco_class", ""),
                sb,
                fn,
                r.get("class_source", ""),
                r.get("n_source", ""),
            ]
        )

    for idx, r in enumerate(lf_rows):
        lid_to_idx[parse_int(r["logical_id"])] = idx

    # Build direct callees & callers in dense index space
    callees: list[list[int]] = [[] for _ in lf_rows]
    callers: list[list[int]] = [[] for _ in lf_rows]
    for r in iter_tsv(data_dir / "logical_call_edges.tsv"):
        ci = lid_to_idx.get(parse_int(r["caller_logical_id"], -1))
        ti = lid_to_idx.get(parse_int(r["callee_logical_id"], -1))
        if ci is None or ti is None or ci == ti:
            continue
        if len(callees[ci]) < MAX_EDGES_PER_NODE:
            callees[ci].append(ti)
        if len(callers[ti]) < MAX_EDGES_PER_NODE:
            callers[ti].append(ci)

    # Group by class for fast sibling / similar lookup
    by_cls_idx: dict[int, list[int]] = defaultdict(list)
    records: list[dict] = []
    for idx, r in enumerate(lf_rows):
        lid = parse_int(r["logical_id"])
        cls_idx = get_cls(normalize_class_name(r.get("canon_class", "")))
        if cls_idx:
            by_cls_idx[cls_idx].append(idx)
        cw = by_lid_cw.get(lid, [])
        src_path = cw[0][0] if cw else ""
        src_line = cw[0][1] if cw else 0
        mangled = cw[0][2] if cw else ""
        src_idx = get_src(src_path)
        idents = by_lid_ident.get(lid, [])
        records.append(
            {
                "id": idx,
                "logicalId": lid,
                "game": r.get("game", ""),
                "clsIdx": cls_idx,
                "name": r.get("best_name", "") or r.get("canon_method", "") or f"fn_{lid}",
                "signature": r.get("best_signature", ""),
                "srcIdx": src_idx,
                "srcLine": src_line,
                "mangled": mangled,
                "nMembers": len(idents),
                "identities": idents,
                "callees": callees[idx],
                "callers": callers[idx],
                "similar": [],
                "recoveredC": by_lid_rec.get(lid, []),
                "k1Shared": by_lid_k1s.get(lid, []),
                "transfers": by_lid_tr.get(lid, []),
                "conventions": by_lid_conv.get(lid, []),
            }
        )

    # Compute top similar functions (same class first, scored by shared callees)
    callee_sets = [set(c) for c in callees]
    for idx, rec in enumerate(records):
        cls_idx = rec["clsIdx"]
        cset = callee_sets[idx]
        cands: dict[int, float] = {}
        if cls_idx:
            for sib in by_cls_idx[cls_idx][:40]:
                if sib != idx:
                    inter = len(cset & callee_sets[sib]) if cset else 0
                    union = len(cset | callee_sets[sib]) if cset else 0
                    score = 0.5 + (0.5 * inter / union if union else 0.0)
                    cands[sib] = score
        if cands:
            top = sorted(cands.items(), key=lambda x: (-x[1], x[0]))[:MAX_SIMILAR]
            rec["similar"] = [[j, int(round(sc * 100))] for j, sc in top]

    rows = [encode_row(rec, CATALOG_FIELDS) for rec in records]

    return {
        "version": 2,
        "generatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "repo": repo_slug,
        "branch": branch,
        "binaries": binaries,
        "classes": classes,
        "srcFiles": src_files,
        "fields": list(CATALOG_FIELDS),
        "rows": rows,
    }


def build_site(
    repo_root: Path,
    out_dir: Path,
    skip_stubs: bool = False,
    github_repo: str = "",
    branch: str = "",
) -> dict:
    t0 = time.monotonic()
    repo_root = repo_root.resolve()
    out_dir = out_dir.resolve()
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    resolved_repo = github_repo.strip() or detect_repo_slug(repo_root)
    resolved_branch = branch.strip() or detect_branch()
    catalog = index_kotorxid(
        repo_root / "data" / "kotorxid",
        repo_slug=resolved_repo,
        branch=resolved_branch,
    )

    data_dir = out_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    catalog_json = json.dumps(catalog, separators=(",", ":"))
    (data_dir / "catalog.json").write_text(catalog_json, encoding="utf-8")

    # Copy C++ src/ files for instant viewing and Pagefind full-text indexing
    src_root = repo_root / "src"
    raw_root = out_dir / "raw"
    stubs_root = out_dir / "search-stubs"
    if not skip_stubs:
        stubs_root.mkdir(parents=True, exist_ok=True)

    f_idx = {name: i for i, name in enumerate(catalog["fields"])}

    # Map src file -> first logical row id for Pagefind jump-to-function
    src_to_first_row: dict[str, int] = {}
    for row in catalog["rows"]:
        sp = catalog["srcFiles"][row[f_idx["srcIdx"]]]
        if sp and sp not in src_to_first_row:
            src_to_first_row[sp] = row[f_idx["id"]]

    copied_src = 0
    if src_root.is_dir():
        for file_path in sorted(src_root.rglob("*")):
            if file_path.is_symlink() or not file_path.is_file():
                continue
            if file_path.suffix.lower() not in SRC_EXTS:
                continue
            rel = file_path.relative_to(repo_root).as_posix()
            raw_bytes = file_path.read_bytes()
            dest = raw_root / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(raw_bytes)
            copied_src += 1
            if not skip_stubs:
                text = raw_bytes.decode("latin1")
                first_id = src_to_first_row.get(rel, -1)
                stub_html = (
                    "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
                    f"<title>{html.escape(rel)}</title></head><body>"
                    "<main data-pagefind-body data-pagefind-filter='kind:src'>"
                    f"<span data-pagefind-meta='id'>{first_id}</span>"
                    f"<span data-pagefind-meta='src'>{html.escape(rel)}</span>"
                    f"<h1>{html.escape(file_path.name)}</h1>"
                    f"<p>{html.escape(rel)}</p>"
                    f"<pre>{html.escape(text)}</pre></main></body></html>"
                )
                (stubs_root / f"src_{copied_src}.html").write_text(
                    stub_html, encoding="utf-8"
                )

    # Copy static frontend assets (skip test files)
    site_src = repo_root / "site"
    if site_src.is_dir():
        for asset in site_src.iterdir():
            if asset.is_file() and not asset.name.endswith(".test.mjs"):
                shutil.copy2(asset, out_dir / asset.name)

    rec_c_fns = sum(1 for row in catalog["rows"] if row[f_idx["recoveredC"]])
    k1_shared_fns = sum(1 for row in catalog["rows"] if row[f_idx["k1Shared"]])

    return {
        "logicalFunctions": len(catalog["rows"]),
        "binaries": len(catalog["binaries"]),
        "recoveredCFunctions": rec_c_fns,
        "k1SharedFunctions": k1_shared_fns,
        "srcFilesCopied": copied_src,
        "catalogBytes": len(catalog_json.encode("utf-8")),
        "elapsedSec": round(time.monotonic() - t0, 2),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path("."))
    parser.add_argument("--out", type=Path, default=Path("_site"))
    parser.add_argument("--skip-stubs", action="store_true")
    parser.add_argument("--github-repo", default="")
    parser.add_argument("--branch", default="")
    args = parser.parse_args(argv)
    stats = build_site(
        args.repo,
        args.out,
        skip_stubs=args.skip_stubs,
        github_repo=args.github_repo,
        branch=args.branch,
    )
    print(json.dumps(stats, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

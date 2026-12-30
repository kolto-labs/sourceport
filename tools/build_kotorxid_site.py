#!/usr/bin/env python3
"""Build static GitHub Pages kotorxid Explorer from committed data/kotorxid/ and src/."""

from __future__ import annotations

import argparse
from collections import defaultdict
import csv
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

GITHUB_REMOTE_RE = re.compile(r"github\.com[:/]([^/\s]+/[^/\s]+?)(?:\.git)?/?$")
VALID_CLASS_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(?:::[A-Za-z_][A-Za-z0-9_]*)*$")
OBJC_CATEGORY_RE = re.compile(r"^objc::Categories::([A-Za-z_][A-Za-z0-9_]*)\([^()]*\)$")
SRC_EXTS = frozenset({".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp", ".hxx"})
MAX_EDGES_PER_NODE = 24
MAX_SIMILAR = 6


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


def read_tsv(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        return []
    with path.open("r", encoding="utf-8") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def index_kotorxid(
    data_dir: Path,
    repo_slug: str = "",
    branch: str = "main",
) -> dict:
    bin_rows = read_tsv(data_dir / "binaries.tsv")
    lf_rows = read_tsv(data_dir / "logical_functions.tsv")
    id_rows = read_tsv(data_dir / "identities.tsv")
    edge_rows = read_tsv(data_dir / "logical_call_edges.tsv")
    cw_rows = read_tsv(data_dir / "sourceport_crosswalk.tsv")
    rec_rows = read_tsv(data_dir / "recovered_c.tsv")
    shared_k1_rows = read_tsv(data_dir / "shared_k1_targets.tsv")
    transfer_rows = read_tsv(data_dir / "supplemental_transfers.tsv")
    conv_rows = read_tsv(data_dir / "func_conventions.tsv")

    binaries: list[dict] = []
    bin_id_to_idx: dict[int, int] = {}
    for r in bin_rows:
        bid = int(r["id"])
        bin_id_to_idx[bid] = len(binaries)
        binaries.append(
            {
                "id": bid,
                "slug": r["slug"],
                "game": r["game"],
                "platform": r["platform"],
                "arch": r["arch"],
                "bits": int(r["bits"]) if r.get("bits") else 0,
            }
        )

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

    # Group per-build identities by logical_id (and keep (binary_id, addr) -> logical_id for conventions)
    by_lid_ident: dict[int, list[list]] = defaultdict(list)
    bin_addr_to_lid: dict[tuple[int, str], int] = {}
    for r in id_rows:
        lid = int(r["logical_id"])
        bid = int(r["binary_id"])
        bidx = bin_id_to_idx.get(bid)
        if bidx is None:
            continue
        conf_pct = int(round(float(r["confidence"]) * 100)) if r.get("confidence") else 0
        addr = r["addr"]
        by_lid_ident[lid].append([bidx, addr, conf_pct, r.get("method", "")])
        bin_addr_to_lid[(bid, addr.lower())] = lid

    # Group sourceport crosswalk sites by logical_id
    by_lid_cw: dict[int, list[tuple[str, int, str, str]]] = defaultdict(list)
    for r in cw_rows:
        lid_s = r.get("logical_id", "").strip()
        if not lid_s:
            continue
        lid = int(lid_s)
        line_no = int(r["line"]) if r.get("line", "").isdigit() else 0
        by_lid_cw[lid].append((r["src"], line_no, r["mangled"], r["game"]))

    # Group canonical recovered-C entries by logical_id
    by_lid_rec: dict[int, list[list]] = defaultdict(list)
    for r in rec_rows:
        lid_s = r.get("logical_id", "").strip()
        if not lid_s:
            continue
        lid = int(lid_s)
        bid = int(r["binary_id"]) if r.get("binary_id", "").isdigit() else -1
        bidx = bin_id_to_idx.get(bid, -1)
        size_v = int(r["size"]) if r.get("size", "").isdigit() else 0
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
    for r in shared_k1_rows:
        lid_s = r.get("logical_id", "").strip()
        if not lid_s:
            continue
        lid = int(lid_s)
        if lid in by_lid_k1s:
            continue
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
    for r in transfer_rows:
        lid_s = r.get("logical_id", "").strip()
        if not lid_s:
            continue
        lid = int(lid_s)
        by_lid_tr[lid].append(
            [
                r.get("target_package", ""),
                r.get("target_address", ""),
                r.get("verdict", ""),
                r.get("basis", ""),
                (r.get("source_sha256", "") or "")[:12],
            ]
        )

    # Group derived calling conventions by logical_id via (binary_id, addr)
    by_lid_conv: dict[int, list[list]] = defaultdict(list)
    for r in conv_rows:
        bid_s = r.get("binary_id", "").strip()
        if not bid_s.isdigit():
            continue
        bid = int(bid_s)
        bidx = bin_id_to_idx.get(bid)
        if bidx is None:
            continue
        addr = r.get("addr", "")
        lid = bin_addr_to_lid.get((bid, addr.lower()))
        if lid is None:
            continue
        sb = int(r["stack_bytes"]) if r.get("stack_bytes", "").lstrip("-").isdigit() else None
        fn = int(r["fastcall_n"]) if r.get("fastcall_n", "").lstrip("-").isdigit() else None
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
        lid_to_idx[int(r["logical_id"])] = idx

    # Build direct callees & callers in dense index space
    callees: list[list[int]] = [[] for _ in lf_rows]
    callers: list[list[int]] = [[] for _ in lf_rows]
    for r in edge_rows:
        ci = lid_to_idx.get(int(r["caller_logical_id"]))
        ti = lid_to_idx.get(int(r["callee_logical_id"]))
        if ci is None or ti is None or ci == ti:
            continue
        if len(callees[ci]) < MAX_EDGES_PER_NODE:
            callees[ci].append(ti)
        if len(callers[ti]) < MAX_EDGES_PER_NODE:
            callers[ti].append(ci)

    # Group by class for fast sibling / similar lookup
    by_cls_idx: dict[int, list[int]] = defaultdict(list)
    rows: list[list] = []
    for idx, r in enumerate(lf_rows):
        lid = int(r["logical_id"])
        cls_idx = get_cls(normalize_class_name(r.get("canon_class", "")))
        if cls_idx:
            by_cls_idx[cls_idx].append(idx)
        cw = by_lid_cw.get(lid, [])
        src_path = cw[0][0] if cw else ""
        src_line = cw[0][1] if cw else 0
        mangled = cw[0][2] if cw else ""
        src_idx = get_src(src_path)
        idents = by_lid_ident.get(lid, [])
        rows.append(
            [
                idx,
                lid,
                r.get("game", ""),
                cls_idx,
                r.get("best_name", "") or r.get("canon_method", "") or f"fn_{lid}",
                r.get("best_signature", ""),
                src_idx,
                src_line,
                mangled,
                len(idents),
                idents,
                callees[idx],
                callers[idx],
                [],  # similar (filled below)
                by_lid_rec.get(lid, []),
                by_lid_k1s.get(lid, []),
                by_lid_tr.get(lid, []),
                by_lid_conv.get(lid, []),
            ]
        )

    # Compute top similar functions (same class first, scored by shared callees)
    callee_sets = [set(c) for c in callees]
    for idx, row in enumerate(rows):
        cls_idx = row[3]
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
            row[13] = [[j, int(round(sc * 100))] for j, sc in top]

    return {
        "version": 2,
        "generatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "repo": repo_slug,
        "branch": branch,
        "binaries": binaries,
        "classes": classes,
        "srcFiles": src_files,
        "fields": [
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
        ],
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

    # Map src file -> first logical row id for Pagefind jump-to-function
    src_to_first_row: dict[str, int] = {}
    for row in catalog["rows"]:
        sp = catalog["srcFiles"][row[6]]
        if sp and sp not in src_to_first_row:
            src_to_first_row[sp] = row[0]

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

    f_idx = {name: i for i, name in enumerate(catalog["fields"])}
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

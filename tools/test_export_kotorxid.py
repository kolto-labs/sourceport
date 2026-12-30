"""Unit tests for tools/export_kotorxid.py using :memory: SQLite fixtures."""

from __future__ import annotations

import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from export_kotorxid import (
    GHIDRA_ARM64_REBASE,
    clean_str,
    export_kotorxid,
)
from kotorxid_store import TABLE_SCHEMAS, read_tsv


def create_schema(con: sqlite3.Connection) -> None:
    con.executescript(
        """
        CREATE TABLE binary (
            id INTEGER PRIMARY KEY,
            slug TEXT,
            game TEXT,
            platform TEXT,
            variant TEXT,
            arch TEXT,
            bits INTEGER,
            format TEXT,
            md5 TEXT,
            func_count INTEGER,
            named_count INTEGER
        );
        CREATE TABLE logical_function (
            id INTEGER PRIMARY KEY,
            game TEXT,
            canon_class TEXT,
            canon_method TEXT,
            best_name TEXT,
            best_signature TEXT,
            source_file TEXT
        );
        CREATE TABLE identity (
            logical_id INTEGER,
            binary_id INTEGER,
            addr INTEGER,
            confidence REAL,
            method TEXT
        );
        CREATE TABLE calledge (
            binary_id INTEGER,
            caller_addr INTEGER,
            callee_addr INTEGER
        );
        CREATE TABLE ghidra_type (
            binary_id INTEGER,
            name TEXT,
            kind TEXT,
            size INTEGER,
            n_fields INTEGER
        );
        CREATE TABLE func (
            binary_id INTEGER,
            name TEXT,
            addr INTEGER
        );
        CREATE TABLE recovered_function (
            logical_id INTEGER,
            binary_id INTEGER,
            program TEXT,
            addr INTEGER,
            name TEXT,
            size INTEGER,
            convention TEXT,
            real_c INTEGER
        );
        CREATE TABLE func_convention_derived (
            binary_id INTEGER,
            addr INTEGER,
            deco_class TEXT,
            stack_bytes INTEGER,
            fastcall_n INTEGER,
            class_source TEXT,
            n_source TEXT
        );
        CREATE TABLE ghidra_type_origin (
            binary_id INTEGER,
            name TEXT,
            donor_slug TEXT,
            donor_game TEXT,
            size INTEGER
        );
        """
    )


def seed_fixture_db(con: sqlite3.Connection) -> None:
    con.executemany(
        "INSERT INTO binary VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        [
            (2, "K1__android", "K1", "android", "arm64", "AARCH64", 64, "ELF", "aaa", 2, 2),
            (13, "TSL__android", "K2", "android", "arm64", "AARCH64", 64, "ELF", "bbb", 2, 2),
            (99, "NWN__linux", "NWN", "linux", "x86", "x86", 32, "ELF", "ccc", 1, 1),
        ],
    )
    con.executemany(
        "INSERT INTO logical_function VALUES (?,?,?,?,?,?,?)",
        [
            (100, "SHARED", "CExoApp", "Init", "CExoApp::Init", "int CExoApp::Init()", "app.cpp"),
            (101, "SHARED", "CExoApp", "Run", "CExoApp::Run", "int CExoApp::Run()", "/home/alice/secret/app.cpp"),
            (999, "NWN", "CNwnOnly", "Foo", "CNwnOnly::Foo", "void CNwnOnly::Foo()", "nwn.cpp"),
        ],
    )
    k1_addr = 0x1000 + GHIDRA_ARM64_REBASE
    k2_addr = 0x2000 + GHIDRA_ARM64_REBASE
    con.executemany(
        "INSERT INTO identity VALUES (?,?,?,?,?)",
        [
            (100, 2, k1_addr, 0.99, "name-unique"),
            (100, 13, k2_addr, 0.98, "name-unique"),
            (101, 13, 0x2040 + GHIDRA_ARM64_REBASE, 0.95, "name-unique"),
            (999, 99, 0x5000, 1.0, "name-unique"),
        ],
    )
    con.executemany(
        "INSERT INTO calledge VALUES (?,?,?)",
        [
            (13, k2_addr, 0x2040 + GHIDRA_ARM64_REBASE),
            (13, k2_addr, k2_addr),  # self-edge excluded
            (99, 0x5000, 0x6000),  # non-KotOR excluded
        ],
    )
    con.executemany(
        "INSERT INTO func VALUES (?,?,?)",
        [
            (2, "_ZN7CExoApp4InitEv", k1_addr),
            (13, "_ZN7CExoApp3RunEv", 0x2040 + GHIDRA_ARM64_REBASE),
        ],
    )
    con.executemany(
        "INSERT INTO ghidra_type VALUES (?,?,?,?,?)",
        [
            (2, "CExoApp", "struct", 64, 8),
            (99, "CNwnStruct", "struct", 12, 2),
        ],
    )
    con.executemany(
        "INSERT INTO recovered_function VALUES (?,?,?,?,?,?,?,?)",
        [
            (100, 2, "k1_android", k1_addr, "CExoApp_Init", 32, "unknown", 1),
            (101, 13, "k2_android", 0x2040 + GHIDRA_ARM64_REBASE, "CExoApp_Run", 16, "unknown", 0),
            (999, 99, "nwn_linux", 0x5000, "CNwnOnly_Foo", 8, "cdecl", 1),
        ],
    )
    con.executemany(
        "INSERT INTO func_convention_derived VALUES (?,?,?,?,?,?,?)",
        [
            (2, k1_addr, "ecx", 4, 8, "same_game", "ret_imm"),
            (99, 0x5000, "cdecl", 0, 0, "other", "other"),
        ],
    )
    con.executemany(
        "INSERT INTO ghidra_type_origin VALUES (?,?,?,?,?)",
        [
            (2, "CExoApp", "K1__win", "K1", 64),
            (99, "CNwnStruct", "NWN__win", "NWN", 12),
        ],
    )


class ExportKotorxidTests(unittest.TestCase):
    def test_clean_str_scrubs_local_host_paths_and_whitespace(self) -> None:
        self.assertEqual(clean_str("  hello\tworld\n"), "hello world")
        self.assertEqual(clean_str(None), "")
        for leaked in (
            "/home/user/repo/file.c",
            "/run/media/disk/game/file.exe",
            "C:\\Users\\alice\\file.c",
            "D:\\Games\\kotor\\swkotor.exe",
        ):
            with self.subTest(leaked=leaked):
                self.assertEqual(clean_str(leaked), "")

    def test_export_filters_non_kotor_scrubs_paths_and_rebases_arm64(self) -> None:
        con = sqlite3.connect(":memory:")
        self.addCleanup(con.close)
        create_schema(con)
        seed_fixture_db(con)

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td) / "repo"
            out = Path(td) / "out"
            fnindex = repo / "docs" / "fnindex.tsv"
            fnindex.parent.mkdir(parents=True, exist_ok=True)
            fnindex.write_text(
                "game\tmangled\tsrc\tline\taddr\n"
                "KOTOR1\t_ZN7CExoApp4InitEv\tsrc/app.cpp\t10\t0x1000\n"
                "KOTOR2\t_ZN7CExoApp3RunEv\tsrc/app.cpp\t20\t-\n",
                encoding="utf-8",
            )

            stats = export_kotorxid(con, out, repo_root=repo)
            self.assertEqual(stats["binaries"], 2)
            self.assertEqual(stats["logical_functions"], 2)
            self.assertEqual(stats["identities"], 3)
            self.assertEqual(stats["logical_call_edges"], 1)
            self.assertEqual(stats["types"], 1)
            self.assertEqual(stats["crosswalk_rows"], 2)
            self.assertEqual(stats["crosswalk_matched"], 2)
            self.assertEqual(stats["recovered_c"], 1)
            self.assertEqual(stats["func_conventions"], 1)
            self.assertEqual(stats["type_origins"], 1)

            for key, schema in TABLE_SCHEMAS.items():
                path = out / f"{key}.tsv"
                self.assertTrue(path.is_file(), f"missing {path}")
                with path.open("r", encoding="utf-8") as fh:
                    header = fh.readline().rstrip("\n").split("\t")
                self.assertEqual(tuple(header), schema)

            lfs = read_tsv(out / "logical_functions.tsv")
            self.assertEqual([r["logical_id"] for r in lfs], ["100", "101"])
            self.assertEqual(lfs[1]["source_file"], "")  # scrubbed /home/ path

            cw = read_tsv(out / "sourceport_crosswalk.tsv")
            self.assertEqual(cw[0]["elf_addr"], "0x1000")
            self.assertEqual(cw[0]["warehouse_addr"], hex(0x1000 + GHIDRA_ARM64_REBASE))
            self.assertEqual(cw[0]["logical_id"], "100")
            # Fallback via func symbol lookup derives ELF address by subtracting GHIDRA_ARM64_REBASE
            self.assertEqual(cw[1]["elf_addr"], "0x2040")
            self.assertEqual(cw[1]["warehouse_addr"], hex(0x2040 + GHIDRA_ARM64_REBASE))
            self.assertEqual(cw[1]["logical_id"], "101")

            rec = read_tsv(out / "recovered_c.tsv")
            self.assertEqual(len(rec), 1)
            self.assertEqual(rec[0]["name"], "CExoApp_Init")
            self.assertEqual(rec[0]["source_sha256"], "")

    def test_export_prefers_c_representations_jsonl_over_sqlite(self) -> None:
        con = sqlite3.connect(":memory:")
        self.addCleanup(con.close)
        create_schema(con)
        seed_fixture_db(con)

        with tempfile.TemporaryDirectory() as td:
            reports = Path(td) / "reports"
            reports.mkdir(parents=True, exist_ok=True)
            out = Path(td) / "out"
            records = [
                {
                    "logical_id": 100,
                    "binary_id": 2,
                    "real_c": 1,
                    "program": "k1_android",
                    "addr": 0x101000,
                    "name": "JsonlPreferred_Init",
                    "size": 48,
                    "convention": "__cdecl",
                    "source_sha256": "deadbeef12345678",
                    "verification_status": "verified",
                },
                {
                    "logical_id": 999,
                    "binary_id": 99,  # non-KotOR, must be excluded
                    "real_c": 1,
                    "program": "nwn_linux",
                    "addr": 0x5000,
                    "name": "ExcludedNwn",
                },
                {
                    "logical_id": 101,
                    "binary_id": 13,
                    "real_c": 0,  # not real C, must be excluded
                    "program": "k2_android",
                    "addr": 0x102040,
                    "name": "ExcludedStub",
                },
            ]
            (reports / "c_representations.jsonl").write_text(
                "\n".join(json.dumps(r) for r in records) + "\n",
                encoding="utf-8",
            )

            stats = export_kotorxid(con, out, reports_dir=reports)
            self.assertEqual(stats["recovered_c"], 1)
            rec = read_tsv(out / "recovered_c.tsv")
            self.assertEqual(rec[0]["name"], "JsonlPreferred_Init")
            self.assertEqual(rec[0]["source_sha256"], "deadbeef12345678")
            self.assertEqual(rec[0]["verification_status"], "verified")


if __name__ == "__main__":
    unittest.main()

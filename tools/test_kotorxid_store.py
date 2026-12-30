"""Unit tests for tools/kotorxid_store.py."""

from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from kotorxid_store import (
    TABLE_SCHEMAS,
    TSV_TABLES,
    addr_key,
    count_tsv_rows,
    group_rows_by_logical_id,
    index_by_binary_addr,
    iter_tsv,
    load_binaries,
    normalize_addr,
    parse_int,
    read_tsv,
    write_tsv,
)


class KotorxidStoreTests(unittest.TestCase):
    def test_table_schemas_match_committed_tsv_headers(self) -> None:
        self.assertEqual(len(TABLE_SCHEMAS), 12)
        self.assertEqual([k for k, _, _ in TSV_TABLES], list(TABLE_SCHEMAS.keys()))
        data_dir = Path(__file__).resolve().parent.parent / "data" / "kotorxid"
        if not data_dir.is_dir():
            self.skipTest("data/kotorxid not present")
        for key, filename, _ in TSV_TABLES:
            path = data_dir / filename
            with self.subTest(table=key):
                self.assertTrue(path.is_file(), f"missing {path}")
                with path.open("r", encoding="utf-8") as fh:
                    header = fh.readline().rstrip("\r\n").split("\t")
                self.assertEqual(tuple(header), TABLE_SCHEMAS[key])

    def test_normalize_addr_and_addr_key(self) -> None:
        self.assertEqual(normalize_addr("0x00401060"), "0x401060")
        self.assertEqual(normalize_addr("0X00401060"), "0x401060")
        self.assertEqual(normalize_addr("0x401060"), normalize_addr("0x00401060"))
        self.assertEqual(normalize_addr("  0x00000000  "), "0x0")
        self.assertEqual(normalize_addr(""), "")
        self.assertEqual(normalize_addr("not-hex"), "not-hex")
        self.assertEqual(addr_key(8, "0x00401060"), (8, "0x401060"))

    def test_parse_int(self) -> None:
        self.assertEqual(parse_int("42"), 42)
        self.assertEqual(parse_int(" -7 "), -7)
        self.assertEqual(parse_int(15), 15)
        self.assertEqual(parse_int(""), 0)
        self.assertEqual(parse_int(None, -1), -1)
        self.assertEqual(parse_int("abc", 99), 99)

    def test_tsv_round_trip_and_row_count(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "sub" / "sample.tsv"
            self.assertEqual(list(iter_tsv(path)), [])
            self.assertEqual(read_tsv(path), [])
            self.assertEqual(count_tsv_rows(path), 0)

            written = write_tsv(
                path,
                ("logical_id", "addr", "note"),
                [
                    (100, "0x401060", "alpha"),
                    (101, "0x401080", "beta"),
                ],
            )
            self.assertEqual(written, 2)
            self.assertEqual(count_tsv_rows(path), 2)
            rows = read_tsv(path)
            self.assertEqual(
                rows,
                [
                    {"logical_id": "100", "addr": "0x401060", "note": "alpha"},
                    {"logical_id": "101", "addr": "0x401080", "note": "beta"},
                ],
            )

    def test_load_binaries_returns_rows_by_id_and_id_to_idx(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            data_dir = Path(td)
            write_tsv(
                data_dir / "binaries.tsv",
                TABLE_SCHEMAS["binaries"],
                [
                    (2, "K1__android", "K1", "android", "arm64", "AARCH64", 64, "ELF", "aaa", 10, 5),
                    (13, "TSL__android", "K2", "android", "arm64", "AARCH64", 64, "ELF", "bbb", 12, 6),
                    ("bad", "skip", "K1", "win", "x86", "x86", 32, "PE", "ccc", 1, 1),
                ],
            )
            catalog = load_binaries(data_dir)
            self.assertEqual(len(catalog.rows), 2)
            self.assertEqual(catalog.id_to_idx, {2: 0, 13: 1})
            self.assertEqual(catalog.by_id[13]["slug"], "TSL__android")
            self.assertEqual(catalog.by_id[2]["bits"], 64)
            self.assertEqual(catalog.rows[0]["func_count"], 10)

    def test_join_helpers(self) -> None:
        rows = [
            {"logical_id": "10", "binary_id": "8", "addr": "0x00401060"},
            {"logical_id": "20", "binary_id": "8", "addr": "0x402000"},
            {"logical_id": "", "binary_id": "2", "addr": "0x200000"},
        ]
        grouped = group_rows_by_logical_id(rows)
        self.assertEqual(list(grouped.keys()), [10, 20])
        filtered = group_rows_by_logical_id(rows, filter_lids={20})
        self.assertEqual(list(filtered.keys()), [20])

        indexed = index_by_binary_addr(rows)
        self.assertIn((8, "0x401060"), indexed)
        self.assertEqual(indexed[(8, "0x401060")]["logical_id"], "10")

        subset = index_by_binary_addr(rows, keys_needed={(8, "0x402000")})
        self.assertEqual(list(subset.keys()), [(8, "0x402000")])


if __name__ == "__main__":
    unittest.main()

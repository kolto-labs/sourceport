"""Unit tests for tools/kotorxid.py."""

from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest

import kotorxid


def write_tsv(path: Path, header: str, rows: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    content = header + "\n" + ("\n".join(rows) + "\n" if rows else "")
    path.write_text(content, encoding="utf-8")


def build_fixture_dir(root: Path) -> Path:
    data = root / "kotorxid"
    write_tsv(
        data / "binaries.tsv",
        "id\tslug\tgame\tplatform\tvariant\tarch\tbits\tformat\tmd5\tfunc_count\tnamed_count",
        [
            "2\tK1__k1_android_ARM64\tK1\tandroid\tk1_android_ARM64\tAARCH64\t64\tELF\t111\t10\t8",
            "8\tK1__k1_win_gog_swkotor.exe\tK1\twin\tk1_win_gog_swkotor.exe\tx86\t32\tPE\t222\t12\t10",
            "13\tTSL__k2_android_arm64\tK2\tandroid\tk2_android_arm64\tAARCH64\t64\tELF\t333\t14\t12",
        ],
    )
    write_tsv(
        data / "logical_functions.tsv",
        "logical_id\tgame\tcanon_class\tcanon_method\tbest_name\tbest_signature\tsource_file\tn_members",
        [
            "100\tSHARED\tCClientExoApp\tGetCharacterFileBuffer\tCClientExoApp::GetCharacterFileBuffer\tvoid* CClientExoApp::GetCharacterFileBuffer()\tclientexoapp.cpp\t3",
            "101\tSHARED\tCClientExoApp\tGetCharacterFileBufferSize\tCClientExoApp::GetCharacterFileBufferSize\tint CClientExoApp::GetCharacterFileBufferSize()\tclientexoapp.cpp\t2",
            "102\tSHARED\tCExoResMan\tDemand\tCExoResMan::Demand\tvoid* CExoResMan::Demand()\texoresman.cpp\t2",
            "103\tK1\tCSWSCreature\tLoadFromGff\tCSWSCreature::LoadFromGff\tint CSWSCreature::LoadFromGff()\tswscreature.cpp\t1",
            "104\tK2\tCSWSCreature\tSaveToGff\tCSWSCreature::SaveToGff\tint CSWSCreature::SaveToGff()\tswscreature.cpp\t1",
        ],
    )
    write_tsv(
        data / "identities.tsv",
        "logical_id\tbinary_id\taddr\tconfidence\tmethod",
        [
            "100\t2\t0x2e8df8\t0.99\tname-unique",
            "100\t8\t0x401060\t0.95\tname-disambiguated",
            "100\t13\t0x601a14\t0.99\tname-unique",
            "101\t13\t0x601a40\t0.99\tname-unique",
            "102\t2\t0x2f0000\t0.90\tname-unique",
        ],
    )
    # Include a cycle: 100 -> 101 -> 102 -> 100, plus self-loop 100 -> 100, plus branch 102 -> 103 -> 104
    write_tsv(
        data / "logical_call_edges.tsv",
        "caller_logical_id\tcallee_logical_id",
        [
            "100\t100",
            "100\t101",
            "101\t102",
            "102\t100",
            "102\t103",
            "103\t104",
        ],
    )
    write_tsv(
        data / "sourceport_crosswalk.tsv",
        "game\tmangled\tsrc\tline\telf_addr\twarehouse_addr\tlogical_id\tconfidence\tmethod",
        [
            "KOTOR2\t_ZN13CClientExoApp22GetCharacterFileBufferEv\tsrc/game/clientcore/clientexoapp.cpp\t26\t0x501a14\t0x601a14\t100\t0.99\tname-unique",
            "KOTOR2\t_ZN13CClientExoApp26GetCharacterFileBufferSizeEv\tsrc/game/clientcore/clientexoapp.cpp\t40\t0x501a40\t0x601a40\t101\t0.99\tname-unique",
            "KOTOR2\t_ZN10CExoResMan6DemandEv\tsrc/game/exocore/exoresman.cpp\t12\t0x1f0000\t0x2f0000\t102\t0.90\tname-unique",
            "KOTOR2\t_ZN9Unmatched4FuncEv\tsrc/game/unmatched.cpp\t5\t0x999000\t0xa99000\t\t\t",
        ],
    )
    write_tsv(
        data / "recovered_c.tsv",
        "logical_id\tbinary_id\tprogram\taddr\tname\tsize\tconvention\tsource_sha256\tverification_status",
        [
            "100\t2\tk1_android_ARM64\t0x2e8df8\tCClientExoApp_GetCharacterFileBuffer\t12\tunknown\tdd4debd67c3d618b\thistorical_ledger_claim_not_recompiled",
        ],
    )
    write_tsv(
        data / "shared_k1_targets.tsv",
        "logical_id\tgame\tmangled\tsource\telf_address\ttarget_address\twarehouse_func_id\tstatus\tc_representation_ids\tpackage_c_ids",
        [
            "100\t1\t_ZN13CClientExoApp22GetCharacterFileBufferEv\tsrc/game/clientcore/clientexoapp.cpp\t0x1e8df8\t0x2e8df8\t23487\tsymbol_resolved_shared_source_candidate_compile_pending\tc:k1_android_ARM64:CClientExoApp_GetCharacterFileBuffer\t",
        ],
    )
    write_tsv(
        data / "supplemental_transfers.tsv",
        "logical_id\ttarget_package\ttarget_address\tsource_gog_address\tsymbol\tbasis\tverdict\tsource_integrity\tsource_sha256\treceipt_sha256\ttarget_image_sha256\tclaim",
        [
            "100\tK1__k1_win_amazongames_swkotor.exe\t0x004076d0\t0x401060\tCClientExoApp_GetCharacterFileBuffer\tpair-data\treloc_resolved_exact\thash_matches\t05bf6c525df56b22\t7bd5b9a4\t0b6a2a7f\thistorical_unit_transfer_receipt_not_android_match",
        ],
    )
    write_tsv(
        data / "func_conventions.tsv",
        "binary_id\taddr\tdeco_class\tstack_bytes\tfastcall_n\tclass_source\tn_source",
        [
            "8\t0x401060\tecx\t4\t8\tsame_game\tret_imm",
        ],
    )
    write_tsv(
        data / "types.tsv",
        "binary_id\tname\tkind\tsize\tn_fields",
        [
            "8\tCSWSCreature\tstruct\t2760\t445",
            "8\tCSWSCreatureStats\tstruct\t440\t140",
            "13\tCExoArrayList_CSWSCreature\tstruct\t1\t0",
            "8\tAABB\tstruct\t24\t6",
        ],
    )
    write_tsv(
        data / "type_origins.tsv",
        "binary_id\tname\tdonor_slug\tdonor_game\tsize",
        [
            "13\tCExoArrayList_CSWSCreature\tTSL__k2_mac_swkotor2.app\tK2\t1",
            "2\tCSWSCreature\tK1__k1_win_gog_swkotor.exe\tK1\t2760",
        ],
    )
    write_tsv(
        data / "unindexed_c_leads.tsv",
        "logical_id\ttarget_binary_id\ttarget_address\ttarget_name\tc_representation_id\tidentity_confidence\tidentity_method\tstatus",
        [
            "100\t2\t0x2e8df8\tCClientExoApp::GetCharacterFileBuffer\tc:k1_win_gog:GetCharacterFileBuffer\t0.95\tname-disambiguated\tshared_symbol_candidate_compile_pending",
            "103\t2\t0x359180\tCSWSCreature::LoadFromGff\tc:k1_win_gog:LoadFromGff\t0.85\tname-unique\tnot_in_fnindex_not_proof_of_missing_implementation",
        ],
    )
    return data


def run_cli(argv: list[str]) -> tuple[int, str, str]:
    out = io.StringIO()
    err = io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        rc = kotorxid.main(argv)
    return rc, out.getvalue(), err.getvalue()


class KotorxidCliTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.data_dir = build_fixture_dir(Path(self._tmp.name))

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_stats_text_and_json(self) -> None:
        rc, out, err = run_cli(["--data-dir", str(self.data_dir), "stats"])
        self.assertEqual(rc, 0, err)
        self.assertIn("kotorxid dataset summary", out)
        self.assertIn("binaries.tsv", out)
        self.assertIn("Crosswalk matched:  3", out)

        rc, out, err = run_cli(["--data-dir", str(self.data_dir), "stats", "--json"])
        self.assertEqual(rc, 0, err)
        payload = json.loads(out)
        self.assertEqual(payload["counts"]["binaries"], 3)
        self.assertEqual(payload["counts"]["logical_functions"], 5)
        self.assertEqual(payload["counts"]["identities"], 5)
        self.assertEqual(payload["counts"]["logical_call_edges"], 6)
        self.assertEqual(payload["counts"]["sourceport_crosswalk"], 4)
        self.assertEqual(payload["crosswalk_matched"], 3)
        self.assertEqual(payload["counts"]["recovered_c"], 1)
        self.assertEqual(payload["counts"]["shared_k1_targets"], 1)
        self.assertEqual(payload["counts"]["unindexed_c_leads"], 2)
        self.assertEqual(payload["counts"]["supplemental_transfers"], 1)
        self.assertEqual(payload["counts"]["func_conventions"], 1)
        self.assertEqual(payload["counts"]["types"], 4)
        self.assertEqual(payload["counts"]["type_origins"], 2)

    def test_lookup_by_logical_id_and_full_enrichment(self) -> None:
        rc, out, err = run_cli(["--data-dir", str(self.data_dir), "lookup", "100", "--json"])
        self.assertEqual(rc, 0, err)
        payload = json.loads(out)
        self.assertEqual(payload["mode"], "logical_id")
        self.assertEqual(payload["total_matches"], 1)
        item = payload["results"][0]
        self.assertEqual(item["best_name"], "CClientExoApp::GetCharacterFileBuffer")
        self.assertEqual(len(item["identities"]), 3)
        self.assertEqual(len(item["sourceport_crosswalk"]), 1)
        self.assertEqual(item["sourceport_crosswalk"][0]["src"], "src/game/clientcore/clientexoapp.cpp")
        self.assertEqual(item["sourceport_crosswalk"][0]["line"], 26)
        self.assertEqual(len(item["recovered_c"]), 1)
        self.assertEqual(len(item["supplemental_transfers"]), 1)
        self.assertEqual(len(item["shared_k1_targets"]), 1)
        self.assertEqual(len(item["unindexed_c_leads"]), 1)
        self.assertEqual(len(item["conventions"]), 1)
        self.assertEqual(item["conventions"][0]["deco_class"], "ecx")

        rc, text_out, _ = run_cli(["--data-dir", str(self.data_dir), "lookup", "100"])
        self.assertEqual(rc, 0)
        self.assertIn("Sourceport C++:", text_out)
        self.assertIn("src/game/clientcore/clientexoapp.cpp:26", text_out)
        self.assertIn("Cross-build identities (3):", text_out)
        self.assertIn("Calling conventions (1):", text_out)
        self.assertIn("Recovered C receipts (1):", text_out)
        self.assertIn("Supplemental transfer receipts (1):", text_out)
        self.assertIn("Shared K1 targets (1):", text_out)

    def test_lookup_by_hex_address_mangled_and_substring(self) -> None:
        # Padded uppercase hex matching supplemental_transfers target_address
        rc, out, _ = run_cli(["--data-dir", str(self.data_dir), "lookup", "0x004076D0", "--json"])
        self.assertEqual(rc, 0)
        payload = json.loads(out)
        self.assertEqual(payload["mode"], "address")
        self.assertEqual([r["logical_id"] for r in payload["results"]], [100])

        # ELF address from sourceport_crosswalk
        rc, out, _ = run_cli(["--data-dir", str(self.data_dir), "lookup", "0x501a14", "--json"])
        self.assertEqual(rc, 0)
        self.assertEqual([r["logical_id"] for r in json.loads(out)["results"]], [100])

        # Mangled symbol
        rc, out, _ = run_cli(
            ["--data-dir", str(self.data_dir), "lookup", "_ZN13CClientExoApp22GetCharacterFileBufferEv", "--json"]
        )
        self.assertEqual(rc, 0)
        self.assertEqual([r["logical_id"] for r in json.loads(out)["results"]], [100])

        # Substring with --limit (exact match ranks ahead of prefix match)
        rc, out, _ = run_cli(
            [
                "--data-dir",
                str(self.data_dir),
                "lookup",
                "CClientExoApp::GetCharacterFileBuffer",
                "--limit",
                "1",
                "--json",
            ]
        )
        self.assertEqual(rc, 0)
        payload = json.loads(out)
        self.assertEqual(payload["total_matches"], 2)
        self.assertEqual([r["logical_id"] for r in payload["results"]], [100])

    def test_callers_and_callees_cycle_safe_depth_and_limit(self) -> None:
        # Depth 1 callees of 100: only 101 (self-loop 100->100 must be skipped)
        rc, out, _ = run_cli(["--data-dir", str(self.data_dir), "callees", "100", "--depth", "1", "--json"])
        self.assertEqual(rc, 0)
        payload = json.loads(out)
        self.assertEqual([n["logical_id"] for n in payload["nodes"]], [101])

        # Depth 3 callees of 100: 101 (d1), 102 (d2), 103 (d3); cycle 102->100 must not revisit 100
        rc, out, _ = run_cli(["--data-dir", str(self.data_dir), "callees", "100", "--depth", "3", "--json"])
        self.assertEqual(rc, 0)
        payload = json.loads(out)
        self.assertEqual([(n["logical_id"], n["depth"]) for n in payload["nodes"]], [(101, 1), (102, 2), (103, 3)])

        # Limit on callees
        rc, out, _ = run_cli(
            ["--data-dir", str(self.data_dir), "callees", "100", "--depth", "3", "--limit", "2", "--json"]
        )
        self.assertEqual(rc, 0)
        payload = json.loads(out)
        self.assertEqual(payload["total_found"], 3)
        self.assertEqual(len(payload["nodes"]), 2)

        # Callers of 103 at depth 2: 102 (d1), 101 (d2)
        rc, out, _ = run_cli(["--data-dir", str(self.data_dir), "callers", "103", "--depth", "2", "--json"])
        self.assertEqual(rc, 0)
        payload = json.loads(out)
        self.assertEqual([(n["logical_id"], n["depth"]) for n in payload["nodes"]], [(102, 1), (101, 2)])

        # Text output for callees
        rc, text_out, _ = run_cli(["--data-dir", str(self.data_dir), "callees", "100", "--depth", "2"])
        self.assertEqual(rc, 0)
        self.assertIn("Callees (depth<=2): showing 2 of 2", text_out)
        self.assertIn("[101] CClientExoApp::GetCharacterFileBufferSize", text_out)

        # Unknown logical_id returns exit code 1
        rc, out, _ = run_cli(["--data-dir", str(self.data_dir), "callees", "999999"])
        self.assertEqual(rc, 1)
        self.assertIn("not found", out)

    def test_types_search_and_origins(self) -> None:
        rc, out, _ = run_cli(["--data-dir", str(self.data_dir), "types", "CSWSCreature", "--json"])
        self.assertEqual(rc, 0)
        payload = json.loads(out)
        # Includes both types.tsv matches and type_origins-only entry (binary 2 CSWSCreature)
        self.assertEqual(payload["total_matches"], 4)
        # Exact matches rank first
        self.assertEqual(payload["results"][0]["name"], "CSWSCreature")
        self.assertEqual(payload["results"][0]["binary_id"], 2)
        self.assertEqual(payload["results"][0]["origins"][0]["donor_slug"], "K1__k1_win_gog_swkotor.exe")
        self.assertEqual(payload["results"][1]["name"], "CSWSCreature")
        self.assertEqual(payload["results"][1]["binary_id"], 8)

        # --limit and text output
        rc, text_out, _ = run_cli(["--data-dir", str(self.data_dir), "types", "CSWSCreature", "--limit", "2"])
        self.assertEqual(rc, 0)
        self.assertIn("Showing 2 of 4 type match(es)", text_out)
        self.assertIn("origin=K1__k1_win_gog_swkotor.exe", text_out)

    def test_leads_list_filter_and_json(self) -> None:
        rc, out, _ = run_cli(["--data-dir", str(self.data_dir), "leads", "--json"])
        self.assertEqual(rc, 0)
        payload = json.loads(out)
        self.assertEqual(payload["total_matches"], 2)
        self.assertEqual(len(payload["results"]), 2)

        rc, out, _ = run_cli(
            ["--data-dir", str(self.data_dir), "leads", "--status", "compile_pending", "--limit", "5", "--json"]
        )
        self.assertEqual(rc, 0)
        payload = json.loads(out)
        self.assertEqual(payload["total_matches"], 1)
        self.assertEqual(payload["results"][0]["logical_id"], 100)

        rc, text_out, _ = run_cli(["--data-dir", str(self.data_dir), "leads", "--limit", "1"])
        self.assertEqual(rc, 0)
        self.assertIn("Showing 1 of 2 unindexed C lead(s)", text_out)

    def test_missing_data_dir_returns_error(self) -> None:
        rc, _, err = run_cli(["--data-dir", str(self.data_dir / "missing"), "stats"])
        self.assertEqual(rc, 2)
        self.assertIn("data directory not found", err)


if __name__ == "__main__":
    unittest.main()

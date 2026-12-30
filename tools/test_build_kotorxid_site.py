"""Unit tests for tools/build_kotorxid_site.py."""

import json
from pathlib import Path
import tempfile
import unittest

from build_kotorxid_site import (
    CATALOG_FIELDS,
    build_site,
    encode_row,
    normalize_class_name,
)


def write_file(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class NormalizeClassNameTests(unittest.TestCase):
    def test_valid_identifiers_and_namespaces_preserved(self) -> None:
        self.assertEqual(normalize_class_name("CExoResMan"), "CExoResMan")
        self.assertEqual(normalize_class_name("std::string"), "std::string")
        self.assertEqual(normalize_class_name("ASL::SDL::Window"), "ASL::SDL::Window")
        self.assertEqual(normalize_class_name("  CExoApp  "), "CExoApp")

    def test_pointer_artifacts_stripped(self) -> None:
        self.assertEqual(normalize_class_name("*CExoResMan"), "CExoResMan")
        self.assertEqual(normalize_class_name("*CSWGuiListBox"), "CSWGuiListBox")
        self.assertEqual(normalize_class_name("*CSWGuiPanel"), "CSWGuiPanel")
        self.assertEqual(normalize_class_name("CAurObject*CSWCRoom"), "CSWCRoom")
        self.assertEqual(normalize_class_name("CAurRoom*Scene"), "Scene")

    def test_dylib_and_framework_paths_normalized(self) -> None:
        self.assertEqual(
            normalize_class_name("/usr/lib/libc++.1.dylib::std::string"),
            "std::string",
        )
        self.assertEqual(
            normalize_class_name("/usr/lib/libc++.1.dylib::std::__shared_weak_count"),
            "std::__shared_weak_count",
        )
        self.assertEqual(normalize_class_name("/usr/lib/libc++.1.dylib"), "")
        self.assertEqual(
            normalize_class_name("/System/Library/Frameworks/OpenGLES.framework/OpenGLES"),
            "",
        )

    def test_anonymous_namespace_fragments_normalized(self) -> None:
        self.assertEqual(
            normalize_class_name("namespace)::ImposterManager"),
            "ImposterManager",
        )
        self.assertEqual(
            normalize_class_name("namespace)::Input::InputBinary"),
            "Input::InputBinary",
        )
        self.assertEqual(
            normalize_class_name("(anonymous namespace)::PreMain"),
            "PreMain",
        )
        self.assertEqual(normalize_class_name("namespace)"), "")
        self.assertEqual(normalize_class_name("(anonymous namespace)"), "")

    def test_objc_categories_unwrapped(self) -> None:
        self.assertEqual(
            normalize_class_name("objc::Categories::NSString(Base64)"),
            "NSString",
        )
        self.assertEqual(
            normalize_class_name("objc::Categories::NSCursor(InvisibleCursor)"),
            "NSCursor",
        )

    def test_template_lambda_and_module_fragments_dropped(self) -> None:
        for noisy in (
            "",
            "   ",
            "2009>",
            "short)2002>",
            "char>",
            "long>",
            "short>",
            "int)::$_1",
            "DINPUT8.DLL",
            "KERNEL32.DLL",
            "xboxkrnl.exe",
        ):
            with self.subTest(noisy=noisy):
                self.assertEqual(normalize_class_name(noisy), "")


class BuildKotorxidSiteTests(unittest.TestCase):
    def test_build_site_joins_crosswalk_call_edges_and_repo_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td) / "repo"
            out = Path(td) / "out"
            write_file(
                repo / "data/kotorxid/binaries.tsv",
                "id\tslug\tgame\tplatform\tvariant\tarch\tbits\tformat\tmd5\tfunc_count\tnamed_count\n"
                "2\tK1__android\tK1\tandroid\tarm64\tAARCH64\t64\tELF\tabc\t10\t5\n"
                "13\tTSL__android\tK2\tandroid\tarm64\tAARCH64\t64\tELF\tdef\t12\t6\n",
            )
            write_file(
                repo / "data/kotorxid/logical_functions.tsv",
                "logical_id\tgame\tcanon_class\tcanon_method\tbest_name\tbest_signature\tsource_file\tn_members\n"
                "100\tSHARED\t*CExoApp\tGetBuf\tCExoApp::GetBuf\tvoid* CExoApp::GetBuf()\tapp.cpp\t2\n"
                "101\tSHARED\tCExoApp\tGetSize\tCExoApp::GetSize\tint CExoApp::GetSize()\tapp.cpp\t1\n"
                "102\tSHARED\tKERNEL32.DLL\tRtlUnwind\tKERNEL32.DLL::RtlUnwind\tvoid RtlUnwind()\t\t1\n",
            )
            write_file(
                repo / "data/kotorxid/identities.tsv",
                "logical_id\tbinary_id\taddr\tconfidence\tmethod\n"
                "100\t2\t0x2e8df8\t1.00\tname\n"
                "100\t13\t0x601a14\t1.00\tname\n"
                "101\t13\t0x601a20\t0.95\tname\n",
            )
            write_file(
                repo / "data/kotorxid/logical_call_edges.tsv",
                "caller_logical_id\tcallee_logical_id\n100\t101\n",
            )
            write_file(
                repo / "data/kotorxid/sourceport_crosswalk.tsv",
                "game\tmangled\tsrc\tline\telf_addr\twarehouse_addr\tlogical_id\tconfidence\tmethod\n"
                "KOTOR2\t_ZN7CExoApp6GetBufEv\tsrc/app.cpp\t3\t0x501a14\t0x601a14\t100\t1.00\tname\n",
            )
            write_file(
                repo / "data/kotorxid/recovered_c.tsv",
                "logical_id\tbinary_id\tprogram\taddr\tname\tsize\tconvention\tsource_sha256\tverification_status\n"
                "100\t2\tk1_android_ARM64\t0x2e8df8\tCExoApp::GetBuf\t48\t__thiscall\tabcdef0123456789\thistorical_ledger_claim_not_recompiled\n",
            )
            write_file(
                repo / "data/kotorxid/shared_k1_targets.tsv",
                "logical_id\tgame\tmangled\tsource\telf_address\ttarget_address\twarehouse_func_id\tstatus\tc_representation_ids\tpackage_c_ids\n"
                "100\t1\t_ZN7CExoApp6GetBufEv\tsrc/app.cpp\t0x1e8df8\t0x2e8df8\t500\tsymbol_resolved_shared_source_candidate_compile_pending\tc:k1:GetBuf\t\n",
            )
            write_file(
                repo / "data/kotorxid/supplemental_transfers.tsv",
                "logical_id\ttarget_package\ttarget_address\tsource_gog_address\tsymbol\tbasis\tverdict\tsource_integrity\tsource_sha256\treceipt_sha256\ttarget_image_sha256\tclaim\n"
                "100\tK1__k1_win_steam_swkotor.exe\t0x00401060\t0x401060\tGetBuf\tpair-data\texact_unit_slice\thash_matches\tdeadbeef00112233\t0000\t1111\thistorical_unit_transfer_receipt_not_android_match\n",
            )
            write_file(
                repo / "data/kotorxid/func_conventions.tsv",
                "binary_id\taddr\tdeco_class\tstack_bytes\tfastcall_n\tclass_source\tn_source\n"
                "13\t0x00601A14\tecx\t4\t12\tsame_game\tret_imm\n",
            )
            write_file(repo / "src/app.cpp", "// test\nvoid* CExoApp::GetBuf() { return 0; }\n")
            write_file(repo / "site/index.html", "<!doctype html><title>kotorxid</title>")
            write_file(repo / "site/catalog_engine.test.mjs", "// should not copy")

            stats = build_site(
                repo,
                out,
                skip_stubs=False,
                github_repo="fork-owner/sourceport",
                branch="main",
            )
            self.assertEqual(stats["logicalFunctions"], 3)
            self.assertEqual(stats["recoveredCFunctions"], 1)
            self.assertEqual(stats["k1SharedFunctions"], 1)
            self.assertEqual(stats["srcFilesCopied"], 1)
            self.assertTrue((out / "raw/src/app.cpp").is_file())
            self.assertTrue((out / "search-stubs/src_1.html").is_file())
            self.assertFalse((out / "catalog_engine.test.mjs").exists())

            cat = json.loads((out / "data/catalog.json").read_text(encoding="utf-8"))
            self.assertEqual(cat["repo"], "fork-owner/sourceport")
            self.assertEqual(cat["classes"], ["", "CExoApp"])
            f = {name: i for i, name in enumerate(cat["fields"])}
            r0, r1, r2 = cat["rows"]
            self.assertEqual(r0[f["logicalId"]], 100)
            self.assertEqual(cat["classes"][r0[f["clsIdx"]]], "CExoApp")
            self.assertEqual(cat["classes"][r2[f["clsIdx"]]], "")
            self.assertEqual(cat["srcFiles"][r0[f["srcIdx"]]], "src/app.cpp")
            self.assertEqual(r0[f["srcLine"]], 3)
            self.assertEqual(r0[f["callees"]], [r1[f["id"]]])
            self.assertEqual(r1[f["callers"]], [r0[f["id"]]])
            self.assertEqual(r0[f["similar"]][0][0], r1[f["id"]])
            self.assertEqual(len(r0[f["recoveredC"]]), 1)
            self.assertEqual(r0[f["recoveredC"]][0][5], "abcdef012345")
            self.assertEqual(r0[f["k1Shared"]][0], "0x1e8df8")
            self.assertEqual(r0[f["k1Shared"]][3], 1)
            self.assertEqual(len(r0[f["transfers"]]), 1)
            self.assertEqual(r0[f["transfers"]][0][2], "exact_unit_slice")
            self.assertEqual(len(r0[f["conventions"]]), 1)
            self.assertEqual(r0[f["conventions"]][0][2], "ecx")
            self.assertEqual(r0[f["conventions"]][0][4], 12)
            self.assertEqual(r1[f["recoveredC"]], [])
            self.assertEqual(r1[f["k1Shared"]], [])

    def test_catalog_fields_drives_row_encoding_when_reordered(self) -> None:
        reordered = tuple(reversed(CATALOG_FIELDS))
        record = {name: f"val:{name}" for name in CATALOG_FIELDS}
        encoded = encode_row(record, reordered)
        self.assertEqual(len(encoded), len(CATALOG_FIELDS))
        self.assertEqual(
            {name: encoded[i] for i, name in enumerate(reordered)},
            record,
        )


if __name__ == "__main__":
    unittest.main()

"""Unit tests for tools/build_kotorxid_site.py."""

import json
from pathlib import Path
import tempfile
import unittest

from build_kotorxid_site import build_site


def write_file(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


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
                "100\tSHARED\tCExoApp\tGetBuf\tCExoApp::GetBuf\tvoid* CExoApp::GetBuf()\tapp.cpp\t2\n"
                "101\tSHARED\tCExoApp\tGetSize\tCExoApp::GetSize\tint CExoApp::GetSize()\tapp.cpp\t1\n",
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
            self.assertEqual(stats["logicalFunctions"], 2)
            self.assertEqual(stats["srcFilesCopied"], 1)
            self.assertTrue((out / "raw/src/app.cpp").is_file())
            self.assertTrue((out / "search-stubs/src_1.html").is_file())
            self.assertFalse((out / "catalog_engine.test.mjs").exists())

            cat = json.loads((out / "data/catalog.json").read_text(encoding="utf-8"))
            self.assertEqual(cat["repo"], "fork-owner/sourceport")
            f = {name: i for i, name in enumerate(cat["fields"])}
            r0, r1 = cat["rows"]
            self.assertEqual(r0[f["logicalId"]], 100)
            self.assertEqual(cat["srcFiles"][r0[f["srcIdx"]]], "src/app.cpp")
            self.assertEqual(r0[f["srcLine"]], 3)
            self.assertEqual(r0[f["callees"]], [r1[f["id"]]])
            self.assertEqual(r1[f["callers"]], [r0[f["id"]]])
            self.assertEqual(r0[f["similar"]][0][0], r1[f["id"]])


if __name__ == "__main__":
    unittest.main()

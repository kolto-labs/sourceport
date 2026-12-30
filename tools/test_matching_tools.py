"""Unit tests for elfmatch, tubuild, tuname, fnindex.markers_for_file, and lint_idiom verdicts.

Zero dependency on `decomp_bins/` or `toolchain/`: uses in-memory fake images/objects, temp
directories, and injected compiler runners.
"""
import os
import pathlib
import struct
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

import elfmatch
import fnindex
import lint_idiom
import tubuild
import tuname


class FakeTargetImage:
    """In-memory TargetImage substitute for `elfmatch.score_tu` tests."""

    def __init__(self, dynsyms=None, fdes=None, blobs=None, text_lo=0x1000, text_hi=0x3000):
        self.dynsyms = dict(dynsyms or {})
        self.fdes = sorted(fdes or [])
        self.blobs = dict(blobs or {})
        self.text_lo = text_lo
        self.text_hi = text_hi
        self._sorted_dynsyms = sorted(self.dynsyms)

    def resolve_symbol(self, addr, *, allow_synth=True):
        if addr in self.dynsyms:
            name, sz = self.dynsyms[addr]
            return name, sz, "dynsym"
        if addr in self.fdes:
            i = self.fdes.index(addr)
            end = self.fdes[i + 1] if i + 1 < len(self.fdes) else self.text_hi
            return None, end - addr, "fde"
        if allow_synth and self.text_lo <= addr < self.text_hi:
            nxt = min((a for a in self._sorted_dynsyms if a > addr), default=self.text_hi)
            return None, nxt - addr, "synthesized"
        return None, None, None

    def get_bytes(self, addr, size):
        return self.blobs[addr][:size]


def _pack_insns(*words):
    return b"".join(struct.pack("<I", w) for w in words)


class ElfmatchTests(unittest.TestCase):
    def test_mask_bytes_zeroes_bl_and_lo12_relocs(self):
        bl_a = 0x94000010  # BL +0x40
        bl_b = 0x94000234  # BL +0x8d0
        add_a = 0x91004021  # ADD x1, x1, #0x10
        add_b = 0x910ff021  # ADD x1, x1, #0x3fc
        ret = 0xd65f03c0
        code_a = _pack_insns(bl_a, add_a, ret)
        code_b = _pack_insns(bl_b, add_b, ret)

        # Without LO12 relocation at offset 4, ADD immediates differ.
        self.assertNotEqual(elfmatch.mask_bytes(code_a, 0x1000), elfmatch.mask_bytes(code_b, 0x2000))
        # With R_AARCH64_ADD_ABS_LO12_NC (277) at offset 4, both mask identically.
        relocs = [(4, 277)]
        self.assertEqual(
            elfmatch.mask_bytes(code_a, 0x1000, relocs),
            elfmatch.mask_bytes(code_b, 0x2000, relocs),
        )

    def test_in_engine_scope_rules(self):
        self.assertTrue(elfmatch.in_engine_scope("_ZN11CSWGuiPanel4ShowEv"))
        self.assertTrue(elfmatch.in_engine_scope("Java_com_aspyr_kotor_Init"))
        self.assertTrue(elfmatch.in_engine_scope("_ZN15FModAudioSystem12InitChannelsEv"))
        self.assertTrue(elfmatch.in_engine_scope("_Z11MacroRecordPc"))
        self.assertTrue(elfmatch.in_engine_scope("_ZN9CExoSound10Set2D3DBiasEf"))
        self.assertTrue(elfmatch.in_engine_scope("_ZN14CWin32MSGQueue12AdjustStatusERK9MSG_Mac_tb"))

        self.assertFalse(elfmatch.in_engine_scope("strlen"))
        self.assertFalse(elfmatch.in_engine_scope("_ZNSt6__ndk112basic_stringIcEE"))
        self.assertFalse(elfmatch.in_engine_scope("_ZN4FMOD6System4initEv"))
        self.assertFalse(elfmatch.in_engine_scope("_ZN3ASL11OpenDisplayEv"))
        self.assertFalse(elfmatch.in_engine_scope("_Z10MacGetTickv"))
        self.assertFalse(elfmatch.in_engine_scope("_Z12D3DShaderNewv"))
        self.assertFalse(elfmatch.in_engine_scope("_ZN10HANDLE_MacD1Ev"))

    def test_score_tu_statuses_and_sources(self):
        insn_match_orig = _pack_insns(0x94000010, 0xd65f03c0)
        insn_match_ours = _pack_insns(0x94000123, 0xd65f03c0)
        insn_diff_ours = _pack_insns(0x94000123, 0x52800020)
        insn_short_ours = _pack_insns(0xd65f03c0)

        img = FakeTargetImage(
            dynsyms={
                0x1000: ("_ZN4CFoo3BarEv", 8),
                0x1010: ("_ZN4CFoo3BazEv", 8),
                0x1020: ("_ZN4CFoo3LenEv", 8),
                0x1030: ("_ZN4FMOD4InitEv", 8),
                0x1040: ("_ZN4CFoo4MissEv", 8),
            },
            fdes=[0x1100, 0x1108],
            blobs={
                0x1000: insn_match_orig,
                0x1010: insn_match_orig,
                0x1020: insn_match_orig,
                0x1030: insn_match_orig,
                0x1040: insn_match_orig,
                0x1100: insn_match_orig,
                0x1200: insn_match_orig,
            },
            text_lo=0x1000,
            text_hi=0x1208,
        )
        ours = {
            "_ZN4CFoo3BarEv": (insn_match_ours, []),
            "_ZN4CFoo3BazEv": (insn_diff_ours, []),
            "_ZN4CFoo3LenEv": (insn_short_ours, []),
            "_ZN4FMOD4InitEv": (insn_match_ours, []),
            "_ZL10local_funcv": (insn_match_ours, []),
        }
        markers = [
            ("0x1000", "_ZN4CFoo3BarEv"),
            ("0x1010", "_ZN4CFoo3BazEv"),
            ("0x1020", "_ZN4CFoo3LenEv"),
            ("0x1030", "_ZN4FMOD4InitEv"),
            ("0x1040", "_ZN4CFoo4MissEv"),
            ("0x1100", "_ZL10local_funcv"),
            ("0x1200", "_ZL10synth_funcv"),
            ("0x9999", "_ZN4CFoo4GoneEv"),
        ]

        res_synth = elfmatch.score_tu(markers, img, ours, allow_synth=True)
        by_name = {r.mangled: r for r in res_synth}
        self.assertEqual(by_name["_ZN4CFoo3BarEv"].status, "match")
        self.assertTrue(by_name["_ZN4CFoo3BarEv"].in_scope)
        self.assertEqual(by_name["_ZN4CFoo3BarEv"].source, "dynsym")

        self.assertEqual(by_name["_ZN4CFoo3BazEv"].status, "diff")
        self.assertEqual(by_name["_ZN4CFoo3BazEv"].ndiff, 4)

        self.assertEqual(by_name["_ZN4CFoo3LenEv"].status, "length_mismatch")
        self.assertEqual(by_name["_ZN4CFoo3LenEv"].our_size, 4)
        self.assertEqual(by_name["_ZN4CFoo3LenEv"].orig_size, 8)

        self.assertEqual(by_name["_ZN4FMOD4InitEv"].status, "match")
        self.assertFalse(by_name["_ZN4FMOD4InitEv"].in_scope)

        self.assertEqual(by_name["_ZN4CFoo4MissEv"].status, "miss")

        self.assertEqual(by_name["_ZL10local_funcv"].status, "match")
        self.assertEqual(by_name["_ZL10local_funcv"].source, "fde")

        self.assertEqual(by_name["_ZL10synth_funcv"].status, "miss")
        self.assertEqual(by_name["_ZL10synth_funcv"].source, "synthesized")

        self.assertEqual(by_name["_ZN4CFoo4GoneEv"].status, "not_found")

        # allow_synth=False leaves non-dynsym, non-FDE address as not_found
        res_no_synth = elfmatch.score_tu([("0x1200", "_ZL10synth_funcv")], img, ours, allow_synth=False)
        self.assertEqual(res_no_synth[0].status, "not_found")
        self.assertIsNone(res_no_synth[0].source)


class TubuildTests(unittest.TestCase):
    def setUp(self):
        tubuild.clear_caches()

    def test_stem_disambiguation_and_inverse(self):
        with tempfile.TemporaryDirectory() as tmp:
            for rel in (
                "src/libA/shared.cpp",
                "src/libB/shared.cpp",
                "src/libA/unique.cpp",
            ):
                p = pathlib.Path(tmp) / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text("// stub\n")

            self.assertEqual(tubuild.tu_name("src/libA/unique.cpp", repo=tmp), "unique")
            self.assertEqual(tubuild.obj_path("src/libA/unique.cpp", repo=tmp), "build/unique.o")
            self.assertEqual(
                tubuild.obj_path("src/libA/unique.cpp", outdir="out", repo=tmp),
                "out/unique.o",
            )
            self.assertEqual(tubuild.tu_name("src/libA/shared.cpp", repo=tmp), "libA_shared")
            self.assertEqual(tubuild.tu_name("src/libB/shared.cpp", repo=tmp), "libB_shared")

            self.assertEqual(tubuild.src_for_tu("unique", repo=tmp), "src/libA/unique.cpp")
            self.assertEqual(tubuild.src_for_tu("libB_shared", repo=tmp), "src/libB/shared.cpp")
            self.assertIsNone(tubuild.src_for_tu("shared", repo=tmp))

            # tuname compatibility facade delegates to tubuild
            self.assertIs(tuname.tu_name, tubuild.tu_name)
            self.assertIs(tuname.obj_path, tubuild.obj_path)

    def test_libflags_prefix_matching(self):
        rows = (
            ("*", "src", "-fbuiltin -fno-builtin-strlen"),
            ("k1", "src/libsource/exobase", "-fbuiltin"),
            ("*", "src/libsource/exobase/exostring.cpp", "-fbuiltin -O2"),
            ("k2", "src/libsource/exobase/exostring.cpp", "-fbuiltin -O3"),
        )
        self.assertEqual(
            tubuild.resolve_flags("src/game/foo.cpp", game="k2", libflags=rows),
            "-fbuiltin -fno-builtin-strlen",
        )
        self.assertEqual(
            tubuild.resolve_flags("src/libsource/exobase/other.cpp", game="k1", libflags=rows),
            "-fbuiltin",
        )
        self.assertEqual(
            tubuild.resolve_flags("src/libsource/exobase/other.cpp", game="k2", libflags=rows),
            "-fbuiltin -fno-builtin-strlen",
        )
        # Game-specific row beats wildcard row of equal prefix length.
        self.assertEqual(
            tubuild.resolve_flags("src/libsource/exobase/exostring.cpp", game="k2", libflags=rows),
            "-fbuiltin -O3",
        )
        self.assertEqual(
            tubuild.resolve_flags("src/libsource/exobase/exostring.cpp", game="k1", libflags=rows),
            "-fbuiltin -O2",
        )

    def test_compile_tu_uses_injected_runner(self):
        calls = []

        def fake_runner(cmd, **kwargs):
            calls.append((cmd, kwargs))
            return SimpleNamespace(returncode=0, stderr="", stdout="built ok\n")

        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "src/mod/sample.cpp"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("// stub\n")

            res = tubuild.compile_tu(
                "src/mod/sample.cpp",
                outdir="alt_build",
                extra_cflags=["-DTEST=1"],
                runner=fake_runner,
                cc_script="/fake/cc.sh",
                env={"BASE": "1"},
                repo=tmp,
            )
            self.assertEqual(res.returncode, 0)
            self.assertEqual(res.obj_path, "alt_build/sample.o")
            self.assertEqual(res.stdout, "built ok\n")
            self.assertEqual(len(calls), 1)
            cmd, kwargs = calls[0]
            self.assertEqual(cmd, ["/fake/cc.sh", "src/mod/sample.cpp"])
            self.assertEqual(kwargs["env"]["BASE"], "1")
            self.assertEqual(kwargs["env"]["CC_OUTDIR"], "alt_build")
            self.assertEqual(kwargs["env"]["EXTRA_CFLAGS"], "-DTEST=1")


class FnindexTests(unittest.TestCase):
    def test_markers_for_file_uses_path_without_text_hash(self):
        fake_rows = {
            "src/mod/a.cpp": [
                fnindex.Row(2, "_ZN1A1fEv", "src/mod/a.cpp", 10, None),
                fnindex.Row(1, "_ZN1A1fEv", "src/mod/a.cpp", 10, None),
                fnindex.Row(2, "_ZL1gv", "src/mod/a.cpp", 20, "0x1234"),
            ],
        }
        fake_dynsyms = {
            1: {"_ZN1A1fEv": 0xaaa0},
            2: {"_ZN1A1fEv": 0xbbb0},
        }
        with mock.patch.object(fnindex, "by_src", return_value=fake_rows), \
             mock.patch.object(fnindex, "dynsyms", side_effect=lambda g: fake_dynsyms[g]), \
             mock.patch.object(fnindex, "_text_index", side_effect=AssertionError("must not hash text")):
            self.assertEqual(
                fnindex.markers_for_file("src/mod/a.cpp", games=(2,)),
                [("0xbbb0", "_ZN1A1fEv"), ("0x1234", "_ZL1gv")],
            )
            self.assertEqual(
                fnindex.markers_for_file("src/mod/a.cpp", games=(1, 2)),
                [("0xbbb0", "_ZN1A1fEv"), ("0xaaa0", "_ZN1A1fEv"), ("0x1234", "_ZL1gv")],
            )

    def test_markers_for_file_rejects_outside_repo(self):
        with self.assertRaises(KeyError):
            fnindex.markers_for_file("/tmp/outside_repo_file.cpp")


class LintIdiomVerdictTests(unittest.TestCase):
    def test_lint_tu_gates_h_and_merges_dups_and_fnptr_typedefs(self):
        with tempfile.TemporaryDirectory() as tmp:
            tu_dir = pathlib.Path(tmp) / "CFoo"
            tu_dir.mkdir(parents=True)
            cpp = tu_dir / "foo.cpp"
            hdr = tu_dir / "foo.h"
            cpp.write_text(
                "int f(void* p) {\n"
                "  return *reinterpret_cast<int*>(reinterpret_cast<char*>(p) + 0x10);\n"  # line 2: A
                "}\n"
            )
            hdr.write_text(
                "struct CFoo {\n"
                "  int m_Unk04;\n"                                     # line 2: H (gated out)
                "  typedef void (*VFn)(void*);\n"                      # line 3: G from fnptr_typedefs
                "};\n"
            )
            dups = {cpp: [(1, "struct CDup {};", False)]}
            tdefs = {hdr: [(3, "  typedef void (*VFn)(void*);", True)]}

            verdict = lint_idiom.lint_tu(cpp, dups=dups, fnptr_typedefs=tdefs)
            self.assertEqual(verdict.h_count, 1)
            self.assertTrue(verdict.suppress_distances)

            found = {(pathlib.Path(f).name, ln): (tuple(cls), tagged)
                     for f, ln, cls, _raw, tagged in verdict.findings}
            self.assertIn(("foo.cpp", 2), found)
            self.assertIn("A", found[("foo.cpp", 2)][0])
            self.assertIn(("foo.cpp", 1), found)
            self.assertEqual(found[("foo.cpp", 1)], (("E",), False))
            self.assertIn(("foo.h", 3), found)
            self.assertEqual(found[("foo.h", 3)], (("G",), True))
            # Class-H-only line is excluded from findings and untagged.
            self.assertNotIn(("foo.h", 2), found)
            self.assertEqual(len(verdict.untagged), 2)

    def test_lint_repo_gates_h_separately(self):
        fake = {
            pathlib.Path("src/a.cpp"): [
                (1, ["H"], "int m_Unk00;", False),
                (2, ["G"], "typedef void (*F)();", True),
                (3, ["A", "H"], "x = (char*)p + 4;", False),
            ]
        }
        verdict = lint_idiom.lint_repo(all_findings=fake)
        self.assertEqual(verdict.h_count, 2)
        self.assertEqual(len(verdict.findings), 2)
        self.assertEqual(len(verdict.untagged), 1)
        self.assertTrue(verdict.suppress_distances)
        self.assertIs(verdict.by_file, fake)


if __name__ == "__main__":
    unittest.main()

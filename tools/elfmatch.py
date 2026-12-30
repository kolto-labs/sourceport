"""elfmatch.py -- shared ELF image loading, AArch64 masking, scope filtering, and TU scoring.

Unidirectional dependency layer used by `match.py`, `progress.py`, and `fnindex.py`:
  - `TargetImage` opens a target `.so` once to extract `.dynsym`, `.eh_frame_hdr`, and `.text`.
  - `obj_functions` parses compiled `.o` function symbols and their relocations.
  - `unveneer` undoes Cortex-A53 erratum-843419 linker fixup stubs.
  - `mask_bytes` zeroes PC-relative / relocated immediate bit-fields.
  - `in_engine_scope` classifies `.dynsym` symbols into engine vs third-party/port-shim.
  - `score_tu` compares a TU's markers against a target image and compiled object map.
"""
import bisect
import re
import struct
from typing import NamedTuple

from elftools.elf.elffile import ELFFile
from elftools.elf.relocation import RelocationSection

TARGET_SO = "decomp_bins/swkotorii_extracted/lib/arm64-v8a/libkotor2.so"

# ---- AArch64 immediate masking -------------------------------------------------
# Each entry zeroes the PC-relative immediate bit-fields, keeping opcode/register bits.
def mask_word(w):
    """Return w with PC-relative / literal immediate fields zeroed, if this is such a form."""
    top6 = (w >> 26) & 0x3f
    top8 = (w >> 24) & 0xff
    # B (000101 imm26) / BL (100101 imm26)
    if top6 == 0b000101 or top6 == 0b100101:
        return w & ~0x03ffffff                      # zero imm26
    # ADR (0 immlo 10000 immhi) / ADRP (1 immlo 10000 immhi): bit31=op, bits[30:29]=immlo, [23:5]=immhi
    if ((w >> 24) & 0x1f) == 0b10000:
        return w & ~((0x3 << 29) | (0x7ffff << 5))  # zero immlo(30:29)+immhi(23:5)
    # B.cond (0101010 0 imm19 cond) : bits[31:24]=0x54, bit4=0
    if top8 == 0x54 and ((w >> 4) & 1) == 0:
        return w & ~(0x7ffff << 5)                  # zero imm19
    # CBZ/CBNZ (0110101 0/1 ...): sf 011010 op imm19 Rt -> match [30:25]=011010
    if ((w >> 25) & 0x3f) == 0b011010:
        return w & ~(0x7ffff << 5)                  # zero imm19
    # TBZ/TBNZ ([30:25]=011011)
    if ((w >> 25) & 0x3f) == 0b011011:
        return w & ~(0x3fff << 5)                   # zero imm14
    # LDR (literal): [29:24] = 011000 (32b) / 011001? forms; opc[31:30], 011 V 00 imm19 Rt
    if ((w >> 27) & 0x7) == 0b011 and ((w >> 24) & 0x3) == 0b00 and ((w >> 31) & 1) == 0:
        return w & ~(0x7ffff << 5)
    return w


# AArch64 relocation types whose instruction carries a low-12-bit (page-offset)
# immediate that the linker fills in — form-based masking can't see these because
# the opcode is a plain ADD/LDR/STR. imm12 (bits [21:10]) must be zeroed wherever our
# object has one of these relocations, on both streams.
LO12_RELOCS = {
    277,  # R_AARCH64_ADD_ABS_LO12_NC
    278,  # R_AARCH64_LDST8_ABS_LO12_NC
    284,  # R_AARCH64_LDST16_ABS_LO12_NC
    285,  # R_AARCH64_LDST32_ABS_LO12_NC
    286,  # R_AARCH64_LDST64_ABS_LO12_NC
    299,  # R_AARCH64_LDST128_ABS_LO12_NC
    312,  # R_AARCH64_LD64_GOT_LO12_NC  (GOT-indirect ldr)
    313,  # R_AARCH64_TLSDESC_LD64_LO12 / low12 variants
}

# ---- Cortex-A53 erratum-843419 veneers -----------------------------------------
_VENEER_PAGE_OFFSETS = (0xffc, 0x000, 0x004, 0x008)


def _is_branch(w):
    """True for any AArch64 branch/return: B, BL, B.cond, CBZ/CBNZ, TBZ/TBNZ, BR/BLR/RET."""
    return ((w >> 26) & 0x1f) == 0b00101 \
        or (w & 0xff000010) == 0x54000000 \
        or (w & 0x7e000000) == 0x34000000 \
        or (w & 0x7e000000) == 0x36000000 \
        or (w & 0xfe000000) == 0xd6000000


def unveneer(code, addr, text_lo, text_hi, text_data):
    """Undo linker erratum-843419 fixups in the ORIGINAL byte stream."""
    out = None
    n = len(code) & ~3
    for i in range(0, n, 4):
        va = addr + i
        if (va & 0xfff) not in _VENEER_PAGE_OFFSETS:
            continue
        w = struct.unpack_from("<I", code, i)[0]
        if (w >> 26) != 0b000101:          # unconditional B
            continue
        imm = w & 0x3ffffff
        if imm & (1 << 25):
            imm -= (1 << 26)
        tgt = va + imm * 4
        if addr <= tgt < addr + n:         # intra-function branch: never a veneer
            continue
        if not (text_lo <= tgt < text_hi - 8):
            continue
        moved, back = struct.unpack_from("<II", text_data, tgt - text_lo)
        if _is_branch(moved) or (back >> 26) != 0b000101:
            continue
        bimm = back & 0x3ffffff
        if bimm & (1 << 25):
            bimm -= (1 << 26)
        if tgt + 4 + bimm * 4 != va + 4:
            continue
        if out is None:
            out = bytearray(code)
        struct.pack_into("<I", out, i, moved)
    return bytes(out) if out is not None else code


def mask_bytes(code, addr, relocs=None):
    """Zero PC-relative / relocated immediate fields. `relocs` is a list of
    (func_relative_offset, r_type) from OUR object; the same offsets are masked on
    the linked original, since matched functions are instruction-aligned."""
    out = bytearray(code)
    for i in range(0, len(code) & ~3, 4):
        w = struct.unpack_from("<I", code, i)[0]
        struct.pack_into("<I", out, i, mask_word(w))
    if relocs:
        for off, rtype in relocs:
            if rtype in LO12_RELOCS and 0 <= off <= len(out) - 4:
                w = struct.unpack_from("<I", out, off)[0]
                struct.pack_into("<I", out, off, w & ~(0xfff << 10))  # zero imm12 [21:10]
    return bytes(out)


# ---- Engine-scope filter -------------------------------------------------------
_SCOPE_SHIM_NS = re.compile(
    # `FMOD`, not `FMod`: the third-party API namespace is all caps (`_ZN4FMOD...`). A
    # case-sensitive `FMod` alternative would never match it, and would only have caught the
    # engine's own `_ZN15FModAudioSystem*` backend class, keeping that whole TU out of scope.
    r'_ZNK?\d+(ASL|Json|TiXml|FMOD|OpenGLES|GLSLTranslator|ARBTranslator|NvStrip|FT|Mac)')
# `Mac(?!ro)`: `Mac` would also match the console macro recorder's free functions
# (`_Z11MacroRecordPc` and friends), which are engine code.
_SCOPE_SHIM_FREE = re.compile(r'_Z\d+(ASL|Mac(?!ro)|Win|DOS2Mac)')


def in_engine_scope(name):
    """True if a .so dynsym FUNC belongs to the decompilable engine."""
    if not name.startswith('_Z'):
        return name.startswith('Java_com_aspyr')
    if name.startswith(('_ZNSt6__ndk1', '_ZNKSt6__ndk1', '_ZSt',
                        '_ZN9__gnu_cxx', '_ZNK9__gnu_cxx')):
        return False
    if _SCOPE_SHIM_NS.match(name) or _SCOPE_SHIM_FREE.match(name):
        return False
    # Coarse net for the D3D9-compat layer; carve out CExoSound's 2D/3D-positional-audio probe.
    if ('D3D' in name and '2D3DBias' not in name) or 'IDirect3D' in name:
        return False
    # `_Mac` drops the Mac port-shim layer; carve out CWin32MSGQueue::AdjustStatus(MSG_Mac_t const&, bool).
    if '_Mac' in name and not name.startswith('_ZN14CWin32MSGQueue'):
        return False
    return True


# ---- ELF loading ---------------------------------------------------------------
def fde_starts(elf):
    """Sorted function start addresses from `.eh_frame_hdr`'s binary-search FDE table."""
    hdr = elf.get_section_by_name('.eh_frame_hdr')
    if hdr is None:
        return []
    D = hdr.data()
    va = hdr['sh_addr']
    if len(D) < 12:
        return []

    def rd(enc, p):
        f = enc & 0x0f
        if f == 0x0b:
            v, = struct.unpack_from('<i', D, p)
            n = 4
        elif f == 0x03:
            v, = struct.unpack_from('<I', D, p)
            n = 4
        elif f == 0x04:
            v, = struct.unpack_from('<Q', D, p)
            n = 8
        elif f == 0x0c:
            v, = struct.unpack_from('<q', D, p)
            n = 8
        else:
            raise ValueError(hex(enc))
        if enc & 0x70 == 0x10:
            v += va
        return v, p + n

    p = 4
    _, p = rd(D[1], p)
    cnt, p = rd(D[2], p)
    out = []
    for _ in range(cnt):
        a, = struct.unpack_from('<i', D, p)
        out.append(va + a)
        p += 8
    out.sort()
    return out


class TargetImage:
    """Target `.so` loaded once for `.dynsym`, `.eh_frame_hdr`, and `.text`."""

    def __init__(self, so_path=TARGET_SO):
        self.path = so_path
        with open(so_path, "rb") as f:
            elf = ELFFile(f)
            text = elf.get_section_by_name(".text")
            self.text_lo = text["sh_addr"]
            self.text_data = text.data()
            self.text_hi = self.text_lo + len(self.text_data)
            self.dynsyms = {}
            dyn = elf.get_section_by_name(".dynsym")
            for s in dyn.iter_symbols():
                if s["st_info"]["type"] != "STT_FUNC":
                    continue
                if s["st_size"] == 0 or s["st_shndx"] == "SHN_UNDEF":
                    continue
                self.dynsyms[s["st_value"]] = (s.name, s["st_size"])
            self.fdes = fde_starts(elf)
        self._sorted_dynsyms = sorted(self.dynsyms)
        self._fde_only = None

    def get_bytes(self, addr, size):
        """Return unveneered bytes for `[addr, addr + size)` from `.text`."""
        off = addr - self.text_lo
        return unveneer(self.text_data[off:off + size], addr, self.text_lo, self.text_hi, self.text_data)

    def fde_only_functions(self):
        """addr -> size for FUNC starts that `.eh_frame_hdr` knows and `.dynsym` does not."""
        if self._fde_only is None:
            starts = [a for a in self.fdes if self.text_lo <= a < self.text_hi]
            out = {}
            for i, a in enumerate(starts):
                if a in self.dynsyms:
                    continue
                end = starts[i + 1] if i + 1 < len(starts) else self.text_hi
                if end > a:
                    out[a] = end - a
            self._fde_only = out
        return self._fde_only

    def resolve_symbol(self, addr, *, allow_synth=True):
        """Return `(name, size, source)` for `addr`, or `(None, None, None)` if unresolved.

        `source` is `"dynsym"`, `"fde"`, or `"synthesized"`.
        """
        entry = self.dynsyms.get(addr)
        if entry is not None:
            return entry[0], entry[1], "dynsym"
        if self.fdes:
            i = bisect.bisect_left(self.fdes, addr)
            if i < len(self.fdes) and self.fdes[i] == addr:
                end = self.fdes[i + 1] if i + 1 < len(self.fdes) else self.text_hi
                osize = end - addr
                if osize > 0:
                    return None, osize, "fde"
        if allow_synth and self.text_lo <= addr < self.text_hi:
            j = bisect.bisect_right(self._sorted_dynsyms, addr)
            nxt = self._sorted_dynsyms[j] if j < len(self._sorted_dynsyms) else self.text_hi
            return None, nxt - addr, "synthesized"
        return None, None, None


def orig_functions(so_path):
    """addr -> (name, size) and getbytes(addr, size) from the target .so dynsym."""
    img = TargetImage(so_path)
    return img.dynsyms, img.get_bytes


def fde_only_functions(so_path, om):
    """addr -> size for FUNC starts that `.eh_frame_hdr` knows and `om` does not."""
    with open(so_path, "rb") as f:
        elf = ELFFile(f)
        text = elf.get_section_by_name(".text")
        lo, hi = text["sh_addr"], text["sh_addr"] + text["sh_size"]
        starts = [a for a in fde_starts(elf) if lo <= a < hi]
    out = {}
    for i, a in enumerate(starts):
        if a in om:
            continue
        end = starts[i + 1] if i + 1 < len(starts) else hi
        if end > a:
            out[a] = end - a
    return out


def obj_functions(obj_path):
    """mangled name -> (bytes, relocs) from our compiled object (.symtab).

    `relocs` is a list of `(func_relative_offset, r_type)` for that function.
    """
    with open(obj_path, "rb") as f:
        elf = ELFFile(f)
        symtab = elf.get_section_by_name(".symtab")
        rela_by_sec = {}
        for sec in elf.iter_sections():
            if isinstance(sec, RelocationSection):
                tgt = sec["sh_info"]
                lst = rela_by_sec.setdefault(tgt, [])
                for r in sec.iter_relocations():
                    lst.append((r["r_offset"], r["r_info_type"]))
        out = {}
        for s in symtab.iter_symbols():
            if s["st_info"]["type"] != "STT_FUNC" or s["st_size"] == 0:
                continue
            shndx = s["st_shndx"]
            if not isinstance(shndx, int):
                continue
            sec = elf.get_section(shndx)
            data = sec.data()
            off = s["st_value"]
            fn_relocs = [(ro - off, rt) for (ro, rt) in rela_by_sec.get(shndx, [])
                         if off <= ro < off + s["st_size"]]
            out[s.name] = (bytes(data[off:off + s["st_size"]]), fn_relocs)
    return out


# ---- Unified TU scoring --------------------------------------------------------
class MarkerScore(NamedTuple):
    addr: int
    mangled: str
    status: str           # "match" | "diff" | "length_mismatch" | "miss" | "not_found"
    orig_size: int | None
    our_size: int | None
    ndiff: int
    in_scope: bool
    source: str | None    # "dynsym" | "fde" | "synthesized" | None
    ob: bytes | None
    mb: bytes | None
    mrel: list | None


def score_tu(markers, image, ours, *, allow_synth=True):
    """Score a TU's `(addr_hex, mangled)` markers against `image` and `ours`.

    `image` only needs `.resolve_symbol(addr, allow_synth=...)` and `.get_bytes(addr, size)`
    (satisfied by `TargetImage` and in-memory test fakes).
    `ours` is a mapping `mangled -> (bytes, relocs)`.
    """
    results = []
    for addr_s, mangled in markers:
        addr = int(addr_s, 16) if isinstance(addr_s, str) else int(addr_s)
        oname, osize, source = image.resolve_symbol(addr, allow_synth=allow_synth)
        if source is None or osize is None:
            results.append(MarkerScore(
                addr=addr, mangled=mangled, status="not_found",
                orig_size=None, our_size=None, ndiff=0,
                in_scope=False, source=None, ob=None, mb=None, mrel=None,
            ))
            continue
        scope = in_engine_scope(oname) if source == "dynsym" and oname is not None else False
        if mangled not in ours:
            results.append(MarkerScore(
                addr=addr, mangled=mangled, status="miss",
                orig_size=osize, our_size=None, ndiff=0,
                in_scope=scope, source=source, ob=None, mb=None, mrel=None,
            ))
            continue
        ob = image.get_bytes(addr, osize)
        mb, mrel = ours[mangled]
        oM = mask_bytes(ob, addr, mrel)
        mM = mask_bytes(mb, 0, mrel)
        if len(oM) != len(mM):
            results.append(MarkerScore(
                addr=addr, mangled=mangled, status="length_mismatch",
                orig_size=len(oM), our_size=len(mM), ndiff=0,
                in_scope=scope, source=source, ob=ob, mb=mb, mrel=mrel,
            ))
            continue
        ndiff = sum(1 for x, y in zip(oM, mM) if x != y)
        status = "match" if ndiff == 0 else "diff"
        results.append(MarkerScore(
            addr=addr, mangled=mangled, status=status,
            orig_size=osize, our_size=len(mM), ndiff=ndiff,
            in_scope=scope, source=source, ob=ob, mb=mb, mrel=mrel,
        ))
    return results

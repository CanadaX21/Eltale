#!/usr/bin/env python3
"""asset_catalogue.py: the asset catalogue (docs/CATALOGUE.md). Every image and palette the build holds, each with a
stable identity, where the original ROM had it, the source that defines it, where this build put it, and every display
list, function and table that uses it; and the checks that hold the definitions to the game's own loads.

    .venv/bin/python3 tools/asset_catalogue.py build [OUT]
        write the catalogue (default build/eltail.jp.catalogue.json) and run its checks; exit 1 when one fails
    .venv/bin/python3 tools/asset_catalogue.py mint
        give an identity to every catalogued asset without one (appends to tools/asset_ids.tsv; never changes a row)
    .venv/bin/python3 tools/asset_catalogue.py accept
        write the constraints the build finds to tools/asset_constraints.tsv, keeping the notes of the rows it keeps

The build's Python: PyYAML, which its .venv holds, reads the splat configuration.

Run from the repository's root after a build: `ninja -f catalogue.ninja build/eltail.jp.catalogue.json` links the
ELF if it must and runs `build` (configure.py writes catalogue.ninja; plain `ninja` does not run it). The original
build and a modified one alike: the target is named so that no default of build.ninja's, such as the ROM's SHA-1
check, runs with it.

What it reads, all of it the project's own:
  - the definitions: eltail.jp.yaml (each image's and palette's type, size and start in the original ROM; a
    colour-indexed image's palette), the linker script splat writes from it (eltail.ld: the object of each piece),
    symbol_addrs.txt (the names of records and their types);
  - the registry: tools/asset_ids.tsv (the identities, append-only) and tools/asset_constraints.tsv (the accepted
    constraints);
  - the build: build/eltail.jp.map (where the linker put each object's sections: address, size, load address),
    build/eltail.jp.elf (each symbol's address and section, and the built bytes), the objects the linker script names
    (their relocations say which display list, function or table names each asset), the images in assets/ (their
    size: a kept change may alter it), the game's C in src/ (the arguments of its texture-load macros);
  - baserom.jp.z64, the original ROM, for the registry's provenance hashes.
Writes the catalogue (JSON; no ROM bytes: offsets, sizes, formats, names and SHA-1 hashes) and prints a summary. The
catalogue is written even when a check fails, with its problems listed, and the exit status is then 1.
Python 3 with PyYAML (the build's .venv has it)."""
import bisect
import collections
import hashlib
import json
import os
import re
import struct
import subprocess
import sys

import asset_files

SCHEMA = 3
ELF, MAP, OUT = 'build/eltail.jp.elf', 'build/eltail.jp.map', 'build/eltail.jp.catalogue.json'
REGISTRY, CONSTRAINTS, BASEROM = 'tools/asset_ids.tsv', 'tools/asset_constraints.tsv', 'baserom.jp.z64'
UNDRAWN = 'tools/asset_undrawn.tsv'     # the assets nothing is known to draw, each with why
IMAGE_KINDS = ('texture', 'palette')     # what this catalogue's `assets` are; the registry holds every extracted file
ID_FORMAT, ID_RE = 'asset-%05d', re.compile(r'^asset-(\d{5})$')

# splat image types: (format, bits per texel); ci4tex and ci8tex are this project's (tools/splat_ext/): a sixth field
# names the start of the image's palette in the original ROM
IMAGE_TYPES = {'rgba16': ('RGBA', 16), 'rgba32': ('RGBA', 32), 'ci4': ('CI', 4), 'ci8': ('CI', 8), 'ci4tex': ('CI', 4),
               'ci8tex': ('CI', 8), 'i4': ('I', 4), 'i8': ('I', 8), 'ia4': ('IA', 4), 'ia8': ('IA', 8),
               'ia16': ('IA', 16)}
RECORD_TYPES = {'gfx', 'vtx', 'anim', 'maprecords', 'records', 'spellrecords', 'gfxrecords', 'textrecords',
                'audiobank', 'npcrecords'}
FMT = ['RGBA', 'YUV', 'CI', 'IA', 'I', '?5', '?6', '?7']       # G_IM_FMT
BITS = [4, 8, 16, 32]                                           # G_IM_SIZ
R_MIPS_32, R_MIPS_HI16, R_MIPS_LO16 = 2, 5, 6
SHN_ABS = 0xFFF1
SEGMENT_SYMBOL = re.compile(r'_(ROM_START|ROM_END|VRAM|VRAM_END|DATA_START|DATA_END|TEXT_START|TEXT_END|BSS_START|'
                            r'BSS_END|RODATA_START|RODATA_END)$')


def hx(v):
    return None if v is None else '0x%X' % v


def sha1(b):
    return hashlib.sha1(b).hexdigest()


# ------------------------------------------------------------------------------------------------ ELF (32-bit, MIPS BE)

class Elf:
    """the sections, symbols, loaded segments and relocations of a 32-bit big-endian ELF file"""

    def __init__(self, path):
        self.path = path
        d = self.data = open(path, 'rb').read()
        if d[:4] != b'\x7fELF' or d[4] != 1 or d[5] != 2:
            raise SystemExit('%s: not a 32-bit big-endian ELF file' % path)
        (_, _, _, _, phoff, shoff, _, _, phentsize, phnum, shentsize, shnum, shstrndx) = \
            struct.unpack_from('>HHIIIIIHHHHHH', d, 16)
        self.sections = []
        for i in range(shnum):
            name, typ, flags, addr, off, size, link, info, _, _ = struct.unpack_from('>IIIIIIIIII', d, shoff + i * shentsize)
            self.sections.append(dict(name_off=name, type=typ, addr=addr, offset=off, size=size, link=link, info=info))
        strs = self.sections[shstrndx]['offset'] if shnum else 0
        for s in self.sections:
            s['name'] = self.cstr(strs + s['name_off'])
        self.loads = []
        for i in range(phnum):
            typ, off, vaddr, paddr, filesz, _, _, _ = struct.unpack_from('>IIIIIIII', d, phoff + i * phentsize)
            if typ == 1:                                            # PT_LOAD
                self.loads.append((off, filesz, vaddr, paddr))
        self._symbols = None

    def cstr(self, o):
        return self.data[o:self.data.index(b'\0', o)].decode('latin-1')

    def symbols(self):
        """[(name, value, size, type, bind, section index)] of the symbol table, in its order"""
        if self._symbols is None:
            out = []
            for s in self.sections:
                if s['type'] != 2:                                  # SHT_SYMTAB
                    continue
                strs = self.sections[s['link']]['offset']
                for j in range(s['size'] // 16):
                    nm, value, size, info, _, shndx = struct.unpack_from('>IIIBBH', self.data, s['offset'] + 16 * j)
                    out.append((self.cstr(strs + nm), value, size, info & 0xF, info >> 4, shndx))
            self._symbols = out
        return self._symbols

    def rom_of(self, shndx, vaddr):
        """the load address (ROM offset) of an address in a section, through the loaded segment holding its bytes"""
        s = self.sections[shndx]
        fo = s['offset'] + (vaddr - s['addr'])
        for off, filesz, _, paddr in self.loads:
            if off <= fo < off + filesz:
                return paddr + (fo - off)
        return None

    def read(self, shndx, vaddr, n):
        s = self.sections[shndx]
        o = vaddr - s['addr']
        if o < 0 or o + n > s['size'] or s['type'] == 8:           # SHT_NOBITS holds no bytes
            return None
        return self.data[s['offset'] + o:s['offset'] + o + n]

    def section_data(self, shndx):
        s = self.sections[shndx]
        return b'' if s['type'] == 8 else self.data[s['offset']:s['offset'] + s['size']]

    def relocations(self):
        """{target section index: [(offset, type, symbol index)]} from the SHT_REL sections"""
        out = collections.defaultdict(list)
        for s in self.sections:
            if s['type'] != 9:                                      # SHT_REL
                continue
            for j in range(s['size'] // 8):
                r_offset, r_info = struct.unpack_from('>II', self.data, s['offset'] + 8 * j)
                out[s['info']].append((r_offset, r_info & 0xFF, r_info >> 8))
        return out


def with_addends(data, relocs):
    """each relocation of one section with its addend. REL keeps the addend in the relocated word; a HI16 takes its
    low half from the next LO16 of the same symbol (the MIPS ABI's pairing). [(offset, type, symbol index, addend)]"""
    out, pending = [], []
    for off, typ, sym in relocs:
        w = struct.unpack_from('>I', data, off)[0] if off + 4 <= len(data) else 0
        if typ == R_MIPS_32:
            out.append((off, typ, sym, w))
        elif typ == R_MIPS_HI16:
            pending.append((off, sym, w & 0xFFFF))
        elif typ == R_MIPS_LO16:
            lo = w & 0xFFFF
            lo = lo - 0x10000 if lo & 0x8000 else lo
            keep = []
            for hoff, hsym, hi in pending:
                if hsym == sym:
                    out.append((hoff, R_MIPS_HI16, sym, ((hi << 16) + lo) & 0xFFFFFFFF))
                else:
                    keep.append((hoff, hsym, hi))
            pending = keep
            out.append((off, typ, sym, lo))
        else:
            out.append((off, typ, sym, 0))
    for hoff, hsym, hi in pending:
        out.append((hoff, R_MIPS_HI16, hsym, hi << 16))
    return sorted(out)


# ------------------------------------------------------------------------------------------------ the definitions

def read_config(path='eltail.jp.yaml'):
    """the top-level segments in ROM order, each with its subsegments [(start, end, type, name, args)]"""
    tops = []
    for s in asset_files.segments(path):
        if isinstance(s, dict):
            subs = s.get('subsegments') or []
            if not subs and s.get('type') and s.get('type') != 'code':       # the segment is one piece
                subs = [[s['start'], s['type'], str(s['name'])]]
            tops.append(dict(name=str(s['name']), start=s['start'], vram=s.get('vram'), subs=subs,
                             dir=str(s.get('dir', s['name'])), splat_dir=str(s.get('dir', ''))))   # splat's own folder
        elif isinstance(s, list) and s and isinstance(s[0], int):
            tops.append(dict(name=None, start=s[0], vram=None, subs=[]))
    for i, t in enumerate(tops):
        t['end'] = tops[i + 1]['start'] if i + 1 < len(tops) else None
        subs = []
        for sub in t['subs']:
            if isinstance(sub, list):
                start, typ = sub[0], str(sub[1]) if len(sub) > 1 else None
                name, args = (str(sub[2]) if len(sub) > 2 else None), list(sub[3:])
            else:
                start, typ, name, args = sub.get('start'), str(sub.get('type')), sub.get('name'), []
                name = '/'.join(str(x) for x in (sub.get('dir'), name) if x) if name is not None else None
                if sub.get('images'):           # a records unit's PNG-backed arrays (tools/splat_ext/anim.py)
                    args = [dict(images=sub['images'], include_in=sub.get('include_in'), dir=sub.get('dir'))]
            if isinstance(start, int):
                subs.append([start, None, typ, name, args])
        subs.sort(key=lambda x: x[0])
        for j, sub in enumerate(subs):
            later = [x[0] for x in subs[j + 1:] if x[0] > sub[0]]
            sub[1] = later[0] if later else t['end']
        t['subs'] = [tuple(x) for x in subs]
    return [t for t in tops if t['name']]


def read_linker_script(path='eltail.ld'):
    """{output section: [(object path, input section)]} in link order"""
    sections, cur = collections.OrderedDict(), None
    for line in open(path, encoding='utf-8'):
        m = re.match(r'\s*(\.\w+)\s.*:\s*AT\(', line)
        if m:
            cur = m.group(1)
            sections[cur] = []
            continue
        m = re.match(r'\s*(build/\S+?\.o)\((\.\w+)\)\s*;', line)
        if m and cur:
            sections[cur].append((m.group(1), m.group(2)))
    return sections


def read_map(path):
    """the linker's placement: {output section: (address, size, load address)} and {(object, input section): (output
    section, address, size)}"""
    outs, place, cur, wrapped = {}, {}, None, None
    head = re.compile(r'^(\.\w+)\s+0x([0-9a-f]+)\s+0x([0-9a-f]+)(?:\s+load address 0x([0-9a-f]+))?\s*$')
    rest = re.compile(r'^\s+0x([0-9a-f]+)\s+0x([0-9a-f]+)(?:\s+load address 0x([0-9a-f]+))?\s*$')
    item = re.compile(r'^ (\.\w+)\s+0x([0-9a-f]+)\s+0x([0-9a-f]+)\s+(build/\S+\.o)\s*$')
    with open(path, encoding='utf-8', errors='replace') as f:
        for line in f:
            if wrapped:                                     # a long section name puts its numbers on the next line
                m = rest.match(line)
                if m:
                    cur = wrapped
                    vma, size = int(m.group(1), 16), int(m.group(2), 16)
                    outs[cur] = (vma, size, int(m.group(3), 16) if m.group(3) else vma)
                    wrapped = None
                    continue
                wrapped = None
            m = re.match(r'^(\.\w+)\s*$', line)
            if m:
                wrapped = m.group(1)
                continue
            m = head.match(line)
            if m:
                cur = m.group(1)
                vma, size = int(m.group(2), 16), int(m.group(3), 16)
                outs[cur] = (vma, size, int(m.group(4), 16) if m.group(4) else vma)
                continue
            m = item.match(line)
            if m and cur:
                place.setdefault((m.group(4), m.group(1)), (cur, int(m.group(2), 16), int(m.group(3), 16)))
    return outs, place


def read_symbol_addrs(path='symbol_addrs.txt'):
    """{name: (address, [segments], type or None)}"""
    out = {}
    for line in open(path, encoding='utf-8'):
        m = re.match(r'\s*(\w+)\s*=\s*(0x[0-9A-Fa-f]+)\s*;(.*)', line)
        if m:
            t = re.search(r'\btype:(\w+)', m.group(3))
            out.setdefault(m.group(1), (int(m.group(2), 16), re.findall(r'\bsegment:(\w+)', m.group(3)),
                                        t.group(1) if t else None))
    return out


def png_size(path):
    """an image file's width and height, from its IHDR chunk"""
    with open(path, 'rb') as f:
        head = f.read(24)
    if head[:8] != b'\x89PNG\r\n\x1a\n' or head[12:16] != b'IHDR':
        raise SystemExit('%s: not a PNG image' % path)
    return struct.unpack('>II', head[16:24])


def object_of(top, sub, entries):
    """the object (path, input section) of the linker script that holds a subsegment, or None"""
    start, end, typ, name, args = sub
    if name is None:
        return None
    by_path = _objects.get(id(entries))
    if by_path is None:
        by_path = _objects[id(entries)] = collections.defaultdict(set)
        for path, insec in entries:
            by_path[path].add(insec)
            by_path[os.path.basename(path)].add(path)
    file = 'build/assets/' + '/'.join(x for x in (top['splat_dir'], name) if x)
    if typ in IMAGE_TYPES:
        file += '.png.o'
    elif typ == 'bin':
        file += '.bin.o'
    elif typ in RECORD_TYPES:
        file += '.%s.inc.c.o' % typ
    else:
        file = None
    if file:
        cands = [(file, insec) for insec in by_path.get(file, ())]
    elif typ in ('.data', '.rodata'):
        cands = [(p, typ) for p in by_path.get(os.path.basename(name) + '.c.o', ()) if p.endswith('/' + name + '.c.o') and typ in by_path[p]]
    elif typ in ('data', 'rodata'):
        base = name.split('/')[-1]
        cands = [(p, '.' + typ) for b in {'%s.%s.s.o' % (base, typ), '%s.data.s.o' % base} for p in by_path.get(b, ()) if '.' + typ in by_path[p]]
    else:
        cands = []
    return cands[0] if len(cands) == 1 else None


_objects = {}                   # the linker script's entries by their objects' paths and names, for object_of


# ------------------------------------------------------------------------------------------------ display lists

DRAWS = {0xBF, 0xB1, 0xB5, 0xE4, 0xE5}       # G_TRI1, G_TRI2, G_LINE3D (F3DEX 1.x), G_TEXRECT, G_TEXRECTFLIP


# how a draw uses its texture's alpha, from the RDP state a list sets (docs/CATALOGUE.md, `alpha`). A state is
# (low word, its known bits, high word, its known bits, the combiner's two words or None), or 'call' where another list
# draws with the texture. The combiner's alpha inputs (gbi.h): A, B, D: 0 COMBINED, 1 TEXEL0, 2 TEXEL1, 3 PRIMITIVE,
# 4 SHADE, 5 ENVIRONMENT, 6 ONE, 7 ZERO; C: 0 LOD_FRACTION, 1 TEXEL0, 2 TEXEL1, ..., 7 ZERO.
def _alpha_takes_texel(eq, combined):
    a, b, c, d = eq

    def term(x, is_c=False):
        return x in (1, 2) or (x == 0 and not is_c and combined)
    return term(d) or (c != 7 and a != b and (term(a) or term(b) or term(c, True)))


def alpha_use(s):
    """blended, coverage, compare, ignored, caller, elsewhere or undecided (see the module's `alpha` notes)"""
    if s == 'call':
        return 'elsewhere'
    low, lmask, high, hmask, comb = s
    if comb is None or (lmask & 0xFFFFFFF8) != 0xFFFFFFF8:
        return 'caller'
    w0, w1 = comb
    e0 = ((w0 >> 12) & 7, (w1 >> 12) & 7, (w0 >> 9) & 7, (w1 >> 9) & 7)
    e1 = ((w1 >> 21) & 7, (w1 >> 3) & 7, (w1 >> 18) & 7, w1 & 7)
    cycle = (high >> 20) & 3 if (hmask >> 20) & 3 == 3 else None
    if cycle in (2, 3):                                 # G_CYC_COPY, G_CYC_FILL: not this rule's
        return 'undecided'
    if cycle is not None:
        readings = [cycle == 1]
    elif ((low >> 18) & 0x3333) != ((low >> 16) & 0x3333):
        readings = [True]                               # a two-cycle render mode (G_RM_FOG_SHADE_A before an ...2 mode)
    else:
        readings = [False, True]                        # one blender setting for both cycles: the caller's cycle type
    uses = set(_alpha_reading(low, lmask, e0, e1, two) for two in readings)
    return uses.pop() if len(uses) == 1 else 'undecided'


def _alpha_reading(low, lmask, e0, e1, two):
    if two:                                             # cycle 1's alpha, COMBINED being cycle 0's
        tex = _alpha_takes_texel(e1, _alpha_takes_texel(e0, False))
    else:                                               # one cycle: the lists set both combiner cycles alike
        t0, t1 = _alpha_takes_texel(e0, False), _alpha_takes_texel(e1, False)
        if t0 != t1:
            return 'undecided'
        tex = t1
    if not tex:
        return 'ignored'
    alpha_cvg_sel = bool(low & 0x2000)

    def blender(k):                                     # (A, M, B) of blender cycle k
        return ((low >> 26) & 3, (low >> 22) & 3, (low >> 18) & 3) if k == 0 else ((low >> 24) & 3, (low >> 20) & 3, (low >> 16) & 3)
    if low & 0x1000:                                    # CVG_X_ALPHA: the coverage times the alpha (with AA_EN)
        return 'coverage' if low & 0x8 else 'undecided'
    if low & 0x4000 and not alpha_cvg_sel and any(blender(k) == (0, 1, 0) for k in ((0, 1) if two else (0,))):
        return 'blended' if low & 0x40 else 'undecided'  # FORCE_BL; A = A_IN, M = memory, B = 1 - A; IM_RD reads memory
    if lmask & 3 == 3:
        if low & 3 in (1, 3):
            return 'undecided' if alpha_cvg_sel else 'compare'
        return 'ignored'
    return 'caller'                                     # alpha compare is the caller's


def render_facts(states):
    """(alpha uses, render modes, combiners) of a load's draws, each sorted and distinct"""
    if not states:
        return ['elsewhere'], [], []
    uses = sorted(set(alpha_use(s) for s in states))
    modes = sorted(set('caller' if s == 'call' or (s[1] & 0xFFFFFFF8) != 0xFFFFFFF8 else '0x%08X' % (s[0] & 0xFFFFFFF8)
                       for s in states if s != 'call'))
    combs = sorted(set('caller' if s[4] is None else '0x%06X%08X' % s[4] for s in states if s != 'call'))
    return uses, modes, combs


def decode_list(data, start, end, settimg_target):
    """the texture and palette loads of one display list, in order. A load's state (the image set, the tiles, the
    palette entries loaded into TMEM) is this list's own: what a list it calls changes, or what its caller set, is not
    followed. A colour-indexed texture's palette is the one TMEM holds at the first draw after its load (a triangle, a
    texture rectangle, a call to another list or the list's end): lists often load the palette after the texture's tile
    size and before the triangles. A palette this list did not load by then says so ('inherited').
    settimg_target(offset of the G_SETTIMG's address word) -> its resolved target, or None."""
    loads, tiles, tlut, timg, pending, waiting = [], {}, {}, None, None, []
    state = (0, 0, 0, 0, None)            # the RDP state this list sets (alpha_use); none of it at its start
    drawing = []                          # the texture load whose bytes the draws that follow use

    def finish(p, render, size):
        p['render'] = render
        p['drawn_size'] = size
        if render and render.get('fmt') == 'CI':
            waiting.append(p)                                       # its palette: the one TMEM holds at the draw
        loads.append(p)

    def draw():
        for p in waiting:
            r = p['render']
            hit = tlut.get(256 + (16 * r['pal'] if r['bits'] == 4 else 0))
            p['palette'] = ('loaded', hit[0], hit[1]) if hit else ('inherited',)
        del waiting[:]

    o = start
    while o + 8 <= end:
        w0, w1 = struct.unpack_from('>II', data, o)
        c = w0 >> 24
        if c in DRAWS:
            draw()
            for p in drawing:
                p.setdefault('states', []).append(state)
        if c == 0xFD:                                               # G_SETTIMG
            if pending:
                finish(pending, None, None)
                pending = None
            timg = dict(at=o - start, fmt=FMT[(w0 >> 21) & 7], bits=BITS[(w0 >> 19) & 3], width=(w0 & 0xFFF) + 1,
                        target=settimg_target(o + 4), word=w1)
        elif c == 0xF5:                                             # G_SETTILE
            tiles[(w1 >> 24) & 7] = dict(fmt=FMT[(w0 >> 21) & 7], bits=BITS[(w0 >> 19) & 3], line=(w0 >> 9) & 0x1FF,
                                         tmem=w0 & 0x1FF, pal=(w1 >> 20) & 0xF)
        elif c == 0xF0 and timg:                                    # G_LOADTLUT
            t = (w1 >> 24) & 7
            count = ((w1 >> 14) & 0x3FF) + 1
            tmem = tiles.get(t, {}).get('tmem')
            rec = dict(kind='tlut', at=o - start, timg=timg, count=count, tmem=tmem, start=0, size=2 * count)
            loads.append(rec)
            if tmem is not None:
                for k in range(count):
                    tlut[tmem + k] = (rec, k)
        elif c in (0xF3, 0xF4) and timg:                            # G_LOADBLOCK, G_LOADTILE
            if pending:
                finish(pending, None, None)
            t = (w1 >> 24) & 7
            nib = timg['bits'] // 4
            if c == 0xF3:
                uls, lrs = (w0 >> 12) & 0xFFF, (w1 >> 12) & 0xFFF
                s, e = uls * nib // 2, ((lrs + 1) * nib + 1) // 2
                pending = dict(kind='block', at=o - start, timg=timg, tile=t, start=s, size=e - s, rect=None)
                drawing = [pending]
            else:
                uls, ult = ((w0 >> 12) & 0xFFF) >> 2, (w0 & 0xFFF) >> 2
                lrs, lrt = ((w1 >> 12) & 0xFFF) >> 2, (w1 & 0xFFF) >> 2
                s = (ult * timg['width'] + uls) * nib // 2
                e = ((lrt * timg['width'] + lrs + 1) * nib + 1) // 2
                pending = dict(kind='tile', at=o - start, timg=timg, tile=t, start=s, size=e - s,
                               rect=(uls, ult, lrs, lrt))
                drawing = [pending]
        elif c == 0xF2:                                             # G_SETTILESIZE
            t = (w1 >> 24) & 7
            if pending and t != pending['tile']:
                uls, ult, lrs, lrt = (w0 >> 12) & 0xFFF, w0 & 0xFFF, (w1 >> 12) & 0xFFF, w1 & 0xFFF
                finish(pending, dict(tiles.get(t, {}), tile=t), ((lrs - uls) // 4 + 1, (lrt - ult) // 4 + 1))
                pending = None
        elif c in (0xB9, 0xBA):                                     # G_SETOTHERMODE_L / _H: shift << 8 | length
            sh, ln = (w0 >> 8) & 0xFF, w0 & 0xFF
            m = (((1 << ln) - 1) << sh) & 0xFFFFFFFF
            lo_, lm, hi_, hm, cb = state
            state = (((lo_ & ~m) | (w1 & m)), lm | m, hi_, hm, cb) if c == 0xB9 else (lo_, lm, ((hi_ & ~m) | (w1 & m)), hm | m, cb)
        elif c == 0xEF:                                             # G_RDPSETOTHERMODE: both words
            state = (w1, 0xFFFFFFFF, w0 & 0xFFFFFF, 0xFFFFFF, state[4])
        elif c == 0xFC:                                             # G_SETCOMBINE
            state = state[:4] + ((w0 & 0xFFFFFF, w1),)
        elif c == 0x06:                                             # G_DL: the callee draws with TMEM as it is, then
            if pending:                                             # may change it
                finish(pending, None, None)
                pending = None
            draw()
            tlut = {}
            for p in drawing:                                       # the callee draws with it, in a state of its own
                p.setdefault('states', []).append('call')
            drawing, state = [], (0, 0, 0, 0, None)
            if (w0 >> 16) & 0xFF:                                   # a branch: this list ends here
                break
        elif c == 0xB8:                                             # G_ENDDL
            break
        o += 8
    if pending:
        finish(pending, None, None)
    draw()
    return loads


# ------------------------------------------------------------------------------------------------ the game's C

LOAD_MACROS = {      # name without its packet argument: (image, format, bits or a fixed value, width, height)
    'DPLoadTextureBlock': (0, 1, 2, 3, 4), 'DPLoadTextureBlockS': (0, 1, 2, 3, 4),
    'DPLoadTextureBlock_4b': (0, 1, 4, 2, 3), 'DPLoadTextureTile': (0, 1, 2, 3, 4),
    'DPLoadTextureTile_4b': (0, 1, 4, 2, 3), 'DPLoadMultiBlock': (0, 3, 4, 5, 6),
    'DPLoadMultiBlock_4b': (0, 3, 4, 4, 5), 'DPLoadMultiTile': (0, 3, 4, 5, 6), 'DPLoadMultiTile_4b': (0, 3, 4, 4, 5),
    'DPSetTextureImage': (3, 0, 1, 2, None), 'DPLoadTLUT_pal16': (1, None, None, None, None),
    'DPLoadTLUT_pal256': (0, None, None, None, None), 'DPLoadTLUT': (2, None, None, None, None)}
FIXED_4B = {'DPLoadTextureBlock_4b', 'DPLoadTextureTile_4b', 'DPLoadMultiBlock_4b', 'DPLoadMultiTile_4b'}
TILE_RECT = {'DPLoadTextureTile': 5, 'DPLoadTextureTile_4b': 4, 'DPLoadMultiTile': 7, 'DPLoadMultiTile_4b': 6}


def split_args(s):
    out, depth, cur = [], 0, ''
    for ch in s:
        if ch in '([{':
            depth += 1
        elif ch in ')]}':
            depth -= 1
        if ch == ',' and depth == 0:
            out.append(cur.strip())
            cur = ''
        else:
            cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


def literal_int(s):
    s = s.strip()
    if re.fullmatch(r'[0-9xXa-fA-F\s\+\-\*/\(\)<>]+', s) and re.search(r'\d', s):
        try:
            v = eval(s.replace('/', '//'), {'__builtins__': {}})     # digits and operators only (checked above)
            return v if isinstance(v, int) else None
        except Exception:
            return None
    return None


def code_loads(root='src'):
    """{(source file, function): [load]}: the texture and palette load macros of the game's C, with the arguments that
    are literals (a name, a G_IM_FMT_ and G_IM_SIZ_ constant, numbers); anything computed is left unread"""
    out = collections.defaultdict(list)
    for dp, dn, fn in os.walk(root):
        dn.sort()
        for f in sorted(fn):
            if not f.endswith('.c'):
                continue
            path = os.path.join(dp, f).replace(os.sep, '/')
            text = open(path, encoding='utf-8', errors='replace').read()
            text = re.sub(r'/\*.*?\*/', lambda m: re.sub(r'[^\n]', ' ', m.group(0)), text, flags=re.S)
            text = re.sub(r'//[^\n]*', '', text)
            # function bodies: a name, its parameters and a brace at depth 0
            funcs, depth, i = [], 0, 0
            for m in re.finditer(r'[{}]', text):
                if m.group(0) == '{':
                    if depth == 0:
                        h = re.search(r'\b([A-Za-z_]\w*)\s*\([^;{}]*\)\s*$', text[max(0, m.start() - 400):m.start()])
                        funcs.append([h.group(1) if h else '(file scope)', m.start(), None])
                    depth += 1
                else:
                    depth -= 1
                    if depth == 0 and funcs and funcs[-1][2] is None:
                        funcs[-1][2] = m.end()
            starts = [x[1] for x in funcs]
            for m in re.finditer(r'\bg(s?)(DP\w+)\s*\(', text):
                name = m.group(2)
                if name not in LOAD_MACROS:
                    continue
                depth, j = 1, m.end()
                while j < len(text) and depth:
                    depth += {'(': 1, ')': -1}.get(text[j], 0)
                    j += 1
                args = split_args(text[m.end():j - 1])
                if not m.group(1):
                    args = args[1:]                                 # the packet
                img_i, fmt_i, bits_i, w_i, h_i = LOAD_MACROS[name]
                k = bisect.bisect_right(starts, m.start()) - 1
                func = funcs[k][0] if k >= 0 and (funcs[k][2] is None or m.start() < funcs[k][2]) else '(file scope)'
                img = args[img_i] if img_i < len(args) else ''
                im = re.fullmatch(r'&?\s*([A-Za-z_]\w*)(?:\s*\[\s*0\s*\])?', img)
                rec = dict(macro='g%s%s' % (m.group(1), name), line=text.count('\n', 0, m.start()) + 1,
                           image=im.group(1) if im else None, image_text=img)
                if fmt_i is not None:
                    fm = re.fullmatch(r'G_IM_FMT_(RGBA|YUV|CI|IA|I)', args[fmt_i]) if fmt_i < len(args) else None
                    if name in FIXED_4B:
                        bits = 4
                    else:
                        bm = re.fullmatch(r'G_IM_SIZ_(4|8|16|32)b', args[bits_i]) if bits_i < len(args) else None
                        bits = int(bm.group(1)) if bm else None
                    rec.update(fmt=fm.group(1) if fm else None, bits=bits,
                               width=literal_int(args[w_i]) if w_i is not None and w_i < len(args) else None,
                               height=literal_int(args[h_i]) if h_i is not None and h_i < len(args) else None)
                    if name in TILE_RECT:
                        k0 = TILE_RECT[name]
                        rect = [literal_int(x) for x in args[k0:k0 + 4]]
                        rec['rect'] = rect if len(rect) == 4 and None not in rect else None
                    rec['kind'] = 'tile' if name in TILE_RECT else 'image' if name == 'DPSetTextureImage' else 'block'
                    rec['tlut'] = False
                else:
                    rec['tlut'] = True
                    if name == 'DPLoadTLUT_pal16':
                        rec['count'] = 16
                    elif name == 'DPLoadTLUT_pal256':
                        rec['count'] = 256
                    else:
                        rec['count'] = literal_int(args[0]) if args else None
                out[(path, func)].append(rec)
    return out


def read_aliases(path='undefined_syms.jp.txt'):
    """{name: (base name, offset)}: the linker's `NAME = BASE;` and `NAME = BASE + N;` definitions"""
    out = {}
    text = re.sub(r'/\*.*?\*/', '', open(path, encoding='utf-8').read(), flags=re.S)
    for m in re.finditer(r'^\s*(\w+)\s*=\s*([A-Za-z_]\w*)\s*(?:\+\s*(0x[0-9A-Fa-f]+|\d+))?\s*;', text, re.M):
        out[m.group(1)] = (m.group(2), int(m.group(3), 0) if m.group(3) else 0)
    return out


# ------------------------------------------------------------------------------------------------ the registry

REGISTRY_HEAD = '''\
# tools/asset_ids.tsv: the identities of the asset catalogue (docs/CATALOGUE.md; tools/asset_catalogue.py).
# One row per identity. An identity is a name, not a place: it does not change when the asset is renamed, moved,
# resized or loaded differently. Append-only: the rows run from asset-00001 in order; a row is never deleted, moved or
# renumbered, and an identity is never given to another asset, even once retired. `.venv/bin/python3
# tools/asset_catalogue.py mint` appends a row for each catalogued asset without one, after the highest identity given (the line below), and
# touches no other row. Every catalogue checks these rules, the rows against the original ROM and, where git has the
# history, against the version this registry replaced (the last commit's, or once a change is committed, the one
# before it): a committed row may be retired, and its first byte, size and hash may change (a piece moved, split or
# typed) only with "was 0x<first byte>, 0x<size> bytes" in its note; its kind never.
# Columns: id; kind (texture, palette); status (active, retired); rom and size: the asset's first byte and its length
# in the original ROM, which join the row to the asset's definition (the start of its piece in eltail.jp.yaml, or of
# its bytes inside another piece); sha1: of those bytes in the original ROM; batch: the mint run that gave it; note:
# why a row changed (a retired identity names its successor).
'''
REGISTRY_COLUMNS = 'id\tkind\tstatus\trom\tsize\tsha1\tbatch\tnote'
CONSTRAINTS_HEAD = '''\
# tools/asset_constraints.tsv: the accepted constraints of the asset catalogue (docs/CATALOGUE.md).
# A constraint is a use of an asset that its definition does not describe: a load that reads past the asset's end,
# draws it in another format or depth, reads it with another row width, loads a palette from a texture or past a
# palette's end, or loads a texture from a palette. Each is the game's own data, not an error, once someone has looked at it and said why. The build's
# check fails on a constraint not listed here, on a count that differs and on a listed one it no longer finds.
# `.venv/bin/python3 tools/asset_catalogue.py accept` rewrites the file from the build, keeping the notes of the rows it keeps.
# Columns: id; constraint; value; count (the uses that show it); note.
'''
CONSTRAINT_COLUMNS = 'id\tconstraint\tvalue\tcount\tnote'


def read_rows(path, ncols):
    rows = []
    if not os.path.exists(path):
        return rows
    for n, line in enumerate(open(path, encoding='utf-8'), 1):
        line = line.rstrip('\n')
        if line.startswith('#') or not line.strip() or line.startswith('id\t'):
            continue
        f = line.split('\t')
        if len(f) > ncols:
            raise SystemExit('%s:%d: %d columns, %d expected' % (path, n, len(f), ncols))
        rows.append(f + [''] * (ncols - len(f)))
    return rows


MARK_RE = re.compile(r'^# highest identity given: asset-(\d{5})\s*$', re.M)


def parse_registry(text, path=REGISTRY):
    """(rows, the highest identity given or None) from a registry's text"""
    rows = []
    for n, line in enumerate(text.split('\n'), 1):
        if line.startswith('#') or not line.strip() or line.startswith('id\t'):
            continue
        f = line.split('\t')
        if len(f) > 8:
            raise SystemExit('%s:%d: %d columns, 8 expected' % (path, n, len(f)))
        f += [''] * (8 - len(f))
        rows.append(dict(id=f[0], kind=f[1], status=f[2], rom=int(f[3], 16), size=int(f[4], 16), sha1=f[5],
                         batch=int(f[6]), note=f[7]))
    m = MARK_RE.search(text)
    return rows, int(m.group(1)) if m else None


def read_registry(path=REGISTRY):
    """the registry's rows (the highest identity given: read_mark)"""
    return parse_registry(open(path, encoding='utf-8').read(), path)[0] if os.path.exists(path) else []


def read_mark(path=REGISTRY):
    return parse_registry(open(path, encoding='utf-8').read(), path)[1] if os.path.exists(path) else None


def registry_baseline(work, head, before_last):
    """the registry text a working registry is held to, and what it is: the last commit's where the two differ (a change
    not committed yet), else the version before the commit that last changed the registry (a committed change is held
    to what it replaced, so a change committed without a catalogue run is still checked); (None, None) where there is
    no such version"""
    if head is None:
        return None, None
    if work != head:
        return head, 'the last commit\'s'
    if before_last is None:
        return None, None
    return before_last, 'the version before the last commit that changed it'


def committed_registry(path=REGISTRY):
    """(rows, mark, what) of the registry this one is held to (registry_baseline), or None where there is no such
    history (a copy without git, a registry not committed yet, its first version)"""
    def git(*args):
        try:
            p = subprocess.run(['git'] + list(args), capture_output=True, timeout=120)
        except (OSError, subprocess.SubprocessError):
            return None
        return p.stdout.decode('utf-8') if p.returncode == 0 else None
    head = git('show', 'HEAD:' + path)
    work = open(path, encoding='utf-8').read() if os.path.exists(path) else None
    before = None
    if head is not None and work == head:
        last = (git('log', '-1', '--format=%H', '--', path) or '').strip()
        if last:
            before = git('show', '%s^:%s' % (last, path))
    text, what = registry_baseline(work, head, before)
    if text is None:
        return None
    rows, mark = parse_registry(text, '%s (%s)' % (path, what))
    return rows, mark, what


def write_registry(rows, mark, path=REGISTRY):
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(REGISTRY_HEAD + '# highest identity given: %s\n' % (ID_FORMAT % mark) + REGISTRY_COLUMNS + '\n')
        for r in rows:
            f.write('\t'.join([r['id'], r['kind'], r['status'], '0x%X' % r['rom'], '0x%X' % r['size'], r['sha1'],
                               str(r['batch']), r['note']]) + '\n')


# ------------------------------------------------------------------------------------------------ the catalogue

class Catalogue:
    def __init__(self, elf=ELF, map_=MAP):
        self.problems, self.counts = [], collections.Counter()
        self.cfg = read_config()
        self.ld = read_linker_script()
        self.outs, self.place = read_map(map_)
        self.elf = Elf(elf)
        self.symaddrs = read_symbol_addrs()
        self.aliases = read_aliases()
        self.rom = open(BASEROM, 'rb').read()
        self.secidx = {s['name']: i for i, s in enumerate(self.elf.sections)}
        self.globals, self.gsize = {}, {}
        for name, value, size, typ, bind, shndx in self.elf.symbols():
            if name and shndx and typ not in (3, 4) and bind in (1, 2):
                self.globals.setdefault(name, (value, shndx))
                self.gsize.setdefault(name, size)
        # the typed assets inside an object that holds more than one (a unit's PNG-backed arrays): (vma, size, asset)
        self.inner = collections.defaultdict(list)
        self.items = collections.defaultdict(list)
        for (path, insec), (out, vma, size) in self.place.items():
            if size:
                self.items[out].append((vma, size, path, insec))
        for v in self.items.values():
            v.sort()
        self.item_starts = {k: [x[0] for x in v] for k, v in self.items.items()}
        self.sub_of = {}
        for top in self.cfg:
            entries = self.ld.get('.' + top['name'], [])
            for sub in top['subs']:
                o = object_of(top, sub, entries)
                if o:
                    self.sub_of.setdefault(o, (top, sub))
        # the names symbol_addrs.txt declares at an original address, by segment (None: a name it gives no segment),
        # and the names the build gives each address of an output section (the linker's own artefacts left out)
        self.declared_at = collections.defaultdict(list)
        for n, (addr, segs, t) in sorted(self.symaddrs.items()):
            for s in (segs or [None]):
                self.declared_at[(s, addr)].append(n)
        self.names_at = collections.defaultdict(list)
        for n, (value, shndx) in sorted(self.globals.items()):
            if shndx != SHN_ABS and not n.startswith('_binary_') and not SEGMENT_SYMBOL.search(n):
                self.names_at[(self.elf.sections[shndx]['name'], value)].append(n)
        self.assets, self.by_object, self.refs, self.other_loads, self.located = [], {}, [], [], {}
        self.pending = []

    def problem(self, text):
        self.problems.append(text)

    def load_address(self, out, vma):
        ovma, _, load = self.outs[out]
        return load + (vma - ovma)

    # -- the typed assets: every image and palette piece of the configuration
    def read_typed(self):
        declared_at = self.declared_at
        alias_of = collections.defaultdict(list)
        for n, (base, off) in self.aliases.items():
            if off == 0:
                alias_of[base].append(n)
        piece_symbol = {}
        for n, (value, shndx) in self.globals.items():
            if n.endswith('__png') and shndx != SHN_ABS:
                piece_symbol[(self.elf.sections[shndx]['name'], value)] = n
        for top in self.cfg:
            entries = self.ld.get('.' + top['name'], [])
            for sub in top['subs']:
                start, end, typ, name, args = sub
                if typ not in IMAGE_TYPES or name is None:
                    continue
                obj = object_of(top, sub, entries)
                pl = self.place.get(obj) if obj else None
                if pl is None:
                    self.problem('%s %s (0x%X): no linked object holds it' % (top['name'], name, start))
                    continue
                out, vma, size = pl
                fmt, bits = IMAGE_TYPES[typ]
                palette = '.tlut.' in name
                w, h = int(args[0]), int(args[1])
                orig_size = w * h * 2 if palette else (w * h * bits + 7) // 8
                if end is not None and start + orig_size > end:
                    self.problem('%s %s (0x%X): its %dx%d %s%d image runs past the next piece' % (
                        top['name'], name, start, w, h, fmt, bits))
                png = obj[0][len('build/'):-len('.o')]
                bw, bh = png_size(png)
                shndx = self.secidx[out]
                rom = self.load_address(out, vma)
                if self.elf.rom_of(shndx, vma) != rom:
                    self.problem('%s: the linker map and the ELF disagree on its load address' % png)
                data = self.elf.read(shndx, vma, size)
                built = bw * bh * 2 if palette else (bw * bh * bits + 7) // 8
                if data is None or size != built:
                    self.problem('%s: the build holds 0x%X bytes for its %dx%d picture' % (png, size, bw, bh))
                ovram = top['vram'] + (start - top['start']) if isinstance(top['vram'], int) else None
                link = piece_symbol.get((out, vma))
                # the names symbol_addrs.txt declares at the piece's original address (in its segment, or in none),
                # kept where the build defines them at the piece itself
                declared = sorted(n for n in set(declared_at.get((top['name'], ovram), []) +
                                                 declared_at.get((None, ovram), []))
                                  if self.globals.get(n) == (vma, shndx)) if ovram is not None else []
                linked = sorted(set(alias_of.get(link, [])) - set(declared)) if link else []
                a = dict(kind='palette' if palette else 'texture', coverage='typed', segment=top['name'], piece=name,
                         type=typ, file=png, fmt=fmt, bits=bits, width=bw, height=bh, orig_rom=start,
                         orig_size=orig_size, orig_w=w, orig_h=h, out=out, vma=vma, size=size, rom=rom,
                         sha1=sha1(data or b''), object=obj, names=declared + linked, link_symbol=link,
                         pal_field=int(args[2]) if typ in ('ci4tex', 'ci8tex') and len(args) > 2 else None, why={'typed'})
                self.assets.append(a)
                self.by_object[obj] = a
        self.read_png_arrays()

    # -- the PNG-backed arrays (tools/splat_ext/anim.py, a records unit's `images`): typed assets inside the object
    # that holds the unit's records (a C file's .data when the unit is included in it), each found by its own name
    def read_png_arrays(self):
        kinds = {'ci4': ('.ci4.png', 'CI', 4), 'ci8': ('.ci8.png', 'CI', 8), 'tlut': ('.tlut.rgba16.png', 'RGBA', 16),
                 'i8': ('.i8.png', 'I', 8), 'rgba16': ('.rgba16.png', 'RGBA', 16)}
        starts = collections.defaultdict(list)          # each section's global symbols' addresses, for the next one
        for n, (value, shndx) in self.globals.items():
            if shndx != SHN_ABS:
                starts[shndx].append(value)
        for v in starts.values():
            v.sort()
        for top in self.cfg:
            for sub in top['subs']:
                start, end, typ, name, args = sub
                extra = next((x for x in args if isinstance(x, dict)), None)
                if typ not in RECORD_TYPES or not extra or not extra.get('images'):
                    continue
                orig = {str(r[0]): self.symaddrs.get(str(r[0]), (None,))[0] for r in extra['images']}
                for row in extra['images']:
                    sym, kind, stem, w, h = str(row[0]), row[1], str(row[2]), int(row[3]), int(row[4])
                    pal = str(row[5]) if len(row) > 5 else None
                    suffix, fmt, bits = kinds[kind]
                    # the unit's own folder (a records unit main's C includes names one: `dir: effects`)
                    png = '/'.join(x for x in ('assets', top.get('splat_dir', ''), str(extra.get('dir') or ''), stem + suffix) if x)
                    g = self.globals.get(sym)
                    if g is None or g[1] == SHN_ABS or orig.get(sym) is None or not isinstance(top['vram'], int):
                        self.problem('%s (%s): no symbol of the build or symbol_addrs.txt names it' % (png, sym))
                        continue
                    vma, shndx = g
                    out = self.elf.sections[shndx]['name']
                    items = self.items.get(out, [])
                    i = bisect.bisect_right(self.item_starts.get(out, []), vma) - 1
                    if i < 0 or not items[i][0] <= vma < items[i][0] + items[i][1]:
                        self.problem('%s (%s): no linked object holds it' % (png, sym))
                        continue
                    ivma, isize, path, insec = items[i]
                    bw, bh = png_size(png)
                    size = bw * bh * bits // 8
                    # the room the build gives it: the array's own size where its object states one (IDO's data
                    # symbols do: exact, whatever follows it, a static with no symbol of its own included); else to
                    # the next name in its section, or to its object's end (where the unit's own data or the pad to
                    # 16 bytes follows), its picture's bytes and at most the pad to 4
                    later = [x for x in starts[shndx] if vma < x < ivma + isize]
                    exact = self.gsize.get(sym) or 0
                    room = exact or (later[0] if later else ivma + isize) - vma
                    if not (room == size if exact else size <= room < size + (4 if later else 16)):
                        self.problem('%s: the build holds 0x%X bytes for its %dx%d picture' % (png, room, bw, bh))
                    orig_rom = top['start'] + (orig[sym] - top['vram'])
                    orig_size = w * h * bits // 8
                    if end is not None and not start <= orig_rom < orig_rom + orig_size <= end:
                        self.problem('%s: its original bytes (0x%X) are outside its records unit' % (png, orig_rom))
                    pal_field = None
                    if pal is not None:
                        pa = orig.get(pal)
                        pal_field = top['start'] + (pa - top['vram']) if pa is not None else -1
                    data = self.elf.read(shndx, vma, size)
                    a = dict(kind='palette' if kind == 'tlut' else 'texture', coverage='typed', segment=top['name'],
                             piece=stem + suffix[:-len('.png')], type='pngarray', file=png, fmt=fmt, bits=bits,
                             width=bw, height=bh, orig_rom=orig_rom, orig_size=orig_size, orig_w=w, orig_h=h, out=out,
                             vma=vma, size=size, rom=self.load_address(out, vma), sha1=sha1(data or b''),
                             object=(path, insec), names=[sym], link_symbol=None, pal_field=pal_field, why={'typed'})
                    self.assets.append(a)
                    self.inner[(path, insec)].append((vma, size, a))

    # -- where a relocation leads
    def target_at(self, out, v, name):
        items = self.items.get(out, [])
        i = bisect.bisect_right(self.item_starts.get(out, []), v) - 1
        if i >= 0 and items[i][0] <= v < items[i][0] + items[i][1]:
            vma, size, path, insec = items[i]
            a = self.by_object.get((path, insec))
            if a:
                return ('asset', a, v - vma)
            for avma, asize, a in self.inner.get((path, insec), ()):
                if avma <= v < avma + asize:            # a PNG-backed array of the object (read_png_arrays)
                    return ('asset', a, v - avma)
            if insec == '.bss':
                return ('buffer', name, out, v)
            return ('holder', (path, insec), v - vma, out, v)
        sx = self.secidx.get(out)
        if sx is not None and self.elf.sections[sx]['type'] == 8:
            return ('buffer', name, out, v)
        return ('none', name, out, v)

    def target_abs(self, v, name, ref_out):
        outs = [o for o, (ovma, size, load) in self.outs.items() if size and ovma <= v < ovma + size]
        if ref_out in outs:
            return self.target_at(ref_out, v, name)
        if len(outs) == 1:
            return self.target_at(outs[0], v, name)
        return ('ambiguous', name, v)

    def resolve(self, path, obj, sym, addend, ref_out):
        name, value, size, typ, bind, sx = sym
        if sx and sx < 0xFF00:                                      # defined in this object
            pl = self.place.get((path, obj.sections[sx]['name']))
            if pl is None:
                return ('none', name, None, None)
            out, vma0, _ = pl
            return self.target_at(out, (vma0 + (0 if typ == 3 else value) + addend) & 0xFFFFFFFF, name)
        if SEGMENT_SYMBOL.search(name or ''):
            return ('segment', name)
        g = self.globals.get(name)
        if g is None:
            return ('unknown', name)
        gv, gx = g
        if gx == SHN_ABS:
            # an absolute name is a fixed address. In a family linked at a nominal address it names the run-time
            # buffer there, not the bytes the build links there (gInventoryPalette sits at day_palettes' link address):
            # marked, so that a table or code word through it is no reference of a located asset (scan)
            r = self.target_abs((gv + addend) & 0xFFFFFFFF, name, ref_out)
            return r + ('absolute',) if r[0] == 'holder' else r
        return self.target_at(self.elf.sections[gx]['name'], (gv + addend) & 0xFFFFFFFF, name)

    def asset_named(self, name):
        """the asset (typed, or located once located) a source name stands for at its start, or None"""
        g = self.globals.get(name)
        if g is None or g[1] == SHN_ABS:
            return None
        r = self.target_at(self.elf.sections[g[1]]['name'], g[0], name)
        if r[0] == 'asset':
            return r[1] if r[2] == 0 else None
        if r[0] == 'holder':
            for a in self.located.values():
                if a['holder'] == r[1] and a['holder_offset'] == r[2]:
                    return a
        return None

    # -- the located assets: images and palettes the game reaches inside a piece that is not an image. Each is joined
    # through the name the project gives its address (symbol_addrs.txt's original address for it), which moves with
    # the bytes in any build; where no name is declared there, through its offset in its piece (a modified build that
    # changes the piece before it breaks that join, and the check says so).
    def locate(self, kind, holder, off, why):
        ts = self.sub_of.get(holder)
        if ts is None:
            self.problem('a %s load reaches %s (%s) at +0x%X, which no piece of the configuration places' % (
                kind, holder[0], holder[1], off))
            return None
        top, sub = ts
        out, hvma, hsize = self.place[holder]
        v = hvma + off
        orig, join, name = sub[0] + off, 'offset', None
        for n in self.names_at.get((out, v), ()):
            d = self.symaddrs.get(n)
            if not d:
                continue
            addr, segs, t = d
            t0 = top if (not segs or top['name'] in segs) else next((x for x in self.cfg if x['name'] in segs), None)
            if t0 is None or not isinstance(t0['vram'], int):
                continue
            orig, join, name = t0['start'] + (addr - t0['vram']), 'symbol', n
            # while the holder holds the original ROM's bytes, the declared address must be where the original layout
            # puts the name; once the holder changed (data grown inside it), the name is what the join follows
            if orig != sub[0] + off and self.holds_original(out, hvma, hsize, sub[0]):
                self.problem('%s: symbol_addrs.txt gives it 0x%X, but the original layout puts it at 0x%X' % (
                    n, addr, t0['vram'] + (sub[0] + off - t0['start'])))
            break
        a = self.located.get((orig, kind))
        if a is None:
            cov = 'in-raw' if sub[2] == 'bin' else 'in-record' if sub[2] in RECORD_TYPES else 'in-code-data'
            a = dict(kind=kind, coverage=cov, segment=top['name'], piece=sub[3], type=sub[2], file=None,
                     holder=holder, holder_offset=off, fmt=None, bits=None, width=None, height=None, orig_rom=orig,
                     orig_size=0, out=out, vma=v, size=0, rom=self.load_address(out, v), sha1=None,
                     object=None, names=[name] if name else [], link_symbol=None, pal_field=None, why=set(), join=join)
            self.located[(orig, kind)] = a
        a['why'].add(why)
        return a

    def holds_original(self, out, hvma, hsize, start):
        """whether a holder's bytes in this build are the original ROM's from its piece's start"""
        return self.elf.read(self.secidx[out], hvma, hsize) == self.rom[start:start + hsize]

    def locate_original(self, kind, orig, why):
        """locate the bytes at an original-ROM offset a definition names (a colour-indexed piece's palette field): their
        place in this build through the name declared at that original address, else through the offset in the piece
        that holds them"""
        hit = None
        for obj, (top, sub) in sorted(self.sub_of.items()):
            if sub[0] <= orig < (sub[1] or sub[0]) and sub[2] not in IMAGE_TYPES and obj in self.place:
                hit = obj, top, sub
                break
        if hit is None:
            return None
        obj, top, sub = hit
        out, hvma, hsize = self.place[obj]
        off = orig - sub[0]
        if isinstance(top['vram'], int):
            ovram = top['vram'] + (orig - top['start'])
            for n in self.declared_at.get((top['name'], ovram), []) + self.declared_at.get((None, ovram), []):
                g = self.globals.get(n)
                if g and g[1] != SHN_ABS and self.elf.sections[g[1]]['name'] == out and hvma <= g[0] < hvma + hsize:
                    off = g[0] - hvma
                    break
        return self.locate(kind, obj, off, why)

    def built(self, path):
        """whether an object the linker script names was built (a problem when not)"""
        if os.path.exists(path):
            return True
        self.problem('%s: the linker script names it, but it is not built' % path)
        return False

    # -- the references: every relocation of every object that names an asset
    def scan(self):
        # the display lists: what symbol_addrs.txt types Gfx, and every Gfx array the game's C and the generated
        # record files define (a record file's lists: Brian's branching lists, a segment's setup lists)
        # A RawGfx array is a list the decomp keeps as raw words (include/raw_data.h: nothing known draws it): its loads
        # are read too, and their references marked raw.
        gfx = {n for n, (addr, segs, t) in self.symaddrs.items() if t == 'Gfx'}
        self.raw_lists = set()
        for root in ('src', 'assets'):
            for dp, dn, fn in asset_files.walk_listed(root):
                for f in fn:
                    if f.endswith('.c'):
                        text = open(os.path.join(dp, f), encoding='utf-8', errors='replace').read()
                        gfx.update(re.findall(r'\bGfx\s+([A-Za-z_]\w*)\s*\[', text))
                        self.raw_lists.update(re.findall(r'\bRawGfx\s+([A-Za-z_]\w*)\s*\[', text))
        gfx |= self.raw_lists
        # the functions the game's C still keeps as assembly (#pragma GLOBAL_ASM): no macro to read in them
        self.asm_funcs = set()
        for dp, dn, fn in os.walk('src'):
            for f in fn:
                if f.endswith('.c'):
                    p = os.path.join(dp, f).replace(os.sep, '/')
                    for m in re.finditer(r'#pragma\s+GLOBAL_ASM\(\s*"[^"]*?/(\w+)\.s"\s*\)',
                                         open(p, encoding='utf-8', errors='replace').read()):
                        self.asm_funcs.add((p, m.group(1)))
        paths = sorted({p for entries in self.ld.values() for p, insec in entries})
        c_loads = code_loads()
        self.c_loads = c_loads
        self.segment_refs = collections.defaultdict(set)
        for path in paths:
            if path.endswith(('.png.o', '.bin.o', '.vtx.inc.c.o')) or re.search(r'\.(npcnames|dialogue|seqbank)\.', path):
                continue
            if not self.built(path):
                continue
            obj = Elf(path)
            syms = obj.symbols()
            for shndx, rl in sorted(obj.relocations().items()):
                secname = obj.sections[shndx]['name']
                pl = self.place.get((path, secname))
                if pl is None:
                    continue
                data = obj.section_data(shndx)
                defs = sorted((v, sz, n) for (n, v, sz, t, b, sx) in syms if sx == shndx and n and t in (0, 1, 2))
                def_starts = [d[0] for d in defs]

                def owner(off):
                    """the symbol whose bytes hold the word: a sized symbol only within its size (a function's static
                    data has no symbol of its own)"""
                    i = bisect.bisect_right(def_starts, off) - 1
                    if i >= 0 and (not defs[i][1] or off < defs[i][0] + defs[i][1]):
                        return defs[i]
                    return (off, 0, '(unnamed %s at +0x%X)' % (secname, off))
                resolved = {}
                for off, typ, si, addend in with_addends(data, rl):
                    if typ in (R_MIPS_32, R_MIPS_LO16, R_MIPS_HI16):
                        resolved.setdefault(off, (typ, self.resolve(path, obj, syms[si], addend, pl[0])))
                lists = {}
                for off, (typ, r) in sorted(resolved.items()):
                    if typ == R_MIPS_HI16:
                        continue                                    # its LO16 counts the use once
                    v0, size, oname = owner(off)
                    is_list = secname in ('.data', '.rodata') and (path.endswith('.gfx.inc.c.o') or oname in gfx)
                    if is_list and off >= 4 and (off - 4 - v0) % 8 == 0 and data[off - 4] == 0xFD:
                        lists[v0] = (size, oname)
                        continue
                    if r[0] == 'segment':                           # a segment's ROM address: code copies it
                        m = re.match(r'(\w+?)_ROM_(START|END)$', r[1])
                        if m:
                            self.segment_refs[m.group(1)].add((path, oname))
                        continue
                    by = 'code' if secname == '.text' else 'table'
                    site = self.load_address(pl[0], pl[1] + off)
                    if r[0] == 'holder':                            # inside another piece: kept for the assets
                        if r[5:] != ('absolute',):                  # located there (attach_pending); never through a
                            self.pending.append(dict(by=by, object=path, symbol=oname, holder=r[1], hoff=r[2],
                                                     site=site))    # fixed address (resolve)
                        continue
                    if r[0] != 'asset':
                        continue
                    if by == 'table' and is_list:
                        self.counts['list words naming an asset outside a G_SETTIMG'] += 1
                    self.refs.append(dict(asset=r[1], by=by, object=path, symbol=oname, command=None, offset=r[2],
                                          site=site))
                for v0, (size, oname) in sorted(lists.items()):
                    self.read_list(path, oname, data, v0, v0 + size if size else len(data), resolved, pl)

    def read_list(self, path, lname, data, start, end, resolved, pl):
        def target(o):
            r = resolved.get(o)
            return r[1] if r else None
        for ld in decode_list(data, start, end, target):
            t = ld['timg']['target']
            kind = 'palette' if ld['kind'] == 'tlut' else 'texture'
            if t is None:
                self.other_loads.append(dict(object=path, symbol=lname, command=ld['timg']['at'] // 8, kind=kind,
                                             target='a fixed address, 0x%08X' % ld['timg']['word']))
                continue
            if t[0] == 'asset':
                a, aoff = t[1], t[2]
            elif t[0] == 'holder' and t[5:] != ('absolute',):
                a = self.locate(kind, t[1], t[2], 'raw list' if lname in self.raw_lists else 'list')
                if a is None:
                    continue
                aoff = 0
            else:
                if t[0] == 'buffer':
                    desc = 'the buffer %s at 0x%08X' % (t[1], t[3])
                elif t[0] == 'holder':
                    # through an absolute name: the run-time buffer at that address, not the bytes the
                    # build links there (the HUD's D_803AA9F0 loads the inventory palette's second half)
                    desc = 'the run-time buffer at 0x%08X, through an absolute name' % t[4]
                elif t[0] == 'ambiguous':
                    desc = '%s at 0x%08X, in RAM several segments share' % (t[1], t[2])
                elif t[0] == 'none':
                    desc = '%s, between objects' % t[1]
                else:
                    desc = '%s (%s)' % (t[1], t[0])
                self.other_loads.append(dict(object=path, symbol=lname, command=ld['timg']['at'] // 8, kind=kind,
                                             target=desc))
                continue
            ref = dict(asset=a, by='list', object=path, symbol=lname, command=ld['timg']['at'] // 8,
                       offset=aoff + ld['start'], size=ld['size'], load=ld['kind'], timg=ld['timg'],
                       site=self.load_address(pl[0], pl[1] + start + ld['timg']['at']), raw=lname in self.raw_lists,
                       image_offset=aoff)
            if ld['kind'] == 'tlut':
                ref['count'] = ld['count']
            else:
                ref['render'] = ld.get('render')
                ref['drawn_size'] = ld.get('drawn_size')
                ref['palette'] = ld.get('palette')
                ref['rect'] = ld.get('rect')
                ref['states'] = ld.get('states', [])
            ld['ref'] = ref
            self.refs.append(ref)
            if a['coverage'] != 'typed':
                end_ = aoff + ld['start'] + ld['size']
                a['size'] = max(a['size'], end_)
                if kind == 'texture' and ref.get('render'):
                    a.setdefault('formats', collections.Counter())[(ref['render']['fmt'], ref['render']['bits'])] += 1

    # -- the palettes the definitions name: a colour-indexed piece's palette, typed or inside another piece
    def default_palettes(self):
        typed = {(a['orig_rom'], a['kind']): a for a in self.assets}
        for a in list(self.assets):
            if a['pal_field'] is None:
                continue
            p = typed.get((a['pal_field'], 'palette'))
            if p is None:
                p = self.located.get((a['pal_field'], 'palette'))
            if p is None:
                p = self.locate_original('palette', a['pal_field'], 'definition')
                if p is None:
                    self.problem('%s: its palette at 0x%X is in no piece the build links' % (a['file'], a['pal_field']))
                    continue
            if p['coverage'] != 'typed':
                p['size'] = max(p['size'], 2 * (16 if a['bits'] == 4 else 256))
            a['default_palette'] = p

    # -- the located assets' reach, formats and bytes, once every load is read
    def finish_located(self):
        for a in self.located.values():
            a['reach'] = a['orig_size'] = a['size']
            if a['kind'] == 'palette':
                a['fmt'], a['bits'] = 'RGBA', 16
            elif a.get('formats'):
                (a['fmt'], a['bits']), _ = sorted(a['formats'].items(), key=lambda x: (-x[1], x[0]))[0]
            data = self.elf.read(self.secidx[a['out']], a['vma'], a['size']) if a['size'] else b''
            a['sha1'] = sha1(data or b'')
            self.assets.append(a)

    # -- the table and code words that name a place inside another piece: a reference of the located asset there
    def attach_pending(self):
        by_holder = collections.defaultdict(list)
        for a in self.located.values():
            by_holder[a['holder']].append((a['holder_offset'], a['holder_offset'] + max(a['size'], 1), a))
        for p in self.pending:
            for s, e, a in sorted(by_holder.get(p['holder'], ()), key=lambda x: x[0]):
                if s <= p['hoff'] < e:
                    self.refs.append(dict(asset=a, by=p['by'], object=p['object'], symbol=p['symbol'], command=None,
                                          offset=p['hoff'] - s, site=p['site']))
                    break

    # -- what a function's code does with an asset it names: the texture-load macros of its C that name the asset
    # (their literal arguments), "assembly" for a function still in assembly, or "no load macro" (a copy, a pointer
    # kept, a load through a variable)
    def code_uses(self):
        for r in self.refs:
            if r['by'] != 'code':
                continue
            m = re.match(r'build/(src/.+\.c)\.o$', r['object'])
            if not m or (m.group(1), r['symbol']) in self.asm_funcs:
                r['loads'] = 'assembly'
                continue
            recs = [x for x in self.c_loads.get((m.group(1), r['symbol']), [])
                    if x['image'] and self.asset_named(x['image']) is r['asset']]
            r['loads'] = recs or 'no load macro'

    def run(self):
        self.read_typed()
        self.scan()
        self.default_palettes()
        self.finish_located()
        self.attach_pending()
        self.code_uses()
        self.assets.sort(key=lambda a: (a['orig_rom'], a['kind']))
        return self

    # -- identities: each asset joins its registry row through its first byte in the original ROM and its kind
    def identify(self, registry, mark=None, committed=None):
        """the registry's rules, then the join. `mark` is the registry's highest identity given; `committed` the (rows,
        mark) of the version the registry is held to (committed_registry), or None where there is no history"""
        seen = set()
        for r in registry:
            if not ID_RE.match(r['id']):
                self.problem('%s: %s is not an identity (asset-NNNNN)' % (REGISTRY, r['id']))
                continue
            if r['id'] in seen:
                self.problem('%s: %s is given twice' % (REGISTRY, r['id']))
            seen.add(r['id'])
            if r['status'] not in ('active', 'retired') or r['kind'] not in asset_files.KINDS:
                self.problem('%s: %s: kind %r, status %r' % (REGISTRY, r['id'], r['kind'], r['status']))
            if self.rom[r['rom']:r['rom'] + r['size']] == b'' or sha1(self.rom[r['rom']:r['rom'] + r['size']]) != r['sha1']:
                self.problem('%s: %s: the original ROM does not hold the bytes its provenance names (0x%X, 0x%X '
                             'bytes)' % (REGISTRY, r['id'], r['rom'], r['size']))
        # append-only: the rows are asset-00001 onwards in order, up to the highest identity ever given
        for i, r in enumerate(registry):
            if r['id'] != ID_FORMAT % (i + 1):
                self.problem('%s: row %d is %s, not %s: the rows must run from asset-00001 in order (a row was '
                             'deleted, inserted, moved or renumbered)' % (REGISTRY, i + 1, r['id'], ID_FORMAT % (i + 1)))
                break
        if registry and mark is None:
            self.problem('%s: no "highest identity given" line' % REGISTRY)
        elif mark is not None and mark != len(registry):
            self.problem('%s: the highest identity given is %s, but the rows end at %s: rows were removed (an identity '
                         'is never given again)' % (REGISTRY, ID_FORMAT % mark, ID_FORMAT % len(registry)))
        # against the version it replaced: a committed row stays, the same, but for its status (retired) and its note;
        # its kind never changes, and a definition that moved or changed size names its old values in the note ("was
        # 0x<first byte>, 0x<size> bytes"). An earlier version may have no highest-identity line (cmark None)
        if committed is not None:
            crows, cmark = committed[0], committed[1]
            work = {r['id']: r for r in registry}
            for c in crows:
                w = work.get(c['id'])
                if w is None:
                    self.problem('%s: %s is in the committed registry and gone from this one' % (REGISTRY, c['id']))
                    continue
                was = 'was 0x%X, 0x%X bytes' % (c['rom'], c['size'])
                if w['kind'] != c['kind'] or (w['rom'], w['size'], w['sha1']) != (c['rom'], c['size'], c['sha1']) and \
                        was not in w['note']:
                    self.problem('%s: %s differs from the committed row (%s 0x%X, 0x%X bytes): an identity keeps its '
                                 'asset; its kind never changes, and a definition that moved or changed size says so in '
                                 'the note ("%s")' % (REGISTRY, c['id'], c['kind'], c['rom'], c['size'], was))
                if c['status'] == 'retired' and w['status'] != 'retired':
                    self.problem('%s: %s was retired: a retired identity is never given back' % (REGISTRY, c['id']))
            if cmark is not None and mark is not None and mark < cmark:
                self.problem('%s: the highest identity given went down from %s' % (REGISTRY, ID_FORMAT % cmark))
        active = {}
        for r in registry:
            if r['status'] == 'active' and r['kind'] in IMAGE_KINDS:    # the other files' join: tools/asset_files.py
                k = (r['rom'], r['kind'])
                if k in active:
                    self.problem('%s: %s and %s join the same asset (0x%X, %s)' % (REGISTRY, active[k]['id'], r['id'],
                                                                                   r['rom'], r['kind']))
                active[k] = r
        joined = set()
        for a in self.assets:
            r = active.get((a['orig_rom'], a['kind']))
            a['id'] = r['id'] if r else None
            if r is None:
                self.problem('%s %s at 0x%X (%s): no identity: run `.venv/bin/python3 tools/asset_catalogue.py mint`' % (
                    a['kind'], a['piece'], a['orig_rom'], a['segment']))
                continue
            joined.add(r['id'])
            if a['coverage'] == 'typed':
                if r['size'] != a['orig_size']:
                    self.problem('%s: the registry gives 0x%X bytes, the definition 0x%X (its piece was redefined: '
                                 'decide whether it is the same asset and record it, docs/CATALOGUE.md)' % (
                                     r['id'], r['size'], a['orig_size']))
            else:
                # a located asset's extent is the one its identity was given (what the loads reached then); a load
                # that now reads further is a new use of the bytes after it
                if a['reach'] > r['size']:
                    self.problem('%s: a load now reaches 0x%X bytes of it, past the 0x%X its identity was given' % (
                        r['id'], a['reach'], r['size']))
                a['orig_size'] = a['size'] = r['size']
                a['sha1'] = sha1(self.elf.read(self.secidx[a['out']], a['vma'], r['size']) or b'')
            a['orig_sha1'] = r['sha1']
        for k, r in sorted(active.items()):
            if r['id'] not in joined:
                self.problem('%s: no asset of the build joins it (0x%X, %s): its definition is gone; retire it or '
                             'record where its asset went (docs/CATALOGUE.md)' % (r['id'], r['rom'], r['kind']))

    def mint(self, registry, mark=None):
        """rows for the assets without an identity, in original-ROM order, after the highest identity ever given; the
        registry's rows are not touched. Returns (new rows, the new highest identity given)"""
        active = {(r['rom'], r['kind']) for r in registry if r['status'] == 'active'}
        last = max([int(ID_RE.match(r['id']).group(1)) for r in registry if ID_RE.match(r['id'])] + [mark or 0])
        batch = max([r['batch'] for r in registry] or [0]) + 1
        new = []
        for a in sorted(self.assets, key=lambda a: (a['orig_rom'], a['kind'])):
            if (a['orig_rom'], a['kind']) in active:
                continue
            last += 1
            new.append(dict(id=ID_FORMAT % last, kind=a['kind'], status='active', rom=a['orig_rom'],
                            size=a['orig_size'], sha1=sha1(self.rom[a['orig_rom']:a['orig_rom'] + a['orig_size']]),
                            batch=batch, note=''))
        return new, last

    # -- constraints: the uses of an asset its definition does not describe
    def find_constraints(self):
        """the constraints the build's uses show, and which assets a load checks at all (self.checked)"""
        found = collections.Counter()
        self.past_reads, self.checked = [], set()
        for r in self.refs:
            a = r['asset']
            if a.get('id') is None:
                continue
            typed = a['coverage'] == 'typed'
            if r['by'] == 'list':
                self.checked.add(a['id'])
                if r['load'] == 'tlut':
                    if a['kind'] != 'palette':
                        found[(a['id'], 'tlut-from-texture', '')] += 1
                    elif typed and r['offset'] + r['size'] > a['size']:
                        found[(a['id'], 'tlut-past-end', '0x%X' % (r['offset'] + r['size'] - a['size']))] += 1
                    continue
                if a['kind'] == 'palette':
                    found[(a['id'], 'texture-from-palette', '')] += 1
                    continue
                if typed and r['offset'] + r['size'] > a['size']:
                    found[(a['id'], 'reads-past-end', '0x%X' % (r['offset'] + r['size'] - a['size']))] += 1
                    self.past_reads.append((a, r, r['offset'] + r['size'] - a['size']))
                rd = r.get('render')
                if rd and (rd.get('fmt'), rd.get('bits')) != (a['fmt'], a['bits']):
                    found[(a['id'], 'drawn-as', '%s%d' % (rd['fmt'], rd['bits']))] += 1
                if r['load'] == 'tile' and a['width']:
                    row = r['timg']['width'] * r['timg']['bits'] // 8
                    if row != a['width'] * a['bits'] // 8:
                        found[(a['id'], 'row-width', '%d bytes' % row)] += 1
                elif r['load'] == 'block' and a['width'] and rd and 'line' in rd and \
                        (rd.get('fmt'), rd.get('bits')) == (a['fmt'], a['bits']):
                    # a block load is linear: the row the texture is drawn with is its render tile's line (64-bit
                    # words), which must be the typed row rounded up to 8 bytes (a 32x64 typed 64x32 is caught here)
                    if rd['line'] * 8 != (a['width'] * a['bits'] + 63) // 64 * 8:
                        found[(a['id'], 'row-width', '%d bytes' % (rd['line'] * 8))] += 1
                    elif a['width'] * a['bits'] < 64 and r.get('drawn_size') and r['drawn_size'][0] != a['width']:
                        # a typed row under 8 bytes fills one TMEM word whatever its width, so the line cannot show
                        # it: the render tile's width does (a CI4 16x80 typed 8x160 is caught here)
                        found[(a['id'], 'row-width', '%d bytes' % (r['drawn_size'][0] * a['bits'] // 8))] += 1
            elif r['by'] == 'table' and (r['symbol'], r.get('site')) in getattr(self, 'geometry', {}):
                # a table entry a parallel table or a record draws at a size (record_catalogue's rules)
                g = self.geometry[(r['symbol'], r['site'])]
                self.checked.add(a['id'])
                n = g['width'] * g['height'] * g['bits'] // 8
                if typed and r['offset'] + n > a['size']:
                    found[(a['id'], 'reads-past-end', '0x%X' % (r['offset'] + n - a['size']))] += 1
                    self.past_reads.append((a, dict(r, command='entry %d' % g['entry']), r['offset'] + n - a['size']))
                if (g['fmt'], g['bits']) != (a['fmt'], a['bits']):
                    found[(a['id'], 'drawn-as', '%s%d' % (g['fmt'], g['bits']))] += 1
                elif a['width'] and g['height'] > 1 and g['width'] != a['width']:    # of a single row the width shows nothing
                    found[(a['id'], 'row-width', '%d bytes' % (g['width'] * g['bits'] // 8))] += 1
            elif r['by'] == 'code':
                for p in (r['loads'] if isinstance(r.get('loads'), list) else []):
                    if p['tlut'] and p.get('count') or not p['tlut'] and p.get('fmt') and p.get('bits'):
                        self.checked.add(a['id'])
                    if p['tlut']:
                        if a['kind'] != 'palette':
                            found[(a['id'], 'tlut-from-texture', '')] += 1
                        elif p.get('count') and typed and 2 * p['count'] > a['size'] - r['offset']:
                            found[(a['id'], 'tlut-past-end', '0x%X' % (2 * p['count'] - (a['size'] - r['offset'])))] += 1
                        continue
                    if p.get('fmt') and p.get('bits') and (p['fmt'], p['bits']) != (a['fmt'], a['bits']):
                        found[(a['id'], 'drawn-as', '%s%d' % (p['fmt'], p['bits']))] += 1
                    if p.get('bits') and p.get('width'):
                        if p['kind'] == 'block' and p.get('height') and typed:
                            need = (p['width'] * p['height'] * p['bits'] + 7) // 8
                            if r['offset'] + need > a['size']:
                                found[(a['id'], 'reads-past-end', '0x%X' % (r['offset'] + need - a['size']))] += 1
                        elif p['kind'] == 'tile' and a['width']:
                            row = p['width'] * p['bits'] // 8
                            if row != a['width'] * a['bits'] // 8:
                                found[(a['id'], 'row-width', '%d bytes' % row)] += 1
                            if p.get('rect') and typed:
                                uls, ult, lrs, lrt = p['rect']
                                end = ((lrt * p['width'] + lrs + 1) * p['bits'] + 7) // 8
                                if r['offset'] + end > a['size']:
                                    found[(a['id'], 'reads-past-end', '0x%X' % (r['offset'] + end - a['size']))] += 1
        return found

    def check_constraints(self, accepted_rows):
        found = self.find_constraints()
        accepted = {(f[0], f[1], f[2]): f for f in accepted_rows}
        self.constraint_list = []
        for key in sorted(set(found) | set(accepted)):
            f = accepted.get(key)
            n = found.get(key, 0)
            self.constraint_list.append(dict(id=key[0], constraint=key[1], value=key[2], count=n,
                                             accepted=bool(f and int(f[3]) == n), note=f[4] if f else ''))
            if f is None:
                self.problem('%s: %s %s (%d use(s)) is not accepted: look at the uses, then record it '
                             '(`.venv/bin/python3 tools/asset_catalogue.py accept`, a note saying why)' % (key[0], key[1], key[2], n))
            elif n == 0:
                self.problem('%s: the accepted constraint %s %s is no longer found: remove its row' % key)
            elif int(f[3]) != n:
                self.problem('%s: %s %s has %d use(s), %s accepted' % (key[0], key[1], key[2], n, f[3]))
        # a load that reads past an asset's end draws the bytes after it: they must still be the original ROM's (an
        # asset after it edited, or moved there by a modified build, changes what that load draws)
        for a, r, past in self.past_reads:
            if a['size'] != a['orig_size']:
                continue                                    # the asset itself changed: its constraint's value shows it
            built = self.elf.read(self.secidx[a['out']], a['vma'] + a['size'], past)
            start = a['orig_rom'] + a['orig_size']
            if built != self.rom[start:start + past]:
                self.problem('%s: %s (command %s) reads 0x%X bytes past its end, and they are no longer the original '
                             'ROM\'s: what follows it changed or moved, so that load draws something else' % (
                                 a['id'], r['symbol'], r['command'], past))
        return found

    # -- the assets nothing is known to draw: a curated list, since the build's evidence says what names an
    # asset, not what draws it; each row names an asset by one of its names and says why
    def check_undrawn(self, rows):
        names = {}
        for a in self.assets:
            for n in list(a.get('names') or []) + ([a['link_symbol']] if a.get('link_symbol') else []):
                names.setdefault(n, a)
        self.undrawn = {}
        for sym, why in rows:
            if sym not in names:
                self.problem('%s: %s names no asset (no asset of this build has that name)' % (UNDRAWN, sym))
            elif not why.strip():
                self.problem('%s: %s: no reason given' % (UNDRAWN, sym))
            else:
                self.undrawn[id(names[sym])] = why.strip()

    # -- the document
    def document(self):
        by = collections.defaultdict(set)
        for r in self.refs:
            by[id(r['asset'])].add('raw list' if r.get('raw') else r['by'])
        assets = []
        for a in sorted(self.assets, key=lambda a: (a.get('id') or 'asset-~', a['orig_rom'])):
            ev = sorted(by.get(id(a), ()))
            if not ev:
                ev = ['segment'] if a['segment'] in self.segment_refs else ['none']
            if a['coverage'] == 'typed':
                source = dict(segment=a['segment'], piece=a['piece'], type=a['type'], file=a['file'],
                              symbol=a['names'][0] if a['names'] else a['link_symbol'],
                              aliases=a['names'][1:] + ([a['link_symbol']] if a['names'] and a['link_symbol'] else []))
            else:
                source = dict(segment=a['segment'], piece=a['piece'], type=a['type'],
                              file=source_file(a['holder'][0]), symbol=a['names'][0] if a['names'] else None,
                              offset=hx(a['holder_offset']), joined_by=a['join'], located_by=sorted(a['why']))
            fmt = dict(fmt=a['fmt'], bits=a['bits'])
            orig = dict(rom=hx(a['orig_rom']), size=hx(a['orig_size']), sha1=a.get('orig_sha1'))
            if a['kind'] == 'palette':
                fmt['colours'] = a['size'] // 2
                orig['colours'] = a['orig_size'] // 2
            elif a['coverage'] == 'typed':
                fmt.update(width=a['width'], height=a['height'], row_bytes=a['width'] * a['bits'] // 8)
                orig.update(width=a['orig_w'], height=a['orig_h'])
                if a.get('default_palette'):
                    fmt['palette'] = a['default_palette'].get('id')
            build = dict(rom=hx(a['rom']), vram=hx(a['vma']), size=hx(a['size']), sha1=a['sha1'],
                         moved=a['rom'] != a['orig_rom'], changed=a['sha1'] != a.get('orig_sha1'))
            assets.append(dict(id=a.get('id'), kind=a['kind'], coverage=a['coverage'], evidence=ev,
                               checked=a.get('id') in getattr(self, 'checked', ()), original=orig, source=source,
                               build=build, display_name=None, format=fmt))
            why = getattr(self, 'undrawn', {}).get(id(a))
            if why:
                assets[-1]['not_known_drawn'] = why
        refs = []
        for r in self.refs:
            a = r['asset']
            d = dict(asset=a.get('id'), by=r['by'], **{'in': dict(file=source_file(r['object']), symbol=r['symbol'])})
            if r['by'] == 'list':
                d['in']['command'] = r['command']
                if r.get('raw'):
                    d['in']['raw'] = True
            d['offset'] = hx(r['offset'])
            if r['by'] == 'list':
                d['size'] = hx(r['size'])
                d['load'] = r['load']
                if r['load'] == 'tlut':
                    d['colours'] = r['count']
                else:
                    d['row_bytes'] = r['timg']['width'] * r['timg']['bits'] // 8 if r['load'] == 'tile' else None
                    rd, ds = r.get('render'), r.get('drawn_size')
                    d['drawn'] = dict(fmt=rd['fmt'], bits=rd['bits'], width=ds[0], height=ds[1]) if rd and ds else None
                    d['palette'] = self.palette_of(r)
                    d['alpha'], d['render_modes'], d['combiners'] = render_facts(r.get('states'))
                # the bytes this load reads that no asset holds, with their hashes (docs/CATALOGUE.md, `unheld`)
                un = self.unheld_at(a.get('out'), a['vma'] + r['offset'], r['size'])
                if un:
                    d['unheld'] = un
            elif r['by'] == 'code':
                d['loads'] = [dict((k, p.get(k)) for k in ('macro', 'line', 'fmt', 'bits', 'width', 'height', 'rect',
                                                           'count') if p.get(k) is not None)
                              for p in r['loads']] if isinstance(r['loads'], list) else r['loads']
            elif r['by'] == 'table' and (r['symbol'], r.get('site')) in getattr(self, 'geometry', {}):
                # a parallel table gives the size the code draws this entry at (record_catalogue.PARALLEL_TABLES)
                g = self.geometry[(r['symbol'], r['site'])]
                # a parallel table's entries are drawn in the one format the code states for the table; a record's rule
                # gives each record's own, which may differ from its asset's (gProjTex32: drawn I 8-bit by material 12,
                # CI 8-bit by material 32): that is recorded in `drawn`, not a problem
                if g.get('rule', 'parallel') == 'parallel' and (a['fmt'], a['bits']) != (g['fmt'], g['bits']):
                    self.problem('%s: %s[%d] is drawn %s %d-bit, but its asset is %s %d-bit' % (
                        a.get('id'), r['symbol'], g['entry'], g['fmt'], g['bits'], a['fmt'], a['bits']))
                d['entry'] = g['entry']
                d['drawn'] = dict(fmt=g['fmt'], bits=g['bits'], width=g['width'], height=g['height'])
                d['reaches'] = self.reaches_at(a.get('out'), a['vma'] + r['offset'],
                                               g['width'] * g['height'] * g['bits'] // 8)
                un = self.unheld_at(a.get('out'), a['vma'] + r['offset'], g['width'] * g['height'] * g['bits'] // 8)
                if un:
                    d['unheld'] = un
            refs.append(d)
        # a parallel table's entries that start in no asset (a raw piece of their own): the window the code draws, with
        # where it starts and the assets it reaches; no asset of its own (docs/CATALOGUE.md, `table`)
        used = {(r['symbol'], r.get('site')) for r in self.refs if r['by'] == 'table'}
        files = {r['symbol']: source_file(r['object']) for r in self.refs if r['by'] == 'table'}
        for (ptab, site), g in sorted(getattr(self, 'geometry', {}).items(), key=lambda kv: kv[1]['entry']):
            if (ptab, site) in used:
                continue
            out = next((o for o, (ovma, osize, _) in self.outs.items() if ovma <= g['word'] < ovma + osize), None)
            refs.append(dict(asset=None, by='table', **{'in': dict(file=files.get(ptab), symbol=ptab)}, offset=None,
                             entry=g['entry'], start=g['start'],
                             drawn=dict(fmt=g['fmt'], bits=g['bits'], width=g['width'], height=g['height']),
                             reaches=self.reaches_at(out, g['word'], g['width'] * g['height'] * g['bits'] // 8),
                             unheld=self.unheld_at(out, g['word'], g['width'] * g['height'] * g['bits'] // 8)))
        refs.sort(key=lambda d: (d['asset'] or '', d['by'], d['in']['file'] or '', d['in']['symbol'] or '',
                                 d['in'].get('command') or 0, d['offset'] or '', d.get('entry', -1)))
        others = sorted(([o['kind'], source_file(o['object']), o['symbol'], o['command'], o['target']]
                         for o in self.other_loads))
        return assets, refs, others

    def unheld_at(self, out, lo, n):
        """the bytes of [lo, lo + n) in output section `out` that no asset of it holds: [{rom, size, sha1}], the
        build's ROM offset, the span's length and the SHA-1 of its bytes in the built ELF, in address order. A tool
        checks them as it checks an asset's bytes, so a window that reads them is checked whole."""
        if out is None or n <= 0:
            return []
        index = getattr(self, '_held_index', None)
        if index is None:
            index = self._held_index = {}
            for b in self.assets:
                index.setdefault(b.get('out'), []).append((b['vma'], b['vma'] + b['size']))
            for v in index.values():
                v.sort()
        hi, pos, gaps = lo + n, lo, []
        for s, e in index.get(out, []):
            if e <= lo or s >= hi:
                continue
            if s > pos:
                gaps.append((pos, s))
            pos = max(pos, e)
        if pos < hi:
            gaps.append((pos, hi))
        spans = []
        for s, e in gaps:
            data = self.elf.read(self.secidx[out], s, e - s)
            if data is None:
                self.problem('a drawn window at 0x%08X reads 0x%X bytes past its output section (%s)' % (s, e - s, out))
                continue
            spans.append(dict(rom=hx(self.load_address(out, s)), size=hx(e - s), sha1=sha1(data)))
        return spans

    def reaches_at(self, out, lo, n):
        """the identities of the assets of output section `out` whose bytes [lo, lo + n) covers, in address order"""
        hi = lo + n
        return [b.get('id') for b in sorted(self.assets, key=lambda b: b['vma'])
                if b.get('out') == out and b['vma'] < hi and lo < b['vma'] + b['size']]

    def palette_of(self, r):
        p = r.get('palette')
        if not p:
            return None
        if p[0] == 'inherited':
            return dict(inherited=True)
        rec, k = p[1], p[2]
        pr = rec.get('ref')
        if pr is None:
            t = rec['timg']['target']
            return dict(unresolved=t[1] if t and t[0] in ('buffer', 'none', 'ambiguous') else 'a fixed address')
        pa = pr['asset']
        d = dict(asset=pa.get('id'), offset=hx(pr['offset'] + 2 * k))
        dp = r['asset'].get('default_palette')
        if dp is not None and dp is not pa:
            d['alternate'] = True
        return d


def source_file(obj):
    """the source a build object is made from"""
    p = obj[len('build/'):] if obj.startswith('build/') else obj
    return p[:-2] if p.endswith('.o') else p


def write_document(path, c, assets, refs, others, records=None):
    summary = collections.OrderedDict()
    summary['assets'] = len(assets)
    for k, v in sorted(collections.Counter('%s, %s' % (a['kind'], a['coverage']) for a in assets).items()):
        summary[k] = v
    for k, v in sorted(collections.Counter('evidence %s' % '+'.join(a['evidence']) for a in assets).items()):
        summary[k] = v
    summary['references'] = len(refs)
    for k, v in sorted(collections.Counter('references by %s' % r['by'] for r in refs).items()):
        summary[k] = v
    summary['loads from no asset (buffers, fixed addresses)'] = len(others)
    summary['assets moved'] = sum(1 for a in assets if a['build']['moved'])
    summary['assets changed'] = sum(1 for a in assets if a['build']['changed'])
    summary['typed definitions no load checks'] = sum(1 for a in assets if a['coverage'] == 'typed' and not a['checked'])
    summary['assets nothing is known to draw'] = sum(1 for a in assets if a.get('not_known_drawn'))
    summary['constraints'] = len(c.constraint_list)
    if records is not None:
        rule_of = dict((g['table'], g.get('rule', 'parallel')) for g in records['geometry'].values())
        drawn_by = lambda rule: sum(1 for r in refs if 'drawn' in r and r['by'] == 'table'
                                    and rule_of.get(r['in']['symbol']) == rule)
        summary['references drawn at a parallel table\'s size'] = drawn_by('parallel')
        summary['references drawn at their record\'s shape'] = drawn_by('record')
        summary['of them starting in no asset'] = sum(1 for r in refs if r['asset'] is None)
        summary['layouts'] = len(records['layouts'])
        summary['regions'] = len(records['regions'])
        summary['blocks'] = len(records['blocks'])
        summary['blocks moved'] = sum(1 for b in records['blocks'] if b['build']['moved'])
        summary['blocks changed'] = sum(1 for b in records['blocks'] if b['build'].get('changed'))
        summary['tables'] = len(records['tables'])
        summary['table words the build relocates'] = sum(len(t['links']) for t in records['tables'])
        summary['symbols'] = len(records['symbols'])
    summary['problems'] = len(c.problems)

    def line(x):
        return json.dumps(x, ensure_ascii=False, separators=(', ', ': '))
    parts = ['{\n', '"catalogue": "the images and palettes, and the records, of Eltale Monsters (Japan) as this build '
                     'holds them",\n',
             '"schema": %d,\n' % SCHEMA, '"original_rom_sha1": %s,\n' % line(sha1(c.rom)),
             '"summary": %s,\n' % line(summary)]
    sections = [('assets', assets), ('references', refs), ('other_loads', others), ('constraints', c.constraint_list)]
    if records is not None:
        sections += [(k, records[k]) for k in ('layouts', 'regions', 'blocks', 'tables', 'symbols')]
    for key, rows in sections + [('problems', c.problems)]:
        parts.append('"%s": [\n' % key)
        parts.append(',\n'.join(line(x) for x in rows))
        parts.append('\n]%s\n' % (',' if key != 'problems' else ''))
    parts.append('}\n')
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8', newline='\n') as f:
        f.write(''.join(parts))
    os.replace(tmp, path)
    return summary


def main(argv):
    cmd = argv[1] if len(argv) > 1 else 'build'
    if cmd not in ('build', 'mint', 'accept'):
        raise SystemExit(__doc__)
    c = Catalogue().run()
    registry, mark = read_registry(), read_mark()
    if cmd == 'mint':
        new, last = c.mint(registry, mark)
        write_registry(registry + new, last)
        print('%s: %d identities added (%d rows; the highest identity given: %s)' % (
            REGISTRY, len(new), len(registry) + len(new), ID_FORMAT % last))
        return 0
    committed = committed_registry()
    print('%s: %s' % (REGISTRY, 'compared with %s' % committed[2] if committed is not None else
                      'no earlier version to compare with (no git history here, or its first version): its rows are '
                      'checked on their own'))
    c.identify(registry, mark, committed)
    import record_catalogue             # the records (docs/CATALOGUE.md, "Records"): layouts, regions, blocks, tables
    records = record_catalogue.records(c)
    c.geometry = records['geometry']    # before the constraints: a table entry drawn at a size is checked too
    if cmd == 'accept':
        found = c.find_constraints()
        old = {(f[0], f[1], f[2]): f for f in read_rows(CONSTRAINTS, 5)}
        with open(CONSTRAINTS, 'w', encoding='utf-8', newline='\n') as f:
            f.write(CONSTRAINTS_HEAD + CONSTRAINT_COLUMNS + '\n')
            for key in sorted(found):
                note = old[key][4] if key in old else ''
                f.write('\t'.join([key[0], key[1], key[2], str(found[key]), note]) + '\n')
        print('%s: %d constraints (%d new)' % (CONSTRAINTS, len(found), len(set(found) - set(old))))
        return 0
    c.check_constraints(read_rows(CONSTRAINTS, 5))
    c.check_undrawn(read_rows(UNDRAWN, 2))
    out = argv[2] if len(argv) > 2 else OUT
    assets, refs, others = c.document()
    summary = write_document(out, c, assets, refs, others, records)
    for k, v in summary.items():
        print('  %-48s %s' % (k, v))
    for p in c.problems[:40]:
        print('PROBLEM: ' + p)
    if len(c.problems) > 40:
        print('PROBLEM: ... and %d more (the catalogue lists them all)' % (len(c.problems) - 40))
    print('%s: %s' % (out, 'OK' if not c.problems else 'FAILED, %d problem(s)' % len(c.problems)))
    return 1 if c.problems else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))

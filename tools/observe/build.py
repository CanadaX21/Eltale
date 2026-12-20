"""build.py: what the observation kit takes from the build, so that a probe names the game's state the way the source
does, and nothing is a second definition:
- **addresses** from the ELF the build linked (`build/eltail.jp.elf`), each symbol keyed by its section, because the
  overlays share their link addresses;
- **the variables' types** from the asset catalogue's `symbols` (`build/eltail.jp.catalogue.json`): main's variables
  that a project header declares, with the header and the declared type;
- **type layouts** from `tools/c_layout.py` over the project's headers (the catalogue's engine, IDO's o32 rules),
  with the SDK's headers that a type needs added by name;
- **the boot address** from the build's own ROM header (offset 8): the ELF's entry field is not set by the link.

The ELF's addresses are the original ROM's only when the build is byte-identical: `Build.check_rom(rom)` compares
the ROM a probe runs with the build's own (`build/eltail.jp.z64`), and every run checks RAM against the ELF's bytes
too (the positive control in the probes)."""
import ast
import hashlib
import operator
import json
import os
import re
import struct
import sys

from elf32 import Elf

ORIGINAL_SHA1 = '4161b5c100ec82b0241b20ca8f81366e23564ccb'

# what a constant may be made of (Build.define)
OPERATORS = {ast.BitOr: operator.or_, ast.BitAnd: operator.and_, ast.Add: operator.add, ast.Sub: operator.sub,
             ast.LShift: operator.lshift, ast.RShift: operator.rshift, ast.Invert: operator.invert, ast.USub: operator.neg}


class Build:
    def __init__(self, root):
        self.root = root
        self.elf_path = os.path.join(root, 'build', 'eltail.jp.elf')
        self.rom_path = os.path.join(root, 'build', 'eltail.jp.z64')
        cat = os.path.join(root, 'build', 'eltail.jp.catalogue.json')
        for p, how in ((self.elf_path, './configure && ninja'),
                       (cat, 'ninja -f catalogue.ninja build/eltail.jp.catalogue.json (docs/CATALOGUE.md); the '
                             'default build does not write it')):
            if not os.path.exists(p):
                raise FileNotFoundError('%s is missing: %s' % (os.path.relpath(p, root), how))
        self.elf = Elf(self.elf_path)
        self.catalogue = json.load(open(cat, encoding='utf-8'))
        self.vars = {s['name']: s for s in self.catalogue['symbols']}
        self.entry = struct.unpack('>I', self.elf.bytes_at(8, 4, section='.header'))[0]
        self._layouts = {}
        sys.path.insert(0, os.path.join(root, 'tools'))
        import c_layout                      # the build's own module (the catalogue's layouts)
        self.c_layout = c_layout

    # -- the ROM --------------------------------------------------------------------------------------------------
    def build_rom_sha1(self):
        if not os.path.exists(self.rom_path):       # the catalogue needs the linked program alone
            raise FileNotFoundError('%s is missing: ./configure && ninja' % os.path.relpath(self.rom_path, self.root))
        return hashlib.sha1(open(self.rom_path, 'rb').read()).hexdigest()

    def check_rom(self, rom):
        """(sha1 of the ROM to run, whether it is the build's own ROM, whether it is the original)"""
        sha = hashlib.sha1(open(rom, 'rb').read()).hexdigest()
        return sha, sha == self.build_rom_sha1(), sha == ORIGINAL_SHA1

    # -- symbols and types ----------------------------------------------------------------------------------------
    def addr(self, name, section=None):
        return self.elf.addr(name, section)

    def layout(self, type_name, sdk=()):
        """The layout of `type_name` from the project's headers, and the SDK headers named in `sdk` (paths under
        include/2.0I/, such as 'PR/libaudio.h'): a c_layout Aggregate (.size, .members, .member(name))."""
        key, heads = (type_name, tuple(sdk)), ('every header', tuple(sdk))
        if heads not in self._layouts:
            texts = []
            inc = os.path.join(self.root, 'include')
            for dirpath, dirs, files in [w for top in (inc, os.path.join(self.root, 'src')) for w in os.walk(top)]:
                if os.path.normpath(dirpath).startswith(os.path.normpath(os.path.join(inc, '2.0I'))):
                    continue
                for f in sorted(files):
                    if f.endswith('.h'):
                        texts.append(open(os.path.join(dirpath, f), encoding='utf-8', errors='replace').read())
            for h in ('PR/ultratypes.h',) + tuple(sdk):
                texts.append(open(os.path.join(inc, '2.0I', h), encoding='utf-8', errors='replace').read())
            self._layouts[heads] = self.c_layout.Layouts(texts)
        if key not in self._layouts:
            self._layouts[key] = self._layouts[heads].get(type_name)
        return self._layouts[key]

    def define(self, name, sdk=()):
        """The integer an object-like `#define` gives `name` in the project's headers (and the SDK headers named),
        following a define of another name (`#define START_BUTTON CONT_START`) and working out one made of others
        (`#define WARP_ARRIVAL (DOOR_PASSAGE | DOOR_ARRIVE_STANDING)`): numbers, names, | & + - << >> ~ and
        parentheses, nothing else. A name defined twice differently
        (this reader does not evaluate #if) stops it when it is asked for, never when another name is: the rule of
        tools/c_layout.py for array sizes."""
        key = ('#define',) + tuple(sdk)
        if key not in self._layouts:
            found = {}
            inc = os.path.join(self.root, 'include')
            paths = []
            for dirpath, dirs, files in [w for top in (inc, os.path.join(self.root, 'src')) for w in os.walk(top)]:
                if not os.path.normpath(dirpath).startswith(os.path.normpath(os.path.join(inc, '2.0I'))):
                    paths += [os.path.join(dirpath, f) for f in sorted(files) if f.endswith('.h')]
            paths += [os.path.join(inc, '2.0I', h) for h in sdk]
            rx = re.compile(r'^[ \t]*#[ \t]*define[ \t]+([A-Za-z_]\w*)[ \t]+([^\n]*?)[ \t]*(?:/\*.*|//.*)?$', re.M)
            for p in paths:                             # a comment may run on to the next lines
                for m in rx.finditer(open(p, encoding='utf-8', errors='replace').read()):
                    v = re.sub(r'\b(0[xX][0-9A-Fa-f]+|\d+)[uUlL]+\b', r'\1', m.group(2))
                    if not re.fullmatch(r'(?:(?:0[xX][0-9A-Fa-f]+|\d+|[A-Za-z_]\w*)\b|<<|>>|[|&+\-~()\s])+', v):
                        continue                        # not a whole number: a string, a fraction, a cast, code
                    if found.get(m.group(1), v) != v:
                        v = ValueError('%s: defined twice differently' % m.group(1))
                    found[m.group(1)] = v
            self._layouts[key] = found
        found = self._layouts[key]

        def value(node, seen):
            if isinstance(node, ast.Constant) and isinstance(node.value, int):
                return node.value
            if isinstance(node, ast.Name) and node.id not in seen and node.id in found:
                v = found[node.id]
                if isinstance(v, ValueError):
                    raise v
                return value(ast.parse(v.strip(), mode='eval').body, seen | {node.id})
            if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
                return OPERATORS[type(node.op)](value(node.left, seen), value(node.right, seen))
            if isinstance(node, ast.UnaryOp) and type(node.op) in OPERATORS:
                return OPERATORS[type(node.op)](value(node.operand, seen))
            raise KeyError('%s: no integer #define for it in the headers read' % name)
        try:
            return value(ast.Name(name), frozenset())
        except SyntaxError:
            raise KeyError('%s: no integer #define for it in the headers read' % name) from None

    def var_type(self, name):
        """The declared element type of a variable of main that a project header declares (the catalogue's)."""
        v = self.vars.get(name)
        if v is None:
            raise KeyError('%s: not among the catalogue\'s variables (main\'s, declared in a project header)' % name)
        return v['type']

    def decode(self, agg, data, base=0):
        """{member: value} of an aggregate's scalar and pointer members from its bytes (big-endian). Nested
        aggregates and arrays are left out: a probe reads what it names."""
        out = {}
        for m in agg.members:
            if m.name is None:
                continue
            t = m.type
            if isinstance(t, (self.c_layout.Scalar, self.c_layout.Pointer)):
                v = self.c_layout.decode(t, data, base + m.offset)
                out[m.name] = v[1] if isinstance(v, tuple) else v
        return out

    def label(self, addr):
        return self.elf.label(addr)

    def rom_label(self, off):
        """The build's ROM segment that holds cartridge offset `off` (the linker's NAME_ROM_START to NAME_ROM_END; the
        smallest where segments nest), with the offset into it; or the bare offset outside every segment."""
        if not hasattr(self, '_segs'):
            end = {s['name'][:-8]: s['value'] for s in self.elf.symbols if s['name'].endswith('_ROM_END')}
            self._segs = sorted((e - s['value'], s['value'], e, s['name'][:-10]) for s in self.elf.symbols
                                if s['name'].endswith('_ROM_START') for e in [end.get(s['name'][:-10])] if e)
        for _, lo, hi, name in self._segs:
            if lo <= off < hi:
                return '%s%s' % (name, '+0x%X' % (off - lo) if off > lo else '')
        return 'ROM 0x%X' % off

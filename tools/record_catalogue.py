#!/usr/bin/env python3
"""record_catalogue.py: the asset catalogue's records (docs/CATALOGUE.md, "Records"; the catalogue's schema 3).

What the build holds beside the images and palettes, so that a tool reads the game's data from this build's own
definitions rather than from copies of its own:
  - `layouts`: the record types of the root tables and the element types of main's arrays declared without a length
    (unsized_roots), and every type they reach, laid out from the project's C headers (tools/c_layout.py, IDO's o32
    rules). The compiler checks them: `check-src` writes a C unit of switch statements
    whose two case labels are equal (an error to the compiler) where a size, a member's offset or a table's length
    differs, and catalogue.ninja compiles it with the build's compiler before the catalogue is written;
  - `regions`: the RAM layout's regions (tools/memory_layout.tsv, docs/MEMORY.md) where this build's link put them;
  - `blocks`: every top-level segment of eltail.jp.yaml: where the original ROM had it, where this build put it (ROM
    and link address), its RAM region;
  - `tables`: the root tables the code reads (the registry tools/record_ids.tsv lists them), each with its C type and
    length from its header declaration (every bound: the elements of its type it holds; its size checked against
    the build's symbol), where the original ROM and this build hold it, and every word of it the build
    relocates: which element and member it is and what it names (a block's edge, or a place in the block whose output
    section defines it: blocks share link addresses, so an address alone names no block);
  - `symbols`: main's variables a header declares, where this build put them, with the count and size their
    declarations give (every bound; an array declared without a length takes its count from the build's size), each
    size checked against the build's own.
Nothing here is a second definition: the layouts are the headers', the addresses the ELF's and the link map's, the
relationships the relocations', the regions the RAM layout's definition. A word a pointer member holds with no
relocation is a problem (an address the build does not follow), and so is a nonzero word the build does not relocate
in a member it relocates in the table's other elements (an address held as a number in an integer member).

    .venv/bin/python3 tools/record_catalogue.py check-src OUT.c   the compiler's check of the layouts (catalogue.ninja)
    .venv/bin/python3 tools/record_catalogue.py add-table SYMBOL FAMILY "WHAT"   a registry row for a root table
    .venv/bin/python3 tools/record_catalogue.py mint      registry rows for the blocks without one
asset_catalogue.py's `build` calls `records()` and writes what it returns into the catalogue. Python 3 with PyYAML (the
build's .venv), from the repository's root.
"""
import ast
import collections
import hashlib
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import c_layout                     # noqa: E402
import check_decls                  # noqa: E402
import memory_layout                # noqa: E402

REGISTRY = 'tools/record_ids.tsv'
ID_FORMAT, ID_RE = 'record-%05d', re.compile(r'^record-(\d{5})$')
MARK_RE = re.compile(r'^# highest identity given: record-(\d{5})\s*$', re.M)
KINDS = ('block', 'table')
FAMILIES = ('maps', 'npcs', 'monsters', 'bosses', 'skies', 'player')
SEGMENT_EDGE = re.compile(r'^(\w+?)_(ROM_START|ROM_END|VRAM|VRAM_END)$')
R_MIPS_32 = 2
HEADERS_DIRS = ('include', 'src')
SDK_DIR = os.path.join('include', '2.0I')
# The parallel tables: a table of pointers into an image and a table of the sizes the code draws each entry at, read
# at one index by one function. The pair is the code's (the function named, as cited here); the build checks only that
# both tables are in it and that the size table is declared. Each pointer-table reference then carries the size it is
# drawn at (docs/CATALOGUE.md, `table`). A table named `symbol.member` is that array member of the symbol's struct.
PARALLEL_TABLES = [
    ('gMenuDigitTextures', 'gMenuSpriteSizes', 'w', 'h', 'CI', 8, 'src/interface/start_menu.c: the menu sprite drawing loads '
     'gMenuDigitTextures[sprite] as CI 8-bit, gMenuSpriteSizes[sprite].w wide and .h high'),
    ('gBoxTextureImages.tex', 'gBoxTextures.e', 'width', 'height', 'CI', 8, 'src/interface/message.c: DrawBoxTexture copies both structs to '
     'the stack and loads gBoxTextureImages.tex[i] as a CI 8-bit tile, gBoxTextures.e[i].width wide and .height high'),
]
# The records that select their texture at run time: a variable of a record type whose texture pointer
# member the code loads in a shape the same record's fields give, by the function cited. The catalogue reads the fields
# from the build's bytes for each of the variable's records (its symbol's size over the type's, or one record), and
# each reference to the texture then carries the shape it is drawn at, as a parallel table's does (docs/CATALOGUE.md,
# `table`). `shape` takes the record's integer fields by name and gives (format, bits, width, height); a format of
# None is a record the code draws nothing for.
DUST_FORMATS = {0: ('RGBA', 16), 1: ('RGBA', 32), 2: ('I', 8), 3: ('IA', 8), 4: ('I', 4), 5: ('IA', 4), 6: ('CI', 4),
                7: ('CI', 8)}                    # LoadDustTexture's switch (src/graphics/dust.c), case by case; no other case
_dust = lambda f: DUST_FORMATS.get(f['texFmt'], (None, None)) + (f['texWidth'], f['texHeight'])
_material_side = lambda f: 16 if f['flags'] & 1 else 32
_pak = lambda f: ('CI', 4, f['w'], f['h'])
_PAK_WHY = ('src/interface/pak_menu/pak_menu.c: PakMenu_DrawSprites draws each record with PakMenu_DrawImage mode 2: its '
            'image as 4-bit pixels, two a byte, w wide and h high, on its palette (colour 0 left out)')
SELECTED_TEXTURES = [
    ('gProjModelDefs', 'ProjModelDef', 'texture',
     lambda f: ('I' if f['flags'] & 2 else 'CI', 8, _material_side(f), _material_side(f)),
     "src/graphics/effects.c: SetProjectileTexture loads a slot's material (a copy of gProjModelDefs[i]): its texture as I 8-bit "
     "where flags & 2, else CI 8-bit, 16 x 16 where flags & 1, else 32 x 32 (frame 0: flags 4 and 8 step on by frames)"),
    ('gBurstTemplate', 'Dust', 'dustTexture', _dust,
     "src/graphics/dust.c: DrawDust passes a dust's texFmt, dustTexture, texWidth and texHeight to LoadDustTexture, whose switch "
     "gives the format; src/graphics/effects.c: UpdateSparkleBursts' template"),
    ('gBurstDustTemplate', 'Dust', 'dustTexture', _dust,
     "src/graphics/dust.c: DrawDust and LoadDustTexture, as above; src/graphics/effects.c: SpawnSparkleBurst's template"),
    ('gRunDustTemplate', 'Dust', 'dustTexture', _dust,
     "src/graphics/dust.c: DrawDust and LoadDustTexture, as above; src/graphics/effects.c and src/actors/player.c spawn it as it is"),
    ('gSparkleTemplate', 'Dust', 'dustTexture', _dust,
     "src/graphics/dust.c: DrawDust and LoadDustTexture, as above; src/graphics/effects.c: SpawnSparkle's template, which no code calls"),
    ('gDustEmitterTemplate', 'Dust', 'dustTexture', _dust,
     "src/graphics/dust.c: DrawDust and LoadDustTexture, as above; src/world/map.c: TickDustEmitter spawns it as it is"),
    ('gFadingPuffTemplate', 'Dust', 'dustTexture', _dust,
     "src/graphics/dust.c: DrawDust and LoadDustTexture, as above; src/graphics/effects.c: UpdateSmokeTimers spawns it, its texture as it is"),
    # the Controller Pak menu's sprite records: PakMenu_DrawSprites draws each with PakMenu_DrawImage's mode 2
    ('gPakMenuScreenSprites', 'PakSprite', 'image', _pak, _PAK_WHY),
    ('gPakMenuDialogWindow', 'PakSprite', 'image', _pak, _PAK_WHY),
    ('gPakMenuDialogChoices', 'PakSprite', 'image', _pak, _PAK_WHY),
    ('gPakMenuArrowUp', 'PakSprite', 'image', _pak, _PAK_WHY),
    ('gPakMenuArrowDown', 'PakSprite', 'image', _pak, _PAK_WHY),
    ('gMapDustTemplate', 'Dust', 'dustTexture', _dust,
     "src/graphics/dust.c: DrawDust and LoadDustTexture, as above; src/world/map.c: UpdateDustEmitter spawns it with its texture "
     "moved on 0x400 bytes a frame, so the record's own texture is the first frame"),
]

REGISTRY_HEAD = '''\
# tools/record_ids.tsv: the identities of the catalogue's records (docs/CATALOGUE.md, "Records";
# tools/record_catalogue.py). One row per identity: a block (a top-level segment of eltail.jp.yaml) or a root table
# (a table the game's code reads, the inventory of the tables the catalogue describes). An identity is a name, not a
# place, joined to its record by its first byte in the original ROM and its kind; the rules are the asset registry's
# (tools/asset_ids.tsv): append-only, rows from record-00001 in order, never deleted, moved or renumbered, checked
# against the original ROM and against the version this registry replaced. `record_catalogue.py mint` appends the
# blocks without a row; `record_catalogue.py add-table` appends a root table.
# Columns: id; kind (block, table); status (active, retired); rom and size: its first byte and length in the original
# ROM; sha1: of those bytes; batch: the run that gave it; note: for a table, its family and what it is.
'''
REGISTRY_COLUMNS = 'id\tkind\tstatus\trom\tsize\tsha1\tbatch\tnote'


def hx(v):
    return '0x%X' % v


def sha1(b):
    return hashlib.sha1(b).hexdigest()


# ------------------------------------------------------------------------------------------------- the registry

def parse_registry(text, path=REGISTRY):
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
    if not os.path.exists(path):
        return [], None
    return parse_registry(open(path, encoding='utf-8').read(), path)


def write_registry(rows, mark, path=REGISTRY):
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(REGISTRY_HEAD + '# highest identity given: %s\n' % (ID_FORMAT % mark) + REGISTRY_COLUMNS + '\n')
        for r in rows:
            f.write('\t'.join([r['id'], r['kind'], r['status'], hx(r['rom']), hx(r['size']), r['sha1'],
                               str(r['batch']), r['note']]) + '\n')


def committed_registry(path=REGISTRY):
    """(rows, mark, what) of the version this registry is held to, as asset_catalogue.committed_registry"""
    import asset_catalogue
    got = asset_catalogue.committed_registry(path)
    if got is None:
        return None
    return got


def registry_rules(rows, mark, committed, rom, problem):
    """the asset registry's rules (docs/CATALOGUE.md, Identity), for this registry"""
    seen = set()
    for r in rows:
        if not ID_RE.match(r['id']):
            problem('%s: %s is not an identity (record-NNNNN)' % (REGISTRY, r['id']))
            continue
        if r['id'] in seen:
            problem('%s: %s is given twice' % (REGISTRY, r['id']))
        seen.add(r['id'])
        if r['status'] not in ('active', 'retired') or r['kind'] not in KINDS:
            problem('%s: %s: kind %r, status %r' % (REGISTRY, r['id'], r['kind'], r['status']))
        if sha1(rom[r['rom']:r['rom'] + r['size']]) != r['sha1'] or r['rom'] + r['size'] > len(rom):
            problem('%s: %s: the original ROM does not hold the bytes its provenance names (0x%X, 0x%X bytes)' % (
                REGISTRY, r['id'], r['rom'], r['size']))
    for i, r in enumerate(rows):
        if r['id'] != ID_FORMAT % (i + 1):
            problem('%s: row %d is %s, not %s: the rows must run from record-00001 in order' % (
                REGISTRY, i + 1, r['id'], ID_FORMAT % (i + 1)))
            break
    if rows and mark is None:
        problem('%s: no "highest identity given" line' % REGISTRY)
    elif mark is not None and mark != len(rows):
        problem('%s: the highest identity given is %s, but the rows end at %s: rows were removed' % (
            REGISTRY, ID_FORMAT % mark, ID_FORMAT % len(rows)))
    if committed is not None:
        crows, cmark = committed[0], committed[1]
        work = {r['id']: r for r in rows}
        for c in crows:
            w = work.get(c['id'])
            if w is None:
                problem('%s: %s is in the committed registry and gone from this one' % (REGISTRY, c['id']))
                continue
            was = 'was 0x%X, 0x%X bytes' % (c['rom'], c['size'])
            if w['kind'] != c['kind'] or (w['rom'], w['size'], w['sha1']) != (c['rom'], c['size'], c['sha1']) and \
                    was not in w['note']:
                problem('%s: %s differs from the committed row (%s 0x%X, 0x%X bytes): an identity keeps its record; '
                        'its kind never changes, and a record that moved or changed size says so in the note ("%s")' % (
                            REGISTRY, c['id'], c['kind'], c['rom'], c['size'], was))
            if c['status'] == 'retired' and w['status'] != 'retired':
                problem('%s: %s was retired: a retired identity is never given back' % (REGISTRY, c['id']))
        if cmark is not None and mark is not None and mark < cmark:
            problem('%s: the highest identity given went down from %s' % (REGISTRY, ID_FORMAT % cmark))
    active = {}
    for r in rows:
        if r['status'] == 'active':
            k = (r['rom'], r['kind'])
            if k in active:
                problem('%s: %s and %s join the same record (0x%X, %s)' % (REGISTRY, active[k]['id'], r['id'],
                                                                           r['rom'], r['kind']))
            active[k] = r
    return active


# ------------------------------------------------------------------------------------------------ the declarations

def header_texts():
    """{path: text} of the project's headers (include/ and src/, the SDK's apart)"""
    out = {}
    for root, dirs, files in [w for top in HEADERS_DIRS for w in os.walk(top)]:
        if os.path.normpath(root).startswith(SDK_DIR):
            continue
        for f in sorted(files):
            if f.endswith('.h'):
                p = os.path.join(root, f).replace(os.sep, '/')
                out[p] = open(p, encoding='utf-8', errors='replace').read()
    return out


def declarations(texts):
    """{name: (header, base type text, [bounds], element type)} of the headers' extern variable declarations
    (check_decls.py's reading: one authoritative declaration a variable). The element type is the declaration with its
    name and array bounds taken out: `u16`, `Gfx*`, `void (*)(MonsterBattleData*, EnemyAction*, AnimEntry*)`."""
    out = {}
    for path, text in texts.items():
        s = check_decls.strip(text)
        for a, b in check_decls.extern_statements(s):
            stmt = s[a:b]
            m = re.match(r'\s*extern\s+(.*?)\s*;\s*$', ' '.join(stmt.split()))
            if not m:
                continue
            for name, sig, bounds in check_decls.declarators(stmt):
                base = sig.split('@')[0].strip()
                elem = ' '.join(re.sub(r'@(\[\])*', '', sig).split())
                out.setdefault(name, (path, base, bounds, elem))
    return out


def eval_bound(b, consts):
    """a declaration's array bound as a number: a literal, a #define of one, or a constant expression of those
    (const_expr: `MAP_PAGE_STRIPS`, `2 * (SAVE_SLOTS + 1)`); None otherwise (sizeof, a cast, a name with no value)"""
    b = b.strip()
    if re.fullmatch(r'0[xX][0-9A-Fa-f]+|\d+', b):
        return int(b, 0)
    if b in consts:
        return consts[b]
    return const_expr(b, consts)


def _c_int(lit):
    """a C integer literal's value (hexadecimal, octal with a leading 0, decimal; a u or l suffix)"""
    lit = lit.rstrip('uUlL')
    if lit[:2] in ('0x', '0X'):
        return int(lit, 16)
    return int(lit, 8) if len(lit) > 1 and lit[0] == '0' else int(lit)


def const_expr(text, consts):
    """an integer constant expression over C integer literals and the names in `consts`: + - * / % and parentheses,
    / and % truncating toward zero as C's do on integers; None for anything else"""
    t = re.sub(r'\b(?:0[xX][0-9A-Fa-f]+|\d+)[uUlL]*\b', lambda m: str(_c_int(m.group(0))), text.strip())
    try:
        tree = ast.parse(t, mode='eval').body
    except SyntaxError:
        return None

    def ev(n):
        if isinstance(n, ast.Constant) and type(n.value) is int:
            return n.value
        if isinstance(n, ast.Name) and consts.get(n.id) is not None:
            return consts[n.id]
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.UAdd, ast.USub)):
            v = ev(n.operand)
            return v if isinstance(n.op, ast.UAdd) else -v
        if isinstance(n, ast.BinOp) and isinstance(n.op, (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Mod)):
            a, b = ev(n.left), ev(n.right)
            if isinstance(n.op, ast.Add):
                return a + b
            if isinstance(n.op, ast.Sub):
                return a - b
            if isinstance(n.op, ast.Mult):
                return a * b
            if b == 0:
                raise ValueError('a division by zero')
            q = abs(a) // abs(b) * (1 if (a < 0) == (b < 0) else -1)
            return q if isinstance(n.op, ast.Div) else a - b * q
        raise ValueError('not an integer constant expression')
    try:
        return ev(tree)
    except (ValueError, RecursionError):
        return None


def defines(texts):
    """{name: integer} of the headers' object-like #defines with an integer value: a literal, or a constant expression
    of literals and other such names (const_expr), which a bound like `[6][MAP_PAGE_STRIPS]` needs; the first
    definition of a name counts"""
    out, exprs = {}, {}
    for text in texts.values():
        for m in re.finditer(r'^\s*#\s*define\s+(\w+)\s+\(?\s*(0[xX][0-9A-Fa-f]+|\d+)\s*\)?\s*(?:/[*/].*)?$', text, re.M):
            out.setdefault(m.group(1), int(m.group(2), 0))
    for text in texts.values():
        s = re.sub(r'/\*.*?\*/', lambda m: '\n' * m.group(0).count('\n') or ' ', text, flags=re.S)
        s = re.sub(r'//[^\n]*', '', s)
        for m in re.finditer(r'^[ \t]*#[ \t]*define[ \t]+([A-Za-z_]\w*)(?![\w(])[ \t]+([^\n]*?)[ \t]*$', s, re.M):
            if m.group(1) not in out and not m.group(2).endswith('\\'):
                exprs.setdefault(m.group(1), m.group(2))
    changed = True
    while changed:
        changed = False
        for name, e in list(exprs.items()):
            v = const_expr(e, out)
            if v is not None:
                out[name] = v
                del exprs[name]
                changed = True
    return out


def unsized_roots(decls, symaddrs, config, lay):
    """the element types of main's arrays declared without a length (`extern SignObject gSigns[];`): a record's count is
    then the build's size over its element's, so the element is laid out, and checked by the compiler, with the root
    tables' types. One reading for check-src and records(), so the two lay out the same types. Main's arrays are those
    symbol_addrs.txt names in main's image (the root tables are found through it too); the types those the project's
    headers define (`lay`: a c_layout.Layouts of them), not the SDK's or a function pointer's typedef"""
    main = next((s for s in config if s.get('name') == 'main'), None)
    if main is None or main.get('vram') is None or main.get('end') is None:
        return set()
    lo, hi = main['vram'], main['vram'] + main['end'] - main['start']
    out = set()
    for name, (header, base, bounds, elem) in decls.items():
        if not bounds or bounds[0].strip() or base.endswith('*') or '(*' in elem:
            continue
        t = base.strip()
        if t in c_layout.SCALARS or not (t in lay.defs or t in lay.tags):
            continue
        a = symaddrs.get(name)
        if a and lo <= a[0] < hi:
            out.add(t)
    return out


# ------------------------------------------------------------------------------------------------ the layouts

def type_json(t, layouts, want):
    """a member type as the catalogue writes it; `want` collects the record types it names"""
    if isinstance(t, c_layout.Scalar):
        return dict(kind='scalar', type=t.name, size=t.size, signed=t.kind == 's', float=t.kind == 'f')
    if isinstance(t, c_layout.Pointer):
        to = ' '.join(str(t.target).split())             # the pointed-to type as written: "Submap", "AnimEntry*"
        base = re.sub(r'^(struct|union)\s+', '', to.rstrip('*').strip())
        if base and base not in c_layout.SCALARS and base != 'void':
            want.add(base)
        return dict(kind='pointer', size=4, to=to)
    if isinstance(t, c_layout.Array):
        return dict(kind='array', size=t.size, count=t.count, of=type_json(t.elem, layouts, want))
    if isinstance(t, c_layout.Aggregate):
        if t.name and not t.name.startswith('<') and '.' not in t.name:
            want.add(t.name)
            return dict(kind=t.kind, type=t.name, size=t.size)
        return dict(kind=t.kind, size=t.size, members=[dict(name=m.name, offset=m.offset,
                                                             **type_json(m.type, layouts, want))
                                                        for m in t.members])
    return dict(kind='unknown', text=repr(t))


def layout_closure(roots, texts, problem):
    """{type name: layout dict} for the root types and every record type they reach; a type c_layout cannot lay out is
    written as opaque, with why"""
    lay = c_layout.Layouts(list(texts.values()))
    out, todo = {}, list(roots)
    while todo:
        name = todo.pop()
        if name in out or name in c_layout.SCALARS or name == 'void':
            continue
        c_name = name
        try:
            try:
                agg = lay.get(name)
            except c_layout.LayoutError:
                if name not in lay.tags:                        # a struct known by its tag alone (struct EncounterSet)
                    raise
                agg = lay._tag(name, name)
                c_name = '%s %s' % (lay.tags[name][0], name)
        except c_layout.LayoutError as e:
            why = str(e).split('\n')[0][:200]
            if name in lay.defs or name in lay.tags:      # the project's headers define it: not to be skipped in silence
                problem('layout %s: the headers define it, but it cannot be laid out (%s)' % (name, why))
            out[name] = dict(name=name, opaque=why)
            continue
        except Exception as e:                                  # noqa: BLE001 (a name the headers do not define)
            out[name] = dict(name=name, opaque='not laid out: %s' % str(e).split('\n')[0][:200])
            continue
        want = set()
        if isinstance(agg, c_layout.Aggregate):
            members = [dict(name=m.name, offset=m.offset, **type_json(m.type, lay, want)) for m in agg.members]
            out[name] = dict(name=name, kind=agg.kind, size=agg.size, align=agg.align, members=members)
            if c_name != name:
                out[name]['c'] = c_name                          # how C names it: by its tag
        else:
            out[name] = dict(name=name, kind='alias', size=agg.size, of=type_json(agg, lay, want))
        todo.extend(sorted(want - set(out)))
    return out


# ------------------------------------------------------------------------------------------------ the build

class Build:
    def __init__(self, elf, config, rom, place=None, elf_class=None):
        self.elf, self.config, self.rom = elf, config, rom
        self.place, self.elf_class, self.objects = place or {}, elf_class, {}
        self.syms = {}
        for name, value, size, typ, bind, shndx in elf.symbols():
            if name and shndx not in (0,) and not name.startswith('$'):
                self.syms.setdefault(name, (value, size, typ, shndx))
        self.by_index = elf.symbols()
        self.edges = {}
        for name, (value, size, typ, shndx) in self.syms.items():
            m = SEGMENT_EDGE.match(name)
            if m:
                self.edges.setdefault(m.group(1), {})[m.group(2)] = value
        self.relocs = elf.relocations()

    def rom_bytes(self, start, end):
        """the bytes this build put at [start, end) of its ROM, from the ELF's loaded segments"""
        out = bytearray(end - start)
        for off, filesz, vaddr, paddr in self.elf.loads:
            lo, hi = max(start, paddr), min(end, paddr + filesz)
            if lo < hi:
                out[lo - start:hi - start] = self.elf.data[off + (lo - paddr):off + (hi - paddr)]
        return bytes(out)

    def symbol(self, name):
        return self.syms.get(name)

    def rom_at(self, vaddr):
        """the ROM offset this build gave a link address (through the section holding it), or None"""
        for i, s in enumerate(self.elf.sections):
            if s['type'] not in (0, 8) and s['addr'] and s['addr'] <= vaddr < s['addr'] + s['size']:
                r = self.elf.rom_of(i, vaddr)
                if r is not None:
                    return r
        return None

    def name_at(self, addr, shndx=None):
        """the build's name for an address (a data or function symbol starting there), or None: a name
        symbol_addrs.txt declares first, then any other but a linker artefact (a piece's _<offset>_bin symbol). With
        shndx, only a name in that output section: blocks share link addresses"""
        if not hasattr(self, '_at'):
            self._at = {}
            declared = getattr(self, 'declared', set())
            rank = lambda n: (n not in declared, n.startswith('_'), n)          # noqa: E731
            for n, (v, sz, t, sh) in sorted(self.syms.items(), key=lambda kv: rank(kv[0])):
                if t in (0, 1, 2) and not SEGMENT_EDGE.match(n):
                    self._at.setdefault(v, []).append((n, sh))
        names = self._at.get(addr, [])
        return next((n for n, sh in names if shndx is None or sh == shndx), None)

    def object_relocations(self, value, total, out=None):
        """[(offset in [value, value + total), the symbol named, its type, the output section it stands in)] of the
        R_MIPS_32 relocations the object that the link placed there holds for those bytes, in the output section out
        where given (blocks share link addresses); the section is known where the object defines the name (a section
        symbol, or a name of its own): the place of that section of the object. None when no object is placed there"""
        for (path, insec), (osec, vma, size) in self.place.items():
            if not (size and vma <= value < vma + size) or (out is not None and osec != out):
                continue
            obj = self.objects.get(path)
            if obj is None:
                obj = self.objects[path] = self.elf_class(path)
            names = [s['name'] for s in obj.sections]
            if insec not in names:
                continue
            shndx = names.index(insec)
            syms = obj.symbols()
            out_ = []
            for off, typ, symidx in obj.relocations().get(shndx, []):
                a = vma + off
                if typ == R_MIPS_32 and value <= a < value + total:
                    n, v, sz, t, b, sx = syms[symidx] if symidx < len(syms) else ('', 0, 0, 0, 0, 0)
                    tsec = None
                    if 0 < sx < len(obj.sections):                 # defined in this object: where that section went
                        tsec = self.place.get((path, obj.sections[sx]['name']), (None,))[0]
                    if t == 3:                                     # a section symbol: the section's own name
                        n = ''
                    out_.append((a - value, n, t, tsec))
            return sorted(out_, key=lambda x: x[0])
        return None


def blocks(build, mem_rows, where, problem):
    """every top-level segment: original and build places, its region"""
    occ = {}
    for r in mem_rows:
        for o in r['occ']:
            occ.setdefault(o, r['region'])
    out = []
    for i, seg in enumerate(build.config):
        name = seg['name']
        ostart = seg['start']
        oend = seg['end'] if seg['end'] is not None else len(build.rom)
        e = build.edges.get(name, {})
        if 'ROM_START' not in e or 'ROM_END' not in e:
            problem('block %s: the link defines no %s_ROM_START and _ROM_END' % (name, name))
            continue
        bstart, bend = e['ROM_START'], e['ROM_END']
        vram, vend = e.get('VRAM'), e.get('VRAM_END')
        region = occ.get(name)
        d = dict(segment=name, original=dict(rom=hx(ostart), size=hx(oend - ostart)),
                 build=dict(rom=hx(bstart), size=hx(bend - bstart),
                            vram=hx(vram) if vram is not None else None,
                            vram_end=hx(vend) if vend is not None else None,
                            moved=bstart != ostart),
                 region=region)
        d['_orig'] = (ostart, oend - ostart)
        d['_build'] = (bstart, bend, vram, vend)
        out.append(d)
    return out


def symbols(build, blist, decls, consts, layouts, problem=None, defined=()):
    """main's variables: every variable a project header declares that the build places in main's link range (its
    data, read-only data and .bss), with its link address, its ROM place where it has bytes, its declared type and
    length, and its size from them (the buffers a loader copies the game's data into are among them). `count` is the
    declaration's first bound, `size` every bound's product times the element's size (an array of arrays: `u8
    gFadeRamp[256][4]` is 256 of u8[4], 0x400 bytes); an array declared without a length takes its count from the
    build's size over its element's (its definition's rows). Two checks (problems): a size that is not the build's own
    (the ELF symbol's, where it has one), and an array declared without a length whose element type the project's
    headers define (`defined`) but the catalogue did not lay out, which would leave its record without a count"""
    problem = problem or (lambda m: None)
    main = next((b for b in blist if b['segment'] == 'main'), None)
    if main is None:
        return []
    lo, hi = main['_build'][2], main['_build'][3]
    out = []
    for name, (value, size, typ, shndx) in sorted(build.syms.items(), key=lambda kv: (kv[1][0], kv[0])):
        if name not in decls or not (lo <= value < hi) or typ not in (0, 1) or shndx >= len(build.elf.sections):
            continue                                    # (an absolute name, fixed by a link file, is not placed here)
        header, base, bounds, elem = decls[name]
        t = base.rstrip('*').strip()
        pointer = base.endswith('*') or '(*' in elem          # a pointer, a function pointer included
        if pointer:
            esize = 4
        elif t in c_layout.SCALARS:
            esize = c_layout.SCALARS[t][0]
        elif t in layouts and 'size' in layouts[t] and not layouts[t].get('opaque'):
            esize = layouts[t]['size']
        else:
            esize = None
        dims = [eval_bound(b, consts) for b in bounds]
        count = dims[0] if dims else 1
        inner = 1                                       # the bounds after the first: one element's own length
        for d in dims[1:]:
            inner = inner * d if inner is not None and d is not None else None
        if bounds and not bounds[0].strip():            # declared without a length: the build's (its definition's rows)
            count = None
            if esize and inner and size:
                if size % (esize * inner):
                    problem('%s is declared without a length and its symbol in the build is 0x%X bytes, not a whole '
                            'number of 0x%X-byte elements' % (name, size, esize * inner))
                else:
                    count = size // (esize * inner)
            elif esize is None and not pointer and t in defined:
                problem('%s is declared without a length and its element type %s is not laid out: its record has no '
                        'count (main\'s arrays declared without a length are found through symbol_addrs.txt)' % (name, t))
        total = esize * count * inner if None not in (esize, count, inner) else None
        if total is not None and size and total != size:
            problem('%s: 0x%X bytes by its declaration (%s %s[%s]), 0x%X in the build (its symbol)' % (
                name, total, base, name, ']['.join(b.strip() for b in bounds), size))
        sec = build.elf.sections[shndx]
        rom = build.elf.rom_of(shndx, value) if sec['type'] != 8 else None
        out.append(dict(name=name, vram=hx(value), rom=hx(rom) if rom is not None else None, type=elem,
                        count=count, size=hx(total) if total is not None else None,
                        header=header, bss=sec['type'] == 8))
    return out


def regions(mem_rows, where, by, sym, blist=(), problem=None):
    """the RAM layout's regions where this build placed them; a region whose first occupant is a block the build links
    elsewhere than the region's start is a problem (a start the definition fixes by number is not the link's)"""
    segs = {b['segment']: b for b in blist}
    out = []
    for r in mem_rows:
        w = where.get(r['region'])
        first = segs.get(r['occ'][0]) if r['occ'] else None
        if w and first is not None and first['build'].get('vram') and problem \
                and int(first['build']['vram'], 16) != w[0]:
            problem('region %s starts at 0x%X, but its first occupant %s is linked at %s' % (
                r['region'], w[0], first['segment'], first['build']['vram']))
        b = memory_layout.bound_value(r, by, where, sym)
        out.append(dict(name=r['region'], start=hx(w[0]) if w else None, end=hx(w[1]) if w else None,
                        bound=hx(b) if b is not None else None, occupants=r['occ'], symbols=r['syms'],
                        managed=r['managed'] == 'yes', live=r['live'].split(','), loader=r['loader']))
    return out


def block_at(blist, vaddr):
    """the block whose link range holds vaddr (the last one starting at or below it)"""
    best = None
    for b in blist:
        _, _, v, ve = b['_build']
        if v is not None and ve is not None and v <= vaddr < max(ve, v + 1):
            best = b
    return best


def member_at(layout, layouts, off):
    """the member path that covers a byte offset inside one element: [(name, offset)], and its type dict"""
    path, t, base = [], layout, 0
    while t is not None and 'members' in t:
        hit = None
        for m in t['members']:
            if m['offset'] <= off - base < m['offset'] + m['size']:
                hit = m
        if hit is None:
            return path, None
        path.append(hit['name'])
        base += hit['offset']
        if hit['kind'] in ('struct', 'union') and 'type' in hit:
            t = layouts.get(hit['type'])
        elif hit['kind'] in ('struct', 'union'):
            t = hit
        elif hit['kind'] == 'array':
            el = hit['of']
            idx = (off - base) // max(1, el['size'])
            path[-1] += '[%d]' % idx
            base += idx * el['size']
            t = layouts.get(el.get('type')) if el['kind'] in ('struct', 'union') and 'type' in el else \
                (el if el['kind'] in ('struct', 'union') else None)
            if t is None:
                return path, el
        else:
            return path, hit
    return path, t


def tables(build, rows, decls, consts, layouts, blist, problem):
    """the registry's tables: type, length, places and every relocated word"""
    out = []
    for r in rows:
        if r['kind'] != 'table' or r['status'] != 'active':
            continue
        sym = table_symbol(build, r)
        if sym is None:
            problem('%s: no symbol of the build starts at the original ROM\'s 0x%X' % (r['id'], r['rom']))
            continue
        name = sym
        d = decls.get(name)
        if d is None:
            problem('%s: %s has no extern declaration in a header' % (r['id'], name))
            continue
        header, base, bounds = d[:3]
        # every bound counts: `count` is the elements of the type the table holds (an array of arrays
        # [8][2] holds 16), so count x element_size is its extent
        count = 1
        for b in bounds:
            v = eval_bound(b, consts) if b.strip() else None
            count = count * v if count is not None and v is not None else None
        ptr = base.endswith('*')
        tname = base.rstrip('*').strip() if not ptr else base
        if ptr:
            esize, elayout = 4, None
        else:
            lay = layouts.get(tname)
            if tname in c_layout.SCALARS:
                esize, elayout = c_layout.SCALARS[tname][0], None
            elif lay is None or 'size' not in lay or lay.get('opaque'):
                problem('%s: %s\'s type %s is not laid out' % (r['id'], name, tname))
                continue
            else:
                esize, elayout = lay['size'], lay
        value, size, typ, shndx = build.symbol(name)
        brom = build.elf.rom_of(shndx, value)
        tsec = build.elf.sections[shndx]['name']                 # the table's own output section
        by = 'its declaration'
        if len(bounds) == 1 and not bounds[0].strip():
            # declared unsized: the definition's rows give the length (ARRAY_COUNT counts them), so the build's symbol
            # size does, a whole number of elements
            if not size or size % esize:
                problem('%s: %s is declared unsized and its symbol in the build is 0x%X bytes, not a whole number of '
                        '0x%X-byte elements' % (r['id'], name, size, esize))
                continue
            count, by = size // esize, 'its definition (declared unsized: the build\'s size)'
        total = esize * (count or 1)
        if r['size'] != total:
            problem('%s: %s is %d x 0x%X bytes = 0x%X by %s, 0x%X by the registry' % (
                r['id'], name, count or 1, esize, total, by, r['size']))
        if count is not None and size and total != size:
            # independent of the declaration's arithmetic and of the registry: the compiled definition's own size (the
            # ELF symbol's), as the variables' check; it sees a bound the count leaves out even where the registry
            # agrees with the count
            problem('%s: %s is 0x%X bytes by %s (%s %s[%s]), 0x%X in the build (its symbol)' % (
                r['id'], name, total, by, base, name, ']['.join(b.strip() for b in bounds), size))
        blk = block_of_section(blist, tsec)
        links = []
        data = build.elf.read(shndx, value, total) or b''
        # the relocations are the object's: the linked ELF keeps none (the asset catalogue reads them the same way)
        relocs = build.object_relocations(value, total, tsec)
        if relocs is None:
            problem('%s: %s: the object that holds it is not in the link map' % (r['id'], name))
            relocs = []
        relocated = {o for o, _, _, _ in relocs}
        pointers = set()
        for el, poff in pointer_offsets(elayout, layouts, esize, count or 1, ptr):
            o = el * esize + poff
            pointers.add(o)
            w = struct.unpack_from('>I', data, o)[0] if o + 4 <= len(data) else 0
            if w and o not in relocated:
                problem('%s: %s[%d] +0x%X holds 0x%08X, a pointer the build does not relocate (an address as a number)'
                        % (r['id'], name, el, poff, w))
        # an address held as a number in an integer member (bossFile's ROM bounds are s32): a member the build
        # relocates in one element and holds a nonzero word it does not relocate in another
        linked_at = collections.defaultdict(set)
        for o in relocated:
            linked_at[o % esize].add(o // esize)
        for inel, els in sorted(linked_at.items()):
            for el in range(count or 1):
                o = el * esize + inel
                if el in els or o in pointers or o + 4 > len(data):
                    continue
                w = struct.unpack_from('>I', data, o)[0]
                if w:
                    problem('%s: %s[%d] +0x%X holds 0x%08X, a word the build does not relocate, where it relocates the '
                            'same member of %d other element(s) (an address as a number)' % (r['id'], name, el, inel,
                                                                                             w, len(els)))
        for rel, tname_, ttyp, tsec_ in relocs:
            word = struct.unpack_from('>I', data, rel)[0] if rel + 4 <= len(data) else 0
            el, inel = divmod(rel, esize)
            path, mtype = member_at(elayout, layouts, inel) if elayout else ([], None)
            links.append(dict(offset=hx(rel), element=el, member='.'.join(path) or None,
                              target=target(build, blist, tname_, ttyp, word, tsec_, problem,
                                            '%s: %s[%d] +0x%X' % (r['id'], name, el, inel))))
        out.append(dict(id=r['id'], family=r['note'].split(':')[0].strip(), symbol=name, header=header,
                        type=base, count=count, element_size=esize,
                        original=dict(rom=hx(r['rom']), size=hx(r['size']), sha1=r['sha1']),
                        build=dict(rom=hx(brom) if brom is not None else None, vram=hx(value),
                                   block=blk['id'] if blk and 'id' in blk else None,
                                   sha1=sha1(build.rom_bytes(brom, brom + total)) if brom is not None else None),
                        what=r['note'].split(':', 1)[1].strip() if ':' in r['note'] else r['note'],
                        links=links))
    return out


def pointer_offsets(layout, layouts, esize, count, ptr):
    """[(element, offset in it)] of every pointer member (nested structs and arrays followed); every element when the
    table's elements are pointers"""
    if ptr:
        return [(e, 0) for e in range(count)]
    found = []

    def walk(t, base):
        for m in t.get('members', ()):
            k = m['kind']
            if k == 'pointer':
                found.append(base + m['offset'])
            elif k in ('struct', 'union'):
                sub = layouts.get(m['type']) if 'type' in m else m
                if sub and k == 'struct':
                    walk(sub, base + m['offset'])
            elif k == 'array':
                el = m['of']
                for i in range(m['count']):
                    if el['kind'] == 'pointer':
                        found.append(base + m['offset'] + i * el['size'])
                    elif el['kind'] == 'struct':
                        sub = layouts.get(el['type']) if 'type' in el else el
                        if sub:
                            walk(sub, base + m['offset'] + i * el['size'])
    if layout:
        walk(layout, 0)
    return [(e, o) for e in range(count) for o in found]


def segment_of_section(secname, segs):
    """the segment an output section of the link belongs to: .<segment>, or its .bss, .<segment>_bss"""
    if not secname:
        return None
    s = secname[1:] if secname.startswith('.') else secname
    if s in segs:
        return s
    if s.endswith('_bss') and s[:-4] in segs:
        return s[:-4]
    return None


def block_of_section(blist, secname):
    """the block whose output section (or .bss) is secname, or None"""
    segs = {b['segment']: b for b in blist}
    return segs.get(segment_of_section(secname, segs))


def target(build, blist, sname, styp, word, tsec=None, problem=None, where=''):
    """what a relocated word names: a block's edge, or a place in a block (and the symbol there). The place's block
    is the one whose output section defines the target: the object's own section's place where the object defines
    the name (tsec), else the output section of the link's symbol. Not the block whose link range holds the address:
    blocks share link addresses (every map links at one, the monster sets, the NPC files and the mode overlays at two,
    the boss files at one), so an address alone names no block. The reader's recipe, rom = the block's ROM + offset,
    is checked against the link for each place."""
    segs = {b['segment']: b for b in blist}
    m = SEGMENT_EDGE.match(sname or '')
    if m and m.group(1) in segs:
        b = segs[m.group(1)]
        return dict(block=b.get('id'), edge=m.group(2).lower(), value=hx(word))
    secname, shndx = tsec, None
    if secname is None and sname and styp != 3 and sname in build.syms:
        sh = build.syms[sname][3]
        if sh < len(build.elf.sections):
            secname = build.elf.sections[sh]['name']
    if secname is not None:
        shndx = next((i for i, s in enumerate(build.elf.sections) if s['name'] == secname), None)
    d = dict(value=hx(word))
    b = segs.get(segment_of_section(secname, segs))
    vram = b['_build'][2] if b is not None else None
    if b is None or vram is None:
        if problem:
            problem('%s: the word 0x%08X names %s, in no block%s' % (where, word, sname or secname or 'an address',
                                                                   '' if b is None else ' with a link address'))
    else:
        d.update(block=b.get('id'), offset=hx(word - vram))
        if shndx is not None and build.elf.sections[shndx]['type'] != 8 and problem:
            r = build.elf.rom_of(shndx, word)
            if r is not None and r != b['_build'][0] + (word - vram):
                problem('%s: the word 0x%08X: through %s (ROM + offset) it is 0x%X, where the link put it 0x%X' % (
                    where, word, b['segment'], b['_build'][0] + (word - vram), r))
    name = sname if sname and styp != 3 else build.name_at(word, shndx)   # a section symbol names no symbol of its own
    if name:
        d['symbol'] = name
    return d


def table_symbol(build, r):
    """the name the build gives the table's first byte, joined through symbol_addrs.txt's original address"""
    seg = None
    for s in build.config:
        end = s['end'] if s['end'] is not None else len(build.rom)
        if s['start'] <= r['rom'] < end:
            seg = s
    if seg is None or seg.get('vram') is None:
        return None
    addr = seg['vram'] + (r['rom'] - seg['start'])
    names = build.orig_names.get(addr, [])
    for n in names:
        if build.symbol(n):
            return n
    return None


# ------------------------------------------------------------------------------------------------ the entry points

def records(cat):
    """the catalogue's record sections for asset_catalogue.py's Catalogue `cat` (its ELF, configuration, original ROM,
    symbol files, link-map placement and problem list): layouts, regions, blocks, tables, and the parallel tables'
    geometry"""
    import asset_catalogue
    elf, config, rom, symbol_addrs, problem = cat.elf, cat.cfg, cat.rom, cat.symaddrs, cat.problem
    build = Build(elf, config, rom, cat.place, asset_catalogue.Elf)
    build.declared = set(symbol_addrs)
    build.orig_names = collections.defaultdict(list)
    for name, (addr, segs, typ) in symbol_addrs.items():
        build.orig_names[addr].append(name)
    texts = header_texts()
    decls = declarations(texts)
    consts = defines(texts)
    rows, mark = read_registry()
    active = registry_rules(rows, mark, committed_registry(), rom, problem)
    mem_rows = memory_layout.load()
    sym = memory_layout.read_map('build/eltail.jp.map')
    where, by = memory_layout.placed(mem_rows, sym)
    blist = blocks(build, mem_rows, where, problem)
    for b in blist:
        r = active.get((b['_orig'][0], 'block'))
        b['id'] = r['id'] if r else None
        if r is None:
            problem('block %s at 0x%X: no identity: run `.venv/bin/python3 tools/record_catalogue.py mint`' % (
                b['segment'], b['_orig'][0]))
        else:
            b['original']['sha1'] = r['sha1']
            if r['size'] != b['_orig'][1]:
                problem('%s: the registry gives 0x%X bytes, the configuration 0x%X' % (r['id'], r['size'], b['_orig'][1]))
            bstart, bend = b['_build'][:2]
            b['build']['sha1'] = sha1(build.rom_bytes(bstart, bend))
            b['build']['changed'] = b['build']['sha1'] != r['sha1']
    root_types = set()
    for r in rows:
        if r['kind'] == 'table' and r['status'] == 'active':
            n = table_symbol(build, r)
            if n and n in decls:
                base = decls[n][1]
                root_types.add(base.rstrip('*').strip())
    for ptab, stab, wm, hm, fmt, bits, why in PARALLEL_TABLES:
        for t in (ptab, stab):
            tsym = parallel_table(t)[0]          # (not `sym`: that name holds the link map, read above)
            if tsym in decls:
                root_types.add(decls[tsym][1].rstrip('*').strip())
    for var, typ, tmem, shape, why in SELECTED_TEXTURES:
        root_types.add(typ)
    lay = c_layout.Layouts(list(texts.values()))
    root_types |= unsized_roots(decls, symbol_addrs, config, lay)
    layouts = layout_closure(sorted(root_types), texts, problem)
    tlist = tables(build, rows, decls, consts, layouts, blist, problem)
    geometry = {}
    found = list(parallel_geometry(build, decls, layouts, problem).items()) + \
        list(selected_geometry(build, layouts, problem).items())
    for (ptab, k), g in found:
        value, size, typ, shndx = build.symbol(ptab)
        g['site'] = build.elf.rom_of(shndx, value + g.pop('poff'))
        g['table'] = ptab
        g['entry'] = k
        g['start'] = dict(symbol=build.name_at(g['word']), vram=hx(g['word']),
                          rom=hx(build.rom_at(g['word'])) if build.rom_at(g['word']) is not None else None)
        geometry[(ptab, g['site'])] = g
    # the record rules' formats against the assets they draw: a record may draw its texture in a format
    # other than the asset's type (gProjTex32: material 12 draws it I 8-bit, material 32 CI 8-bit, its type), but some
    # record draws each asset in its own type; an asset the records only ever draw otherwise is a wrong rule or type
    # (each entry's asset is the one the catalogue's own table reference at that site resolves to: overlays share RAM,
    # so an address alone can name two assets)
    at_site = dict(((r['symbol'], r.get('site')), r['asset']) for r in cat.refs if r['by'] == 'table')
    drawn_as = {}
    for key, g in geometry.items():
        a = at_site.get(key)
        if g.get('rule') == 'record' and a is not None and a.get('kind') == 'texture':
            s = drawn_as.setdefault(id(a), [a, set(), []])
            s[1].add((g['fmt'], g['bits']))
            s[2].append('%s[%d]' % (g['table'], g['entry']))
    for a, fmts, who in drawn_as.values():
        if (a['fmt'], a['bits']) not in fmts:
            problem('%s: the records that draw it (%s) draw it as %s, never as its type, %s %d-bit' % (
                a.get('id') or a.get('piece'), ', '.join(who[:4]), ' or '.join('%s %d-bit' % f for f in sorted(fmts)),
                a['fmt'], a['bits']))
    slist = symbols(build, blist, decls, consts, layouts, problem, set(lay.defs) | set(lay.tags))
    for b in blist:
        del b['_orig'], b['_build']
    rlist = regions(mem_rows, where, by, sym, blist, problem)
    return dict(layouts=[layouts[k] for k in sorted(layouts)], regions=rlist,
                blocks=blist, tables=tlist, symbols=slist, geometry=geometry)


def parallel_table(name):
    """a PARALLEL_TABLES name: (the symbol, the struct's array member or None)"""
    sym, _, mem = name.partition('.')
    return sym, mem or None


def array_member(layouts, base, mem):
    """the array member `mem` of the laid-out struct `base`: (its offset, its count, its element's layout dict or the
    member's own type dict for a pointer), or None"""
    lay = layouts.get(base)
    m = next((m for m in (lay or {}).get('members', []) if m['name'] == mem), None)
    if m is None or m.get('kind') != 'array':
        return None
    of = m['of']
    return m['offset'], m['count'], (layouts.get(of.get('type')) if of.get('kind') in ('struct', 'union') else of)


def parallel_geometry(build, decls, layouts, problem):
    """{(pointer table's symbol, element index): dict(width, height, fmt, bits, word, poff, rule)} from PARALLEL_TABLES,
    read from the build's bytes (a NULL pointer, the table's end, has none); poff: the entry's offset in the symbol"""
    out = {}
    unpack = {1: '>B', 2: '>H', 4: '>I'}
    for ptab, stab, wm, hm, fmt, bits, why in PARALLEL_TABLES:
        (psym, pmem), (ssym, smem) = parallel_table(ptab), parallel_table(stab)
        ps, ss = build.symbol(psym), build.symbol(ssym)
        if ps is None or ss is None or ssym not in decls:
            problem('the parallel tables %s and %s: not both in the build (%s)' % (ptab, stab, why))
            continue
        base = decls[ssym][1]
        soff, count, lay = 0, (eval_bound(decls[ssym][2][0], {}) if decls[ssym][2] else None), layouts.get(base)
        if smem:
            got = array_member(layouts, base, smem)
            if got is None or got[2] is None or 'members' not in got[2]:
                problem('the parallel tables: %s is no array of a laid-out struct' % stab)
                continue
            soff, count, lay = got
        if lay is None or 'members' not in lay:
            problem('the parallel tables: %s\'s type %s is not laid out' % (stab, base))
            continue
        poff = 0
        if pmem:
            got = array_member(layouts, decls.get(psym, (None, None))[1], pmem)
            if got is None or not got[2] or got[2].get('kind') != 'pointer' or got[1] != count:
                problem('the parallel tables: %s is no array of %s pointers' % (ptab, count))
                continue
            poff = got[0]
        mw = next((m for m in lay['members'] if m['name'] == wm), None)
        mh = next((m for m in lay['members'] if m['name'] == hm), None)
        if mw is None or mh is None or count is None:
            problem('the parallel tables: %s has no %s and %s, or no length' % (stab, wm, hm))
            continue
        data = build.elf.read(ss[3], ss[0] + soff, lay['size'] * count)
        if data is None:
            problem('the parallel tables: %s\'s bytes are not in the build' % stab)
            continue
        pdata = build.elf.read(ps[3], ps[0] + poff, 4 * count) or b''
        for k in range(count):
            o = k * lay['size']
            w = struct.unpack_from(unpack[mw['size']], data, o + mw['offset'])[0]
            h = struct.unpack_from(unpack[mh['size']], data, o + mh['offset'])[0]
            word = struct.unpack_from('>I', pdata, 4 * k)[0] if 4 * k + 4 <= len(pdata) else 0
            if word:
                out[(psym, k)] = dict(width=w, height=h, fmt=fmt, bits=bits, word=word, poff=poff + 4 * k,
                                      rule='parallel')
    return out


def selected_geometry(build, layouts, problem):
    """{(variable, record index): dict(width, height, fmt, bits, word, poff, rule)} from SELECTED_TEXTURES, read from
    the build's bytes: per record, its texture member's word and the shape the rule gives from its fields (a NULL
    texture has none); poff: the texture member's offset in the variable"""
    out = {}
    unpack = {(1, False): '>B', (2, False): '>H', (4, False): '>I', (1, True): '>b', (2, True): '>h', (4, True): '>i'}
    for var, typ, tmem, shape, why in SELECTED_TEXTURES:
        vs, lay = build.symbol(var), layouts.get(typ)
        if vs is None or lay is None or 'members' not in lay:
            problem('the selected textures: %s (%s) is not in the build, or its type is not laid out (%s)' % (var, typ, why))
            continue
        mt = next((m for m in lay['members'] if m['name'] == tmem and m.get('kind') == 'pointer'), None)
        if mt is None:
            problem('the selected textures: %s has no pointer member %s (%s)' % (typ, tmem, var))
            continue
        value, size, styp, shndx = vs
        count = size // lay['size'] if size else 1
        if size and size % lay['size'] or not count:
            problem('the selected textures: %s is 0x%X bytes, not whole %s records' % (var, size, typ))
            continue
        data = build.elf.read(shndx, value, lay['size'] * count)
        if data is None:
            problem('the selected textures: %s\'s bytes are not in the build' % var)
            continue
        for k in range(count):
            o = k * lay['size']
            fields = dict((m['name'], struct.unpack_from(unpack[(m['size'], m['signed'])], data, o + m['offset'])[0])
                          for m in lay['members'] if m.get('kind') == 'scalar' and not m.get('float')
                          and (m['size'], m['signed']) in unpack)
            word = struct.unpack_from('>I', data, o + mt['offset'])[0]
            if not word:
                continue
            fmt, bits, w, h = shape(fields)
            if fmt is None:
                problem('the selected textures: %s[%d] names a texture the code draws in no format (%s)' % (var, k, why))
                continue
            out[(var, k)] = dict(width=w, height=h, fmt=fmt, bits=bits, word=word, poff=o + mt['offset'], rule='record')
    return out


def mint(path=REGISTRY):
    """registry rows for the blocks without one, in original-ROM order; no other row touched"""
    import asset_catalogue
    rom = open(asset_catalogue.BASEROM, 'rb').read()
    config = asset_catalogue.read_config()
    rows, mark = read_registry(path)
    have = {(r['rom'], r['kind']) for r in rows if r['status'] == 'active'}
    last = max([int(ID_RE.match(r['id']).group(1)) for r in rows if ID_RE.match(r['id'])] + [mark or 0])
    batch = max([r['batch'] for r in rows] or [0]) + 1
    new = []
    for s in config:
        end = s['end'] if s['end'] is not None else len(rom)
        if (s['start'], 'block') in have:
            continue
        last += 1
        new.append(dict(id=ID_FORMAT % last, kind='block', status='active', rom=s['start'], size=end - s['start'],
                        sha1=sha1(rom[s['start']:end]), batch=batch, note=s['name']))
    write_registry(rows + new, last, path)
    print('record_catalogue.py mint: %d block row(s) added; the highest identity given is %s' % (len(new),
                                                                                                ID_FORMAT % last))


def add_table(symbol, family, what, path=REGISTRY):
    """a registry row for a root table: its first byte and length in the original ROM from symbol_addrs.txt's original
    address and its header declaration"""
    import asset_catalogue
    if family not in FAMILIES:
        raise SystemExit('add-table: the family is one of %s' % ', '.join(FAMILIES))
    rom = open(asset_catalogue.BASEROM, 'rb').read()
    config = asset_catalogue.read_config()
    sa = asset_catalogue.read_symbol_addrs()
    if symbol not in sa:
        raise SystemExit('add-table: %s is not in symbol_addrs.txt' % symbol)
    addr = sa[symbol][0]
    seg = next((s for s in config if s.get('vram') is not None and s['vram'] <= addr < s['vram'] + (
        (s['end'] if s['end'] is not None else len(rom)) - s['start'])), None)
    if seg is None:
        raise SystemExit('add-table: no segment of the original layout links %s (0x%X)' % (symbol, addr))
    first = seg['start'] + (addr - seg['vram'])
    texts = header_texts()
    d = declarations(texts).get(symbol)
    if d is None:
        raise SystemExit('add-table: %s has no extern declaration in a header' % symbol)
    base, bounds = d[1], d[2]
    count = eval_bound(bounds[0], defines(texts)) if bounds else 1
    if base.endswith('*'):
        esize = 4
    elif base in c_layout.SCALARS:
        esize = c_layout.SCALARS[base][0]
    else:
        esize = c_layout.Layouts(list(texts.values())).get(base).size
    size = esize * count
    rows, mark = read_registry(path)
    if any(r['kind'] == 'table' and r['rom'] == first and r['status'] == 'active' for r in rows):
        raise SystemExit('add-table: a table row at 0x%X is already active' % first)
    last = max([int(ID_RE.match(r['id']).group(1)) for r in rows if ID_RE.match(r['id'])] + [mark or 0]) + 1
    batch = max([r['batch'] for r in rows] or [0]) + 1
    rows.append(dict(id=ID_FORMAT % last, kind='table', status='active', rom=first, size=size,
                     sha1=sha1(rom[first:first + size]), batch=batch, note='%s: %s (%s)' % (family, what, symbol)))
    write_registry(rows, last, path)
    print('record_catalogue.py add-table: %s %s: 0x%X, %d x 0x%X bytes' % (ID_FORMAT % last, symbol, first, count,
                                                                            esize))


def check_src(out):
    """the compiler's check of the layouts: a C unit of switch statements whose two case labels are equal (an error to
    the compiler) where a size, a member's offset (the members of an unnamed member included) or a root table's length
    differs from what this module reads from the headers"""
    import asset_catalogue
    texts = header_texts()
    decls = declarations(texts)
    consts = defines(texts)
    config = asset_catalogue.read_config()
    sa = asset_catalogue.read_symbol_addrs()
    rom = open(asset_catalogue.BASEROM, 'rb').read()
    rows, _ = read_registry()
    by_orig = collections.defaultdict(list)
    for n, (addr, segs, typ) in sa.items():
        by_orig[addr].append(n)
    roots, heads, names = [], set(), set()
    for r in rows:
        if r['kind'] != 'table' or r['status'] != 'active':
            continue
        seg = next((s for s in config if s['start'] <= r['rom'] < (s['end'] if s['end'] is not None else len(rom))),
                   None)
        if seg is None or seg.get('vram') is None:
            continue
        cand = [n for n in by_orig.get(seg['vram'] + r['rom'] - seg['start'], []) if n in decls]
        if cand:
            roots.append(cand[0])
            heads.add(decls[cand[0]][0])
    types = {decls[n][1].rstrip('*').strip() for n in roots}
    for ptab, stab, wm, hm, fmt, bits, why in PARALLEL_TABLES:
        if stab in decls:
            types.add(decls[stab][1].rstrip('*').strip())
    types |= unsized_roots(decls, sa, config, c_layout.Layouts(list(texts.values())))
    layouts = layout_closure(sorted(types), texts, lambda m: None)
    for name in layouts:                                        # the headers that define the types laid out
        pat = re.compile(r'\}\s*%s\s*;|\b(?:struct|union)\s+%s\s*\{' % (re.escape(name), re.escape(name)))
        for path, text in sorted(texts.items()):
            if pat.search(check_decls.strip(text)):
                heads.add(path)
                break
    lines = ['/* generated by tools/record_catalogue.py check-src: the compiler checks the catalogue\'s layouts. Each',
             '   check is a switch whose second case is the check\'s truth: where the build\'s C differs from the',
             '   catalogue, it is 0, the same label as the first, and the compiler stops with an error. (A negative',
             '   array bound is no such check: IDO 5.3 compiles it with a warning.) */',
             '#include "common.h"']
    lines += ['#include "%s"' % h.split('/', 1)[1] for h in sorted(heads)]
    n = 0

    def check(expr, what):
        # forty checks a function: one large function only gets uopt's "not optimized" warning
        nonlocal n
        if n % 40 == 0:
            lines.append(('}\n' if n else '') + 'void catalogue_layouts_check_%d(void) {' % (n // 40))
        n += 1
        lines.append('    switch (0) { case 0: case (%s): ; }   /* %s */' % (expr, what))

    for name in sorted(layouts):
        lay = layouts[name]
        if lay.get('opaque') or lay.get('kind') == 'alias':
            continue
        cn = lay.get('c', name)
        check('sizeof(%s) == %d' % (cn, lay['size']), '%s is %d bytes' % (name, lay['size']))

        def members(ms, prefix, base):
            for m in ms:
                off = base + m['offset']
                if m['name'] and not m['name'].startswith('<'):
                    path = prefix + m['name']
                    check('(unsigned int)&((%s *)0)->%s == %d' % (cn, path, off), '%s.%s at %d' % (name, path, off))
                    if m['kind'] in ('struct', 'union') and 'members' in m:          # a named member of an inline type
                        members(m['members'], path + '.', off)
                elif m['kind'] in ('struct', 'union') and 'members' in m:            # unnamed: its members are the parent's
                    members(m['members'], prefix, off)
        members(lay['members'], '', 0)
    for r in roots:
        base = decls[r][1]
        bounds = decls[r][2]
        count = eval_bound(bounds[0], consts) if bounds else None
        if count is not None:
            check('sizeof(%s) / sizeof(%s[0]) == %d' % (r, r, count), '%s has %d elements' % (r, count))
    lines.append('}')
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    print('record_catalogue.py check-src: %d checks of %d layouts and %d tables' % (n, len(layouts), len(roots)))


def main(argv):
    if argv[1:2] == ['check-src'] and len(argv) == 3:
        check_src(argv[2])
    elif argv[1:2] == ['mint'] and len(argv) == 2:
        mint()
    elif argv[1:2] == ['add-table'] and len(argv) == 5:
        add_table(argv[2], argv[3], argv[4])
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
